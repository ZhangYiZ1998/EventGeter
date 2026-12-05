#!/usr/bin/env python3
"""Per-frame vertical direction marks for the Judge's direction auxiliary supervision, for a configured dataset.
The Judge's r141 batch holds only 141D features (no joint positions), so the marks are computed offline from motion16
(channels 0:3 = joint world positions). Definitions are those of the frozen attribute table verb_motion_attrs_v1
(the same functions as eventgeter/extraction/post/roundtrip.py): height of the reference point (wrist_rel_shoulder /
pelvis_rel_floor / head_rel_pelvis), +-2-frame central differences at 30 fps, rising = velocity > +0.25 m/s, falling =
velocity < -0.25 m/s. Scope: the stage-1 sets (train + mirrors, val). With feature mirroring a mirror copies its
original's marks (the reference heights are invariant under left / right mirroring).
Output: {motion name: {ref: (packbits(rising), packbits(falling), T)}} + .manifest.json.
Positive control (an exception when violated): time reversal -- for the first 50 original samples by sha256 of the
name, the rising marks of the reversed motion equal the reversed falling marks (the truncated central difference is
symmetric), and without reversal they differ in at least half of the cases.
usage: python -m examples.frankenstein.judge_dir_frames --dataset-cfg CFG [--out PKL]"""
import argparse
import hashlib
import json
import pickle
from pathlib import Path

import numpy as np

from eventgeter.extraction.post import roundtrip as IM
from eventgeter.judge.training import dataset as DC

REFS = ('wrist_rel_shoulder', 'pelvis_rel_floor', 'head_rel_pelvis')


def frames(mo):
    out = {}
    for ref in REFS:
        v = IM.vel(IM.height(mo, ref))
        out[ref] = (np.packbits(v > IM.V), np.packbits(v < -IM.V), len(v))
    return out


def unpack(rec):
    up, dn, T = rec
    return np.unpackbits(up)[:T].astype(bool), np.unpackbits(dn)[:T].astype(bool)


def reversal_control(D, n=50):
    ms = sorted((m for m in D if not DC.is_mirror(m)), key=lambda m: hashlib.sha256(m.encode()).hexdigest())[:n]
    eq, ctrl = 0, 0
    for m in ms:
        mo = np.load(DC.motion_file(m), allow_pickle=True)[:, :22].astype(np.float64)
        rv = frames(mo[::-1].copy())
        for ref in REFS:
            up0, dn0 = unpack(D[m][ref]); up1, dn1 = unpack(rv[ref])
            eq += int(np.array_equal(up1, dn0[::-1]) and np.array_equal(dn1, up0[::-1]))
            ctrl += int(not (np.array_equal(up0, dn0[::-1]) and np.array_equal(dn0, up0[::-1])))
    n_all = len(ms) * len(REFS)
    out = {'n_checks': n_all, 'reversal_equal': eq, 'control_differs': ctrl}
    if eq != n_all or ctrl < 0.5 * n_all:
        raise SystemExit(f'check failed: time reversal {out}')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dataset-cfg', required=True)
    ap.add_argument('--out', default=None, help='default: the configuration artifact dir_frames')
    a = ap.parse_args()
    c = DC.use(a.dataset_cfg)
    out_p = Path(a.out) if a.out else DC.artifact('dir_frames')
    names = DC.names_for('train', c) + DC.names_for('val', c)
    D = {}
    for n in names:
        if c['mirror'] == 'feature' and DC.is_mirror(n, c):
            if DC.partner(n, c) in D:
                D[n] = D[DC.partner(n, c)]
            continue
        p = DC.motion_file(n, c)
        if p.exists():
            D[n] = frames(np.load(p, allow_pickle=True).astype(np.float64))
        elif not c['skip_missing']:
            raise FileNotFoundError(p)
    print('motions', len(D), '(names', len(names), ')', flush=True)
    ctl = {'time_reversal': reversal_control(D)}
    print('positive control (time reversal)', ctl, flush=True)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_p.with_suffix('.tmp.pkl')
    pickle.dump(D, open(tmp, 'wb'))
    sha = hashlib.sha256(tmp.read_bytes()).hexdigest()
    if out_p.exists():
        old = hashlib.sha256(out_p.read_bytes()).hexdigest(); tmp.unlink()
        if old != sha:
            raise SystemExit(f'{out_p} exists with other content (old {old[:16]} / new {sha[:16]}); check it before removing it')
        print(f'{out_p} exists and is byte-identical (sha {sha[:16]})'); return
    tmp.rename(out_p)
    man = {'created_by': 'examples/frankenstein/judge_dir_frames.py', 'n_motions': len(D), 'refs': REFS,
           'velocity_threshold_mps': IM.V, 'fps': IM.FPS, 'out_sha256': sha, 'controls': ctl,
           'dataset_cfg': {'path': c['_path'], 'sha256': c['_sha256'], 'mirror': c['mirror']}}
    out_p.with_suffix('.manifest.json').write_text(json.dumps(man, ensure_ascii=False, indent=1))
    print('written', out_p, sha[:16], 'checks passed')


if __name__ == '__main__':
    main()
