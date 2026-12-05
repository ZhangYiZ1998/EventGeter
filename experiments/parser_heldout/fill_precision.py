"""Held-out parser check, attribute fill readings: per attribute field (side / direction / manner / target), on aligned
events (main = whole action sequence exact; secondary = ordered LCS), with the value extractors and verb normalization of
compare.py:
  filled_precision      = #(parser filled and equal to reference) / #(parser filled)   (empty reference counts as unequal)
  both_filled_agreement = #(both filled and equal) / #(both filled)
  fill_ratio            = #(parser filled) / #(reference filled)
  ref_filled_covered    = #(both filled) / #(reference filled)
Bootstrap over records, 2000 resamples, seed 0 (ratio = sum of numerators / sum of denominators). Three sets: held-out
(parser vs reference), development (same parser vs the older development reference, side only: the older reference does
not annotate direction / manner / target) and annotation A vs annotation B.
Controls (exit if they fail): the reference against itself must give 1 for filled_precision and fill_ratio; shuffling the
parser values across events (seed 0) must lower filled_precision by >= 0.2 for every field.
usage: python -m experiments.parser_heldout.fill_precision --reference .. --parser .. --dev-reference .. --dev-parser ..
       --annotation-a .. --annotation-b .. --lexicon .. --out fill_precision.json [--normalization ..]
"""
import json
from pathlib import Path
import numpy as np
from experiments.parser_heldout.compare import rows
from experiments.parser_heldout.compare import set_lexicon
import argparse
from experiments.parser_heldout.compare import side
from experiments.parser_heldout.compare import manner
from experiments.parser_heldout.compare import target
from experiments.parser_heldout.compare import lcs_pairs
from experiments.parser_heldout.compare import reference_as_parser


FIELDS = ('side', 'direction', 'manner', 'target')


def val(field, e, reference):
    if field == 'side':
        return side(e, reference)
    if field == 'manner':
        return manner(e, reference)
    if field == 'target':
        return target(e, reference)
    return e.get('direction') if reference else e.get('slots', {}).get('direction')


def pairs_for(g, p, mapping, scope):
    gs = [mapping.get(e['verb'], e['verb']) for e in g['events']]
    ps = [mapping.get(e['verb'], e['verb']) for e in p['events']]
    if scope == 'main':
        return list(zip(range(len(gs)), range(len(ps)))) if gs == ps else []
    return lcs_pairs(gs, ps)


def tally(gold, pred, mapping, fields, scope, override=None):
    """One row per record: per field [ok_pred, n_pred, ok_both, n_both, n_ref]. override(field, record_idx, parser_idx)
    replaces the parser value (used by the shuffle control)."""
    out = []
    for ri, (g, p) in enumerate(zip(gold, pred)):
        assert (g['record_id'], g['caption']) == (p['record_id'], p['caption'])
        row = {f: np.zeros(5) for f in fields}
        for gi, pi in pairs_for(g, p, mapping, scope):
            for f in fields:
                a = val(f, g['events'][gi], True)
                b = override(f, ri, pi) if override else val(f, p['events'][pi], False)
                ha, hb = bool(a), bool(b)
                row[f] += [hb and a == b, hb, ha and hb and a == b, ha and hb, ha]
        out.append(row)
    return out


def summarize(stats, fields, draws):
    res = {}
    for f in fields:
        M = np.stack([r[f] for r in stats])           # records × 5
        S = M.sum(0); B = M[draws].sum(1)             # bootstrap sums
        def ratio(n, d):
            v = None if S[d] == 0 else float(S[n] / S[d]); ok = B[:, d] > 0
            ci = None if v is None else [float(x) for x in np.quantile(B[ok, n] / B[ok, d], [.025, .975])]
            return {'value': v, 'numerator': int(S[n]), 'denominator': int(S[d]), 'ci95': ci}
        res[f] = {'filled_precision': ratio(0, 1), 'both_filled_agreement': ratio(2, 3),
                  'fill_ratio': ratio(1, 4), 'ref_filled_covered': ratio(3, 4),
                  'counts': {'parser_filled': int(S[1]), 'reference_filled': int(S[4]), 'both_filled': int(S[3]),
                             'parser_only': int(S[1] - S[3]), 'reference_only': int(S[4] - S[3])}}
    return res


def main():
    args = parse_args(); set_lexicon(args.lexicon)
    mapping = json.loads(args.normalization.read_text())['mapping']
    gold = rows(args.reference); pred = rows(args.parser)
    dev = rows(args.dev_reference); dev_pred = rows(args.dev_parser)
    a = rows(args.annotation_a); b = reference_as_parser(rows(args.annotation_b))
    sets = {'heldout': (gold, pred, FIELDS), 'dev_same_parser': (dev, dev_pred, ('side',)), 'llm_a_vs_b': (a, b, FIELDS)}
    out = {'schema': 'parser_fill_precision_supplement.v1', 'reading': 'normalized', 'reference_kind': 'blind LLM reference; not human truth',
           'definitions': {
               'filled_precision': '#(parser filled & equals reference) / #(parser filled)',
               'both_filled_agreement': '#(both filled & equal) / #(both filled)',
               'fill_ratio': '#(parser filled) / #(reference filled)',
               'ref_filled_covered': '#(both filled) / #(reference filled)'},
           'scopes': {'main': 'whole-record verb sequence exact', 'secondary': 'ordered LCS over all records'}}
    for name, (G, P, fields) in sets.items():
        draws = np.random.default_rng(0).integers(0, len(G), size=(2000, len(G)))
        out[name] = {sc: summarize(tally(G, P, mapping, fields, sc), fields, draws) for sc in ('main', 'secondary')}
    # control: the reference against itself
    self_ = reference_as_parser(gold); d0 = np.random.default_rng(0).integers(0, len(gold), size=(2000, len(gold)))
    c2 = summarize(tally(gold, self_, mapping, FIELDS, 'main'), FIELDS, d0)
    c2_ok = all(c2[f][k]['value'] == 1.0 for f in FIELDS for k in ('filled_precision', 'fill_ratio'))
    # control: parser values shuffled across all events (fill ratio unchanged, filled precision must drop)
    pool = {f: [(ri, pi, val(f, e, False)) for ri, p in enumerate(pred) for pi, e in enumerate(p['events'])] for f in FIELDS}
    rng = np.random.default_rng(0); shuf = {}
    for f in FIELDS:
        vals = [x[2] for x in pool[f]]; perm = rng.permutation(len(vals))
        shuf[f] = {(ri, pi): vals[perm[k]] for k, (ri, pi, _) in enumerate(pool[f])}
    c3 = summarize(tally(gold, pred, mapping, FIELDS, 'main', override=lambda f, ri, pi: shuf[f][(ri, pi)]), FIELDS, d0)
    real = out['heldout']['main']
    c3_drop = {f: (real[f]['filled_precision']['value'], c3[f]['filled_precision']['value']) for f in FIELDS}
    c3_ok = all(r - s >= 0.2 for r, s in c3_drop.values())
    out['controls'] = {'C2_self_all_one': c2_ok, 'C3_shuffled_values_filled_precision_real_vs_shuffled': c3_drop, 'C3_drop_ge_0.2': c3_ok}
    if not (c2_ok and c3_ok):
        raise SystemExit('controls failed: ' + json.dumps(out['controls'], ensure_ascii=False))
    with args.out.open('x') as s:
        json.dump(out, s, ensure_ascii=False, indent=1); s.write('\n')
    for name in sets:
        for sc in ('main', 'secondary'):
            for f, r in out[name][sc].items():
                fp, fr = r['filled_precision'], r['fill_ratio']
                print(f"{name:16s} {sc:9s} {f:9s} filled_precision {fp['value']:.3f} {fp['ci95'] and [round(x,3) for x in fp['ci95']]} ({fp['numerator']}/{fp['denominator']})"
                      f"  fill_ratio {fr['value']:.3f} ({fr['numerator']}/{fr['denominator']})  both_filled_agreement {r['both_filled_agreement']['value']:.3f}")
    print(json.dumps(out['controls'], ensure_ascii=False))


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    for k in ('reference', 'parser', 'dev-reference', 'dev-parser', 'annotation-a', 'annotation-b', 'lexicon', 'out'):
        ap.add_argument(f'--{k}', type=Path, required=True)
    ap.add_argument('--normalization', type=Path, default=Path(__file__).resolve().parent / 'verb_normalization.json')
    return ap.parse_args()


if __name__ == '__main__':
    main()
