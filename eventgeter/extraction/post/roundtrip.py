"""Window completion for out-and-return verbs. The kinematic helpers height / vel / V are copied from the analysis
scripts that defined the verb motion attributes (copied rather than imported, since those scripts pull in analysis
code).
Scope: verbs of category roundtrip in the frozen table configs/verb_motion_attrs_v1.json (periodic verbs are not
handled), windows with window_kind in {anchor, repeat_hull}.
Reference-point height, +-2-frame differences at 30 fps, +-0.25 m/s; a phase = >= 6 consecutive frames of one sign.
  roundtrip_scope: 'both' (the window meets both a rising and a falling phase) / 'half' / 'none' (no vertical
  out-and-return visible);
  'half' with a phase of the missing direction within 60 frames (2 s) outside the window -> the window is extended to
  cover the nearest such phase; it never crosses the windows of order partners in the text and never overlaps the
  windows of other events of the same head in the caption (violations are only flagged).
  Extended events record roundtrip_ext = the window before extension."""
import json
from pathlib import Path

import numpy as np

from eventgeter.extraction.selection import segjoint as SJ

SNAP = Path(__file__).resolve().parent.parent
NEAR, MINRUN, V, FPS = 60, 6, 0.25, 30
RT = {v: x['ref_point'] for v, x in json.load(open(SNAP / 'configs/verb_motion_attrs_v1.json'))['verbs'].items() if x['category'] == 'roundtrip'}


def height(mo, part):
    if part == 'wrist_rel_shoulder':
        return np.maximum(mo[:, 20, 1] - mo[:, 16, 1], mo[:, 21, 1] - mo[:, 17, 1])
    if part == 'pelvis_rel_floor':
        return mo[:, 0, 1] - min(mo[:, 10, 1].min(), mo[:, 11, 1].min())
    if part == 'head_rel_pelvis':
        return mo[:, 15, 1] - mo[:, 0, 1]
    if part == 'wrist':
        return np.maximum(mo[:, 20, 1], mo[:, 21, 1]) - mo[:, 0, 1]
    if part == 'head':
        return mo[:, 15, 1] - mo[:, 0, 1]
    return mo[:, 0, 1]


def vel(h):
    T = len(h); i = np.arange(T); a = np.minimum(i + 2, T - 1); b = np.maximum(i - 2, 0)
    return (h[a] - h[b]) / ((a - b).clip(min=1) / FPS)


def runs(b, minl=MINRUN):
    out, i, T = [], 0, len(b)
    while i < T:
        if b[i]:
            j = i
            while j < T and b[j]:
                j += 1
            if j - i >= minl:
                out.append((i, j - 1))
            i = j
        else:
            i += 1
    return out


def phases(motion_dir, sid, ref, cache):
    k = (sid, ref)
    if k not in cache:
        if len(cache) > 64:
            cache.clear()
        mo = np.load(Path(motion_dir) / f'{sid}.npy', allow_pickle=True).astype(np.float64)
        v = vel(height(mo, ref)); cache[k] = (runs(v > V), runs(v < -V))
    return cache[k]


def apply(line, ev, cache, motion_dir, mode='seq'):
    """ev = list of events that already have window (modified in place). Returns the number of extended events."""
    _, R = SJ.relation_matrix([e['rel'] for e in line['events']], mode)
    n = 0
    for i, e in enumerate(ev):
        h = e.get('head')
        if h not in RT or e.get('window_kind') not in ('anchor', 'repeat_hull'):
            continue
        ups, dns = phases(motion_dir, line['sample_id'], RT[h], cache)
        s, t = e['window']
        hit = lambda ph: [p for p in ph if p[1] >= s and p[0] <= t]
        hu, hd = hit(ups), hit(dns)
        e['roundtrip_scope'] = 'both' if hu and hd else ('half' if hu or hd else 'none')
        if e['roundtrip_scope'] != 'half':
            continue
        miss = dns if hu else ups
        cand = [p for p in miss if t < p[0] <= t + NEAR] + [p for p in miss if s - NEAR <= p[1] < s]
        if not cand:
            continue
        p = min(cand, key=lambda q: q[0] - t if q[0] > t else s - q[1])
        w = [min(s, p[0]), max(t, p[1])]
        lo, hi = 0, 10 ** 9
        for j, f in enumerate(ev):
            if j == i or f.get('window') is None:
                continue
            if R[i][j] == SJ.FWD:
                hi = min(hi, f['window'][0] - 1)
            elif R[i][j] == SJ.REV:
                lo = max(lo, f['window'][1] + 1)
        clash = any(f.get('head') == h and f.get('window') is not None and w[0] <= f['window'][1] and f['window'][0] <= w[1]
                    for j, f in enumerate(ev) if j != i)
        if w[0] < lo or w[1] > hi or clash:
            continue
        e['roundtrip_ext'] = [s, t]; e['window'] = w; n += 1
    return n
