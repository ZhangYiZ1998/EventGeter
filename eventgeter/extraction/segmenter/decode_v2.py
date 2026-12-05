"""v2 decoder: v1 + rules grouped by the active part mask (second tuning round).

New parameters (with all defaults v2 == v1 == v0, checked programmatically):
  group_overrides  {group: {parameter: value}}: override any parameter per active-mask group. Groups are defined by
                   the mask, not by the verb name (registered in advance, so verbs cannot be picked by name):
                   root = root only (turn/look/spin); legs = both legs only (walk/step/jog/stumble/hop);
                   hands = both hands only (raise/pick/put/place/throw ...); spine_legs = torso + both legs
                   (stand/sit/run/kick/squat); other = everything else.
  deriv_k          > 0 replaces the raw probability map by |p(t+k) - p(t-k)| (clamped at both ends). Reason: the root
                   signal follows "heading deviation from frame 0" (Spearman 0.925), so the event is on the edge.
  maxfilt          > 1 applies a 1D maximum filter of that window to the raw probability map. Reason: leg verbs give
                   one narrow peak per step; the envelope is the action interval.
  pooled_gate      if not None, queries with pooled_prob below the gate output no segment (suppresses hallucinated
                   segments for negative / low-confidence queries).
Order: edge correction -> deriv -> maxfilt -> smoothing -> threshold (v1 logic) -> macro merging -> padding.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
from scipy.ndimage import maximum_filter1d

from . import decode_v1

GROUPS = {(0, 0, 0, 0, 0, 1): 'root', (0, 0, 0, 1, 1, 0): 'legs', (0, 1, 1, 0, 0, 0): 'hands', (1, 0, 0, 1, 1, 0): 'spine_legs'}
GROUP_NAMES = ('root', 'legs', 'hands', 'spine_legs', 'other')
NEW_KEYS = {'deriv_k': 0, 'maxfilt': 0, 'pooled_gate': None}
PARAMS_V2: Dict[str, Any] = {**decode_v1.PARAMS_V1, **NEW_KEYS, 'group_overrides': {}}


def group_of(mask) -> str:
    return GROUPS.get(tuple(int(x) for x in np.asarray(mask).astype(bool)), 'other')


def resolve(params: Optional[Dict[str, Any]], mask) -> Dict[str, Any]:
    p = dict(PARAMS_V2)
    if params:
        unknown = set(params) - set(PARAMS_V2)
        if unknown:
            raise KeyError(f'unknown decoding parameters: {sorted(unknown)}')
        p.update(params)
    go = p.pop('group_overrides') or {}
    bad = set(go) - set(GROUP_NAMES)
    if bad:
        raise KeyError(f'unknown groups: {sorted(bad)}')
    ov = go.get(group_of(mask), {})
    unknown = set(ov) - (set(PARAMS_V2) - {'group_overrides'})
    if unknown:
        raise KeyError(f'unknown parameters in group overrides: {sorted(unknown)}')
    p.update(ov)
    return p


def decode(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, params: Optional[Dict[str, Any]] = None,
           pooled: Optional[float] = None) -> Dict[str, Any]:
    p = resolve(params, active_mask_6)
    if p['pooled_gate'] is not None:
        if pooled is None:
            raise ValueError('pooled_gate needs pooled')
        if pooled < p['pooled_gate']:
            return {'global_segs': [], 'micro_global_segs': [], 'thr_effective': float('nan'), 'gated': True}
    x = np.array(probs_map_T6, dtype=np.float32, copy=True)
    T = x.shape[0]
    h, t = int(p['edge_head']), int(p['edge_tail'])
    if h + t >= T:
        raise ValueError(f'edge_head+edge_tail={h + t} ≥ T={T}')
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
    v1p = {kk: vv for kk, vv in p.items() if kk not in NEW_KEYS}
    v1p['edge_head'] = 0; v1p['edge_tail'] = 0          # already applied above
    res = decode_v1.decode(x, active_mask_6, v1p)
    res['gated'] = False
    return res
