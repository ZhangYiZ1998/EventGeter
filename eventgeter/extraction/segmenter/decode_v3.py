"""decode_v3 = decode_v2 + disabling the relative threshold adaptively by signal flatness.

## Why

The relative threshold `thr = max(thr_rel x the query's signal peak, thr_rel_floor)` suits **peaked** signals but is
disastrous for **plateau** signals: the whole plateau lies below `thr_rel x peak`, so the interval is cut into pieces.

Measured (318 sit queries): D1 degraded 25.8% of sit queries, the worst ones from avgF1 1.000 to 0.000 -- the
reference was one long sit (e.g. 0-299), v0 output the whole interval, D1 only fragments such as (277,299). The sit
signal has a median of 0.59-0.64 and a peak of 0.88-0.95, while thr_rel=0.8 of the spine_legs group gives a
threshold of 0.71-0.76, **above the whole plateau**.

Flatness = median(signal) / max(signal); per-verb medians:
sit 0.639, turn 0.701, put 0.460 ... vs walk 0.034, throw 0.010, jump 0.008, a separation of about 60x.
(Flatness is unrelated to the fraction of the window covered by the reference, Spearman -0.023 p=0.93; it is an
independent signal-shape feature.)

## New parameters

  flat_gate      None (default) = fully off, value-for-value identical to decode_v2. With a value g, queries whose
                 flatness is >= g use the strategy below.
  flat_thr_rel   the **relative threshold coefficient** used when triggered (recommended). Plateau signals need a
                 lower thr_rel (e.g. 0.5 x peak) rather than a fixed threshold -- falling back to thr_part=0.25 raised
                 the whole-window output rate from 0.036 to 0.085, which is exactly v0's old problem (a fixed
                 threshold is too low for plateau signals and captures the noise together with the interval).
  flat_floor_to  when triggered and flat_thr_rel is None: disable the relative threshold and set thr_part to this
                 value; when both are None: disable the relative threshold and keep thr_part (the first version;
                 the whole-window rate rises).

Flatness is computed on the signal after edge correction -> deriv -> maxfilt, the same signal that is compared with
the threshold.
"""
from typing import Any, Dict, Optional

import numpy as np
from scipy.ndimage import maximum_filter1d

from . import decode_v2

NEW_KEYS_V3 = {'flat_gate': None, 'flat_thr_rel': None, 'flat_floor_to': None,
               'flat_stat': 'median_max', 'flat_seg_min': None, 'flat_big_frac': 0.9}


def _preprocess(probs_map_T6: np.ndarray, p: Dict[str, Any]) -> np.ndarray:
    """Line-by-line the preprocessing of decode_v2.decode (edge correction -> deriv -> maxfilt).
    Correctness is checked by an equivalence test: with flat_gate=None, v3 must equal v2 value for value."""
    x = np.array(probs_map_T6, dtype=np.float32, copy=True)
    T = x.shape[0]
    h, t = int(p['edge_head']), int(p['edge_tail'])
    if h > 0:
        x[:h] = x[h]
    if t > 0:
        x[T - t:] = x[T - t - 1]
    k = int(p['deriv_k'])
    if k > 0:
        idx = np.arange(T)
        x = np.abs(x[np.minimum(idx + k, T - 1)] - x[np.maximum(idx - k, 0)]).astype(np.float32)
    w = int(p['maxfilt'])
    if w > 1:
        x = maximum_filter1d(x, size=w, axis=0, mode='nearest').astype(np.float32)
    return x


def signal_of(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, p: Dict[str, Any]) -> np.ndarray:
    """The 1D signal the decoder actually compares with the threshold (after preprocessing, per-frame max over active parts)."""
    x = _preprocess(probs_map_T6, p)
    m = np.asarray(active_mask_6, bool)
    if not m.any():
        m = np.ones(6, bool)
    return x[:, m].max(axis=1)


def flatness(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, p: Dict[str, Any],
             stat: str = 'median_max') -> float:
    """Flatness, two variants:
      median_max (default): median(sig)/max(sig).
      p25_p75             : p25(sig)/p75(sig). Quantiles instead of median/max are insensitive to a few noisy frames
                            raising the max, so there are fewer false plateaus.
    """
    sig = signal_of(probs_map_T6, active_mask_6, p)
    if stat == 'p25_p75':
        num, den = float(np.percentile(sig, 25)), float(np.percentile(sig, 75))
    elif stat == 'median_max':
        num, den = float(np.median(sig)), float(sig.max())
    else:
        raise ValueError(f'unknown flat_stat: {stat}')
    return 0.0 if den <= 0 else float(num / den)


def decode(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, params: Optional[Dict[str, Any]] = None,
           pooled: Optional[float] = None) -> Dict[str, Any]:
    raw = dict(params or {})
    gate = raw.pop('flat_gate', None)
    flat_rel = raw.pop('flat_thr_rel', None)
    floor_to = raw.pop('flat_floor_to', None)
    stat = raw.pop('flat_stat', 'median_max')
    seg_min = raw.pop('flat_seg_min', None)
    big_frac = float(raw.pop('flat_big_frac', 0.9))
    for g in (raw.get('group_overrides') or {}).values():
        for kk in NEW_KEYS_V3:
            g.pop(kk, None)
    if gate is None:
        return decode_v2.decode(probs_map_T6, active_mask_6, raw, pooled)

    eff = decode_v2.resolve(raw, active_mask_6)          # group overrides already merged
    f = flatness(probs_map_T6, active_mask_6, eff, stat)
    triggered = eff['thr_rel'] is not None and f >= float(gate)
    if not triggered:
        res = decode_v2.decode(probs_map_T6, active_mask_6, eff, pooled)
        res['flatness'] = f
        res['flat_triggered'] = False
        res['flat_reverted'] = False
        return res

    eff2 = dict(eff)
    if flat_rel is not None:
        eff2['thr_rel'] = float(flat_rel)                # recommended: a lower relative coefficient
    else:
        eff2['thr_rel'] = None                           # fall back to the fixed threshold
        if floor_to is not None:
            eff2['thr_part'] = float(floor_to)
    res = decode_v2.decode(probs_map_T6, active_mask_6, eff2, pooled)

    # True-plateau check: if the relaxed threshold produced a "large" segment, its **minimum inside the segment**
    # must also be high enough. The lowest point of a real long-event plateau is close to the plateau height,
    # whereas a large segment formed by noise joined at a low threshold has a minimum well below the peak. Otherwise
    # the whole query falls back to the untriggered result (rather than dropping the segment, which would raise the
    # empty-output rate).
    reverted = False
    if seg_min is not None and res['global_segs']:
        sig = signal_of(probs_map_T6, active_mask_6, eff)
        T = len(sig)
        mx = float(sig.max())
        for s, e in res['global_segs']:
            if (e - s + 1) / T >= big_frac and mx > 0 and float(sig[s:e + 1].min()) < float(seg_min) * mx:
                reverted = True
                break
    if reverted:
        res = decode_v2.decode(probs_map_T6, active_mask_6, eff, pooled)
    res['flatness'] = f
    res['flat_triggered'] = not reverted
    res['flat_reverted'] = reverted
    return res
