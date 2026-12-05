"""decode_v4 = decode_v3 + **an absolute threshold predicted from the signal's own statistics**.

## Why

Leave-one-verb-out measurements: when one configuration is forced onto every verb, the most damaged verbs are
**largely recovered by a suitable absolute threshold alone** -- shake +0.280, clean +0.274, crawl +0.241, sit +0.229,
spin +0.215 (own best fixed threshold vs the leave-one-verb-out pipeline); verbs the pipeline handles well (walk,
turn, kick) get worse with their own best fixed threshold (-0.10 to -0.14), since they benefit from
smoothing/derivatives. This agrees with the ceiling analysis: oracle-strip (per-query absolute threshold) 0.501 vs
oracle-full (the current route pushed to its limit) 0.396.

Two simpler hypotheses were rejected by measurement: flatness, Spearman -0.309 p=0.067; deviation from the group's
typical shape, -0.271 p=0.109 -- **neither significant**, so instead of binning by a single shape feature the
threshold is regressed.

## Rule

`thr = clip(a · feat(signal) + b · pooled + c, lo, hi)`, where feat is computed from **the probability map alone**,
never from the verb name or the reference. The capacity is deliberately limited to 1-3 parameters: a high-capacity
fit on the 31 tuning verbs would overfit, while the goal is to hold for **the 37th verb**.

New parameters (all defaults -> value-for-value identical to decode_v3, checked on real queries):
  stats_feat  None = off. One of q10/q25/q50/q75/q90/max/mean/flat/peakw/jitter
  stats_a     coefficient of feat       stats_b  coefficient of pooled (counted as 0 when pooled is None)
  stats_c     constant                  stats_lo / stats_hi  clipping interval (default 0.02 / 0.9)

The threshold must be computed on **the signal that is actually compared with it**: after preprocessing
(edge/derivative/maxfilt) **and** temporal smoothing as in decode_v1. The preprocessed signal alone would not match
the scale of `thr_rel` (smoothing lowers the peaks).
"""
from typing import Any, Dict, Optional

import numpy as np
import torch

from . import action_segment_extract_v0_repo_copy as _repo
from . import decode_v2, decode_v3

NEW_KEYS_V4 = {'stats_feat': None, 'stats_a': 0.0, 'stats_b': 0.0, 'stats_c': 0.25,
               'stats_lo': 0.02, 'stats_hi': 0.9}
FEATS = ('q10', 'q25', 'q50', 'q75', 'q90', 'max', 'mean', 'flat', 'peakw', 'jitter')


def thresholded_signal(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, p: Dict[str, Any]) -> np.ndarray:
    """The 1D signal the decoder really compares with the threshold: preprocessing (decode_v3._preprocess) ->
    temporal smoothing (as decode_v1) -> per-frame max over active parts."""
    x = decode_v3._preprocess(probs_map_T6, p)
    if p.get('time_smooth'):
        t = torch.from_numpy(np.asarray(x, dtype=np.float32)).unsqueeze(0)
        x = _repo._temporal_smooth_group_probs(t, window=p['time_smooth_window'],
                                               mode=p['time_smooth_mode'])[0].numpy()
    m = np.asarray(active_mask_6, bool)
    if not m.any():
        m = np.ones(6, bool)
    return np.asarray(x)[:, m].max(axis=1)


def feature(sig: np.ndarray, name: str) -> float:
    """A shape statistic computed from the probability map only; never from the verb name or the reference."""
    mx = float(sig.max()) if sig.size else 0.0
    if name in ('q10', 'q25', 'q50', 'q75', 'q90'):
        return float(np.percentile(sig, int(name[1:])))
    if name == 'max':
        return mx
    if name == 'mean':
        return float(sig.mean())
    if name == 'flat':
        return 0.0 if mx <= 0 else float(np.median(sig) / mx)
    if name == 'peakw':
        return 0.0 if mx <= 0 else float((sig > 0.5 * mx).mean())
    if name == 'jitter':
        return float(np.median(np.abs(np.diff(sig)))) if sig.size > 1 else 0.0
    raise ValueError(f'unknown stats_feat: {name} (one of {FEATS})')


def predict_thr(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, eff: Dict[str, Any],
                pooled: Optional[float]) -> float:
    sig = thresholded_signal(probs_map_T6, active_mask_6, eff)
    f = feature(sig, eff['stats_feat'])
    thr = float(eff['stats_a']) * f + float(eff['stats_b']) * (0.0 if pooled is None else float(pooled)) + float(eff['stats_c'])
    return float(np.clip(thr, float(eff['stats_lo']), float(eff['stats_hi'])))


def decode(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, params: Optional[Dict[str, Any]] = None,
           pooled: Optional[float] = None) -> Dict[str, Any]:
    raw = dict(params or {})
    mine = {k: raw.pop(k, v) for k, v in NEW_KEYS_V4.items()}
    go = raw.get('group_overrides') or {}
    g = decode_v2.group_of(active_mask_6)
    for name, ov in go.items():                      # stats_* in group overrides apply to that group only
        for k in list(ov):
            if k in NEW_KEYS_V4:
                val = ov.pop(k)
                if name == g:
                    mine[k] = val
    if mine['stats_feat'] is None:
        return decode_v3.decode(probs_map_T6, active_mask_6, raw, pooled)

    # The statistics threshold and the v3 plateau gate are **structurally exclusive**: the gate only triggers when
    # thr_rel is set, and this path clears thr_rel. Silently dropping the v3 parameters here would make a base
    # configuration with flat_gate quietly skip a gate while still producing results, so it raises instead.
    if raw.get('flat_gate') is not None or any((ov or {}).get('flat_gate') is not None for ov in go.values()):
        raise ValueError('stats_feat and flat_gate cannot be combined: the statistics threshold clears thr_rel, so the plateau gate would never trigger')
    eff = decode_v2.resolve({k: v for k, v in raw.items() if k not in decode_v3.NEW_KEYS_V3}, active_mask_6)
    eff.update(mine)
    thr = predict_thr(probs_map_T6, active_mask_6, eff, pooled)
    eff2 = {k: v for k, v in eff.items() if k not in NEW_KEYS_V4}
    eff2['thr_rel'] = None                            # the statistics threshold replaces the relative threshold
    eff2['thr_part'] = thr
    eff2['group_overrides'] = {}                      # eff is already merged; do not let the group overrides apply again
    res = decode_v3.decode(probs_map_T6, active_mask_6, eff2, pooled)
    res['stats_thr'] = thr
    return res
