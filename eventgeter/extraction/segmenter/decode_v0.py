"""v0 decoder: verb segments from cached Judge probability maps.

A line-by-line reproduction of the original segment-extraction chain, without changing any rule; it is the baseline
of the decoder tuning:
  - main flow = the original action segment extraction (temporal smoothing -> decode_saliency_to_segments2 -> macro
    merging), boundary-related parts only, without part-group labelling;
  - decode_saliency_to_segments2 is copied line by line from judge/action_judge.py (copied so that the rules can be
    changed without touching the model module);
  - the other helpers come from the byte-identical copy action_segment_extract_v0_repo_copy.py.
Equivalence with the original chain was checked programmatically, not by inspection.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import torch

from . import action_segment_extract_v0_repo_copy as _repo

# all decoding-related keys of TRAINDIS5_EXTRACTION_DEFAULTS (judge/traindis_utils.py)
PARAMS_V0: Dict[str, Any] = {
    'thr_part': 0.4,
    'thr_global': None,
    'global_mode': 'any',
    'min_len': 10,
    'gap_merge': 10,
    'time_smooth': True,
    'time_smooth_window': 7,
    'time_smooth_mode': 'avg',
    'macro_merge': True,
    'macro_max_gap': 20,
    'macro_max_pause_ratio': 0.35,
    'macro_min_coverage': 0.45,
    'macro_min_part_iou': 0.5,
    'macro_part_keep_ratio': 0.7,
    'macro_min_part_score': 0.2,
    'macro_focus_reduce': 'max',
    'macro_smooth_window': 9,
}


def decode_saliency_to_segments2(probs_map, parts_focus, thr_part=0.55, thr_global=None, global_mode='any',
                                 min_len=6, gap_merge=3):
    """Copied from judge/action_judge.py (docstring omitted)."""
    if probs_map.dim() != 3:
        raise ValueError(f"Expected probs_map of shape (B,T,P), got {probs_map.shape}")
    if parts_focus.dim() != 2:
        raise ValueError(f"Expected parts_focus of shape (B,P), got {parts_focus.shape}")
    B, T, P = probs_map.shape
    if parts_focus.shape != (B, P):
        raise ValueError(f"parts_focus must have shape (B,P)=({B},{P}), got {parts_focus.shape}")
    if thr_global is None:
        thr_global = thr_part
    focus = parts_focus.to(device=probs_map.device)
    if focus.dtype != torch.bool:
        focus = focus != 0
    results: Dict[int, Dict[str, list]] = {}

    def _segments(mask_1d: torch.Tensor) -> list:
        segs = []
        in_seg = False
        s = 0
        for t in range(T):
            if bool(mask_1d[t]) and not in_seg:
                in_seg = True
                s = t
            if in_seg and (t == T - 1 or not bool(mask_1d[t + 1])):
                e = t
                segs.append((s, e))
                in_seg = False
        merged = []
        for seg in segs:
            if not merged:
                merged.append(seg)
                continue
            ps, pe = merged[-1]
            cs, ce = seg
            if cs - pe - 1 <= gap_merge:
                merged[-1] = (ps, ce)
            else:
                merged.append(seg)
        merged = [(s, e) for (s, e) in merged if (e - s + 1) >= min_len]
        return merged

    for b in range(B):
        focus_b = focus[b]
        idx_parts = torch.where(focus_b)[0].tolist()
        per_part: Dict[int, list] = {}
        for p in idx_parts:
            mask_p = probs_map[b, :, p] > thr_part
            per_part[int(p)] = _segments(mask_p)
        if len(idx_parts) == 0:
            glob_segs = []
        else:
            sub = probs_map[b, :, idx_parts]
            if global_mode == "any":
                glob_mask = (sub > thr_part).any(dim=-1)
            elif global_mode == "max":
                glob_mask = sub.max(dim=-1).values > thr_global
            elif global_mode == "mean":
                glob_mask = sub.mean(dim=-1) > thr_global
            else:
                raise ValueError(f"global_mode must be 'any', 'max', or 'mean', got {global_mode}")
            glob_segs = _segments(glob_mask)
        results[b] = {"parts": per_part, "global_segs": glob_segs}
    return results


def decode(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """One (sample, verb): probability map [T,6] + part mask [6] -> segments (inclusive frame indices)."""
    p = dict(PARAMS_V0)
    if params:
        unknown = set(params) - set(PARAMS_V0)
        if unknown:
            raise KeyError(f'unknown decoding parameters: {sorted(unknown)}')
        p.update(params)
    probs_map = torch.as_tensor(np.asarray(probs_map_T6, dtype=np.float32)).unsqueeze(0)      # [1,T,6]
    active_part_mask = torch.as_tensor(np.asarray(active_mask_6).astype(bool)).unsqueeze(0)  # [1,6]
    if p['time_smooth']:
        decode_probs_map = _repo._temporal_smooth_group_probs(probs_map, window=p['time_smooth_window'], mode=p['time_smooth_mode'])
    else:
        decode_probs_map = probs_map
    decoded = decode_saliency_to_segments2(decode_probs_map, active_part_mask, thr_part=p['thr_part'],
                                           thr_global=p['thr_global'], global_mode=p['global_mode'],
                                           min_len=p['min_len'], gap_merge=p['gap_merge'])
    micro = [tuple(seg) for seg in decoded[0]['global_segs']]
    if p['macro_merge']:
        info = _repo._macro_merge_segments(
            micro, probs_map[0], active_part_mask[0], thr_part=p['thr_part'], max_gap=p['macro_max_gap'],
            max_pause_ratio=p['macro_max_pause_ratio'], min_macro_coverage=p['macro_min_coverage'],
            min_part_iou=p['macro_min_part_iou'], part_keep_ratio=p['macro_part_keep_ratio'],
            min_part_score=p['macro_min_part_score'], focus_reduce=p['macro_focus_reduce'],
            smooth_window=p['macro_smooth_window'])
        final = [tuple(seg) for seg in info['macro_segs']]
        log = info['decision_log']
    else:
        final, log = micro, None
    return {'global_segs': [[int(s), int(e)] for s, e in final],
            'micro_global_segs': [[int(s), int(e)] for s, e in micro],
            'macro_decision_log': log}
