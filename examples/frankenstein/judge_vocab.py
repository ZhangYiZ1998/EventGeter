#!/usr/bin/env python3
"""Judge vocabulary and mask table built from a dataset's own parse (data-driven head set), used to train the Judge
from scratch on FrankenStein. The verb-level rules are those of the HumanML3D vocabulary v3 (aliases, the posture
entry / maintenance split, the light-verb use of take, negative exclusions, label consistency).

Head set: after the verb-level rules, every label with >= min_pos positive original train samples gets a head
(vocab.min_pos in the dataset configuration, 20 in the paper), except vocab.exclude_verbs (verbs without a definite
body movement, chosen by semantic class). Masks: a head present in vocab.mask_reuse (the HumanML3D v3 table) keeps that
mask; any other head takes the most frequent parts_hint combination of its original-sample events (lower -> both
legs), with root added by the 141 rule (spine or legs active -> root); a one-hand combination counts as both hands
(Judge heads are not side-specific and mirrored samples copy the original labels). vocab.derive_empty_top: 'fallback'
uses the most frequent non-empty combination when the most frequent one is empty, 'drop' (the paper) builds no head;
labels whose events never carry part hints get no head either. Light take: take followed by an action word (a verb the
parser outputs >= vocab.min_known times on original samples, or a posture family name) is not a take event.
Negative exclusions: mirror / lemma / posture_unknown / low_stat / light_take.
Mirroring (configuration mirror): feature = each record of an original train sample is copied once with the mirror name
(record_id unchanged, so the posture split still applies); none = no mirrors.
Checks (an exception when violated): (1) no duplicates, every name exists; (3) positive controls: the alias get_up is
merged into stand_up, no bare posture heads, with feature mirroring every head's positives are closed under mirroring;
(4) exclusions and positives do not overlap; (5) every head has >= min_pos original train positives; (6) mask keys =
head set (same order), every mask has at least one part, masks are left / right symmetric.
Outputs (configuration artifacts action_dic / mask_file): <action_dic>.pkl, .neg_exclude.pkl, .consistency.pkl,
.manifest.json and the mask table.
usage: python -m examples.frankenstein.judge_vocab --dataset-cfg CFG [--min-pos N] [--out-dir DIR]
       python -m examples.frankenstein.judge_vocab --dataset-cfg CFG --report-thresholds 10,20,30
"""
import argparse
import hashlib
import json
import pickle
from collections import Counter, defaultdict
from pathlib import Path

from eventgeter.judge.training import dataset as DC

VERB_ALIAS = {'pick_up': 'pick', 'get_up': 'stand_up'}
FAMS = ('stand', 'sit', 'squat', 'crouch', 'kneel', 'lie')
DYN = {'stand': 'stand_up', 'sit': 'sit_down', 'squat': 'squat_down', 'crouch': 'crouch_down', 'kneel': 'kneel_down', 'lie': 'lie_down'}
SPLIT_FAMS = ('stand', 'sit', 'squat', 'crouch', 'kneel')
LOW = ('sit', 'squat', 'crouch', 'kneel')
TAKE_SKIP = {'a', 'an', 'the', 'his', 'her', 'their', 'its', 'one', 'two', 'three', 'four', 'five', 'several', 'few', 'couple', 'of',
             'some', 'another', 'small', 'big', 'large', 'quick', 'long', 'deep', 'left', 'right', 'sharp', 'gradual', 'slow', 'short',
             'clumsy', 'little', 'tiny', 'wide', 'giant', 'huge', 'full', 'half', 'single', 'brief', 'careful', 'slight', 'light', 'heavy'}
split_heads = {f: (DYN[f], f + '_still') for f in SPLIT_FAMS}
fam_of_head = {h: f for f, hs in split_heads.items() for h in hs}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def derive(gpmask):
    """The 141 rule: a mask with spine or legs active and root inactive gets root."""
    out, changed = {}, []
    for v, g in gpmask.items():
        g = [int(x) for x in g]
        if len(g) != 6:
            raise ValueError(f'mask of {v} has length {len(g)} != 6')
        h = list(g)
        if (g[0] or g[3] or g[4]) and not g[5]:
            h[5] = 1
            changed.append(v)
        out[v] = h
    return out, changed


def family(v):
    b = v.split('_')[0]
    return b if b in FAMS and v in (b, DYN[b], b + '_still') else None


def m6(t):
    s = set(t)
    return [int('spine' in s), int('lhand' in s), int('rhand' in s), int('lower' in s), int('lower' in s), 0]


def records(c):
    """Parser export records; with feature mirroring every record of an original train sample is repeated after all
    original records, with the mirror name as motion_id and the same record_id."""
    train = set(DC.split_ids('train', c))
    for r in map(json.loads, open(c['parser_export'])):
        if c['mirror'] == 'feature' and DC.is_mirror(r['motion_id'], c):
            raise ValueError(f'with mirror=feature the parser export must not hold mirrored samples: {r["motion_id"]}')
        yield r
    if c['mirror'] == 'feature':
        for r in map(json.loads, open(c['parser_export'])):
            if r['motion_id'] in train:
                yield {**r, 'motion_id': DC.mirror_name(r['motion_id'], c)}


def actw_for(c):
    """Action words of the light-take rule: every verb the parser outputs >= min_known times, plus the posture families."""
    v = c['vocab']
    if v['head_rule'] != 'data':
        raise ValueError(f'vocab.head_rule must be data, got {v["head_rule"]!r}')
    return lambda PV: {h for h, n in PV.items() if n >= v['min_known']} | set(FAMS)


def label_pass(c, actw_fn):
    is_m = lambda m: DC.is_mirror(m, c)  # noqa: E731
    sp = {(x['record_id'], x['event_idx']): x for x in map(json.loads, open(c['posture_split']))}
    PV = Counter()
    for r in records(c):
        if not is_m(r['motion_id']):
            PV.update(e['verb'] for e in r['events'])
    ACTW = actw_fn(PV)
    S = dict(light_take=set(), n_light=0, P=defaultdict(set), LV=defaultdict(set), fam_any=defaultdict(set), unk=defaultdict(set),
             lowstat=defaultdict(set), ph=defaultdict(Counter), capk=defaultdict(lambda: defaultdict(int)), ncap=Counter(), n_rec=0, PV=PV)
    P, LV, ph, capk, ncap = S['P'], S['LV'], S['ph'], S['capk'], S['ncap']
    for r in records(c):
        S['n_rec'] += 1; m = r['motion_id']; ncap[m] += 1
        LV[m] |= {t for t, g in zip(r['lemma_tokens'], r['pos_tags']) if g.startswith('VB')}
        labs = set()
        for j, e in enumerate(r['events']):
            v = VERB_ALIAS.get(e['verb'], e['verb']); f = family(v)
            if v == 'take':
                nxt = [w for w in r['lemma_tokens'][e['trigger_idx'] + 1:e['trigger_idx'] + 6] if w not in TAKE_SKIP]
                if nxt and nxt[0] in ACTW:
                    S['light_take'].add(m); S['n_light'] += 1; continue
            if not is_m(m):
                ph[v][tuple(sorted(e.get('parts_hint') or []))] += 1
            if f:
                S['fam_any'][f].add(m); labs.add('FAM:' + f)
                if f == 'lie':
                    v = 'lie'
                elif v == f:
                    x = sp[(r['record_id'], j)]
                    if x['label'] in ('dyn', 'stat'):
                        v = x['new_verb']
                        if x['label'] == 'stat' and f in LOW: S['lowstat'][f].add(m)
                    else:
                        S['unk'][f].add(m); continue
            P[v].add(m); labs.add(v)
        for h in labs: capk[h][m] += 1
    return S


def exclusions(new, S, names, c):
    P, LV = S['P'], S['LV']
    train = set(DC.split_ids('train', c))
    trainorig = lambda s: {m for m in s if m in train and not DC.is_mirror(m, c)}  # noqa: E731
    excl, per = {}, {}
    for h, lst in new.items():
        pos = set(lst)
        if not pos:
            continue
        f = fam_of_head.get(h) or ('lie' if h == 'lie' else None)
        lem = f or h
        parsed_h = S['fam_any'][f] if f else P.get(h, set())
        mir = ({DC.partner(m, c) for m in pos} & names) if c['mirror'] != 'none' else set()
        lm = {m for m in names if lem in LV.get(m, ()) and m not in parsed_h}
        od = set()
        pu = S['unk'][f] if f else (S['light_take'] if h == 'take' else set())
        ls = S['lowstat'][f] if (f in LOW and h == DYN[f]) else set()
        ex = (mir | lm | od | pu | ls) - pos
        excl[h] = sorted(ex)
        per[h] = {'pos': len(pos), 'pos_train_orig': len(trainorig(pos)),
                  'neg_exclude': len(ex), 'mirror': len(mir - pos), 'lemma': len(lm - pos), 'old': len(od - pos), 'posture_unknown': len(pu - pos),
                  'low_stat': len(ls - pos), 'light_take': len(S['light_take'] - pos) if h == 'take' else 0}
    for h, ex in excl.items():
        assert not set(ex) & set(new[h]), ('check 4', h)
    return excl, per


def consistency(new, S):
    cons = {}
    for h, lst in new.items():
        f = fam_of_head.get(h) or ('lie' if h == 'lie' else None)
        key = 'FAM:' + f if f else h
        cons[h] = {m: (S['capk'][key][m] if f else S['capk'][h][m], S['ncap'][m]) for m in lst}
        bad = [m for m, (k, n) in cons[h].items() if not 1 <= k <= n]
        assert not bad, ('consistency k out of range', h, bad[:3])
    return cons


def derive_mask(h, S, empty_top='fallback'):
    """Mask of a new head: the most frequent parts_hint combination of its original-sample events (the two kneel heads
    pool the kneel family) -> m6 -> derive adds root. Returns (mask, note) or (None, reason)."""
    base = 'kneel' if h.startswith('kneel') else h
    t = Counter()
    for v, cnt in S['ph'].items():
        if (family(v) == 'kneel') if base == 'kneel' else v == h:
            t.update(cnt)
    if not t:
        return None, 'no_parts_hint'
    top, k = t.most_common(1)[0]
    note = f'parts_hint {top} ({k / sum(t.values()):.3f})'
    if not top:
        ne = [(x, n) for x, n in t.most_common() if x]
        if not ne:
            return None, 'parts_hint_all_empty'
        if empty_top == 'drop':
            return None, f'empty_top (the most frequent combination is empty, share {k / sum(t.values()):.3f})'
        if empty_top != 'fallback':
            raise ValueError(f'vocab.derive_empty_top must be fallback / drop, got {empty_top!r}')
        top, k = ne[0]
        note = f'parts_hint {top} ({k / sum(t.values()):.3f}; the most frequent combination is empty, the most frequent non-empty one is used)'
    raw = m6(top)
    if raw[1] != raw[2]:                 # a one-hand combination counts as both hands (heads are not side-specific)
        raw[1] = raw[2] = 1
        note += '; one-hand combination taken as both hands'
    mk = derive({h: raw})[0][h]
    if not any(mk[:5]):
        return None, f'no_body_part {top}'
    return mk, note


def reuse_path(c, v):
    return DC._abs(Path(c['_path']).parent, v['mask_reuse']) if v.get('mask_reuse') else None


def candidates(c, S, min_pos):
    """Labels with >= min_pos original train positives (bare posture family names never appear: split or unknown)."""
    train = set(DC.split_ids('train', c))
    cnt = {h: len({m for m in ms if m in train and not DC.is_mirror(m, c)}) for h, ms in S['P'].items()}
    ex = set(c['vocab'].get('exclude_verbs') or ())
    return {h: n for h, n in cnt.items() if n >= min_pos and h not in ex}, cnt


def build_data(c, S, names, v, min_pos):
    keep, cnt = candidates(c, S, min_pos)
    reuse_p = reuse_path(c, v)
    reuse = json.load(open(reuse_p))['gpmask'] if reuse_p else {}
    order = [h for h in reuse if h in keep] + sorted(h for h in keep if h not in reuse)
    new, src, mv, mask_src, dropped = {}, {}, {}, {}, {}
    for h in order:
        if h in reuse:
            mk, note = list(reuse[h]), f'reuse:{reuse_p.name}'
        else:
            mk, note = derive_mask(h, S, v.get('derive_empty_top', 'fallback'))
            if mk is None:
                dropped[h] = note; continue
        new[h] = sorted(S['P'][h] & names); src[h] = 'reuse_mask' if h in reuse else 'derived_mask'
        mv[h] = mk; mask_src[h] = note
    train = set(DC.split_ids('train', c))
    for h, lst in new.items():
        assert len(lst) == len(set(lst)), ('check 1', h)
        assert set(lst) <= names, ('check 1', h)
        n = len({m for m in lst if m in train and not DC.is_mirror(m, c)})
        assert n >= min_pos, ('check 5', h, n)
    assert not set(new) & set(SPLIT_FAMS), ('check 3: bare posture heads', set(new) & set(SPLIT_FAMS))
    assert list(mv) == list(new) and all(any(m) for m in mv.values()), 'check 6'   # root-only heads (turn / spin ...) are legal
    asym = [h for h, m in mv.items() if m[1] != m[2] or m[3] != m[4]]
    assert not asym, ('check 6: masks must be left / right symmetric', asym[:5])
    mdoc_extra = {'derived_from': reuse_p.name if reuse_p else None, 'derived_from_sha256': sha(reuse_p) if reuse_p else None,
                  'rule': f'labels with >= {min_pos} original train positives get a head; heads in {reuse_p.name if reuse_p else "(none)"} '
                          f'keep that mask, the others take the most frequent parts_hint combination + the 141 root rule',
                  'order': 'reused_then_alpha', 'part_order': ['spine', 'lhand', 'rhand', 'lleg', 'rleg', 'root'],
                  'dropped_no_mask': dropped, 'n_reused': sum(1 for h in new if h in reuse), 'n_derived': sum(1 for h in new if h not in reuse)}
    return new, src, mv, mask_src, cnt, mdoc_extra


def data_controls(c, new, S):
    ctl = {}
    gu = {r['motion_id'] for r in records(c) if any(e['verb'] == 'get_up' for e in r['events'])}
    if gu and 'stand_up' in new:
        assert gu <= set(new['stand_up']), 'check 3: alias get_up not merged into stand_up'
        ctl['get_up⊂stand_up'] = len(gu)
    if c['mirror'] == 'feature':
        train = set(DC.split_ids('train', c)); bad = []
        for h, lst in new.items():
            s = set(lst)
            bad += [h for m in s if m in train and DC.mirror_name(m, c) not in s][:1]
        assert not bad, ('check 3: positives not closed under feature mirroring', bad[:5])
        ctl['mirror_closed_heads'] = len(new)
    ctl['take_light_events'] = S['n_light']
    return ctl


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--dataset-cfg', required=True)
    ap.add_argument('--min-pos', type=int, default=None, help='threshold N; default vocab.min_pos of the configuration')
    ap.add_argument('--out-dir', default=None, help='default: the configuration artifacts action_dic / mask_file')
    ap.add_argument('--report-thresholds', default=None, help='comma-separated thresholds: only count heads, write nothing')
    a = ap.parse_args()
    c = DC.use(a.dataset_cfg); v = c['vocab']
    names = DC.all_ids(c)
    S = label_pass(c, actw_for(c))
    print(f"[{c['name']}] parser records {S['n_rec']} (including copied mirror records); labels {len(S['P'])}; light take events {S['n_light']}", flush=True)

    if a.report_thresholds:
        ths = [int(x) for x in a.report_thresholds.split(',')]
        train = set(DC.split_ids('train', c))
        cnt = {h: len({m for m in ms if m in train and not DC.is_mirror(m, c)}) for h, ms in S['P'].items()}
        exv = set(v.get('exclude_verbs') or ())
        cnt = {h: n for h, n in cnt.items() if h not in exv}
        reuse = set(json.load(open(reuse_path(c, v)))['gpmask']) if v.get('mask_reuse') else set()
        rep = {}
        for t in ths:
            hs = sorted(h for h, n in cnt.items() if n >= t)
            rep[t] = {'n_heads': len(hs), 'n_in_reuse_mask': sum(h in reuse for h in hs), 'n_new': sum(h not in reuse for h in hs),
                      'new_heads': [h for h in hs if h not in reuse]}
        lo = min(ths); hi = max(ths)
        rep['between'] = sorted(((h, n) for h, n in cnt.items() if lo <= n < hi), key=lambda x: -x[1])
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return

    min_pos = a.min_pos if a.min_pos is not None else v.get('min_pos')
    if min_pos is None:
        raise SystemExit('give the threshold N (--min-pos or vocab.min_pos)')
    new, src, mv, mask_src, cnt, mdoc_extra = build_data(c, S, names, v, min_pos)
    ctl = data_controls(c, new, S)
    excl, per = exclusions(new, S, names, c)
    for h in per:
        per[h] = {'source': src[h], **per[h]}
    cons = consistency(new, S)

    if a.out_dir:
        od = Path(a.out_dir); od.mkdir(parents=True, exist_ok=True)
        out_pkl = od / f'action_dic_{c["name"]}_N{min_pos}.pkl'
        mout = od / f'verb_gpmask_{c["name"]}_N{min_pos}.json'
    else:
        out_pkl, mout = DC.artifact('action_dic', c), DC.artifact('mask_file', c)
    for q in (out_pkl, mout):
        if q.exists():
            raise SystemExit(f'{q} exists: not overwritten (check it, then remove it or choose another --out-dir)')
    out_pkl.parent.mkdir(parents=True, exist_ok=True); mout.parent.mkdir(parents=True, exist_ok=True)
    stem = out_pkl.with_suffix('')
    neg_p, cons_p = stem.parent / (stem.name + '.neg_exclude.pkl'), stem.parent / (stem.name + '.consistency.pkl')
    pickle.dump(new, open(out_pkl, 'wb')); pickle.dump(excl, open(neg_p, 'wb')); pickle.dump(cons, open(cons_p, 'wb'))
    mdoc = {**{k: mdoc_extra[k] for k in ('derived_from', 'derived_from_sha256')}, 'created_by': 'examples/frankenstein/judge_vocab.py',
            **{k: x for k, x in mdoc_extra.items() if k not in ('derived_from', 'derived_from_sha256')},
            'n_verbs': len(mv), 'new_heads_mask_source': mask_src, 'gpmask': mv}
    mout.write_text(json.dumps(mdoc, ensure_ascii=False, indent=1))
    man = {'created_by': 'examples/frankenstein/judge_vocab.py', 'dataset_cfg': {'path': c['_path'], 'sha256': c['_sha256'], 'name': c['name'], 'mirror': c['mirror']},
           'head_rule': v['head_rule'], 'min_pos': min_pos, 'vocab_cfg': v, 'verb_alias': VERB_ALIAS,
           'parser_export': str(c['parser_export']), 'parser_export_sha256': sha(c['parser_export']),
           'posture_split': str(c['posture_split']), 'posture_split_sha256': sha(c['posture_split']),
           'n_export_records': S['n_rec'], 'n_verbs': len(new), 'out_sha256': sha(out_pkl), 'neg_exclude_sha256': sha(neg_p),
           'consistency_sha256': sha(cons_p), 'gpmask': str(mout), 'gpmask_sha256': sha(mout),
           'neg_exclude_total': sum(len(x) for x in excl.values()), 'controls': ctl,
           'dropped_heads': mdoc_extra.get('dropped_no_mask', {}), 'per_verb': per}
    out_pkl.with_suffix('.manifest.json').write_text(json.dumps(man, ensure_ascii=False, indent=1))
    print(f'vocabulary {len(new)} heads (threshold {min_pos}); sources {dict(Counter(src.values()))}; exclusions {man["neg_exclude_total"]}; controls {ctl}')
    if man['dropped_heads']:
        print(f'{len(man["dropped_heads"])} labels without a head: {man["dropped_heads"]}')
    print('written', out_pkl, mout)


if __name__ == '__main__':
    main()
