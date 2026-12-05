"""Judge model factory, shared by training, head consolidation and scoring.

Why it exists: rebuilding the same checkpoint in different places "with whatever verb2parts is current there" made
the conventions drift. Training, consolidation and scoring all go through this module, and the model structure and
masks are determined only by the `judge_variant` stored in the checkpoint.

Switches (all off by default = the original judge):
  input          'rot6d' (original, rot6d only) | 'vel_rot6d' (per joint [vel(3), rot6d(6)])
                 | 'r141' (141D representation; the data side must pack with prepare_motion / pack141)
  head           'orig' (one logit per part) | 'fuse' (fusion across the active parts inside the head -> one
                 per-frame verb logit)
  mask_set       'frozen' (verb_gpmask_frozen.json) | 'g141' (verb_gpmask_141.json: root added to leg/spine verbs)
                 | 'g141v3' (verb_gpmask_141_v3.json)
  part_override  {verb: part combination}, e.g. {'look': 'spine'}; part groups spine / hands / legs / root, joined by +
  mirror         'orig' (the original _mirror_rot6d) | 'data' (the convention that matches the dataset's mirrored
                 samples value for value; the original formula had the signs of the 4th and 5th components flipped)
  topk           'orig' (original MIL convention) | 'active' (ratio over active cells) | 'active_nocap' (also without
                 topk_max) | 'time' (along time only, for the fused head)
  topk_ratio     None (cfg.topk_ratio, dis.yaml = 0.1) | a float in (0,1]; only with topk='active_nocap'
"""
import hashlib
import json
from collections import OrderedDict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

import eventgeter.judge.action_judge as AJ

from eventgeter import paths as _paths
WS = Path(__file__).resolve().parent
FROZEN = WS / 'configs/verb_gpmask_frozen.json'
MASK_SETS = {'frozen': FROZEN, 'g141': WS / 'configs/verb_gpmask_141.json',
             'g141v3': WS / 'configs/verb_gpmask_141_v3.json'}   # v3: posture entry/maintenance split heads + added heads
PART_GROUPS = {'spine': [0], 'hands': [1, 2], 'legs': [3, 4], 'root': [5]}
PART_TYPE = [0, 1, 1, 2, 2, 3]
INPUTS = ('rot6d', 'vel_rot6d', 'r141')
HEADS = ('orig', 'fuse')
MIRRORS = ('orig', 'data')
# Per-component signs of the left-to-right rot6d mirror (6 values in motion16 storage order).
# ORIG is value-for-value equivalent to the original RawMotionPartEncoder._mirror_rot6d.
# DATA matches the dataset's mirrored samples on 8 real mirror pairs (000005/M000005, ...) exactly (max residual
# 0.000); ORIG has a max residual of 2.0 on the same pairs. With DATA, the gap between mirrored-left-limb mean and
# right-limb mean drops from 1.82/1.99 (hands/legs) to 0.0008/0.0006.
MIRROR_SIGN_ROT6D = {'orig': (1., -1., -1., 1., -1., 1.), 'data': (1., -1., -1., -1., 1., 1.)}


MASK_FILE_PREFIX = 'file:'   # mask_set = 'file:<absolute path>': the mask table built for another dataset


# ───────────────────────── masks ─────────────────────────
def mask_path(mask_set):
    """Mask set name -> file. Registered names come from MASK_SETS; 'file:<path>' is taken as is (absolute, must exist)."""
    if mask_set in MASK_SETS:
        return MASK_SETS[mask_set]
    if isinstance(mask_set, str) and mask_set.startswith(MASK_FILE_PREFIX):
        p = Path(mask_set[len(MASK_FILE_PREFIX):])
        if not p.is_absolute() or not p.exists():
            raise ValueError(f'the mask file must be an existing absolute path: {p}')
        return p
    raise ValueError(f'mask_set must be one of {tuple(MASK_SETS)} or {MASK_FILE_PREFIX}<absolute path>, got {mask_set!r}')


def mask_set_for_file(path):
    """Mask file -> mask set name: the registered name when the file is a registered one (the HumanML3D variants keep
    exactly their keys), otherwise 'file:<absolute path>'."""
    p = Path(path).resolve()
    for k, q in MASK_SETS.items():
        if Path(q).resolve() == p:
            return k
    return MASK_FILE_PREFIX + str(p)


def load_frozen_masks(mask_set='frozen'):
    return OrderedDict((v, list(g)) for v, g in json.load(open(mask_path(mask_set)))['gpmask'].items())


def parse_part_override(items):
    """['look=spine', 'look2=spine+root'] -> {'look': [1,0,0,0,0,0], ...}; unknown part groups or empty combinations raise."""
    out = {}
    for it in items or []:
        if '=' not in it:
            raise ValueError(f'a part override must be written verb=combination, got {it!r}')
        verb, combo = it.split('=', 1)
        g = [0] * 6
        for part in combo.split('+'):
            if part not in PART_GROUPS:
                raise ValueError(f'unknown part group {part!r} (available: {list(PART_GROUPS)})')
            for i in PART_GROUPS[part]:
                g[i] = 1
        out[verb.strip()] = g
    return out


def masks_for(part_override=None, mask_set='frozen'):
    masks = load_frozen_masks(mask_set)
    for v, g in (part_override or {}).items():
        if v not in masks:
            raise KeyError(f'overridden verb {v!r} has no head')
        masks[v] = list(g)
    return masks


def _verb2parts(masks):
    v2p = {}
    for v, g in masks.items():
        if g[1] != g[2] or g[3] != g[4]:
            raise ValueError(f'the mask of {v} is left/right asymmetric and cannot be turned back into verb2parts: {g}')
        v2p[v] = [g[0], g[1], g[3], g[5], 0]
    return v2p


def apply_masks(net, masks):
    """Write the mask into all five fields of every head (gpmask / K / selected_part_ids / selected_types / type_to_kidx)."""
    for v, h in net.heads.items():
        g = masks[v]
        ids = [i for i, x in enumerate(g) if x]
        if not ids:
            raise ValueError(f'the mask of {v} is empty')
        if not getattr(h, 'share_lr_head', True) and len(ids) != h.K:
            raise RuntimeError(f'{v}: the convolution shape of a non-shared head depends on K; the mask cannot change')
        h.gpmask.data = torch.tensor([bool(x) for x in g], dtype=torch.bool, device=h.gpmask.device)
        h.K = len(ids)
        h.selected_part_ids = ids
        h.selected_types = [PART_TYPE[i] for i in ids]
        h.type_to_kidx = [[k for k, t in enumerate(h.selected_types) if t == ty] for ty in range(4)]


def check_masks(net, masks):
    bad = []
    for v, h in net.heads.items():
        g = [bool(x) for x in masks[v]]
        ids = [i for i, x in enumerate(g) if x]
        types = [PART_TYPE[i] for i in ids]
        want_kidx = [[k for k, t in enumerate(types) if t == ty] for ty in range(4)]
        if ([bool(x) for x in h.gpmask.tolist()] != g or h.K != len(ids) or list(h.selected_part_ids) != ids
                or list(h.selected_types) != types or [list(x) for x in h.type_to_kidx] != want_kidx):
            bad.append(v)
    if bad:
        raise RuntimeError(f'the five mask fields of {len(bad)} heads differ from the expected ones: {bad[:8]}')


# ───────────────────────── input variants ─────────────────────────
class RawMotionPartEncoderMirror(AJ.RawMotionPartEncoder):
    """Original input (rot6d only) with a selectable mirror convention. With mirror='orig' it is value-for-value
    equivalent to the original implementation."""
    def __init__(self, out_dim: int, norm_dataset: str = 'human3d', mirror: str = 'orig'):
        super().__init__(out_dim, norm_dataset)
        if mirror not in MIRRORS:
            raise ValueError(f'mirror must be one of {MIRRORS}')
        self.mirror = mirror
        self.register_buffer('rot6d_mirror_sign', torch.tensor(MIRROR_SIGN_ROT6D[mirror]), persistent=False)

    def _mirror_rot6d(self, rot6d):
        return rot6d * self.rot6d_mirror_sign.to(device=rot6d.device, dtype=rot6d.dtype)


class RawMotionPartEncoderVel(AJ.RawMotionPartEncoder):
    """Per-joint features [vel(3), rot6d(6)] (the original uses rot6d(6) only).

    Channels: motion16 = [pos(3), vel(3), rot6d(6), ...]. When mirroring left limbs to the right-limb convention,
    rot6d uses the original R' = M R M; velocity is a spatial vector, so v' = M v with M = diag(-1, 1, 1).
    Measured on the real mirror pair 000005 / M000005: max difference between the original left-hand velocity and
    the mirrored right-hand velocity is 0.0898 without flipping and 0.0019 with x negated.
    Positions are not used: absolute positions would introduce a translation dependence.
    """
    PER_JOINT = 9

    def __init__(self, out_dim: int, norm_dataset: str = 'human3d', mirror: str = 'orig'):
        super().__init__(out_dim, norm_dataset)
        if mirror not in MIRRORS:
            raise ValueError(f'mirror must be one of {MIRRORS}')
        self.mirror = mirror
        self.register_buffer('rot6d_mirror_sign', torch.tensor(MIRROR_SIGN_ROT6D[mirror]), persistent=False)
        d = self.PER_JOINT
        self.trunk_proj = nn.Linear(len(self.trunk_ids) * d, out_dim)
        self.hand_proj = nn.Linear(len(self.lhand_ids) * d, out_dim)
        self.leg_proj = nn.Linear(len(self.lleg_ids) * d, out_dim)
        self.root_proj = nn.Linear(len(self.root_ids) * d, out_dim)

    def _mirror_rot6d(self, rot6d):
        return rot6d * self.rot6d_mirror_sign.to(device=rot6d.device, dtype=rot6d.dtype)

    def _mirror_vel(self, v):
        return v * torch.tensor([-1.0, 1.0, 1.0], dtype=v.dtype, device=v.device)

    def joint_features(self, x):
        """Return (trunk, lhand, rhand, lleg, rleg, root), each [B,T,n_joint,9], left limbs mirrored. Used directly by tests."""
        if x.dim() != 4 or x.shape[2] < 22 or x.shape[3] < 12:
            raise ValueError(f'expected (B,T,>=22,>=12), got {tuple(x.shape)}')
        x = x[:, :, :22, :12]
        mean = self.normalizer.motion_mean.to(device=x.device, dtype=x.dtype)
        std = self.normalizer.motion_std.to(device=x.device, dtype=x.dtype).clamp_min(1e-8)
        if mean.shape[-1] != x.shape[-1]:
            mean, std = mean[:, : x.shape[-1]], std[:, : x.shape[-1]]
        x = (x - mean) / std
        vel, rot = x[..., 3:6], x[..., 6:12]
        cat = lambda ids: torch.cat([vel[:, :, ids], rot[:, :, ids]], dim=-1)
        mir = lambda ids: torch.cat([self._mirror_vel(vel[:, :, ids]), self._mirror_rot6d(rot[:, :, ids])], dim=-1)
        return (cat(self.trunk_ids), mir(self.lhand_ids), cat(self.rhand_ids),
                mir(self.lleg_ids), cat(self.rleg_ids), cat(self.root_ids))

    def forward(self, x):
        tr, lh, rh, ll, rl, ro = self.joint_features(x)
        B, T = tr.shape[:2]
        f = lambda t: t.reshape(B, T, -1)
        parts = [self.trunk_proj(f(tr)), self.hand_proj(f(lh)), self.hand_proj(f(rh)),
                 self.leg_proj(f(ll)), self.leg_proj(f(rl)), self.root_proj(f(ro))]
        return torch.stack(parts, dim=2)


# ───────────────────────── input variant r141 ─────────────────────────
# Data side: every motion16 sequence is converted to 141D as a whole (feat141.motion16_to_141d, which calls the
# shared repr141 implementation), then pack141 packs it into [T,22,12] (264 cells: the first 141 hold the features,
# cell 141 holds the marker PACK_MAGIC, the rest are 0). The original dataset code `motion[:, :22, :12]`, padding and
# collation therefore stay unchanged, and padded frames are all-zero rows. unpack141 checks the marker frame by
# frame: if unpacked motion16 is fed in, cell 141 (a rot6d component of joint 11) is essentially never exactly
# 141.0 or 0, so it raises immediately.
# Part channels: joint ids as in RawMotionPartEncoder.*_ids; the body 6D of joint j is at [(j-1)*6, (j-1)*6+6);
# root = [126:141].
# Mirroring: left limbs are multiplied by the 6D sign *before* normalisation (the data convention, equal to
# feat141.MIRROR_SIGN_6D) and then normalised with statistics pooled over both sides, so the shared projections see
# the same affine transform on both sides (normalising first and mirroring afterwards is only equivalent when the
# mean happens to be left/right symmetric).
PACK_SLOT, PACK_MAGIC, PACK_CELLS = 141, 141.0, 22 * 12
R141_JOINTS = {'spine': [3, 6, 9, 12, 15], 'lhand': [14, 17, 19, 21], 'rhand': [13, 16, 18, 20],
               'lleg': [2, 5, 8, 11], 'rleg': [1, 4, 7, 10]}
R141_ROOT = list(range(126, 141))
R141_NORM = _paths.asset_dir('extraction') / 'feat141_judge_norm.npz'
R141_NORM_KEYS = ('spine', 'hand', 'leg', 'root')
R141_EPS = 1e-4            # lower bound on std, as in the 141D normalisation builder; clipped channels are listed in the manifest


def r141_channels(part):
    if part == 'root':
        return list(R141_ROOT)
    return [c for j in R141_JOINTS[part] for c in range((j - 1) * 6, (j - 1) * 6 + 6)]


def pack141(f):
    """[T,141] -> float32 tensor [T,22,12]."""
    f = np.asarray(f, dtype=np.float32)
    if f.ndim != 2 or f.shape[1] != 141:
        raise ValueError(f'expected (T,141), got {f.shape}')
    buf = np.zeros((f.shape[0], PACK_CELLS), dtype=np.float32)
    buf[:, :141] = f
    buf[:, PACK_SLOT] = PACK_MAGIC
    return torch.from_numpy(buf.reshape(f.shape[0], 22, 12))


def unpack141(x):
    """[...,22,12] -> [...,141]; the marker cell may only be PACK_MAGIC (valid frame) or 0 (padding, whole row 0); all other cells must be 0."""
    if x.shape[-2:] != (22, 12):
        raise ValueError(f'r141 input must be (...,22,12) packed by pack141, got {tuple(x.shape)}')
    flat = x.reshape(*x.shape[:-2], PACK_CELLS)
    mk = flat[..., PACK_SLOT]
    valid, pad = mk == PACK_MAGIC, mk == 0
    if not bool((valid | pad).all()):
        raise ValueError('the marker cell of the r141 input is neither PACK_MAGIC nor 0: this is most likely unpacked motion16 (prepare_motion not called on the data side)')
    if bool((flat[..., PACK_SLOT + 1:] != 0).any()):
        raise ValueError('the r141 input is non-zero after cell 142: not produced by pack141')
    if bool((flat[..., :PACK_SLOT][pad] != 0).any()):
        raise ValueError('the r141 input has frames marked as padding with non-zero features')
    return flat[..., :PACK_SLOT]


def prepare_motion(m16, input):
    """The single data-side entry: np [T,>=22,>=12] motion16 -> the float32 tensor this input variant expects
    (rot6d/vel_rot6d: [T,22,C] as is; r141: pack141)."""
    m16 = np.asarray(m16)
    if input == 'r141':
        from eventgeter.judge import feat141  # lazy import: only r141 needs the 141D representation
        return pack141(feat141.motion16_to_141d(m16))
    if input not in INPUTS:
        raise ValueError(f'input must be one of {INPUTS}, got {input!r}')
    return torch.from_numpy(m16).float()[:, :22].clone()


def r141_canon_parts(f, sign):
    """[...,141] -> (spine [...,30], hands [...,2,24], legs [...,2,24], root [...,15]); index [0] of hands/legs is the
    left limb (already mirrored to the right-limb convention). The encoder and the normalisation builder share this
    one function (statistics and forward pass must use the same convention)."""
    def limb(name, mirror):
        t = f[..., r141_channels(name)]
        if mirror:
            t = (t.reshape(*t.shape[:-1], 4, 6) * sign).reshape(t.shape)
        return t
    hands = torch.stack([limb('lhand', True), limb('rhand', False)], dim=-2)
    legs = torch.stack([limb('lleg', True), limb('rleg', False)], dim=-2)
    return f[..., r141_channels('spine')], hands, legs, f[..., R141_ROOT]


def load_r141_norm(path=R141_NORM):
    z = np.load(path)
    out = {}
    for k in R141_NORM_KEYS:
        m, s = z[f'{k}_mean'].astype(np.float32), z[f'{k}_std'].astype(np.float32)
        if m.shape != s.shape or not np.all(np.isfinite(m)) or not np.all(s >= R141_EPS):
            raise ValueError(f'invalid {k} statistics in {path}')
        out[k] = (m, s)
    return out, hashlib.sha256(Path(path).read_bytes()).hexdigest()


class RawMotionPartEncoder141(nn.Module):
    """Part encoder for r141 input: spine 30 / hand 24 / leg 24 / root 15 -> out_dim; left/right hands and legs share
    their projections (left limbs mirrored first). The normalisation statistics are persistent buffers (saved with
    the checkpoint), read from R141_NORM at construction; their sha must match the one recorded in the variant."""

    def __init__(self, out_dim, norm):
        super().__init__()
        self.register_buffer('mirror_sign', torch.tensor(MIRROR_SIGN_ROT6D['data']), persistent=False)
        for k in R141_NORM_KEYS:
            m, s = norm[k]
            self.register_buffer(f'{k}_mean', torch.from_numpy(m))
            self.register_buffer(f'{k}_std', torch.from_numpy(s))
        self.trunk_proj = nn.Linear(30, out_dim)
        self.hand_proj = nn.Linear(24, out_dim)
        self.leg_proj = nn.Linear(24, out_dim)
        self.root_proj = nn.Linear(15, out_dim)

    def forward(self, x):
        if x.dim() != 4:
            raise ValueError(f'expected (B,T,22,12), got {tuple(x.shape)}')
        f = unpack141(x)
        sp, hd, lg, ro = r141_canon_parts(f, self.mirror_sign.to(device=f.device, dtype=f.dtype))
        nz = lambda t, k: (t - getattr(self, f'{k}_mean')) / getattr(self, f'{k}_std')
        sp, hd, lg, ro = nz(sp, 'spine'), nz(hd, 'hand'), nz(lg, 'leg'), nz(ro, 'root')
        parts = [self.trunk_proj(sp), self.hand_proj(hd[..., 0, :]), self.hand_proj(hd[..., 1, :]),
                 self.leg_proj(lg[..., 0, :]), self.leg_proj(lg[..., 1, :]), self.root_proj(ro)]
        return torch.stack(parts, dim=2)                     # (B,T,6,D), same part order as the original encoder


# ───────────────────────── fused head ─────────────────────────
# 1) every active part: the type-shared temporal convolutions of the original head (temporal_by_type, 128->128,
#    k=7; taken over from the original VerbHead with the same initialisation);
# 2) per frame, fusion across the verb's K active parts: learnable verb queries attend over the K part features
#    (plus part-type embeddings, LayerNorm) with multi-head attention -> MLP -> per-frame verb logit;
# 3) no auxiliary per-part outputs. The output stays [B,T,6]: active parts all carry the same verb logit and inactive
#    parts carry logit_fill, so downstream code (decoding takes the max over parts) is unchanged; MIL must use
#    topk='time' (top-k along time only), which make_variant enforces.
# Left/right hands and legs share a type and an embedding, so the fusion is invariant to swapping left and right
# (left limbs are already mirrored to the right-limb convention).
FUSE_ATTN_HEADS = 4


class FuseVerbHead(nn.Module):
    def __init__(self, base, hidden_dim, n_heads=FUSE_ATTN_HEADS):
        super().__init__()
        if not isinstance(base, AJ.VerbHead) or not base.share_lr_head:
            raise TypeError('FuseVerbHead can only be built from an AJ.VerbHead with share_lr_head=True')
        self.act, self.P_full, self.logit_fill, self.share_lr_head = base.act, base.P_full, base.logit_fill, True
        self.register_buffer('gpmask', base.gpmask.detach().clone())
        self.K = base.K
        self.selected_part_ids = list(base.selected_part_ids)
        self.selected_types = list(base.selected_types)
        self.type_to_kidx = [list(x) for x in base.type_to_kidx]
        self.temporal_by_type = base.temporal_by_type
        if hidden_dim % n_heads:
            raise ValueError(f'hidden_dim {hidden_dim} is not divisible by the number of attention heads {n_heads}')
        self.n_heads = n_heads
        self.type_emb = nn.Parameter(torch.randn(4, hidden_dim) * 0.02)
        # one learnable query per attention head (with a single query, W_q·q is equivalent to learning q directly)
        self.query = nn.Parameter(torch.randn(n_heads, hidden_dim // n_heads) * 0.02)
        self.tok_norm = nn.LayerNorm(hidden_dim)
        self.k_proj = nn.Linear(hidden_dim, hidden_dim)
        self.v_proj = nn.Linear(hidden_dim, hidden_dim)
        self.o_proj = nn.Linear(hidden_dim, hidden_dim)
        self.mlp = nn.Sequential(nn.LayerNorm(hidden_dim), nn.Linear(hidden_dim, hidden_dim), nn.GELU(), nn.Linear(hidden_dim, 1))

    def part_tokens(self, feat):
        """[B,T,6,H] -> temporal-conv features of the active parts + type embeddings [B,T,K,H] (before LayerNorm)."""
        B, T, P, H = feat.shape
        if P != self.P_full:
            raise ValueError(f'expected P={self.P_full}, got {P}')
        x = feat[:, :, self.gpmask, :]
        K = x.shape[2]
        if K != self.K:
            raise RuntimeError(f'{self.act}: gpmask selects {K} parts but K={self.K}')
        z = x.permute(0, 2, 3, 1)                            # (B,K,H,T)
        out = feat.new_empty((B, K, H, T))
        for type_id in range(4):
            idxs = self.type_to_kidx[type_id]
            if idxs:
                out[:, idxs] = self.temporal_by_type[type_id](z[:, idxs].reshape(B * len(idxs), H, T)).reshape(B, len(idxs), H, T)
        tok = out.permute(0, 3, 1, 2)                        # (B,T,K,H)
        return tok + self.type_emb[self.selected_types]

    def verb_logit(self, feat):
        """[B,T,6,H] -> per-frame verb logit [B,T]."""
        tok = self.part_tokens(feat)
        B, T, K, H = tok.shape
        nh, d = self.query.shape
        tok = self.tok_norm(tok)
        k = self.k_proj(tok).reshape(B, T, K, nh, d)
        v = self.v_proj(tok).reshape(B, T, K, nh, d)
        # attention written out explicitly instead of nn.MultiheadAttention / SDPA: with B·T as the batch dimension
        # this reaches ~150k x 4 heads, beyond the CUDA grid limit of some SDPA kernels ("invalid configuration argument")
        w = torch.softmax(torch.einsum('btkhd,hd->btkh', k, self.query) / d ** 0.5, dim=2)
        h = self.o_proj(torch.einsum('btkh,btkhd->bthd', w, v).reshape(B, T, H))
        return self.mlp(h).squeeze(-1)

    def forward(self, feat):
        B, T = feat.shape[:2]
        lg = self.verb_logit(feat)
        full = feat.new_full((B, T, self.P_full), self.logit_fill)
        full[:, :, self.gpmask] = lg.unsqueeze(-1).expand(B, T, self.K)
        return full


def make_head(cfg, verb, variant):
    """Build one new head (used when re-initialising heads in stage 2); the heads in build_judge are created by the
    original model and replaced by the same rule."""
    h = AJ.VerbHead(hidden_dim=cfg.hidden_dim, num_parts=cfg.num_parts, act=verb, head_kernel=cfg.kernel_size)
    return FuseVerbHead(h, cfg.hidden_dim) if variant_head(variant) == 'fuse' else h


# ───────────────────────── MIL top-k conventions ─────────────────────────
# Why: the original k = clamp(ceil(topk_ratio * len*P), topk_min, topk_max) uses P=6 **including inactive parts**,
# and topk_max=64 makes every sample with T >= 107 frames (98% of the pool) take 64 cells. The "fraction asked to
# light up" k/(len*P_active) therefore differs by a factor of 5.4 across verbs (look with 1 active part must light
# 32%, walk with 6 parts only 5.3%).
#   orig         original convention, **installs nothing** (restores the original function object; zero-risk default)
#   active       tp = len * P_active (ratio over active cells), still capped by topk_max
#   active_nocap also without topk_max -> the lit fraction is always topk_ratio
# topk_ratio overrides cfg.topk_ratio and is only allowed with active_nocap: orig restores the original function
# (the override would not apply), and active is still capped at topk_max=64 (a larger ratio only makes more samples
# hit the cap, so the ratio itself could not be measured).
# All modes enforce k <= number of active cells: otherwise the -1e4 fill value would enter the top-k and collapse the
# pooled logit (the original convention can also hit this when len and the number of active parts are very small).
#   time         along time only (for the fused head): all active parts carry the same value; one column of per-frame
#                logits is used with k = _compute_topk_k(len, cfg) = clamp(ceil(0.1·len), 8, 64) (the original
#                formula with frames instead of cells); asserts per sample that the active columns are identical,
#                otherwise it is not a fused head
TOPK_MODES = ('orig', 'active', 'active_nocap', 'time')
ALIVE_THR = -5e3                      # VerbHead fills inactive parts with logit_fill=-1e4
_ORIG_TOPK_POOL = AJ.mil_topk_pool_2d_masked   # captured at import, so install_topk('orig') restores the very object


def check_topk_ratio(mode, ratio):
    if ratio is None:
        return
    if mode != 'active_nocap':
        raise ValueError(f'topk_ratio is only allowed with topk=active_nocap (got topk={mode!r})')
    if not (isinstance(ratio, float) and 0.0 < ratio <= 1.0):
        raise ValueError(f'topk_ratio must be a float in (0,1], got {ratio!r}')


def topk_k(len_i, n_parts, n_active, cfg, mode, ratio=None):
    """Top-k of one sample from its valid frame count and number of active parts. Pure function, tested directly.
    ratio=None uses cfg.topk_ratio."""
    check_topk_ratio(mode, ratio)
    if mode not in TOPK_MODES:
        raise ValueError(f'topk must be one of {TOPK_MODES}, got {mode!r}')
    if n_active <= 0 or n_active > n_parts:
        raise ValueError(f'number of active parts {n_active} is not in 1..{n_parts}')
    if mode == 'time':
        return AJ._compute_topk_k(len_i, cfg)                # independent of the number of parts
    if mode == 'orig':
        return AJ._compute_topk_k(len_i * n_parts, cfg)      # the original formula verbatim (including its own min(tp,k))
    tp = len_i * n_active
    if mode == 'active':
        return AJ._compute_topk_k(tp, cfg)
    r = cfg.topk_ratio if ratio is None else ratio
    k = int(torch.ceil(torch.tensor(r * tp)).item())   # same float32 path as the original
    return min(tp, max(cfg.topk_min, k))


def active_parts(col):
    """Number of active parts from one sample's valid-frame logits [len,P].

    Inactive parts are logit_fill for the whole column and active parts never are; **this all-or-nothing property is
    asserted per column**. A column in between means either a numerical blow-up or a head mask that is not applied
    to the whole column; continuing silently would give a normal-looking wrong result.
    """
    alive = col > ALIVE_THR                     # [len,P]
    any_, all_ = alive.any(dim=0), alive.all(dim=0)
    if not bool(torch.equal(any_, all_)):
        bad = torch.nonzero(any_ != all_).flatten().tolist()
        raise ValueError(f'parts {bad} mix fill values and normal logits; active parts cannot be determined (threshold {ALIVE_THR})')
    n = int(any_.sum().item())
    if n <= 0:
        raise ValueError('the sample has no active part (gpmask all zero?)')
    return n


def make_topk_pool(mode, ratio=None):
    """Return a pooling function with the signature of mil_topk_pool_2d_masked (mode='orig' returns the original function)."""
    check_topk_ratio(mode, ratio)
    if mode == 'orig':
        return _ORIG_TOPK_POOL
    if mode not in TOPK_MODES:
        raise ValueError(f'topk must be one of {TOPK_MODES}, got {mode!r}')

    def pool(logits_tp, time_mask, cfg):
        if logits_tp.dim() != 3:
            raise ValueError(f'expected (B,T,P) logits, got {tuple(logits_tp.shape)}')
        if time_mask.dim() != 2 or time_mask.shape != logits_tp.shape[:2]:
            raise ValueError(f'time_mask must be (B,T)={tuple(logits_tp.shape[:2])}, got {tuple(time_mask.shape)}')
        B, T, P = logits_tp.shape
        pooled = logits_tp.new_empty((B,))
        for i in range(B):
            valid_t = time_mask[i].bool()
            len_i = int(valid_t.long().sum().item())
            if len_i <= 0:
                pooled[i] = 0.0                                  # as in the original: all-padding samples give no supervision
                continue
            col = logits_tp[i, valid_t, :]                       # [len_i,P], padding excluded
            na = active_parts(col)
            if mode == 'time':
                alive = col[0] > ALIVE_THR
                cols = col[:, alive]                             # [len_i,na]
                if not bool((cols == cols[:, :1]).all()):
                    raise ValueError('topk=time requires identical per-frame values across active parts (fused head); the columns differ')
                k_i = min(topk_k(len_i, P, na, cfg, mode, ratio), len_i)
                pooled[i] = torch.topk(cols[:, 0], k=k_i, dim=-1)[0].mean()
                continue
            k_i = min(topk_k(len_i, P, na, cfg, mode, ratio), len_i * na)
            topk_vals, _ = torch.topk(col.reshape(len_i * P), k=k_i, dim=-1)
            pooled[i] = topk_vals.mean()
        return pooled

    pool.topk_mode = mode
    pool.topk_ratio = ratio
    return pool


def install_topk(mode, ratio=None):
    """Replace the **module-global** mil_topk_pool_2d_masked of action_judge (its forward looks the name up globally).

    The original model source is not modified. This is process-global state, like the existing AJ.verb2parts:
    a process builds one judge, and build_judge / load_judge_ckpt reinstall it every time, so they do not leak.
    """
    fn = make_topk_pool(mode, ratio)
    AJ.mil_topk_pool_2d_masked = fn
    return fn


def installed_topk():
    return getattr(AJ.mil_topk_pool_2d_masked, 'topk_mode', 'orig')


def installed_topk_ratio():
    return getattr(AJ.mil_topk_pool_2d_masked, 'topk_ratio', None)

# ───────────────────────── random temporal erasing (Hide-and-Seek) ─────────────────────────
# Why the block length is in **absolute frames** rather than a fraction of the sequence: the temporal receptive field
# of the whole model is only **37 frames** -- the backbone is a depth=4, kernel_size=7 depthwise Conv1d -> 4x6+1=25,
# and VerbHead stacks two more k=7 Conv1d -> +12; CrossPartAttention acts only along the **part axis** and is disabled
# (use_cross_part_attn=false), so there is **no global mixing across time**. Blocks shorter than the receptive field
# do not erase cleanly: the convolution windows of neighbouring frames still see the erased evidence. With a median
# sequence of T=300 frames (30 fps), "15-30% in 1-3 blocks" would give 15-30-frame blocks < 37, i.e. no erasure.
#
# Erasing changes only time_mask and no parameters, so build_judge does not need to know about it; the variant field
# is a record and an assertion that both stages use the same convention. Passing time_mask & ~erase into forward gives
# everything at once: features zeroed (the backbone multiplies by the mask after every residual block), erased frames
# excluded from the top-k pool and from the smoothness/sparsity losses, and the map zeroed.
ERASE_MIN_BLOCK = 40        # ~1.33 s at 30 fps, > the 37-frame receptive field
ERASE_MAX_BLOCKS = 2
ERASE_LAM = 0.5             # L = (L_clean + lam·L_erase)/(1+lam): normalised to keep the baseline gradient scale


def make_erase(ratio_lo=0.15, ratio_hi=0.30, min_block=ERASE_MIN_BLOCK, max_blocks=ERASE_MAX_BLOCKS, lam=ERASE_LAM):
    e = {'ratio_lo': float(ratio_lo), 'ratio_hi': float(ratio_hi),
         'min_block': int(min_block), 'max_blocks': int(max_blocks), 'lam': float(lam)}
    check_erase(e)
    return e


def check_erase(e):
    if e is None:
        return
    if not isinstance(e, dict) or set(e) != {'ratio_lo', 'ratio_hi', 'min_block', 'max_blocks', 'lam'}:
        raise ValueError(f'erase must be a dict with 5 keys, got {e!r}')
    if not (0.0 < e['ratio_lo'] <= e['ratio_hi'] <= 0.5):
        raise ValueError(f"erase ratios must satisfy 0 < lo <= hi <= 0.5, got {e['ratio_lo']}~{e['ratio_hi']}")
    if e['min_block'] < 1 or e['max_blocks'] < 1:
        raise ValueError(f'erase min_block/max_blocks must be >=1, got {e["min_block"]}/{e["max_blocks"]}')
    if not (e['lam'] > 0.0):
        raise ValueError(f'erase lam must be >0, got {e["lam"]}')


def sample_erase_mask(time_mask, erase, gen=None):
    """Sample which frames to erase: returns a [B,T] bool, True = frame erased.

    All six parts share one temporal mask (the shape is [B,T] anyway) -- erasing a single part would test part
    redundancy, not complementary temporal evidence. Sampling is restricted to **valid frames** (padding never
    participates) and at least one frame stays visible. Blocks may overlap (then the actual fraction is slightly
    below the target; the training script records the actual value as train/erase_frac). gen is a separate CPU
    Generator so that the random stream of the control arm is unaffected.
    """
    check_erase(erase)
    if erase is None:
        raise ValueError('sample_erase_mask does not accept erase=None')
    if time_mask.dim() != 2:
        raise ValueError(f'time_mask must be (B,T), got {tuple(time_mask.shape)}')
    tm = time_mask.bool()
    B, T = tm.shape
    out = torch.zeros((B, T), dtype=torch.bool, device=tm.device)
    lo, hi, mb, nbmax = erase['ratio_lo'], erase['ratio_hi'], erase['min_block'], erase['max_blocks']
    for i in range(B):
        idx = torch.nonzero(tm[i], as_tuple=False).flatten()
        Tv = int(idx.numel())
        if Tv <= 1:
            continue
        r = lo + (hi - lo) * float(torch.rand((), generator=gen).item())
        # floor rather than round: rounding could exceed ratio_hi by less than one frame; floor makes the upper bound strict
        E = min(int(r * Tv), Tv - 1)                 # keep at least one frame visible
        if E <= 0:
            continue
        nb = max(1, min(nbmax, E // mb))             # blocks of at least min_block where possible; short sequences with E < min_block get one block
        if nb == 1:
            lens = [E]
        else:
            rest = E - mb * nb                       # >=0 since nb <= E//mb
            cuts = sorted(int(torch.randint(0, rest + 1, (), generator=gen).item()) for _ in range(nb - 1))
            bounds = [0] + cuts + [rest]
            lens = [mb + (bounds[j + 1] - bounds[j]) for j in range(nb)]
        for L in lens:
            if L <= 0:
                continue
            s = int(torch.randint(0, Tv - L + 1, (), generator=gen).item())
            out[i, idx[s:s + L]] = True
    return out


# ───────────────────────── build and load ─────────────────────────
# New training always uses the corrected mirror convention (DEFAULT_TRAIN_MIRROR). The default of make_variant is
# **still 'orig'**, because it is also used to load old checkpoints without a judge_variant field -- those were
# trained with the original formula, and changing the default would silently apply the wrong convention.
DEFAULT_TRAIN_MIRROR = 'data'


def make_variant(input='rot6d', part_override=None, mirror='orig', topk='orig', topk_ratio=None, erase=None,
                 head='orig', mask_set='frozen', r141_norm_sha256=None, r141_norm_path=None):
    """With default head / mask_set the variant dict has exactly the keys of older versions (comparisons with old
    checkpoints and run metadata are unaffected).
    r141_norm_path (another dataset's 141-D statistics): None or equal to the default R141_NORM records no key (the
    variant is unchanged); otherwise the absolute path is recorded and build_judge reads the statistics from it."""
    if input not in INPUTS:
        raise ValueError(f'input must be one of {INPUTS}, got {input!r}')
    if mirror not in MIRRORS:
        raise ValueError(f'mirror must be one of {MIRRORS}, got {mirror!r}')
    if topk not in TOPK_MODES:
        raise ValueError(f'topk must be one of {TOPK_MODES}, got {topk!r}')
    if head not in HEADS:
        raise ValueError(f'head must be one of {HEADS}, got {head!r}')
    mask_path(mask_set)                                    # check: a registered name or an existing file:<absolute path>
    if (head == 'fuse') != (topk == 'time'):
        raise ValueError(f'head=fuse and topk=time must be used together (got head={head!r} topk={topk!r})')
    if input == 'r141' and mirror != 'data':
        raise ValueError('r141 supports only mirror=data (the orig convention is wrong)')
    check_topk_ratio(topk, topk_ratio)
    check_erase(erase)
    v = {'input': input, 'mirror': mirror, 'topk': topk, 'topk_ratio': topk_ratio,
         'erase': dict(erase) if erase else None,
         'part_override': dict(part_override or {}), 'masks': masks_for(part_override, mask_set)}
    if head != 'orig':
        v['head'] = head
    if mask_set != 'frozen':
        v['mask_set'] = mask_set
    npath = None if r141_norm_path is None or Path(r141_norm_path).resolve() == R141_NORM.resolve() else Path(r141_norm_path).resolve()
    if input == 'r141':
        v['r141_norm_sha256'] = r141_norm_sha256 or load_r141_norm(npath or R141_NORM)[1]
        if npath is not None:
            v['r141_norm_path'] = str(npath)
    elif r141_norm_sha256 is not None or npath is not None:
        raise ValueError('only input=r141 has r141_norm_sha256 / r141_norm_path')
    return v


def variant_norm_path(variant):
    return Path(variant.get('r141_norm_path') or R141_NORM)


def variant_head(variant):
    return variant.get('head', 'orig')            # checkpoints older than this switch always use the original VerbHead


def variant_mask_set(variant):
    return variant.get('mask_set', 'frozen')


def rebuild_variant(base, part_override=None):
    """For stage 2 and similar: keep every switch of the base variant and only merge part overrides."""
    po = dict(base.get('part_override') or {})
    po.update(part_override or {})
    return make_variant(input=base['input'], part_override=po, mirror=variant_mirror(base), topk=variant_topk(base),
                        topk_ratio=variant_topk_ratio(base), erase=variant_erase(base), head=variant_head(base),
                        mask_set=variant_mask_set(base), r141_norm_sha256=base.get('r141_norm_sha256'),
                        r141_norm_path=base.get('r141_norm_path'))


def variant_mirror(variant):
    return variant.get('mirror', 'orig')          # checkpoints older than this switch always use the original formula


def variant_topk(variant):
    return variant.get('topk', 'orig')            # checkpoints older than this switch always use the original convention


def variant_topk_ratio(variant):
    return variant.get('topk_ratio')              # checkpoints older than this switch: None = cfg.topk_ratio


def variant_erase(variant):
    return variant.get('erase')                   # checkpoints older than this switch: None = no temporal erasing


def build_judge(cfg, variant):
    masks = variant['masks']
    AJ.verb2parts = _verb2parts(masks)                    # VerbHead looks verb2parts up in the module globals
    install_topk(variant_topk(variant), variant_topk_ratio(variant))   # MIL pooling is module-global as well
    net = AJ.PartWiseWTALSingleVerb(cfg)
    # The original model only builds heads for verbs in the legacy action_dic.pkl. Heads that exist only in the mask
    # table (v3: posture entry/maintenance split heads and added heads) are built here with the same constructor and
    # ordered like the mask table; when no head is missing nothing happens (older mask sets behave as before).
    missing = [v for v in masks if v not in net.heads]
    if missing:
        extra = [v for v in net.heads if v not in masks]
        if extra:
            raise RuntimeError(f'the network has heads that the mask table does not have: {extra[:5]}')
        old, new = net.heads, nn.ModuleDict()
        for v in masks:
            new[v] = old[v] if v in old else AJ.VerbHead(hidden_dim=cfg.hidden_dim, num_parts=cfg.num_parts, act=v,
                                                          head_kernel=cfg.kernel_size)
        net.heads = new
    if list(net.heads.keys()) != list(masks.keys()):
        raise RuntimeError(f'head set/order differs from the mask table: {len(net.heads)} vs {len(masks)}')
    nd = getattr(cfg, 'motion_norm_dataset', 'human3d')
    if variant['input'] == 'r141':
        norm, sha = load_r141_norm(variant_norm_path(variant))
        if sha != variant['r141_norm_sha256']:
            raise RuntimeError(f"sha {sha[:16]} of {variant_norm_path(variant)} differs from {variant['r141_norm_sha256'][:16]} recorded in the variant (the statistics file was replaced)")
        net.raw_part_encoder = RawMotionPartEncoder141(cfg.in_dim, norm)
    elif variant['input'] == 'vel_rot6d':
        net.raw_part_encoder = RawMotionPartEncoderVel(cfg.in_dim, nd, mirror=variant_mirror(variant))
    elif variant_mirror(variant) != 'orig':
        old_enc = net.raw_part_encoder
        net.raw_part_encoder = RawMotionPartEncoderMirror(cfg.in_dim, nd, mirror=variant_mirror(variant))
        net.raw_part_encoder.load_state_dict(old_enc.state_dict(), strict=True)   # same initialisation, only the mirror changes
    if variant_head(variant) == 'fuse':
        for v in list(net.heads.keys()):                     # assigning existing keys of a ModuleDict keeps their order
            net.heads[v] = FuseVerbHead(net.heads[v], cfg.hidden_dim)
    apply_masks(net, masks)
    check_masks(net, masks)
    net.topk_mode = variant_topk(variant)                 # recorded so scoring/training scripts can check the convention
    net.topk_ratio = variant_topk_ratio(variant)
    net.register_forward_pre_hook(_topk_guard)
    return net


def _topk_guard(net, args):
    """Pooling is module-global (install_topk): a judge built later in the same process replaces it, and an earlier
    judge would then silently use the wrong convention in its forward pass (a fused model run after building an
    original-head model gave pooled values off by 0.081). Checked before every forward."""
    if installed_topk() != net.topk_mode or installed_topk_ratio() != net.topk_ratio:
        raise RuntimeError(f'installed MIL pooling {installed_topk()}/{installed_topk_ratio()} differs from this model\'s {net.topk_mode}/{net.topk_ratio}'
                           f' (a judge built later in this process replaced the global pooling; restore it with install_topk)')


def strip_state(sd):
    return {(k[4:] if k.startswith('net.') else k): v for k, v in sd.items()}


def load_state_strict(net, sd, variant):
    """Key sets and shapes must match exactly (the original weight loader silently skipped mismatched shapes).
    The masks are rewritten from the variant after loading."""
    sd = strip_state(sd)
    ms = net.state_dict()
    if set(sd) != set(ms):
        raise RuntimeError(f'key sets differ: extra {sorted(set(sd) - set(ms))[:5]} missing {sorted(set(ms) - set(sd))[:5]}')
    bad = [k for k in sd if tuple(sd[k].shape) != tuple(ms[k].shape)]
    if bad:
        raise RuntimeError(f'shape mismatch (never skipped silently): {bad[:5]}')
    net.load_state_dict(sd, strict=True)
    apply_masks(net, variant['masks'])                   # the gpmask buffers in the checkpoint may predate an override
    check_masks(net, variant['masks'])


def save_consolidated(path, net, variant, trained_verbs, **extra):
    all_v = list(net.heads.keys())
    torch.save({'state_dict': net.state_dict(), 'trained_verbs': list(trained_verbs),
                'head_trained_mask': torch.tensor([v in set(trained_verbs) for v in all_v], dtype=torch.bool),
                'judge_variant': variant, **extra}, path)


def load_judge_ckpt(path, cfg, device='cpu'):
    """Load a checkpoint with judge_variant; old checkpoints without the field are treated as the original judge
    (rot6d + frozen masks)."""
    ck = torch.load(path, map_location='cpu', weights_only=False)
    variant = ck.get('judge_variant') or make_variant()
    net = build_judge(cfg, variant)
    load_state_strict(net, ck['state_dict'] if 'state_dict' in ck else ck, variant)
    return net.to(device).eval(), variant
