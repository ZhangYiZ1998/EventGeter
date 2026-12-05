#!/usr/bin/env python
"""Stage-1 Judge training (joint training of the whole model), reproducing the original recipe; also the training entry of the variants.

Relation to the original training script `actdis.py` (a byte-identical copy): dataset / collate / trainer / early stopping are all reused,
with only four changes, each backed by measurements:

1. `HumanML3D/latent_data.h5` is bypassed: the file no longer exists. For the Judge it only acted as a gate "skip samples not in the h5",
   and that warning occurs 0 times in the original log; the h5 content only goes to data['kwargs'] (used by the generator), not by the Judge. Reading follows the human3d branch of load_1p_data.
   The original split_eventcache_raw30_v3/{train,val}.txt no longer exist either; rebuilt from HumanML3D/split/,
   train 17531 / val 2063 / walk positives 7978/690 / negative pools 9553/1373 are **identical one by one** to the original log.
2. heads are built from `eventgeter/judge/configs/verb_gpmask_frozen.json` (the training-time masks, identical across 6 checkpoints), not from a drifted part_assign.py.
3. the loss is computed here: total = cls + ls*smoothT + lp*sparseP + lt*sparseT.
   Defaults ls=0.20, lp=lt=0 -- in the original stage-1 tfevents, total-cls equals 0.20*smoothT exactly (46 training points, 23 validation points, deviation 0).
   The released action_judge.compute_losses has all three terms commented out (a different version from training time), so it is not called.
4. start-up assertions: data counts, head set and order, every gpmask, state_dict key set and shapes must equal the original (--no-repro-checks disables them, only for ablations that change the structure).

Single-GPU batch 256 is equivalent to the original 2-GPU DDP with 128 per GPU: 264 steps per epoch (N=67378) in both, and DDP averages the gradients of the two GPUs.
"""
import argparse, hashlib, json, math, os, pickle, random, sys, time
from collections import defaultdict
from pathlib import Path

LAUNCH_CWD = Path.cwd()   # relative command-line paths resolve against the launch directory


def from_launch(p):
    """Resolve a command-line path to an absolute path: relative to the launch directory, not to the datasets root after chdir."""
    q = Path(p)
    return q if q.is_absolute() else (LAUNCH_CWD / q).resolve()



import numpy as np
import torch
import torch.nn.functional as F
import lightning.pytorch as pl

from eventgeter.judge import action_judge as AJ
from eventgeter.judge.training import actdis as O
from eventgeter.common.datautil import get_config
from eventgeter.judge import factory as JF
from eventgeter.judge.training import aux_arms as ARM
from eventgeter.judge.training import dataset as DC
from eventgeter import paths

FROZEN = JF.FROZEN
DIS_CFG = JF.WS / 'configs/dis.yaml'
EXPECT = {'train': 17531, 'val': 2063, 'walk_pos': (7978, 690), 'stage1_pairs': 67378}   # = the expect of the built-in humanml3d dataset configuration (the checks verify both are equal)


def sha16(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


LEGACY_ACTION_DIC = paths.data_root() / 'judge_train' / 'action_dic_legacy.pkl'   # the original ActionDis bags (J141F)


def load_action_dic(path=None):
    """Source of the MIL positive / negative bags. None = the original action_dic.pkl (unchanged); with a path that pkl is read, and if a <stem>.manifest.json lies next to it,
    its sha256 is checked. Returns (dict, absolute path, sha16)."""
    p = Path(LEGACY_ACTION_DIC).resolve() if path is None else from_launch(path)
    d = pickle.load(open(p, 'rb'))
    man = p.with_suffix('.manifest.json')
    if path is not None and man.exists():
        want = json.load(open(man))['out_sha256']
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        if got != want:
            raise ValueError(f'sha256 {got[:16]} of {p} does not match the manifest {want[:16]}')
    return d, str(p), sha16(p)


NEG_EXCLUDE = {}   # {verb: set(motion names)}: motions removed from the verb's negative pool (filled by install_neg_exclude)


def load_neg_exclude(actdic_path):
    """<stem>.neg_exclude.pkl next to action_dic (keeps positives out of the negatives).
    Without that file -> (None, None) (the original action_dic has no exclusion list); with it -> sha256 checked against the manifest, returns ({verb: set}, sha16)."""
    p = Path(actdic_path); f = p.parent / (p.stem + '.neg_exclude.pkl')
    if not f.exists():
        return None, None
    man = p.with_suffix('.manifest.json')
    want = json.load(open(man))['neg_exclude_sha256']
    got = hashlib.sha256(f.read_bytes()).hexdigest()
    if got != want:
        raise ValueError(f'sha256 {got[:16]} of {f} does not match the manifest {want[:16]}')
    return {h: set(v) for h, v in pickle.load(open(f, 'rb')).items()}, sha16(f)


def _filter_negs(act, negs, pos):
    ex = NEG_EXCLUDE.get(act, set())
    out = [m for m in negs if m not in ex]
    if not out:
        raise ValueError(f'{act}: negative pool empty after exclusion')
    if set(out) & set(pos) or set(out) & ex:
        raise RuntimeError(f'{act}: the negative pool still contains positives or excluded motions')
    return out


def install_neg_exclude(excl):
    """Install the exclusion list into the two dataset classes of the original script (module-global replacement: GlobalActDataModule / SingleVerbDataModule are looked up by name)."""
    NEG_EXCLUDE.clear(); NEG_EXCLUDE.update(excl)
    if getattr(O, '_neg_exclude_installed', False):
        return
    Base1, Base2 = O.ActJudgeDataset, O.SingleVerbActJudgeDataset

    class ActJudgeDatasetNE(Base1):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            n0 = sum(len(v) for v in self.neg_motion_by_act.values())
            pos = defaultdict(set)
            for act, m in self.idxlst:
                pos[act].add(m)
            self.neg_motion_by_act = {a: _filter_negs(a, v, pos[a]) for a, v in self.neg_motion_by_act.items()}
            n1 = sum(len(v) for v in self.neg_motion_by_act.values())
            print(f'[negatives] stage-1 dataset: negative pools of {len(self.neg_motion_by_act)} verbs, total {n0} -> {n1} (excluded {n0 - n1})', flush=True)

    class SingleVerbActJudgeDatasetNE(Base2):
        def __init__(self, act_name, *args, **kw):
            super().__init__(act_name, *args, **kw)
            n0 = len(self.neg_motion_names)
            self.neg_motion_names = _filter_negs(act_name, self.neg_motion_names, set(self.pos_motion_names))
            print(f'[negatives] {act_name}: negative pool {n0} -> {len(self.neg_motion_names)} (excluded {n0 - len(self.neg_motion_names)})', flush=True)

    O.ActJudgeDataset, O.SingleVerbActJudgeDataset = ActJudgeDatasetNE, SingleVerbActJudgeDatasetNE
    O._neg_exclude_installed = True


def setup_action_dic(path):
    """Common entry: read action_dic (+ exclusion list, if any) and install it. Returns (dict, path, sha16, sha16 of the exclusion list or None)."""
    d, p, s = load_action_dic(path)
    excl, es = load_neg_exclude(p) if path is not None else (None, None)
    if excl is not None:
        install_neg_exclude(excl)
    print(f'[data] action_dic = {p} (sha16 {s}); negative exclusion list = {es or "none"}' + (f' ({sum(len(v) for v in excl.values())} (motion, verb) pairs)' if excl else ''), flush=True)
    return d, p, s, es


def init_from(net, variant, ckpt):
    """--init-ckpt: initialise from an existing stage-1 whole-model checkpoint. The variant must be identical. Returns the path of the loaded checkpoint."""
    ck = torch.load(from_launch(ckpt), map_location='cpu', weights_only=False)
    v0 = ck.get('judge_variant')
    if v0 is None:
        raise ValueError(f'{ckpt} has no judge_variant; cannot confirm the structure matches')
    keys = ('input', 'mirror', 'topk', 'topk_ratio', 'head', 'mask_set', 'part_override', 'masks')
    diff = [k for k in keys if v0.get(k) != variant.get(k)]
    if diff:
        raise ValueError(f'the structure of --init-ckpt differs from this run: {diff}')
    JF.load_state_strict(net, ck['state_dict'], variant)
    sd = net.state_dict()
    bad = [k for k, t in ck['state_dict'].items() if k in sd and not torch.equal(sd[k].cpu(), t.cpu())]
    if bad:
        raise RuntimeError(f'differs from the checkpoint after loading: {bad[:3]}')
    return str(from_launch(ckpt))


SPLIT_SUFFIX = ('_up', '_down', '_still')


def init_from_remap(net, variant, ckpt):
    """--init-remap (for a changed head set): initialise from an existing stage-1 whole model by head name.
    Non-head parameters: key set and shapes must be identical, copied tensor by tensor. Heads: same-name heads are copied; split heads (<family>_up/_down/_still) are copied from the original verb head;
    other new heads keep this run's random initialisation. The mask of a copied head must equal that of its source (a copy with the same shape but different parts would be silently misaligned, so it is an error).
    Apart from mask_set / masks the variant must be identical. Returns the mapping record."""
    ck = torch.load(from_launch(ckpt), map_location='cpu', weights_only=False)
    v0 = ck.get('judge_variant')
    if v0 is None:
        raise ValueError(f'{ckpt} has no judge_variant; cannot confirm the structure matches')
    diff = [k for k in ('input', 'mirror', 'topk', 'topk_ratio', 'head', 'part_override', 'r141_norm_sha256') if v0.get(k) != variant.get(k)]
    if diff:
        raise ValueError(f'the structure of --init-remap differs from this run: {diff}')
    src = JF.strip_state(ck['state_dict']); ms = net.state_dict()
    nh_src = {k for k in src if not k.startswith('heads.')}; nh_ms = {k for k in ms if not k.startswith('heads.')}
    if nh_src != nh_ms:
        raise RuntimeError(f'non-head key sets differ: extra {sorted(nh_src - nh_ms)[:5]} missing {sorted(nh_ms - nh_src)[:5]}')
    src_heads = {k.split('.')[1] for k in src if k.startswith('heads.')}
    mapping = {}
    for h in net.heads.keys():
        if h in src_heads:
            mapping[h] = h
        else:
            base = next((h[:-len(sf)] for sf in SPLIT_SUFFIX if h.endswith(sf)), None)
            mapping[h] = base if base in src_heads else None
    for h, s0 in mapping.items():
        if s0 is not None and list(v0['masks'][s0]) != list(variant['masks'][h]):
            raise RuntimeError(f'mask {variant["masks"][h]} of {h} differs from {v0["masks"][s0]} of its source head {s0}; cannot copy')
    new = dict(ms)
    for k in nh_ms:
        if tuple(src[k].shape) != tuple(ms[k].shape):
            raise RuntimeError(f'shape mismatch: {k}')
        new[k] = src[k]
    copied = []
    for k in ms:
        if not k.startswith('heads.'):
            continue
        _, h, rest = k.split('.', 2)
        s0 = mapping[h]
        if s0 is None or rest == 'gpmask':
            continue
        sk = f'heads.{s0}.{rest}'
        if tuple(src[sk].shape) != tuple(ms[k].shape):
            raise RuntimeError(f'shape mismatch: {k} <- {sk}')
        new[k] = src[sk]; copied.append((k, sk))
    net.load_state_dict(new, strict=True)
    JF.apply_masks(net, variant['masks']); JF.check_masks(net, variant['masks'])
    sd = net.state_dict()
    bad = [k for k in nh_ms if not torch.equal(sd[k].cpu(), src[k].cpu())] + [k for k, sk in copied if not torch.equal(sd[k].cpu(), src[sk].cpu())]
    if bad:
        raise RuntimeError(f'differs from the source after loading: {bad[:3]}')
    info = {'ckpt': str(from_launch(ckpt)), 'same': sorted(h for h, s0 in mapping.items() if s0 == h),
            'from_parent': {h: s0 for h, s0 in mapping.items() if s0 not in (None, h)},
            'fresh': sorted(h for h, s0 in mapping.items() if s0 is None),
            'dropped_src_heads': sorted(src_heads - set(mapping.values())), 'n_tensors_copied': len(copied) + len(nh_ms)}
    print(f"[init] head-name mapping from {info['ckpt']}: same name {len(info['same'])}, from the original verb {len(info['from_parent'])} {info['from_parent']}, "
          f"random {len(info['fresh'])} {info['fresh']}, source heads no longer used {info['dropped_src_heads']}", flush=True)
    return info


def install_arms(a, actdic_path, head_names):
    """--arm-weight / --arm-dir-lam: if neither is given, nothing is installed and None is returned (identical to the baseline value by value). Shared by stage 1 and 2."""
    if not (a.arm_weight or a.arm_dir_lam > 0):
        return None
    if a.action_dic is None:
        raise SystemExit('the control arms need --action-dic (v3, with consistency.pkl next to it)')
    cons, cs = ARM.load_consistency(actdic_path) if a.arm_weight else (None, None)
    dh, ash = ARM.direction_heads(head_names) if a.arm_dir_lam > 0 else ({}, None)
    fr, fs = ARM.load_dir_frames(DC.artifact('dir_frames')) if a.arm_dir_lam > 0 else (None, None)
    ARM.install(O, weights=cons, dir_heads=dh, dir_frames=fr)
    meta = {'weight': bool(a.arm_weight), 'consistency_sha16': cs, 'dir_lam': float(a.arm_dir_lam),
            'dir_heads': {h: list(v) for h, v in sorted(dh.items())}, 'attrs_sha16': ash, 'dir_frames_sha16': fs}
    print(f"[control arms] consistency weighting={meta['weight']}  direction auxiliary lambda={meta['dir_lam']}  {len(dh)} direction heads {sorted(dh)}", flush=True)
    return meta


# -- 1. data: copied from the human3d branch of load_1p_data without the h5 gate; paths / mirroring policy come from the dataset configuration (eventgeter/judge/training/dataset.py) --
def add_dataset_arg(ap):
    ap.add_argument('--dataset-cfg', default=None,
                    help='dataset configuration JSON (dataset.py); default HumanML3D, the paper\'s Judge. With a '
                         'configuration, --action-dic defaults to its artifacts.action_dic and the stage-1 mask table / '
                         '141-D statistics to its mask_file / norm')


def setup_dataset(a):
    """Called by the entry points after parsing: set the dataset; with --dataset-cfg and no --action-dic the
    configuration's vocabulary is used."""
    c = DC.use(a.dataset_cfg)
    if a.dataset_cfg is not None and getattr(a, 'action_dic', None) is None:
        a.action_dic = str(DC.artifact('action_dic'))
    print(f"[dataset] {c['name']} ({c['_path']}) mirror={c['mirror']}", flush=True)
    return c


def build_motion_dict_no_h5(opt, split: str, max_names: int = 0, input: str = 'rot6d'):
    """With input='r141' every sequence is converted whole to 141-D and packed with pack141 (JF.prepare_motion; the Judge does not crop, so converting whole is "crop first, then convert").
    Names / files / mirroring come from the active dataset configuration (DC.active()): in train every original sample is followed by its mirror name; files = read the mirror file, feature = mirror_141d of the original 141-D."""
    c = DC.active()
    names = DC.split_ids(split, c)
    if max_names:
        names = names[:max_names]
    mir = split == 'train' and c['mirror'] != 'none'             # the original load_dataset adds mirrors only for train
    if mir and c['mirror'] == 'feature' and input != 'r141':
        raise ValueError('mirror=feature only supports input=r141 (mirroring is done on the 141-D features)')
    out = {}
    for n in names:
        for nn in ([n, DC.mirror_name(n, c)] if mir else [n]):
            if nn != n and c['mirror'] == 'feature':
                if n in out:                                      # if the original sample was skipped (skip_missing), so is its mirror
                    from eventgeter.judge import feat141
                    f = JF.unpack141(out[n]['motion']).double().numpy()
                    out[nn] = {'name': nn, 'text': [''], 'motion': JF.pack141(feat141.mirror_141d(f))}
                continue
            p = DC.motion_file(nn, c)
            if not p.exists():
                if c['skip_missing']:
                    continue                                      # original logic: a failed load is swallowed by try; in HumanML3D only M011109 is missing
                raise FileNotFoundError(f'{c["name"]}: missing motion file {p}')
            a = np.load(p, allow_pickle=True)
            if a.ndim != 3 or a.shape[1] < c['min_joints'] or a.shape[1] < 22 or a.shape[2] < 12:
                raise ValueError(f'{nn} shape {a.shape}')
            # the original file[:, :22] is a view that keeps the storage of 52 joints; after clone the values are the same and memory drops to about 22/52
            out[nn] = {'name': nn, 'text': [''], 'motion': JF.prepare_motion(a, input)}
    return out


# -- 2. model: always through judge_factory (masks and input variant are set by the variant) --
def build_net(cfg, repro_checks: bool, variant=None):
    variant = variant or JF.make_variant()
    net = JF.build_judge(cfg, variant)
    if repro_checks and (variant['input'] == 'r141' or JF.variant_head(variant) != 'orig'):
        # new structure: the state_dict key set differs from the original checkpoint by design; only the data-count assertions remain
        print(f"[check] new structure input={variant['input']} head={JF.variant_head(variant)} mask_set={JF.variant_mask_set(variant)}: state_dict comparison with the original checkpoint skipped", flush=True)
    elif repro_checks:
        raise SystemExit('the state_dict comparison with the original ActionDis checkpoint (--input rot6d --head orig) '
                         'is not part of the release; pass --no-repro-checks')
    return net


# -- 3. loss --
class Stage1Lit(pl.LightningModule):
    def __init__(self, net, lr, wd, lam_smooth, lam_sparse_p, lam_sparse_t, erase=None, erase_seed=0, arm_weight=False, lam_dir=0.0):
        super().__init__()
        self.net, self.lr, self.wd = net, lr, wd
        self.arm_weight, self.lam_dir = arm_weight, float(lam_dir)   # control arms (aux_arms.py); off by default = baseline
        self.lam = (lam_smooth, lam_sparse_p, lam_sparse_t)
        self.erase = erase
        # a separate CPU random stream: erase sampling does not touch the global RNG, so the random stream of the control arm (erase=None) is unchanged value by value
        self.egen = torch.Generator().manual_seed(int(erase_seed) + 20260922) if erase else None

    def _one(self, x, tm, act, y, prefix, suffix, w=None, rev=None):
        out = self.net(x, act, tm)
        cfg = self.net.cfg
        if w is None:
            cls = F.binary_cross_entropy_with_logits(out['pooled_logits'], y.float(),
                                                     pos_weight=torch.tensor(float(cfg.pos_weight), device=y.device))
        else:
            cls = ARM.weighted_cls(out['pooled_logits'], y, w, cfg.pos_weight)
        sm = AJ.temporal_smoothness_loss_masked(out['probs_map'], time_mask=tm, beta=cfg.smooth_l1_beta)
        sp = AJ.part_sparsity_loss_masked(out['probs_map'], time_mask=tm)
        st = AJ.time_sparsity_loss_masked(out['probs_map'], time_mask=tm)
        total = cls + self.lam[0] * sm + self.lam[1] * sp + self.lam[2] * st
        kw = dict(on_epoch=True, sync_dist=True, batch_size=x.shape[0])
        for k, v in [('loss_cls', cls), ('loss_smoothT', sm), ('loss_sparseP', sp), ('loss_sparseT', st)]:
            self.log(f'{prefix}/{k}{suffix}', v.detach(), **kw)
        if rev is not None:
            ld, n_el, frac = ARM.direction_loss(self.net, out['logits_map'], act, y, rev, tm)
            total = total + self.lam_dir * ld
            self.log(f'{prefix}/loss_dir{suffix}', ld.detach(), **kw)
            self.log(f'{prefix}/dir_rev_frac{suffix}', float(frac), **kw)
        return total

    def _step(self, batch, prefix):
        x, tm, act, y = batch[:4]
        arms = len(batch) > 4 and prefix == 'train'        # control arms act on the training set only; val/loss is the same quantity as in the baseline
        w = batch[4] if arms and self.arm_weight else None
        rev = batch[5] if arms and self.lam_dir > 0 else None
        total = self._one(x, tm, act, y, prefix, '', w, rev)
        kw = dict(on_epoch=True, sync_dist=True, batch_size=x.shape[0])
        # erase on the training set only: the validation set stays clean, so the val/loss used for early stopping is the same quantity as in the control arm
        if self.erase is not None and prefix == 'train':
            tmb = tm.bool()
            em = JF.sample_erase_mask(tmb.detach().cpu(), self.erase, self.egen).to(tmb.device)
            tm_e = tmb & ~em
            tot_e = self._one(x, tm_e, act, y, prefix, '_erase', w, rev)
            lam_e = float(self.erase['lam'])
            total = (total + lam_e * tot_e) / (1.0 + lam_e)   # normalisation: same gradient scale as the baseline
            self.log(f'{prefix}/erase_frac',
                     (em & tmb).sum().float() / tmb.sum().float().clamp_min(1.0), **kw)
        self.log(f'{prefix}/loss', total, prog_bar=True, **kw)
        return total

    def training_step(self, b, i): return self._step(b, 'train')
    def validation_step(self, b, i): return self._step(b, 'val')
    def configure_optimizers(self):
        return torch.optim.Adam(self.net.parameters(), lr=self.lr, weight_decay=self.wd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--batch-size', type=int, default=256)
    ap.add_argument('--lr', type=float, default=3e-4)
    ap.add_argument('--weight-decay', type=float, default=1e-4)
    ap.add_argument('--patience', type=int, default=15)
    ap.add_argument('--max-epochs', type=int, default=1000)
    ap.add_argument('--num-workers', type=int, default=4)
    ap.add_argument('--lam-smooth', type=float, default=0.20)
    ap.add_argument('--lam-sparse-p', type=float, default=0.0)
    ap.add_argument('--lam-sparse-t', type=float, default=0.0)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--smoke', action='store_true', help='CPU smoke test: few samples, 2 batches per stage, 2 epochs')
    ap.add_argument('--smoke-names', type=int, default=150, help='in the smoke test only the first N sample names of each split')
    ap.add_argument('--no-repro-checks', action='store_true')
    ap.add_argument('--action-dic', default=None, help='pkl with the MIL positive / negative bags; not given = the original HumanML3D/action_dic.pkl')
    ap.add_argument('--init-ckpt', default=None, help='initialise from an existing stage-1 whole model (its consolidated stage-1 checkpoint); the rest of the recipe is unchanged')
    ap.add_argument('--init-remap', default=None, help='for a changed head set: initialise by head name, split heads copied from the original verb, new heads random; exclusive with --init-ckpt')
    ap.add_argument('--resume-ckpt', default=None, help='resume from the Lightning last.ckpt of this run (continue after a time-limit cut until normal early stopping; restores optimiser / epoch / early-stopping and best-value state). The other arguments must equal the original command')
    ap.add_argument('--checks-only', action='store_true', help='only the data and model reproduction assertions, no training')
    ap.add_argument('--input', default='rot6d', choices=JF.INPUTS, help='input variant: vel_rot6d = per joint [vel, rot6d]')
    ap.add_argument('--part-override', nargs='*', default=[], help='part-mask override, e.g. look=spine or look=spine+root')
    ap.add_argument('--mirror', default=JF.DEFAULT_TRAIN_MIRROR, choices=JF.MIRRORS,
                    help='mirror convention: data = consistent with the dataset (default); orig = the original formula (shown to be wrong, only for reproducing old results)')
    ap.add_argument('--head', default='orig', choices=JF.HEADS, help='fuse = cross-part fusion inside the head; requires --topk time')
    ap.add_argument('--mask-set', default=None,
                    help=f'{tuple(JF.MASK_SETS)}; default frozen. g141 = root added to the leg / spine verbs; g141v3 = the v3 head set')
    ap.add_argument('--topk', default='orig', choices=JF.TOPK_MODES,
                    help='ablation: MIL top-k convention. orig = original; active = ratio over active cells; active_nocap = additionally without topk_max. Default unchanged')
    ap.add_argument('--erase', action='store_true', help='randomly erase contiguous time blocks during training (Hide-and-Seek); training set only')
    ap.add_argument('--erase-ratio-lo', type=float, default=0.15)
    ap.add_argument('--erase-ratio-hi', type=float, default=0.30)
    ap.add_argument('--erase-min-block', type=int, default=JF.ERASE_MIN_BLOCK, help='minimum frames per block (default 40 > receptive field 37)')
    ap.add_argument('--erase-max-blocks', type=int, default=JF.ERASE_MAX_BLOCKS)
    ap.add_argument('--erase-lam', type=float, default=JF.ERASE_LAM, help='L=(L_clean+lam*L_erase)/(1+lam)')
    ap.add_argument('--arm-weight', action='store_true', help='control arm: weight positives by annotation consistency k/n (normalised to mean 1 per head; training set only)')
    ap.add_argument('--arm-dir-lam', type=float, default=0.0, help='control arm: weight lambda of the direction auxiliary supervision (0 = off; aux_arms.py)')
    ap.add_argument('--topk-ratio', type=float, default=None,
                    help='ablation: override topk_ratio=0.1 of dis.yaml; only with --topk active_nocap. Not overridden by default')
    add_dataset_arg(ap)
    a = ap.parse_args()
    dcfg = setup_dataset(a)
    if a.mask_set is None:
        a.mask_set = JF.mask_set_for_file(DC.artifact('mask_file')) if a.dataset_cfg is not None else 'frozen'
    JF.mask_path(a.mask_set)
    norm_path = DC.artifact('norm') if (a.dataset_cfg is not None and a.input == 'r141') else None

    run = from_launch(a.run_dir); (run / 'stage1').mkdir(parents=True, exist_ok=True)
    pl.seed_everything(a.seed, workers=True)
    torch.set_float32_matmul_precision('high')
    cfg = get_config(str(DIS_CFG))
    repro = not (a.smoke or a.no_repro_checks)

    t0 = time.time()
    maxn = a.smoke_names if a.smoke else 0
    erase = JF.make_erase(a.erase_ratio_lo, a.erase_ratio_hi, a.erase_min_block,
                          a.erase_max_blocks, a.erase_lam) if a.erase else None
    variant = JF.make_variant(input=a.input, part_override=JF.parse_part_override(a.part_override),
                              mirror=a.mirror, topk=a.topk, topk_ratio=a.topk_ratio, erase=erase,
                              head=a.head, mask_set=a.mask_set, r141_norm_path=norm_path)
    tr = build_motion_dict_no_h5(None, 'train', maxn, a.input); va = build_motion_dict_no_h5(None, 'val', maxn, a.input)
    print(f'[data] train {len(tr)}  val {len(va)}  input={a.input} ({time.time()-t0:.0f}s)', flush=True)
    net = build_net(cfg, repro, variant)
    if a.init_ckpt and a.init_remap:
        raise SystemExit('give only one of --init-ckpt and --init-remap')
    init_src = init_from(net, variant, a.init_ckpt) if a.init_ckpt else None
    init_remap = init_from_remap(net, variant, a.init_remap) if a.init_remap else None
    init_src = init_src or (init_remap and init_remap['ckpt'])
    print(f'[init] {init_src or "random (original recipe)"}', flush=True)
    print(f"[convention] MIL top-k variant={JF.variant_topk(variant)} ratio={JF.variant_topk_ratio(variant)}, "
          f"installed={JF.installed_topk()} ratio={JF.installed_topk_ratio()} (None=cfg {cfg.topk_ratio})", flush=True)
    print(f"[convention] random time erasing={erase or 'none'} (training set only; the validation set stays clean)", flush=True)
    actdic, actdic_path, actdic_sha, negex_sha = setup_action_dic(a.action_dic)
    arms_meta = install_arms(a, actdic_path, list(net.heads.keys()))
    if a.action_dic is not None and repro:
        print('[check] action_dic replaced: positive counts no longer equal the original log; walk_pos / stage1_pairs assertions skipped, only train / val motion counts checked', flush=True)
    allowed = set(net.heads.keys())
    tr_ds = O.ActJudgeDataset(allowed_verbs=allowed, data_dic=tr, act_dic=actdic)
    if repro:
        exp = {k: (tuple(v) if isinstance(v, list) else v) for k, v in (dcfg.get('expect') or {}).items()}
        if DC.is_default(dcfg) and exp != EXPECT:
            raise RuntimeError(f'expect {exp} of the humanml3d configuration differs from the script constant EXPECT {EXPECT}')
        checks = {'train': len(tr), 'val': len(va), 'stage1_pairs': len(tr_ds)}
        if 'walk_pos' in exp:
            checks['walk_pos'] = (sum(1 for m in set(actdic['walk']) if m in tr), sum(1 for m in set(actdic['walk']) if m in va))
        bad = {k: (checks.get(k), exp[k]) for k in exp if checks.get(k) != exp[k] and (a.action_dic is None or k in ('train', 'val'))}
        if bad:
            raise RuntimeError(f'data differ from the original training log (measured, expected): {bad}')
        print(f'[check] data counts equal the original log: {checks}', flush=True)

    if a.checks_only:
        print('[checks-only] all reproduction assertions passed, no training', flush=True)
        return
    # reuse the original DataModule: replace its build_motion_dict with the version without h5 (module globals are looked up at call time)
    O.build_motion_dict = lambda opt, split: tr if split == 'train' else va
    O.load_action_dict = lambda *_a, **_k: actdic      # the DataModule calls load_action_dict again internally: substitute this one
    dm = O.GlobalActDataModule(None, O.make_stage_opt(a.batch_size, a.max_epochs, a.lr, str(run / 'stage1'),
                                                      a.num_workers, a.patience, a.weight_decay), allowed_verbs=allowed)
    if dm.act_dic is not actdic:
        raise RuntimeError('the action_dic used by the DataModule is not the one given for this run')
    lit = Stage1Lit(net, a.lr, a.weight_decay, a.lam_smooth, a.lam_sparse_p, a.lam_sparse_t,
                    erase=erase, erase_seed=a.seed, arm_weight=a.arm_weight, lam_dir=a.arm_dir_lam)
    trainer, best_cb = O.build_trainer(str(run / 'stage1'), a.max_epochs if not a.smoke else 2, a.patience)
    if a.smoke:
        trainer.limit_train_batches = 2; trainer.limit_val_batches = 2

    meta = {'argv': sys.argv, 'started': time.strftime('%Y-%m-%dT%H:%M:%S'), 'host': os.uname().nodename,
            'cuda': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            'sha16': {'actdis.py': sha16(O.__file__),
                      'stage1.py': sha16(__file__), 'verb_gpmask_frozen.json': sha16(FROZEN),
                      'action_judge.py': sha16(Path(AJ.__file__)), 'action_dic': actdic_sha,
                      'dis.yaml': sha16(DIS_CFG),
                      'factory.py': sha16(JF.__file__), 'mask_file': sha16(JF.mask_path(JF.variant_mask_set(variant))),
                      **({'feat141_judge_norm.npz': sha16(JF.variant_norm_path(variant)), 'feat141.py': sha16(Path(JF.__file__).with_name('feat141.py'))}
                         if variant['input'] == 'r141' else {})},
            **({'dataset_cfg': {'path': dcfg['_path'], 'sha16': dcfg['_sha256'][:16], 'name': dcfg['name'], 'mirror': dcfg['mirror']}}
               if a.dataset_cfg is not None else {}),
            'lambdas': {'smooth': a.lam_smooth, 'sparse_p': a.lam_sparse_p, 'sparse_t': a.lam_sparse_t},
            'variant': {'input': variant['input'], 'mirror': variant['mirror'],
                        'topk': JF.variant_topk(variant), 'topk_ratio': JF.variant_topk_ratio(variant),
                        'erase': JF.variant_erase(variant), 'head': JF.variant_head(variant),
                        'mask_set': JF.variant_mask_set(variant),
                        'part_override': variant['part_override']},
            'action_dic_path': actdic_path, 'neg_exclude_sha16': negex_sha, 'init_ckpt': init_src, 'init_remap': init_remap, 'arms': arms_meta,
            'n_train': len(tr), 'n_val': len(va), 'n_pairs': len(tr_ds), 'batch_size': a.batch_size, 'seed': a.seed,
            'expected_steps_per_epoch': math.ceil(len(tr_ds) / a.batch_size)}
    if a.resume_ckpt:
        rk = from_launch(a.resume_ckpt)
        if rk.parent != (run / 'stage1').resolve() or not rk.exists():
            raise SystemExit(f'--resume-ckpt must be an existing ckpt under stage1/ of this run: {rk}')
        prev = run / 'stage1' / 'run_meta.json'
        k = 1
        while (run / 'stage1' / f'run_meta_part{k}.json').exists():
            k += 1
        if prev.exists():
            prev.rename(run / 'stage1' / f'run_meta_part{k}.json')   # keep the record of the previous segment, no overwrite
        meta['resumed_from'] = str(rk); meta['resume_part'] = k + 1
    (run / 'stage1' / 'run_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"[start] expected {meta['expected_steps_per_epoch']} steps per epoch" + (f"; resuming from {a.resume_ckpt}" if a.resume_ckpt else ''), flush=True)
    trainer.fit(lit, datamodule=dm, ckpt_path=str(from_launch(a.resume_ckpt)) if a.resume_ckpt else None)
    meta['best'] = best_cb.best_model_path; meta['best_score'] = float(best_cb.best_model_score) if best_cb.best_model_score is not None else None
    meta['finished'] = time.strftime('%Y-%m-%dT%H:%M:%S'); meta['epochs_run'] = trainer.current_epoch
    if best_cb.best_model_path:
        # also save the stage-1 result with judge_variant, so stage 2 can load it strictly by variant
        best_sd = torch.load(best_cb.best_model_path, map_location='cpu', weights_only=False)['state_dict']
        net_cpu = build_net(cfg, False, variant)
        JF.load_state_strict(net_cpu, best_sd, variant)
        JF.save_consolidated(run / 'stage1' / 'stage1_consolidated.ckpt', net_cpu, variant, [],
                             lambdas=meta['lambdas'], source=str(best_cb.best_model_path))
        meta['stage1_consolidated'] = str(run / 'stage1' / 'stage1_consolidated.ckpt')
    (run / 'stage1' / 'run_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"[done] best={meta['best']} val/loss={meta['best_score']}", flush=True)


if __name__ == '__main__':
    main()
