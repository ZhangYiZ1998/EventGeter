"""v1 decoder: v0 + four optional rules (first tuning round, based on a diagnosis of the baseline decoder).

New parameters (with all defaults the output equals v0 segment for segment, checked programmatically):
  edge_head / edge_tail  edge correction: replace the first k / last k frames of the raw probability map with the
                         value of frame k / frame -(k+1). Reason: the mean raw signal is about 0.37 in the first 3
                         frames and 0.5 in the last 3, against 0.2-0.27 in the middle (model boundary artefact).
  thr_low                hysteresis: candidate runs are taken at thr_low and kept only if they contain a frame > thr
                         (the high threshold). Reason: the median fraction of reference frames with signal > 0.4 is
                         only 0.52 (peaks too narrow), against 0.82 for > 0.2.
  thr_rel / thr_rel_floor relative threshold: thr = max(thr_rel x the maximum smoothed signal of the query's active
                         parts, thr_rel_floor), replacing thr_part.
  seg_pad                pad both ends of the final segments by k frames (clipped to the window; overlaps merged).
"""
from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import torch

from . import action_segment_extract_v0_repo_copy as _repo
from .decode_v0 import PARAMS_V0, decode_saliency_to_segments2

PARAMS_V1: Dict[str, Any] = {**PARAMS_V0, 'edge_head': 0, 'edge_tail': 0, 'thr_low': None, 'thr_rel': None,
                             'thr_rel_floor': 0.0, 'seg_pad': 0}


def _runs(mask: np.ndarray):
    d = np.diff(np.r_[0, mask.astype(np.int8), 0])
    return list(zip(np.flatnonzero(d == 1).tolist(), (np.flatnonzero(d == -1) - 1).tolist()))


def _merge_filter(segs, gap_merge, min_len):
    """Line-for-line the same merging and filtering as _segments inside decode_saliency_to_segments2."""
    merged = []
    for seg in segs:
        if merged and seg[0] - merged[-1][1] - 1 <= gap_merge:
            merged[-1] = (merged[-1][0], seg[1])
        else:
            merged.append(seg)
    return [(s, e) for s, e in merged if (e - s + 1) >= min_len]


def decode(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    p = dict(PARAMS_V1)
    if params:
        unknown = set(params) - set(PARAMS_V1)
        if unknown:
            raise KeyError(f'unknown decoding parameters: {sorted(unknown)}')
        p.update(params)
    probs = np.array(probs_map_T6, dtype=np.float32, copy=True)
    T = probs.shape[0]
    mask = np.asarray(active_mask_6).astype(bool)
    h, t = int(p['edge_head']), int(p['edge_tail'])
    if h + t >= T:
        raise ValueError(f'edge_head+edge_tail={h + t} ≥ T={T}')
    if h > 0:
        probs[:h] = probs[h]
    if t > 0:
        probs[T - t:] = probs[T - t - 1]
    probs_map = torch.from_numpy(probs).unsqueeze(0)
    active = torch.from_numpy(mask).unsqueeze(0)
    dec = _repo._temporal_smooth_group_probs(probs_map, window=p['time_smooth_window'], mode=p['time_smooth_mode']) \
        if p['time_smooth'] else probs_map

    thr = p['thr_part']
    if p['thr_rel'] is not None:
        if not mask.any():
            thr = 1.0
        else:
            thr = max(float(p['thr_rel']) * float(dec[0][:, mask].max()), float(p['thr_rel_floor']))

    if p['thr_low'] is None:
        decoded = decode_saliency_to_segments2(dec, active, thr_part=thr, thr_global=p['thr_global'],
                                               global_mode=p['global_mode'], min_len=p['min_len'], gap_merge=p['gap_merge'])
        micro = [tuple(s) for s in decoded[0]['global_segs']]
    else:
        if p['global_mode'] != 'any':
            raise ValueError('thr_low is implemented only for global_mode=any')
        if not p['thr_low'] <= thr:
            raise ValueError(f"thr_low={p['thr_low']} must be <= the high threshold {thr}")
        if not mask.any():
            micro = []
        else:
            sub = dec[0][:, mask].numpy()
            high = (sub > thr).any(-1)
            low = (sub > p['thr_low']).any(-1)
            cand = [(s, e) for s, e in _runs(low) if high[s:e + 1].any()]
            micro = _merge_filter(cand, p['gap_merge'], p['min_len'])

    if p['macro_merge']:
        info = _repo._macro_merge_segments(
            micro, probs_map[0], active[0], thr_part=thr, max_gap=p['macro_max_gap'],
            max_pause_ratio=p['macro_max_pause_ratio'], min_macro_coverage=p['macro_min_coverage'],
            min_part_iou=p['macro_min_part_iou'], part_keep_ratio=p['macro_part_keep_ratio'],
            min_part_score=p['macro_min_part_score'], focus_reduce=p['macro_focus_reduce'],
            smooth_window=p['macro_smooth_window'])
        final = [tuple(s) for s in info['macro_segs']]
    else:
        final = micro
    pad = int(p['seg_pad'])
    if pad > 0 and final:
        padded = sorted((max(0, s - pad), min(T - 1, e + pad)) for s, e in final)
        final = [padded[0]]
        for s, e in padded[1:]:
            if s <= final[-1][1] + 1:
                final[-1] = (final[-1][0], max(final[-1][1], e))
            else:
                final.append((s, e))
    return {'global_segs': [[int(s), int(e)] for s, e in final],
            'micro_global_segs': [[int(s), int(e)] for s, e in micro], 'thr_effective': float(thr)}
