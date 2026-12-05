"""Pure-function library for joint window selection over a whole caption. It reads no BABEL information and works
on any HumanML3D motion.

Input: the events parsed from one caption (text order, with `relation_to_prev` and the Judge head they map to) and
the motion's probability maps for those heads. Output: the selected anchor segment of every event and the class of
every D1 segment (anchor / unselected / conflict).

Rules (fixed before looking at results; mode seq, None = unknown):
 1. Adjacent links follow relation_to_prev (before = this event precedes the previous event in the text):
    then/after -> the earlier one first (FWD); before -> the later one first (REV); parallel -> simultaneous (PAR);
    seq / None depend on mode: none = everything unknown (control); strict = both unknown; seq = seq means earlier
    first, None unknown; all = both mean earlier first.
 2. The relation of any two events (i<j) is folded along the chain: simultaneous∘X = X; ordered∘same direction or
    simultaneous = ordered; ordered∘opposite = unknown; anything with unknown = unknown.
    Events without a Judge head take part in the folding.
 3. Every headed event selects one segment of its head's D1 segments or none (score 0); segment score = evidence
    peak in the segment / peak of the query; backtracking maximises the total score.
    Constraints: ordered -> centres of the selected segments keep the order; simultaneous -> the frames overlap;
    several events of the same head select different segments. Ties keep the first solution found (event order,
    segment order).
 4. Unselected segments: if assigning them to any event of that head conflicts with the selected anchors ->
    conflict; otherwise -> unselected.
"""
import copy, json
from pathlib import Path

import numpy as np

WS = Path(__file__).resolve().parent.parent
FWD, REV, PAR, UNK = 'LT', 'GT', 'EQ', 'UNK'
MODES = ('none', 'strict', 'seq', 'all')
D1_PARAMS = WS / 'outputs/round2/cand_D1.json'
D2_PARAMS = WS / 'versions/D2_j141_rootlegs/version.json'      # decoding of the earlier J141F judge; params in version.json['params']
OLD_MASKS = WS.parent / 'judge/configs/verb_gpmask_frozen.json'  # D1/D2 grouping is defined by this (old) mask set


def load_params(path):
    """Decoding parameter file -> parameter dict. Accepts a plain parameter json or a version.json (its params)."""
    j = json.load(open(path))
    if 'params' in j and 'version' in j:
        return j['params']
    if 'thr_part' not in j or 'group_overrides' not in j:
        raise ValueError(f'{path} does not look like decoding parameters (no thr_part / group_overrides)')
    return j


def link(rel, mode):
    """Link of event k relative to k-1 (rel = relation_to_prev of event k)."""
    if mode not in MODES:
        raise ValueError(f'mode must be one of {MODES}, got {mode!r}')
    if mode == 'none':
        return UNK
    if rel in ('then', 'after'):
        return FWD
    if rel == 'before':
        return REV
    if rel == 'parallel':
        return PAR
    if rel == 'seq':
        return FWD if mode in ('seq', 'all') else UNK
    return FWD if mode == 'all' else UNK          # None / other


def compose(s, l):
    if s == UNK or l == UNK:
        return UNK
    if s == PAR:
        return l
    if l == PAR or l == s:
        return s
    return UNK


def pair_rel(links, i, j):
    """i<j: links[k] is the link of event k relative to k-1 (k>=1). Returns the relation of event i to event j (FWD = i first)."""
    s = PAR
    for k in range(i + 1, j + 1):
        s = compose(s, links[k])
    return s


def relation_matrix(rels, mode):
    """rels = relation_to_prev of each event (text order). Returns (links, R); R[i][j] = relation of i to j."""
    n = len(rels)
    links = [None] + [link(r, mode) for r in rels[1:]]
    R = {i: {} for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            r = pair_rel(links, i, j); R[i][j] = r
            R[j][i] = {FWD: REV, REV: FWD}.get(r, r)
    return links, R


def ctr(s):
    return (s[0] + s[1]) / 2


def ok(rel, si, sj, par_min=0.0):
    """rel = relation of event i to j; si/sj = the selected segments (inclusive frame indices).
    par_min: simultaneity requires an overlap >= max(1, par_min x length of the shorter segment); 0 = overlap of >= 1 frame."""
    if rel == FWD:
        return ctr(si) < ctr(sj)
    if rel == REV:
        return ctr(si) > ctr(sj)
    if rel == PAR:
        ov = min(si[1], sj[1]) - max(si[0], sj[0]) + 1
        return ov >= max(1.0, par_min * min(si[1] - si[0] + 1, sj[1] - sj[0] + 1))
    return True


def solve(heads, cand, R, par_min=0.0, floor=None, cap=20000):
    """heads[i] = head of event i (None = no head); cand[i] = [(segment index, segment, score)]; R[i][j] = relation of i to j.
    Backtracking with upper-bound pruning maximises the total score; returns {event: segment index or None}.
    With floor: enumerate every feasible solution with total >= floor and return [(total, {event: segment index or
    None})] (None if there are more than cap; the caller then treats everything as ambiguous)."""
    idx = [i for i, h in enumerate(heads) if h is not None]
    best = [-1.0, None]
    choice = {}
    near = []

    def rec(p, tot):
        if floor is not None and len(near) > cap:
            return
        if p == len(idx):
            if floor is not None:
                if tot >= floor - 1e-12:
                    near.append((tot, dict(choice)))
            elif tot > best[0] + 1e-12:
                best[0] = tot; best[1] = dict(choice)
            return
        ub = tot + sum(max([c[2] for c in cand[i]] + [0.0]) for i in idx[p:])
        if (floor is not None and ub < floor - 1e-12) or (floor is None and ub <= best[0] + 1e-12):
            return
        i = idx[p]
        for k, seg, sc in cand[i] + [(None, None, 0.0)]:
            if k is not None:
                bad = False
                for j, kj in choice.items():
                    if kj is None:
                        continue
                    if heads[j] == heads[i] and kj == k:
                        bad = True; break
                    sj = cand[j][[c[0] for c in cand[j]].index(kj)][1]
                    if not ok(R[i][j], seg, sj, par_min):
                        bad = True; break
                if bad:
                    continue
            choice[i] = k
            rec(p + 1, tot + sc)
            del choice[i]
    rec(0, 0.0)
    if floor is not None:
        return None if len(near) > cap else near
    return best[1]


def no_pad(params):
    """D1 parameters without the outward padding (global and per-group seg_pad set to 0), otherwise unchanged ->
    decodes the core segments before padding."""
    p = copy.deepcopy(params)
    p['seg_pad'] = 0
    for g in (p.get('group_overrides') or {}).values():
        if 'seg_pad' in g:
            g['seg_pad'] = 0
    return p


def pad_merge(cores, pad, T):
    """The algorithm of segmenter/decode_v1.py: pad both ends by pad frames (clipped to the window) and merge
    overlapping or touching segments."""
    if pad <= 0 or not cores:
        return [tuple(c) for c in cores]
    padded = sorted((max(0, s - pad), min(T - 1, e + pad)) for s, e in cores)
    out = [padded[0]]
    for s, e in padded[1:]:
        if s <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


class MapDecoder:
    """Reads probability maps per (motion, head) and decodes them with D1, with a cache. maps_dir/<sample_id>.npz
    holds probs__/mask__/pooled__<head>. Also gives the core segments (decoded with seg_pad=0) inside every (padded)
    segment and the decoding group; padding and merging the cores must reproduce the D1 segments exactly, otherwise
    it raises."""

    def __init__(self, maps_dir, params=None, check_mask=True):
        from eventgeter.extraction.segmenter import decode_v2 as D2, decode_v4 as D4   # lazy import: the pure rule part needs no torch
        self.D2, self.D4 = D2, D4
        self.maps = Path(maps_dir)
        self.P = params if params is not None else json.load(open(D1_PARAMS))
        # the groups are derived from the mask (decode_v2.group_of): maps carrying the new g141 mask (not remapped to
        # the old-mask view) would put walk etc. into another group and silently use the wrong parameters -- so the
        # mask of every query is checked against the old mask, and a mismatch raises
        self.old = {v: [bool(x) for x in m] for v, m in json.load(open(OLD_MASKS))['gpmask'].items()} if check_mask else None
        self.P_core = no_pad(self.P)
        self.cache = {}

    def load(self, sid, verb):
        """Read probs [T,6], mask [6] and pooled of one (motion, head); subclasses may override (e.g. perturbation tests)."""
        z = np.load(self.maps / f'{sid}.npz')
        return z[f'probs__{verb}'], z[f'mask__{verb}'].astype(bool), float(z[f'pooled__{verb}'])

    def __call__(self, sid, verb):
        k = (sid, verb)
        if k not in self.cache:
            probs, mask, pooled = self.load(sid, verb)
            if self.old is not None and np.asarray(mask).astype(bool).tolist() != self.old[verb]:
                raise ValueError(f'mask__{verb} of {self.maps}/{sid}.npz = {np.asarray(mask).astype(int).tolist()} is not the old-mask grouping view '
                                 f'{[int(x) for x in self.old[verb]]} (remap the maps to the old-mask view first)')
            res = self.D2.decode(probs, mask, self.P, pooled=pooled)
            sig = self.D4.thresholded_signal(probs, mask, self.D2.resolve(self.P, mask))
            segs = [tuple(map(int, s)) for s in res['global_segs']]
            core = [tuple(map(int, s)) for s in self.D2.decode(probs, mask, self.P_core, pooled=pooled)['global_segs']]
            T = int(probs.shape[0])
            pad = int(self.D2.resolve(self.P, mask)['seg_pad'])
            if pad_merge(core, pad, T) != segs:
                raise RuntimeError(f'{sid}/{verb}: padding and merging the core segments does not reproduce the D1 segments: {core} pad={pad} -> {pad_merge(core, pad, T)} != {segs}')
            cores = [[c for c in core if s <= c[0] and c[1] <= e] for s, e in segs]
            if sum(len(c) for c in cores) != len(core):
                raise RuntimeError(f'{sid}/{verb}: core segments are not uniquely assigned')
            peak = float(sig.max()) + 1e-9
            core_vals = [np.concatenate([sig[a:b + 1] for a, b in cs]) for cs in cores]
            mass = [float(v.sum()) for v in core_vals]
            self.cache[k] = {'segs': segs, 'cores': cores, 'group': self.D2.group_of(mask),
                             'score': [float(sig[s:e + 1].max()) / peak for s, e in segs],          # peak: segment peak / caption peak
                             'score_mean': [float(v.mean()) / peak for v in core_vals],           # mean core-frame signal / caption peak
                             'score_mass': [m / (max(mass) + 1e-9) for m in mass],                 # total core-frame signal / the head's largest total
                             'sig': sig, 'pooled': pooled, 'T': T}
        return self.cache[k]


def coverage(d):
    """Total D1 segment frames / T."""
    return sum(e - s + 1 for s, e in d['segs']) / d['T']


SCORE_KEYS = {'peak': 'score', 'mean': 'score_mean', 'mass': 'score_mass'}


def process_line(line, decoder, mode, flat_cov=None, flat_heads=None, score_mode='mass', par_min=0.0, abstain_eps=None):
    """line = {'record_id','sample_id','caption','events':[{'verb','head','rel',...}]} (text order).
    Returns a result dict without any BABEL information; every item of segments has head/k/seg/score/kind/event.
    flat_cov (0.8 in the paper): events whose head covers more than flat_cov of this motion after D1 decoding are
    whole-sequence events -- excluded from selection (still part of the relation folding) and absent from segments;
    instead they are bracketed by their anchored order partners: lo = max end of the anchors of partners before it
    + 1, hi = min start of the anchors of partners after it - 1, neg = the core segments inside those anchors.
    kind: both / one (bracketed), none (no anchored order partner), empty (hi < lo). None = disabled.
    flat_heads: give the set of whole-sequence heads of this caption directly (overrides the per-map flat_cov test).
    score_mode: mass (default) / peak / mean; par_min, see ok();
    abstain_eps: enumerate every feasible solution with total >= best - eps; events whose anchor changes among them
    are ambiguous -- they get no anchor (events[i]['ambiguous']=True, anchor=None), and the segment classes of the
    other events use only the non-ambiguous anchors; None = disabled."""
    ev = line['events']; n = len(ev)
    links, R = relation_matrix([e['rel'] for e in ev], mode)
    D = {h: decoder(line['sample_id'], h) for h in set(e['head'] for e in ev) if h}
    if flat_heads is not None:
        flat_h = set(flat_heads) & set(D)
    else:
        flat_h = {h for h, d in D.items() if flat_cov is not None and coverage(d) > flat_cov}
    heads = [None if e['head'] in flat_h else e['head'] for e in ev]
    Ts = {d['T'] for d in D.values()}
    if len(Ts) > 1:
        raise ValueError(f"{line['record_id']}: the probability maps of the heads have different frame counts: {Ts}")
    sk = SCORE_KEYS[score_mode]
    cand = {i: [(k, s, D[h][sk][k]) for k, s in enumerate(D[h]['segs'])] for i, h in enumerate(heads) if h}
    ch = solve(heads, cand, R, par_min)
    n_constr = sum(1 for i in range(n) for j in range(i + 1, n) if heads[i] and heads[j] and R[i][j] != UNK)
    amb = set()
    if abstain_eps is not None and ch:
        best_tot = sum(D[heads[i]][sk][k] for i, k in ch.items() if k is not None)
        near = solve(heads, cand, R, par_min, floor=best_tot - abstain_eps)
        if near is None:                                   # too many near-optimal solutions -> every headed event is ambiguous
            amb = {i for i, h in enumerate(heads) if h}
        else:
            amb = {i for _, sol in near for i in sol if sol.get(i) != ch.get(i)}
    anchors = {i: (ch[i], D[heads[i]]['segs'][ch[i]]) for i in ch if ch[i] is not None and i not in amb}
    segs_out = []
    for h in sorted(set(x for x in heads if x)):
        used = {anchors[i][0] for i in anchors if heads[i] == h}
        for k, s in enumerate(D[h]['segs']):
            if k in used:
                kind = 'anchor'
            else:
                feasible = False
                for i in [i for i, x in enumerate(heads) if x == h]:
                    if all(ok(R[i][j], s, anchors[j][1], par_min) for j in anchors if j != i):
                        feasible = True; break
                kind = 'unselected' if feasible else 'conflict'
            segs_out.append({'head': h, 'k': k, 'seg': s, 'score': round(D[h]['score'][k], 3), 'kind': kind,
                             'event': [i for i in anchors if heads[i] == h and anchors[i][0] == k]})
    T = Ts.pop() if Ts else None
    flat_out = []
    for i, e in enumerate(ev):
        if e['head'] not in flat_h:
            continue
        bef = [j for j in anchors if R[j][i] == FWD]
        aft = [j for j in anchors if R[j][i] == REV]
        lo = max(anchors[j][1][1] for j in bef) + 1 if bef else 0
        hi = min(anchors[j][1][0] for j in aft) - 1 if aft else T - 1
        kind = 'none' if not (bef or aft) else ('empty' if hi < lo else ('both' if bef and aft else 'one'))
        neg = [list(c) for j in bef + aft for c in D[heads[j]]['cores'][anchors[j][0]]]
        flat_out.append({'event': i, 'head': e['head'], 'kind': kind, 'bracket': [lo, hi] if kind in ('both', 'one') else None,
                         'neg': neg if kind in ('both', 'one') else [], 'partners': sorted(bef + aft)})
    return {'record_id': line['record_id'], 'sample_id': line['sample_id'], 'caption': line.get('caption'),
            'events': [{'verb': e['verb'], 'head': e['head'], 'rel': e['rel'], 'flat': e['head'] in flat_h, 'ambiguous': i in amb,
                        'anchor': (list(anchors[i][1]) if i in anchors else None)} for i, e in enumerate(ev)],
            'links': links, 'n_constraints': n_constr, 'segments': segs_out, 'flat': flat_out, 'T': T}
