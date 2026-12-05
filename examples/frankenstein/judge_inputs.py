#!/usr/bin/env python3
"""Judge inputs for FrankenStein (EventWeaver labels arm):
  1. motion16 per sample, (T, 22, 16) float32, anatomical left / right, not mirrored, cropped exactly as build_141d.py
     (AMASS -> official fix_fps resampling to 30 fps -> Z-up to Y-up -> SMPL neutral FK with betas = 0); only channels
     0:3 (joint world positions) and 6:12 (joint rot6d) are filled, the rest is 0 -- the Judge's 141D input uses only
     those two groups (eventgeter/judge/feat141.py).
  2. texts: caption_label of every sample as a one-line text file <keyid>.txt (the layout scripts/parse_texts.py reads).
Checks (all samples): M1 frames = 141D frames; M2 the Judge's motion16_to_141d(motion16) and the 141D build agree on the
body / heading / velocity block [0:140] within 1e-4; M3 the root-height channel [140] differs by the constant pelvis
minus translation height (-0.2233 m; per-sample median within 1e-3, std < 1e-4); M4 all values finite.
usage: python -m examples.frankenstein.judge_inputs [--procs N] [--limit N] [--data141 DIR] [--out DIR]
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from eventgeter.judge import feat141
from eventgeter.motion import smpl_tools as rt
from examples.frankenstein import motion as M
from examples.frankenstein import paths

PELVIS_MINUS_TRANSL_Y = -0.223333
A = None
ROWS = None
D141 = None
OUT = None


def build_m16(path, t0, t1):
    m30 = M.amass_to_smpl30(path)
    b, e = int(round(t0 * 30)), int(round(t1 * 30))
    go, bp, tr = m30['global_orient'][b:e], m30['body_pose'][b:e], m30['transl'][b:e]
    T = len(tr)
    j = rt.smpl_forward(go, bp, np.zeros(10), tr)[:, :22]
    R = np.concatenate([rt.axis_angle_to_matrix(go)[:, None], rt.axis_angle_to_matrix(bp.reshape(T, 21, 3))], 1)
    m16 = np.zeros((T, 22, 16), np.float32)
    m16[:, :, 0:3] = j; m16[:, :, 6:12] = rt.matrix_to_rot6d(R)
    return m16


def load_index(d141):
    rows = {}
    for s in ('train', 'val', 'test'):
        offs = np.load(d141 / s / 'offsets.npy')
        for l in open(d141 / s / 'index.jsonl'):
            m = json.loads(l); rows[m['keyid']] = (s, m, int(offs[m['row']]))
    return rows


def init(d141, out):
    global A, ROWS, D141, OUT
    A, ROWS, D141, OUT = paths.annotations(), load_index(d141), d141, out


def work(k):
    s, m, off = ROWS[k]
    s0 = m['crop_start_f'] / 30
    m16 = build_m16(A[k]['path'], s0, s0 + m['frames'] / 30)
    feat = np.load(D141 / s / 'feat141.npy', mmap_mode='r')[off:off + m['frames']]
    f = feat141.motion16_to_141d(m16)
    np.save(OUT / 'motion16' / f'{k}.npy', m16)
    dh = f[:, 140] - feat[:, 140]
    return {'keyid': k, 'T': len(m16), 'frames_ok': len(m16) == m['frames'],
            'max_diff_0_140': float(np.abs(f[:, :140] - feat[:, :140]).max()),
            'height_diff_median': float(np.median(dh)), 'height_diff_std': float(np.std(dh)),
            'finite': bool(np.isfinite(m16).all())}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--procs', type=int, default=1)
    ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--data141', type=Path, default=None, help='default: $EVENTGETER_FM_WORK/data141')
    ap.add_argument('--out', type=Path, default=None, help='default: $EVENTGETER_FM_WORK/judge_inputs')
    a = ap.parse_args()
    d141 = a.data141 or paths.work_dir() / 'data141'
    out = a.out or paths.work_dir() / 'judge_inputs'
    (out / 'motion16').mkdir(parents=True, exist_ok=True); (out / 'texts').mkdir(exist_ok=True)
    init(d141, out)
    keys = sorted(ROWS)[: a.limit] if a.limit else sorted(ROWS)
    for k in keys:
        (out / 'texts' / f'{k}.txt').write_text(A[k]['caption_label'].strip() + '\n')
    with Pool(a.procs, initializer=init, initargs=(d141, out)) as p:
        res = list(p.imap_unordered(work, keys, chunksize=8))
    fails = {'M1': [r['keyid'] for r in res if not r['frames_ok']],
             'M2': [r['keyid'] for r in res if r['max_diff_0_140'] >= 1e-4],
             'M3': [r['keyid'] for r in res if abs(r['height_diff_median'] - PELVIS_MINUS_TRANSL_Y) >= 1e-3 or r['height_diff_std'] >= 1e-4],
             'M4': [r['keyid'] for r in res if not r['finite']]}
    rep = {'n': len(res), 'fails': {k: len(v) for k, v in fails.items()}, 'fail_examples': {k: v[:10] for k, v in fails.items()},
           'max_diff_0_140': max(r['max_diff_0_140'] for r in res),
           'height_diff_median_range': [min(r['height_diff_median'] for r in res), max(r['height_diff_median'] for r in res)],
           'mirrored': False, 'convention': 'anatomical; Judge r141 channels only (0:3 pos, 6:12 rot6d)'}
    rep['all_ok'] = all(v == 0 for v in rep['fails'].values())
    (out / ('BUILD_REPORT_smoke.json' if a.limit else 'BUILD_REPORT.json')).write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: rep[k] for k in ('n', 'fails', 'all_ok')}, ensure_ascii=False))
    return 0 if rep['all_ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
