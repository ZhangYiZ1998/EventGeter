"""The two control arms of the vocabulary-v3 Judge retraining (shared by stage 1 and stage 2).

(1) Consistency weighting: the classification loss of a positive pair is multiplied by w = (k/n) / mean k/n of the head's positives (normalised to mean 1 within each head, so the relative weight of heads equals the baseline);
   negatives have w = 1. k / n come from <stem>.consistency.pkl next to action_dic v3 (k = captions mentioning the head, n = captions; posture families merged).
(2) Direction auxiliary supervision: for heads with a direction attribute (up / down in the frozen table verb_motion_attrs_v1), on the frames of a **positive** sample that move in the opposite direction,
   the logits of all active parts of the head are pushed down: L_dir = mean softplus(logit) (= BCE with target 0), averaged over (sample, opposite frame, active part);
   holding heads (*_still) are excluded (dynamic events only). Split-off entry heads keep the attribute of the original verb (sit_down <- sit, ...).
   Per-frame direction marks are computed offline (the r141 batch has no joint positions), with the definitions used to build the attribute table;
   they are read from the dataset configuration's `dir_frames` artifact (eventgeter/judge/training/dataset.py). The builder is not part of this release.
Both arms act **on the training set only**: val/loss is the same quantity as in the baseline (comparable early stopping). Without installing them, dataset / collate functions / loss equal the baseline value by value.
"""
import hashlib
import json
import pickle
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.nn.utils.rnn import pad_sequence

from eventgeter import paths

ATTRS = paths.data_root() / 'judge_train' / 'verb_motion_attrs_v1.json'   # category / ref_point per verb (frozen v1 table)
DIR_FRAMES = paths.data_root() / 'judge_train' / 'dir_frames_v1.pkl'
POSTURE_DYN = {'sit_down': 'sit', 'squat_down': 'squat', 'crouch_down': 'crouch', 'kneel_down': 'kneel', 'lie_down': 'lie'}


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_consistency(actdic_path):
    p = Path(actdic_path); f = p.parent / (p.stem + '.consistency.pkl')
    want = json.load(open(p.with_suffix('.manifest.json')))['consistency_sha256']
    if _sha(f) != want:
        raise ValueError(f'sha256 of {f} does not match the manifest')
    return pickle.load(open(f, 'rb')), _sha(f)[:16]


def direction_heads(head_names):
    """{head: (up|down, ref_point)}; only up / down heads of the attribute table that are not *_still."""
    attrs = json.load(open(ATTRS))['verbs']
    out = {}
    for h in head_names:
        if h.endswith('_still'):
            continue
        a = attrs.get(POSTURE_DYN.get(h, h))
        if a and a['category'] in ('up', 'down'):
            out[h] = (a['category'], a['ref_point'])
    return out, _sha(ATTRS)[:16]


def load_dir_frames(path=None):
    """path not given = DIR_FRAMES (HumanML3D); for another dataset pass artifacts.dir_frames of its dataset configuration."""
    path = Path(path) if path is not None else DIR_FRAMES
    want = json.load(open(path.with_suffix('.manifest.json')))['out_sha256']
    if _sha(path) != want:
        raise ValueError(f'sha256 of {path} does not match the manifest')
    return pickle.load(open(path, 'rb')), want[:16]


ARMS = {'weights': None, 'dir_heads': None, 'dir_frames': None}


def _rev(name, act, T):
    """Opposite-direction frames (bool [T]) of positive sample name under head act; act without direction attribute -> all False."""
    dh = ARMS['dir_heads']
    if not dh or act not in dh:
        return torch.zeros(T, dtype=torch.bool)
    d, ref = dh[act]
    up, dn, T0 = ARMS['dir_frames'][name][ref]
    if T0 != T:
        raise RuntimeError(f'{name}: {T0} direction-mark frames != {T} training input frames (the Judge does not crop; they must be equal)')
    bits = dn if d == 'up' else up                      # the opposite of an upward head = downward frames
    return torch.from_numpy(np.unpackbits(bits)[:T].astype(bool))


def _norm_weights(pairs):
    """pairs: [(act, name)] -> {(act, name): w}, k/n normalised to mean 1 within each head."""
    W = ARMS['weights']
    by = {}
    for act, m in pairs:
        k, n = W[act][m]
        by.setdefault(act, []).append(((act, m), k / n))
    out, NO_INFO[:] = {}, []
    for act, xs in by.items():
        ws = [w for _, w in xs]
        if min(ws) <= 0:
            # k = 0: the head's positives come from the v2 list (the parser does not know the word), no consistency information -> all 1 (= baseline)
            NO_INFO.append(act)
            for key, _ in xs:
                out[key] = 1.0
            continue
        mu = float(np.mean(ws))
        for key, w in xs:
            out[key] = w / mu
    return out


NO_INFO = []   # heads whose weights were all set to 1 because k = 0 in the last _norm_weights call


def install(O, weights=None, dir_heads=None, dir_frames=None):
    """Wraps the current dataset class of the original script module O (the version with negative exclusion installed) and replaces the two collate functions.
    The dataset also returns (w, rev); the collate functions additionally return weights [B] and rev [B,T] after the original logic, shuffled with the same torch.randperm call."""
    if getattr(O, '_arms_installed', False):
        raise RuntimeError('control arms already installed')
    ARMS.update(weights=weights, dir_heads=dir_heads, dir_frames=dir_frames)
    Base1, Base2 = O.ActJudgeDataset, O.SingleVerbActJudgeDataset

    class ActJudgeDatasetArms(Base1):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self._w = _norm_weights(self.idxlst) if ARMS['weights'] is not None else {}
            if ARMS['weights'] is not None:
                print(f'[control arm] stage-1 consistency weighting: {len({a for a, _ in self.idxlst})} heads, {len(NO_INFO)} without consistency information (k=0, weights all 1)', flush=True)

        def __getitem__(self, idx):
            pos, act, neg = super().__getitem__(idx)
            _, name = self.idxlst[idx]
            return pos, act, neg, self._w.get((act, name), 1.0), _rev(name, act, pos.shape[0])

    class SingleVerbActJudgeDatasetArms(Base2):
        def __init__(self, act_name, *a, **kw):
            super().__init__(act_name, *a, **kw)
            self._w = _norm_weights([(act_name, m) for m in self.pos_motion_names]) if ARMS['weights'] is not None else {}

        def __getitem__(self, idx):
            pos, neg = super().__getitem__(idx)
            name = self.pos_motion_names[idx]
            return pos, neg, self._w.get((self.act_name, name), 1.0), _rev(name, self.act_name, pos.shape[0])

    def collate_stage1(batch):
        pos_motion, act, neg_motion, w, rev = zip(*batch)
        B = len(pos_motion)
        all_motion_list = list(pos_motion) + list(neg_motion)
        lengths = torch.tensor([m.shape[0] for m in all_motion_list], dtype=torch.long)
        all_motion = pad_sequence(all_motion_list, batch_first=True)
        all_act = list(act) + list(act)
        time_mask = torch.arange(all_motion.shape[1]).unsqueeze(0) < lengths.unsqueeze(1)
        labels = torch.cat([torch.ones(B, dtype=torch.float32), torch.zeros(B, dtype=torch.float32)], dim=0)
        weights = torch.cat([torch.tensor(w, dtype=torch.float32), torch.ones(B, dtype=torch.float32)], dim=0)
        revs = torch.zeros(2 * B, all_motion.shape[1], dtype=torch.bool)
        for i, r in enumerate(rev):
            revs[i, :len(r)] = r
        shuffle_idx = torch.randperm(all_motion.shape[0])
        all_act = [all_act[i] for i in shuffle_idx.tolist()]
        return all_motion[shuffle_idx], time_mask[shuffle_idx], all_act, labels[shuffle_idx], weights[shuffle_idx], revs[shuffle_idx]

    def collate_stage2(batch):
        pos_motion, neg_motion, w, rev = zip(*batch)
        B = len(pos_motion)
        all_motion_list = list(pos_motion) + list(neg_motion)
        lengths = torch.tensor([m.shape[0] for m in all_motion_list], dtype=torch.long)
        all_motion = pad_sequence(all_motion_list, batch_first=True)
        time_mask = torch.arange(all_motion.shape[1]).unsqueeze(0) < lengths.unsqueeze(1)
        labels = torch.cat([torch.ones(B, dtype=torch.float32), torch.zeros(B, dtype=torch.float32)], dim=0)
        weights = torch.cat([torch.tensor(w, dtype=torch.float32), torch.ones(B, dtype=torch.float32)], dim=0)
        revs = torch.zeros(2 * B, all_motion.shape[1], dtype=torch.bool)
        for i, r in enumerate(rev):
            revs[i, :len(r)] = r
        shuffle_idx = torch.randperm(all_motion.shape[0])
        return all_motion[shuffle_idx], time_mask[shuffle_idx], labels[shuffle_idx], weights[shuffle_idx], revs[shuffle_idx]

    O.ActJudgeDataset, O.SingleVerbActJudgeDataset = ActJudgeDatasetArms, SingleVerbActJudgeDatasetArms
    O.collate_stage1, O.collate_stage2 = collate_stage1, collate_stage2
    O._arms_installed = True


def weighted_cls(pooled_logits, y, w, pos_weight):
    """w=None -> the baseline call; otherwise per-sample BCE x w, then the mean."""
    pw = torch.tensor(float(pos_weight), device=y.device)
    if w is None:
        return F.binary_cross_entropy_with_logits(pooled_logits, y.float(), pos_weight=pw)
    l = F.binary_cross_entropy_with_logits(pooled_logits, y.float(), pos_weight=pw, reduction='none')
    return (l * w.to(l.device)).mean()


def direction_loss(net, logits_map, acts, y, rev, tm):
    """Mean softplus(logit) of active parts on opposite-direction frames; returns (loss, number of elements, share of opposite frames among valid positive frames)."""
    sel = (y > 0.5) & rev.any(dim=1).to(y.device)
    if not bool(sel.any()):
        z = logits_map.sum() * 0.0
        return z, 0, 0.0
    tot, cnt, nrev, nval = logits_map.new_zeros(()), 0, 0, 0
    for i in torch.nonzero(sel).flatten().tolist():
        gm = net.heads[acts[i]].gpmask.to(logits_map.device)
        r = rev[i].to(logits_map.device) & tm[i].bool()
        z = logits_map[i][r][:, gm]
        tot = tot + F.softplus(z).sum(); cnt += z.numel()
        nrev += int(r.sum()); nval += int(tm[i].sum())
    return tot / max(cnt, 1), cnt, nrev / max(nval, 1)
