#!/usr/bin/env python3
"""141D normalisation statistics of the Judge for a configured dataset.
Data: exactly the stage-1 training set (stage1.build_motion_dict_no_h5(None, 'train', input='r141'): the train split
plus its mirrors, whole sequences converted to 141D); val / test are not read. Statistics per encoder part group
(factory.r141_canon_parts: left limbs mirrored to the right-limb convention; hands / legs pool both sides): spine 30 /
hand 24 / leg 24 / root 15; two passes (mean, then variance), float64; std floor factory.R141_EPS = 1e-4 (floored
channels are listed in the manifest). An existing output is only compared, never overwritten.
usage: python -m examples.frankenstein.judge_norm --dataset-cfg CFG [--out NPZ]"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

from eventgeter.judge import factory as JF
from eventgeter.judge.training import stage1 as S1


def parts_of(motion, sign):
    f = JF.unpack141(motion).double()
    sp, hd, lg, ro = JF.r141_canon_parts(f, sign)
    return {'spine': sp, 'hand': hd.reshape(-1, 24), 'leg': lg.reshape(-1, 24), 'root': ro}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=None, help='default: the configuration artifact norm')
    ap.add_argument('--max-names', type=int, default=0, help='first N names only (self-test; must be 0 for the real statistics)')
    S1.add_dataset_arg(ap)
    a = ap.parse_args()
    if a.dataset_cfg is None:
        raise SystemExit('--dataset-cfg is required (the HumanML3D statistics are distributed with the Judge)')
    dcfg = S1.setup_dataset(a)
    out = Path(a.out) if a.out else S1.DC.artifact('norm')
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tr = S1.build_motion_dict_no_h5(None, 'train', a.max_names, 'r141')
    n_m = sum(1 for k in tr if S1.DC.is_mirror(k))
    print(f'[data] train {len(tr)} (mirrors {n_m}), {time.time() - t0:.0f}s', flush=True)
    sign = torch.tensor(JF.MIRROR_SIGN_ROT6D['data'], dtype=torch.float64)
    names = sorted(tr)
    s1 = {k: 0.0 for k in JF.R141_NORM_KEYS}; n = {k: 0 for k in JF.R141_NORM_KEYS}
    for nm in names:
        for k, t in parts_of(tr[nm]['motion'], sign).items():
            s1[k] = s1[k] + t.sum(0); n[k] += t.shape[0]
    mean = {k: s1[k] / n[k] for k in s1}
    s2 = {k: 0.0 for k in JF.R141_NORM_KEYS}
    for nm in names:
        for k, t in parts_of(tr[nm]['motion'], sign).items():
            s2[k] = s2[k] + ((t - mean[k]) ** 2).sum(0)
    arrays, man_parts = {}, {}
    for k in JF.R141_NORM_KEYS:
        std = torch.sqrt(s2[k] / max(n[k] - 1, 1)).numpy()
        floored = np.where(std < JF.R141_EPS)[0].tolist()
        arrays[f'{k}_mean'] = mean[k].numpy().astype(np.float32)
        arrays[f'{k}_std'] = np.maximum(std, JF.R141_EPS).astype(np.float32)
        man_parts[k] = {'dim': int(std.shape[0]), 'n_rows': int(n[k]), 'floored': floored,
                        'raw_std_of_floored': [float(std[i]) for i in floored],
                        'std_min_unfloored': float(np.delete(std, floored).min()) if len(floored) < len(std) else None,
                        'std_max': float(std.max()), 'mean_absmax': float(np.abs(arrays[f'{k}_mean']).max())}
    tmp = out.with_suffix('.tmp.npz')
    np.savez(tmp, **arrays)
    sha = hashlib.sha256(tmp.read_bytes()).hexdigest()
    manifest = {'schema': 'judge141-norm-v1', 'split': f"{dcfg['name']} train + mirrors ({dcfg['mirror']}) (= the stage-1 training set)",
                'dataset_cfg': {'path': dcfg['_path'], 'sha256': dcfg['_sha256']},
                'n_samples': len(tr), 'n_mirror': n_m, 'max_names': a.max_names, 'eps': JF.R141_EPS,
                'mirror_sign_6d': list(JF.MIRROR_SIGN_ROT6D['data']), 'parts': man_parts, 'sha256': sha,
                'seconds': round(time.time() - t0, 1)}
    if out.exists():
        old = hashlib.sha256(out.read_bytes()).hexdigest()
        tmp.unlink()
        if old != sha:
            raise RuntimeError(f'{out} exists with other content (old {old[:16]} / new {sha[:16]}); check it before removing it')
        print(f'{out} exists and is identical (sha {sha[:16]})')
        return 0
    tmp.rename(out)
    out.with_suffix('.manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f'written {out} (sha256 {sha[:16]})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
