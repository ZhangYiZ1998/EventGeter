"""v5 decoder (D5, used with the J141V3 Judge): v2 + a hold group for maintenance heads.

D2 groups heads by their active mask only (decode_v2.group_of), but after the posture split <family>_still and
<family>_down have the same mask and would share one group and its parameters. v5 adds a group defined by the head
name suffix: heads ending in '_still' -> 'hold' (maintaining a posture); all other heads are grouped by mask as before.
It is a generic suffix rule, not a choice of specific verbs (in line with v2's "by mask, registered in advance").
Parameters: group_overrides['hold'] is applied on top of the parameters of the head's mask group (starting from the
current D2 values); without a 'hold' override the result is value-for-value identical to decode_v2 (checked
programmatically).
Callers must pass head (without it there is no hold group, i.e. v2; to avoid silently using the wrong group, a hold
override with head=None raises).
"""
from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np

from . import decode_v2 as D2

HOLD_SUFFIX = '_still'
GROUP_NAMES = D2.GROUP_NAMES + ('hold',)


def group_of(mask, head: Optional[str] = None) -> str:
    if head is not None and head.endswith(HOLD_SUFFIX):
        return 'hold'
    return D2.group_of(mask)


def resolve(params: Optional[Dict[str, Any]], mask, head: Optional[str] = None) -> Dict[str, Any]:
    p = dict(params or {})
    go = dict(p.get('group_overrides') or {})
    hold = go.pop('hold', None)
    p['group_overrides'] = go
    r = D2.resolve(p, mask)
    if hold:
        if head is None:
            raise ValueError('the parameters contain a hold group override but the caller passed no head (it would silently group by mask)')
        unknown = set(hold) - (set(D2.PARAMS_V2) - {'group_overrides'})
        if unknown:
            raise KeyError(f'unknown parameters in the hold group override: {sorted(unknown)}')
        if group_of(mask, head) == 'hold':
            r.update(hold)
    return r


def decode(probs_map_T6: np.ndarray, active_mask_6: np.ndarray, params: Optional[Dict[str, Any]] = None,
           pooled: Optional[float] = None, head: Optional[str] = None) -> Dict[str, Any]:
    flat = resolve(params, active_mask_6, head)
    flat['group_overrides'] = {}
    return D2.decode(probs_map_T6, active_mask_6, flat, pooled=pooled)


class _Bound:
    """Binds head into the v2-style interface (decode/resolve/group_of without head), for selection/segjoint.MapDecoder."""

    def __init__(self, head):
        self.head = head

    def decode(self, probs, mask, params, pooled=None):
        return decode(probs, mask, params, pooled=pooled, head=self.head)

    def resolve(self, params, mask):
        return resolve(params, mask, self.head)

    def group_of(self, mask):
        return group_of(mask, self.head)


def map_decoder(maps_dir, params, old_masks):
    """v5 version of segjoint.MapDecoder: the head name is bound per (motion, head); the mask check uses the old-mask
    view given by the caller (the v3 heads include split and added heads)."""
    from eventgeter.extraction.selection import segjoint as SJ

    class MapDecoderV5(SJ.MapDecoder):
        def __init__(self):
            super().__init__(maps_dir, params=params, check_mask=False)
            self.view = {v: [bool(x) for x in m] for v, m in old_masks.items()}

        def __call__(self, sid, verb):
            k = (sid, verb)
            if k not in self.cache:
                _, mask, _ = self.load(sid, verb)
                if np.asarray(mask).astype(bool).tolist() != self.view[verb]:
                    raise ValueError(f'{sid} mask__{verb} is not the old-mask grouping view')
                self.D2 = _Bound(verb)
            return super().__call__(sid, verb)

    return MapDecoderV5()
