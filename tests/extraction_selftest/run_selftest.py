#!/usr/bin/env python
"""Self-test of the event extraction against the extraction that produced the paper's annotations.

Runs the extraction CLI on a fixed set of HumanML3D captions and compares every output with the output of the frozen
extraction release of the paper. No caption text is shipped: golden*/lines.jsonl hold the inputs without their text
plus, per event, which event of the parser export its local text comes from; the test restores caption and local texts
from YOUR parser export of HumanML3D (scripts/parse_texts.py) and checks each restored line against the sha256 of the
original line. Expected outputs are stored the same way (row without text + sha256 of the full row), so every
comparison below is exact.

Needs: the released Judge assets ($EVENTGETER_CHECKPOINTS/extraction), motion16 ($EVENTGETER_MOTION16) and the parser
export of all HumanML3D captions made with the parser of this repository. CPU, a few minutes.

    python scripts/parse_texts.py --texts-dir <HumanML3D>/texts --output parsed/events.jsonl
    python tests/extraction_selftest/run_selftest.py --export parsed/events.jsonl

Checks (9, each with a control that must differ; 18 results, exit code 0 = all pass):
  R0 inputs restored from your parser export equal the original inputs   control: a neighbouring export event -> differs
  V1 Judge assets match configs/ASSETS.json                                 control: one byte changed in a copy
  V2 re-scored Judge maps equal the paper's (max|d| <= 1e-6, masks, pooled) control: motion shifted by 30 frames
  V3 D5 segments equal the paper's                                          control: the earlier D2 decoding parameters
  V4 events equal the paper's                                               control: post-processing switched off
  V5 merged events equal the paper's                                        control: merged vs unmerged differ
  V6 direction cleaning equals the paper's                                  control: all windows moved by 30 frames
  V7 mirrored captions: selection and cleaning equal the paper's            control: as V6
  V8 rewritten rows record the parser version in use                        control: the former hard-coded tag differs

The fixed set: 4 captions per post-processing category of the frozen release (51 captions, 117 Judge queries) and 12
mirrored captions. 7 captions of the frozen set are not used because the parser of this repository parses them
differently from the parser version of the paper (docs/DATA.md); their inputs could not be restored exactly.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

if os.environ.get('PYTHONHASHSEED') != '0':   # the extraction is run with PYTHONHASHSEED=0 (README, Setup)
    os.execve(sys.executable, [sys.executable, *sys.argv], dict(os.environ, PYTHONHASHSEED='0'))

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
import eventgeter.extraction.cli as X  # noqa: E402

TEXT_KEYS = {'caption', 'local_text', 'corrected_caption', 'corrected_local_text'}
SHIFT = 30
R = []


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def strip_text(x):
    if isinstance(x, dict):
        return {k: (None if k in TEXT_KEYS else strip_text(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [strip_text(v) for v in x]
    return x


def row_sha(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def strip_prov(r):
    """Without rewrite_parser: the golden records the paper's parser version, a run records the version in use (V8)."""
    return {k: v for k, v in r.items() if k != 'rewrite_parser'}


def n_diff(got, golden):
    """Rows of `got` that differ from the golden rows (text-free part and full-row sha256); length mismatch counts too."""
    n = abs(len(got) - len(golden))
    for g, e in zip(got, golden):
        n += strip_text(g) != e['textfree'] or row_sha(g) != e['sha256']
    return n


def rec(name, ok, ctl, d, cd):
    R.append((name, bool(ok), d))
    R.append((name + ' / control', bool(ctl), cd))


def run(*args, export):
    env = dict(os.environ, OMP_NUM_THREADS=os.environ.get('OMP_NUM_THREADS', '1'), PYTHONHASHSEED='0')
    env['PYTHONPATH'] = os.pathsep.join(p for p in (str(REPO), os.environ.get('PYTHONPATH', '')) if p)
    if args[0] == 'clean':
        args = (*args, '--export', str(export))
    p = subprocess.run([sys.executable, '-m', 'eventgeter.extraction.cli', *args], env=env, capture_output=True,
                       text=True, cwd=str(REPO))
    if p.returncode != 0:
        raise RuntimeError(f'extraction {args[0]} failed:\n{p.stderr[-2000:]}')


def read_export(path, want):
    out = {}
    with open(path) as f:
        for l in f:
            r = json.loads(l)
            if r['record_id'] in want:
                out[r['record_id']] = r
    missing = sorted(want - set(out))
    if missing:
        raise SystemExit(f'{len(missing)} records of the self-test are not in {path}, e.g. {missing[:3]}; '
                         'parse all HumanML3D captions (texts/*.txt) with scripts/parse_texts.py')
    return out


def restore(golden_lines, export, offset=0):
    """Lines with caption and local texts taken from the parser export; offset != 0 is the control."""
    lines = []
    for g in golden_lines:
        line = json.loads(json.dumps(g['textfree']))
        ex = export[line['record_id']]
        line['caption'] = ex['caption']
        for e, i in zip(line['events'], g['export_events']):
            e['local_text'] = ex['events'][(i + offset) % len(ex['events'])]['local_text']
        lines.append(line)
    return lines


def write_maps(src, dst):
    """Expected Judge maps: golden*/expected_maps.json -> one .npz per sample in dst (the format the CLI reads)."""
    dst.mkdir()
    for s, d in json.load(open(src)).items():
        np.savez(dst / f'{s}.npz', **{k: np.array(v['data'], dtype=v['dtype']).reshape(v['shape']) for k, v in d.items()})
    return dst


def write_jl(rows, p):
    with open(p, 'w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def shifted(src, dst):
    """Control: every window moved SHIFT frames later (clamped to [0, T-1])."""
    rows = jl(src)
    for r in rows:
        T = r['result'].get('T') or 0
        for e in r['result']['events']:
            if e.get('window') and T:
                s0, e0 = e['window']
                e['window'] = [min(T - 1, s0 + SHIFT), min(T - 1, e0 + SHIFT)]
    write_jl(rows, dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--export', required=True, type=Path,
                    help='parser export of all HumanML3D captions (scripts/parse_texts.py --output)')
    a = ap.parse_args()
    export = a.export.resolve()
    G, GM = HERE / 'golden', HERE / 'golden_mirror'
    gl, gml = jl(G / 'lines.jsonl'), jl(GM / 'lines.jsonl')
    ex = read_export(export, {g['textfree']['record_id'] for g in gl + gml})

    # R0
    lines, mlines = restore(gl, ex), restore(gml, ex)
    bad = [l['record_id'] for l, g in zip(lines + mlines, gl + gml) if row_sha(l) != g['sha256']]
    ctl = sum(row_sha(l) != g['sha256'] for l, g in zip(restore(gl, ex, offset=1) + restore(gml, ex, offset=1), gl + gml))
    rec('R0 inputs restored from the parser export equal the original inputs', not bad, ctl > 0,
        f'{len(gl) + len(gml)} captions' + (f'; differ: {bad[:5]}' if bad else ''),
        f'neighbouring export event -> {ctl} captions differ')
    if bad:
        print('The parser export differs from the parse this test was built with for the captions above. Use the parser '
              'of this repository on the original HumanML3D texts/*.txt.')

    # V1
    m = X.check_manifest(full=True)
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / 'feat141_judge_norm.npz'
        shutil.copyfile(X.ASSETS / 'feat141_judge_norm.npz', f)
        b = bytearray(f.read_bytes())
        b[-2] = (b[-2] + 1) % 256
        f.write_bytes(bytes(b))
        tamper = X.sha256(f) != m['files']['feat141_judge_norm.npz']
    rec('V1 Judge assets match configs/ASSETS.json', True, tamper, f"{len(m['files'])} assets",
        'one byte changed in a copy -> sha256 differs')

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        write_jl(lines, td / 'lines.jsonl')
        write_jl(mlines, td / 'mlines.jsonl')
        emaps = write_maps(G / 'expected_maps.json', td / 'expected_maps')
        emmaps = write_maps(GM / 'expected_maps.json', td / 'expected_mirror_maps')
        # V2
        run('score', '--queries', str(G / 'queries.jsonl'), '--out-dir', str(td / 'maps'), export=export)
        queries = jl(G / 'queries.jsonl')
        dmax, same_mask, same_pool = 0.0, True, True
        for q in queries:
            x, y, v = np.load(td / 'maps' / f"{q['sample_id']}.npz"), np.load(emaps / f"{q['sample_id']}.npz"), q['verb']
            dmax = max(dmax, float(np.abs(x[f'probs__{v}'] - y[f'probs__{v}']).max()))
            same_mask &= np.array_equal(x[f'mask__{v}'].astype(bool), y[f'mask__{v}'].astype(bool))
            same_pool &= abs(float(x[f'pooled__{v}']) - float(y[f'pooled__{v}'])) <= 1e-6
        q0 = queries[0]
        md = td / 'shift'
        md.mkdir()
        mo = np.load(X.MOTION_DIR / f"{q0['sample_id']}.npy", allow_pickle=True)
        np.save(md / f"{q0['sample_id']}.npy", np.concatenate([mo[SHIFT:], mo[:SHIFT]]))
        write_jl([q0], td / 'q0.jsonl')
        run('score', '--queries', str(td / 'q0.jsonl'), '--out-dir', str(td / 'maps_shift'), '--motion-dir', str(md),
            export=export)
        dshift = float(np.abs(np.load(td / 'maps_shift' / f"{q0['sample_id']}.npz")[f"probs__{q0['verb']}"]
                              - np.load(emaps / f"{q0['sample_id']}.npz")[f"probs__{q0['verb']}"]).max())
        rec('V2 re-scored Judge maps equal the paper\'s (max|d| <= 1e-6, masks, pooled)',
            dmax <= 1e-6 and same_mask and same_pool, dshift > 1e-3,
            f'{len(queries)} queries, max|d| {dmax:.1e}', f'motion shifted by {SHIFT} frames -> max|d| {dshift:.3f}')
        # V3
        run('segments', '--maps', str(td / 'maps'), '--queries', str(G / 'queries.jsonl'), '--out', str(td / 'seg.jsonl'),
            export=export)
        seg = [(r['sample_id'], r['verb'], r['segments']) for r in jl(td / 'seg.jsonl')]
        exp = [(r['sample_id'], r['verb'], r['segments']) for r in jl(G / 'expected_segments.jsonl')]
        _, _, SJ, RP, RX = X.setup_imports()
        dec2 = X.decoder(str(td / 'maps'), json.load(open(G / 'D2_params_reference.json')))
        n2 = sum(1 for s, v, sg in exp if [list(x) for x in dec2(s, v)['segs']] != sg)
        rec('V3 D5 segments equal the paper\'s', seg == exp, n2 > 0, f'{len(exp)} queries',
            f'D2 decoding parameters -> {n2} queries differ')
        # V4 / V5
        run('events', '--maps', str(td / 'maps'), '--lines', str(td / 'lines.jsonl'), '--out', str(td / 'ev.jsonl'),
            '--merged-out', str(td / 'evm.jsonl'), export=export)
        ev, evm = jl(td / 'ev.jsonl'), jl(td / 'evm.jsonl')
        gev, gevm = jl(G / 'expected_events.jsonl'), jl(G / 'expected_events_merged.jsonl')
        # control: post-processing off (text repetition counts 1, no out-and-return verbs, no end-state heads)
        count_of, rt, esh = RP.count_of, dict(RX.RT), X.END_STATE_HEADS
        RP.count_of = lambda t: 1
        RX.RT.clear()
        X.END_STATE_HEADS = ()
        try:
            dec = X.decoder(str(td / 'maps'))
            vs = json.load(open(X.SNAP / 'configs/verb_stats.json'))['verbs']
            mask = {v: np.array(mm, bool) for v, mm in X.OLD.items()}
            enc = lambda o: o.tolist() if hasattr(o, 'tolist') else float(o)  # noqa: E731
            off = [{'record_id': l['record_id'], 'sample_id': l['sample_id'], 'caption': l['caption'],
                    'result': json.loads(json.dumps(X.build_line(l, dec, vs, mask, {}, X.MOTION_DIR, Counter(), Counter(),
                                                                 SJ, RP, RX)[0], default=enc))} for l in lines]
        finally:
            RP.count_of = count_of
            RX.RT.update(rt)
            X.END_STATE_HEADS = esh
        n_off = n_diff(off, gev)
        n_m = sum(1 for x, y in zip(ev, evm) if x['result'] != y['result'])
        rec('V4 events equal the paper\'s', n_diff(ev, gev) == 0, n_off > 0, f'{len(gev)} captions',
            f'post-processing off -> {n_off} captions differ')
        rec('V5 merged events equal the paper\'s', n_diff(evm, gevm) == 0, n_m > 0, f'{len(gevm)} captions',
            f'merged vs unmerged: {n_m} captions differ')
        # V6
        run('clean', '--events', str(td / 'ev.jsonl'), '--lines', str(td / 'lines.jsonl'), '--out', str(td / 'clean.jsonl'),
            export=export)
        got_raw = jl(td / 'clean.jsonl')
        gcl = jl(G / 'expected_clean.jsonl')
        tags = [r['rewrite_parser'] for r in got_raw if r.get('rewrite_parser') is not None]
        shifted(td / 'ev.jsonl', td / 'ev_shift.jsonl')
        run('clean', '--events', str(td / 'ev_shift.jsonl'), '--lines', str(td / 'lines.jsonl'), '--out',
            str(td / 'clean_shift.jsonl'), export=export)
        n6 = n_diff([strip_prov(r) for r in jl(td / 'clean_shift.jsonl')], gcl)
        st6 = dict(Counter(r['textfree']['status'] for r in gcl))
        rec('V6 direction cleaning equals the paper\'s', n_diff([strip_prov(r) for r in got_raw], gcl) == 0, n6 > 0,
            f'{len(gcl)} rows {st6}', f'windows moved by {SHIFT} frames -> {n6} rows differ')
        # V7
        run('events', '--maps', str(emmaps), '--lines', str(td / 'mlines.jsonl'), '--out', str(td / 'mev.jsonl'),
            '--merged-out', str(td / 'mevm.jsonl'), export=export)
        run('clean', '--events', str(td / 'mev.jsonl'), '--lines', str(td / 'mlines.jsonl'), '--out',
            str(td / 'mclean.jsonl'), export=export)
        gmcl = jl(GM / 'expected_clean.jsonl')
        ok7 = (n_diff(jl(td / 'mev.jsonl'), jl(GM / 'expected_events.jsonl')) == 0
               and n_diff(jl(td / 'mevm.jsonl'), jl(GM / 'expected_events_merged.jsonl')) == 0
               and n_diff([strip_prov(r) for r in jl(td / 'mclean.jsonl')], gmcl) == 0)
        tags += [r['rewrite_parser'] for r in jl(td / 'mclean.jsonl') if r.get('rewrite_parser') is not None]
        shifted(td / 'mev.jsonl', td / 'mev_shift.jsonl')
        run('clean', '--events', str(td / 'mev_shift.jsonl'), '--lines', str(td / 'mlines.jsonl'), '--out',
            str(td / 'mclean_shift.jsonl'), export=export)
        n7 = n_diff([strip_prov(r) for r in jl(td / 'mclean_shift.jsonl')], gmcl)
        rec('V7 mirrored captions: selection and cleaning equal the paper\'s', ok7, n7 > 0, f'{len(gml)} captions',
            f'windows moved by {SHIFT} frames -> cleaning: {n7} rows differ')
        # V8
        cur = subprocess.run([sys.executable, '-c', 'from eventgeter.parser_bridge import parser_version; print(parser_version())'],
                             cwd=str(REPO), env=dict(os.environ, PYTHONPATH=str(REPO)), capture_output=True, text=True,
                             check=True).stdout.strip()
        old_tag = '258b332 DIRECTION-LR-01.v1'
        rec('V8 rewritten rows record the parser version in use', bool(tags) and set(tags) == {cur}, old_tag != cur,
            f'{len(tags)} rewritten rows, version {cur!r}', f'the former hard-coded tag {old_tag!r} differs from it')
    for name, ok, d in R:
        print(('PASS ' if ok else 'FAIL ') + name + (f'  [{d}]' if d else ''))
    n_fail = sum(not ok for _, ok, _ in R)
    print(f'extraction self-test: {len(R) - n_fail}/{len(R)} checks pass')
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
