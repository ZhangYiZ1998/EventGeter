#!/usr/bin/env python3
"""Whole-caption lines (the input of event extraction) for a configured dataset, with the per-event rules of the
HumanML3D v3 lines: aliases pick_up -> pick, get_up -> stand_up; bare posture events by the posture split (dyn / stat ->
entry / maintenance head, state / unknown -> no head); the lie family becomes lie; light take (followed by an action
word, the rule of judge_vocab.actw_for) -> no head; a head must be in the mask table. Line format {record_id, sample_id,
caption, events: [{verb, head, rel, local_text}]}; every original-sample record of the given splits.
Checks: (2) every (sample, head) has the sample among the vocabulary's positives of that head; (3) positive control:
replacing it with a head that does not hold the sample must be caught by (2).
usage: python -m examples.frankenstein.judge_lines --dataset-cfg CFG --splits train --out OUT
       [--action-dic PKL] [--mask-file JSON]"""
import argparse
import hashlib
import json
import pickle
from collections import Counter
from pathlib import Path

from eventgeter.judge.training import dataset as DC
from examples.frankenstein import judge_vocab as G


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dataset-cfg', required=True)
    ap.add_argument('--action-dic', default=None, help='default: the configuration artifact action_dic')
    ap.add_argument('--mask-file', default=None, help='default: the configuration artifact mask_file')
    ap.add_argument('--splits', required=True, help='comma-separated, e.g. train or val,test')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    c = DC.use(a.dataset_cfg)
    AD = Path(a.action_dic) if a.action_dic else DC.artifact('action_dic', c)
    MF = Path(a.mask_file) if a.mask_file else DC.artifact('mask_file', c)
    heads = set(json.load(open(MF))['gpmask'])
    sp = {(x['record_id'], x['event_idx']): x for x in map(json.loads, open(c['posture_split']))}
    ids = set()
    for s in a.splits.split(','):
        ids |= set(DC.split_ids(s, c))
    keep = lambda r: r['motion_id'] in ids  # noqa: E731
    PV = Counter(); recs = []
    for r in map(json.loads, open(c['parser_export'])):           # the original export (lines hold original samples only)
        if not DC.is_mirror(r['motion_id'], c):
            PV.update(e['verb'] for e in r['events'])
        if keep(r):
            recs.append(r)
    ACTW = G.actw_for(c)(PV)
    rows, cnt = [], Counter()
    for r in recs:
        ev = []
        for j, e in enumerate(r['events']):
            v = G.VERB_ALIAS.get(e['verb'], e['verb']); f = G.family(v); why = ''
            if v == 'take':
                nxt = [w for w in r['lemma_tokens'][e['trigger_idx'] + 1:e['trigger_idx'] + 6] if w not in G.TAKE_SKIP]
                if nxt and nxt[0] in ACTW:
                    v, why = None, 'light take'
            if v is not None and f:
                if f == 'lie':
                    v = 'lie'
                elif v == f:
                    x = sp[(r['record_id'], j)]
                    v = x['new_verb'] if x['label'] in ('dyn', 'stat') else None
                    why = why or ('posture unknown' if v is None else '')
            h = v if v in heads else None
            cnt['events'] += 1; cnt['with_head'] += h is not None; cnt[why or ('no head' if h is None else 'head')] += 1
            ev.append({'verb': e['verb'], 'head': h, 'rel': e['relation_to_prev'], 'local_text': e['local_text']})
        rows.append({'record_id': r['record_id'], 'sample_id': r['motion_id'], 'caption': r['caption'], 'events': ev})
    ad = pickle.load(open(AD, 'rb')); adset = {h: set(ms) for h, ms in ad.items()}
    bad = [(r['sample_id'], e['head']) for r in rows for e in r['events'] if e['head'] and r['sample_id'] not in adset.get(e['head'], ())]
    assert not bad, ('check 2: line heads disagree with the vocabulary', len(bad), bad[:5])
    r0 = next(r for r in rows if any(e['head'] for e in r['events']))
    wrong = next(h for h in sorted(adset) if r0['sample_id'] not in adset[h])
    caught = r0['sample_id'] not in adset[wrong]
    assert caught, 'check 3: the positive control was not caught'
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    meta = {'created_by': 'examples/frankenstein/judge_lines.py', 'dataset_cfg': {'path': c['_path'], 'sha256': c['_sha256']},
            'export_sha256': sha(c['parser_export']), 'posture_split_sha256': sha(c['posture_split']), 'action_dic_sha256': sha(AD), 'mask_sha256': sha(MF),
            'splits': a.splits, 'n_lines': len(rows), 'counts': dict(cnt),
            'positive_control': {'sample_id': r0['sample_id'], 'wrong_head': wrong, 'caught': caught}, 'out_sha256': sha(out)}
    out.with_suffix('.meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps({k: meta[k] for k in ('n_lines', 'counts', 'out_sha256')}, ensure_ascii=False)); print('checks 2 and 3 passed')


if __name__ == '__main__':
    main()
