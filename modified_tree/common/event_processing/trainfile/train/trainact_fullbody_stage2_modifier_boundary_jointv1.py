import argparse
import os
import re
import sys
import time

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

import lightning.pytorch as pl
import torch

from common.rawdatautil import get_config
from lightning.pytorch.callbacks import EarlyStopping
from lightning.pytorch.callbacks import TQDMProgressBar
from newproj.data.event_stage2_boundary_dataset import (
    DEFAULT_BOUNDARY_WINDOW_SIZE,
    EventStage2BoundaryDataset,
    make_event_stage2_boundary_collate,
)
from newproj.event_condition import EventConditionConfig
from newproj.models.fullbody_stage2_boundary import (
    DEFAULT_BOUNDARY_ALPHA,
    DEFAULT_BOUNDARY_APPLY_DECAY_FRAMES,
    DEFAULT_BOUNDARY_APPLY_FRAMES,
    DEFAULT_BOUNDARY_APPLY_MODE,
)
from newproj.models.fullbody_stage2_modifier_boundary_jointv1 import (
    PGenFullBodyStage2ModifierBoundaryJointV1,
)
from newproj.trainfile.train import trainact_fullbody_stage2_modifier as base
from newproj.verb_parts import verb_to_active_parts_fullbody


def parse_args():
    parser = argparse.ArgumentParser("Train boundary-conditioned modifier fullbody stage-2 LoRA (jointv1)")
    parser.add_argument("--cfg", type=str, default="newproj/configs/act_fullbody_stage2_modifier_boundary_jointv1_reroll.yaml")
    parser.add_argument("--verbs", type=str, default=None)
    parser.add_argument("--stage1_modifier_ckpt", type=str, default=None)
    parser.add_argument("--stage2_init_ckpt", type=str, default=None)
    parser.add_argument("--init_mode", type=str, default=None, choices=["refine", "scratch"])
    parser.add_argument("--mot_cfg", type=str, default=None)
    parser.add_argument("--actdb_path", type=str, default=None)
    parser.add_argument("--log_dir", type=str, default=None)
    parser.add_argument("--resume", type=str, default=None)
    parser.add_argument("--clear_log_dir", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--datarate", type=float, default=None)
    parser.add_argument("--event_cache_train", type=str, default=None)
    parser.add_argument("--event_cache_val", type=str, default=None)
    parser.add_argument("--boundary_window_size", type=int, default=None)
    parser.add_argument("--boundary_alpha", type=float, default=None)
    parser.add_argument("--boundary_null_prob", type=float, default=None)
    parser.add_argument("--boundary_apply_mode", type=str, choices=["full", "first_n", "first_n_to_null"], default=None)
    parser.add_argument("--boundary_apply_frames", type=int, default=None)
    parser.add_argument("--boundary_apply_decay_frames", type=int, default=None)
    parser.add_argument("--claim_one", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--claim_loop", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--worker_id", type=str, default=None)
    parser.add_argument("--lock_path", type=str, default=None)
    parser.add_argument("--claim_registry", type=str, default=None)
    parser.add_argument("--claim_stale_minutes", type=int, default=240)
    parser.add_argument("--joint_enabled", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--joint_d_model", type=int, default=None)
    parser.add_argument("--joint_n_layers", type=int, default=None)
    parser.add_argument("--joint_n_heads", type=int, default=None)
    parser.add_argument("--joint_stride", type=int, default=None)
    parser.add_argument("--joint_res_alpha", type=float, default=None)
    parser.add_argument("--joint_filter_trigger_verbs", action=argparse.BooleanOptionalAction, default=None)
    return parser.parse_args()


def _verb_triggers_joint(verb: str) -> bool:
    active_parts = verb_to_active_parts_fullbody(str(verb))
    # mask4 order: [spine, lhand, rhand, lower]
    # Joint is meaningful when at least 2 part groups are active.
    return int(sum(1 for x in active_parts if bool(x))) >= 2


def _filter_joint_trigger_verbs(verbs):
    keep = []
    skip = []
    for verb in verbs:
        if _verb_triggers_joint(verb):
            keep.append(verb)
        else:
            skip.append(verb)
    return keep, skip


def _infer_boundary_layout_from_stage1_ckpt(stage1_modifier_ckpt: str):
    ckpt = torch.load(stage1_modifier_ckpt, map_location="cpu")
    payload = ckpt if isinstance(ckpt, dict) else {}
    window_size = int(payload.get("boundary_window_size", 8))
    upper_state = payload.get("upper_state_dict", None)
    state_dict = payload.get("state_dict", payload if isinstance(payload, dict) else {})
    lower_dim = 54
    if isinstance(upper_state, dict):
        vec = upper_state.get("boundary_encoders.3.net.0.weight", None)
        if torch.is_tensor(vec):
            lower_dim = int(vec.numel() // max(window_size, 1))
    elif isinstance(state_dict, dict):
        for key, value in state_dict.items():
            if str(key).endswith("boundary_encoders.3.net.0.weight") and torch.is_tensor(value):
                lower_dim = int(value.numel() // max(window_size, 1))
                break
    return {
        "boundary_window_size": int(window_size),
        "boundary_part_dims": (30, 24, 24, int(lower_dim)),
        "lower_boundary_include_root": bool(int(lower_dim) > 54),
    }


def _extract_stage1_shared_null_boundary(stage1_modifier_ckpt: str, *, g_dim_hint: int):
    ckpt = torch.load(stage1_modifier_ckpt, map_location="cpu")
    payload = ckpt if isinstance(ckpt, dict) else {}
    found = payload.get("stage1_null_boundary_gcond", None)
    if not torch.is_tensor(found):
        state_dict = payload.get("state_dict", payload if isinstance(payload, dict) else {})
        found = None
        if isinstance(state_dict, dict):
            for key in ("net.stage1_null_boundary_gcond", "stage1_null_boundary_gcond"):
                ten = state_dict.get(key, None)
                if torch.is_tensor(ten):
                    found = ten
                    break
        if found is None:
            print(
                "[Stage2-Modifier-Boundary] Stage1 ckpt 中未找到 stage1_null_boundary_gcond，"
                "将用全零初始化各 verb 的 null boundary 向量。"
            )
            return torch.zeros(4, int(g_dim_hint), dtype=torch.float32)
    found = found.detach().to(dtype=torch.float32, device="cpu")
    if found.dim() == 3 and int(found.shape[0]) == 1:
        found = found[0]
    if found.dim() != 2 or int(found.shape[0]) != 4:
        raise ValueError(
            f"Invalid stage1 null boundary shape: expected [4,{g_dim_hint}], got {tuple(found.shape)}"
        )
    if int(found.shape[1]) != int(g_dim_hint):
        raise ValueError(
            f"Stage1 null boundary g_dim mismatch: stage1={int(found.shape[1])}, stage2={int(g_dim_hint)}"
        )
    return found


def _extract_loaded_null_verbs_from_state(state_dict: dict):
    if not isinstance(state_dict, dict):
        return set()
    actdb_prefixed = base._extract_actdb_only_state_dict(state_dict)
    actdb_sd = base._strip_prefix_state_dict(actdb_prefixed, "actdb.")
    loaded = set()
    for key in actdb_sd.keys():
        m = re.match(r"moduleDic\.([^.]+)\.null_boundary_gcond$", str(key))
        if m:
            loaded.add(m.group(1))
    return loaded


def _extract_actdb_state_dict(state_dict: dict):
    if not isinstance(state_dict, dict):
        return {}
    actdb_prefixed = base._extract_actdb_only_state_dict(state_dict)
    return base._strip_prefix_state_dict(actdb_prefixed, "actdb.")


def _branch_key_prefix(branch_id: int) -> str:
    mapping = {
        0: "spin_params.",
        1: "lhand_params.",
        2: "rhand_params.",
        3: "legs_params.",
    }
    if int(branch_id) not in mapping:
        raise KeyError(f"Unknown branch_id={branch_id}")
    return mapping[int(branch_id)]


def _infer_scratch_branch_ids_from_source_state(source_state_dict: dict, verb: str, active_parts):
    source_actdb_sd = _extract_actdb_state_dict(source_state_dict)
    prefix = f"moduleDic.{verb}."
    out = []
    for branch_id, flag in enumerate(list(active_parts)):
        if not bool(flag):
            continue
        sub = _branch_key_prefix(branch_id)
        exists = any(str(k).startswith(prefix + sub) for k in source_actdb_sd.keys())
        if not exists:
            out.append(int(branch_id))
    return out


def _infer_scratch_joint_from_source_state(source_state_dict: dict, verb: str, active_parts):
    if int(sum(1 for x in list(active_parts) if bool(x))) < 2:
        return False
    source_actdb_sd = _extract_actdb_state_dict(source_state_dict)
    prefix = f"moduleDic.{verb}.joint_v1."
    exists = any(str(k).startswith(prefix) for k in source_actdb_sd.keys())
    return not exists


def _candidate_donor_verbs_for_active_parts(source_actdb_sd: dict, target_verb: str, active_parts):
    available_verbs = set()
    for key in source_actdb_sd.keys():
        m = re.match(r"moduleDic\.([^.]+)\.", str(key))
        if m:
            available_verbs.add(m.group(1))
    donors = []
    target_mask = tuple(bool(x) for x in active_parts)
    for verb in sorted(available_verbs):
        if verb == target_verb:
            continue
        try:
            if tuple(bool(x) for x in verb_to_active_parts_fullbody(verb)) == target_mask:
                donors.append(verb)
        except Exception:
            continue
    return donors


def _init_missing_actdb_keys_from_donors(
    actdb,
    *,
    source_state_dict: dict,
    verbs,
    active_parts_by_verb: dict,
):
    source_actdb_sd = _extract_actdb_state_dict(source_state_dict)
    if not source_actdb_sd:
        print("[Stage2-Modifier-Boundary] donor init skipped: source actdb state is empty")
        return {}

    target_sd = actdb.state_dict()
    init_report = {}
    with torch.no_grad():
        for verb in verbs:
            active_parts = active_parts_by_verb.get(str(verb), None)
            if active_parts is None:
                continue
            donors = _candidate_donor_verbs_for_active_parts(source_actdb_sd, str(verb), active_parts)
            prefix = f"moduleDic.{verb}."
            missing_keys = [k for k in target_sd.keys() if k.startswith(prefix) and k not in source_actdb_sd]
            filled = 0
            still_missing = []
            for key in missing_keys:
                suffix = key[len(prefix):]
                donor_tensors = []
                for donor in donors:
                    donor_key = f"moduleDic.{donor}.{suffix}"
                    ten = source_actdb_sd.get(donor_key, None)
                    if not torch.is_tensor(ten):
                        continue
                    if tuple(ten.shape) != tuple(target_sd[key].shape):
                        continue
                    donor_tensors.append(ten.detach().to(dtype=torch.float32, device="cpu"))
                if donor_tensors:
                    avg = torch.stack(donor_tensors, dim=0).mean(dim=0).to(
                        device=target_sd[key].device,
                        dtype=target_sd[key].dtype,
                    )
                    target_sd[key].copy_(avg)
                    filled += 1
                else:
                    still_missing.append(key)
            init_report[str(verb)] = {
                "donors": list(donors),
                "missing_before": int(len(missing_keys)),
                "filled_from_donor": int(filled),
                "still_missing": int(len(still_missing)),
            }
            print(
                "[Stage2-Modifier-Boundary] donor init missing actdb keys: "
                f"verb={verb} donors={donors} "
                f"missing_before={len(missing_keys)} filled={filled} "
                f"still_missing={len(still_missing)}"
            )
    return init_report


def _init_missing_null_boundary_from_stage1(actdb, verbs, stage1_shared_null: torch.Tensor, loaded_null_verbs):
    inited = []
    skipped = []
    for verb in verbs:
        if verb not in actdb.moduleDic:
            continue
        if verb in loaded_null_verbs:
            skipped.append(verb)
            continue
        vmod = actdb.moduleDic[verb]
        target = vmod.null_boundary_gcond
        if tuple(target.shape) != tuple(stage1_shared_null.shape):
            raise ValueError(
                f"null_boundary_gcond shape mismatch for verb={verb}: "
                f"target={tuple(target.shape)} source={tuple(stage1_shared_null.shape)}"
            )
        with torch.no_grad():
            target.copy_(stage1_shared_null.to(device=target.device, dtype=target.dtype))
        inited.append(verb)
    print(
        "[Stage2-Modifier-Boundary] null boundary init from stage1 shared vector: "
        f"inited={len(inited)} skipped_loaded={len(skipped)}"
    )
    if inited:
        print(f"[Stage2-Modifier-Boundary] inited verbs: {sorted(inited)}")
    return inited


class DataModule(pl.LightningDataModule):
    def __init__(
        self,
        train_opt,
        train_dataset=None,
        val_dataset=None,
        event_cfg: EventConditionConfig | None = None,
        train_drop_last: bool = True,
        boundary_window_size: int = DEFAULT_BOUNDARY_WINDOW_SIZE,
    ):
        super().__init__()
        self.opt = train_opt
        self.train_dataset = train_dataset
        self.val_dataset = val_dataset
        self.collate_fn = make_event_stage2_boundary_collate(
            event_cfg or EventConditionConfig(enabled=False),
            boundary_window_size=boundary_window_size,
        )
        self.train_drop_last = bool(train_drop_last)

    def train_dataloader(self):
        return base.DataLoader(
            self.train_dataset,
            batch_size=self.opt.BATCH_SIZE,
            num_workers=self.opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=True,
            drop_last=self.train_drop_last,
            collate_fn=self.collate_fn,
        )

    def val_dataloader(self):
        return base.DataLoader(
            self.val_dataset,
            batch_size=self.opt.BATCH_SIZE,
            num_workers=self.opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=False,
            drop_last=False,
            collate_fn=self.collate_fn,
        )


def _resolve_boundary_cfg(cfg, args):
    boundary_cfg = getattr(cfg, "BOUNDARYCOND", None)
    enabled = bool(getattr(boundary_cfg, "ENABLED", True))
    if not enabled:
        raise ValueError("BOUNDARYCOND.ENABLED must be true for boundary-conditioned stage2 training.")
    window_size = int(
        getattr(boundary_cfg, "WINDOW_SIZE", DEFAULT_BOUNDARY_WINDOW_SIZE)
        if args.boundary_window_size is None
        else args.boundary_window_size
    )
    alpha = float(
        getattr(boundary_cfg, "ALPHA", DEFAULT_BOUNDARY_ALPHA)
        if args.boundary_alpha is None
        else args.boundary_alpha
    )
    null_prob = float(
        getattr(boundary_cfg, "NULL_PROB", 0.0)
        if args.boundary_null_prob is None
        else args.boundary_null_prob
    )
    apply_mode = str(
        getattr(boundary_cfg, "APPLY_MODE", DEFAULT_BOUNDARY_APPLY_MODE)
        if args.boundary_apply_mode is None
        else args.boundary_apply_mode
    ).strip().lower()
    apply_frames = int(
        getattr(boundary_cfg, "APPLY_FRAMES", DEFAULT_BOUNDARY_APPLY_FRAMES)
        if args.boundary_apply_frames is None
        else args.boundary_apply_frames
    )
    apply_decay_frames = int(
        getattr(boundary_cfg, "APPLY_DECAY_FRAMES", DEFAULT_BOUNDARY_APPLY_DECAY_FRAMES)
        if args.boundary_apply_decay_frames is None
        else args.boundary_apply_decay_frames
    )
    if window_size <= 0:
        raise ValueError(f"boundary_window_size must be positive, got {window_size}")
    if null_prob < 0.0 or null_prob > 1.0:
        raise ValueError(f"boundary_null_prob must be in [0,1], got {null_prob}")
    if apply_mode not in {"full", "first_n", "first_n_to_null"}:
        raise ValueError(
            f"boundary_apply_mode must be 'full', 'first_n', or 'first_n_to_null', got {apply_mode!r}"
        )
    if apply_frames < 0:
        raise ValueError(f"boundary_apply_frames must be >=0, got {apply_frames}")
    if apply_decay_frames < 0:
        raise ValueError(f"boundary_apply_decay_frames must be >=0, got {apply_decay_frames}")
    return {
        "window_size": window_size,
        "alpha": alpha,
        "null_prob": null_prob,
        "apply_mode": apply_mode,
        "apply_frames": apply_frames,
        "apply_decay_frames": apply_decay_frames,
    }


def _resolve_joint_cfg(cfg, args):
    joint_cfg = getattr(cfg, "JOINT", None)
    enabled = bool(
        getattr(joint_cfg, "ENABLED", True) if args.joint_enabled is None else args.joint_enabled
    )
    d_model = int(
        getattr(joint_cfg, "D_MODEL", 256) if args.joint_d_model is None else args.joint_d_model
    )
    n_layers = int(
        getattr(joint_cfg, "N_LAYERS", 2) if args.joint_n_layers is None else args.joint_n_layers
    )
    n_heads = int(
        getattr(joint_cfg, "N_HEADS", 4) if args.joint_n_heads is None else args.joint_n_heads
    )
    stride = int(
        getattr(joint_cfg, "STRIDE", 2) if args.joint_stride is None else args.joint_stride
    )
    res_alpha = float(
        getattr(joint_cfg, "RES_ALPHA", 1.0) if args.joint_res_alpha is None else args.joint_res_alpha
    )
    filter_trigger_verbs = bool(
        getattr(joint_cfg, "FILTER_TRIGGER_VERBS", True)
        if args.joint_filter_trigger_verbs is None
        else args.joint_filter_trigger_verbs
    )
    if d_model <= 0:
        raise ValueError(f"joint_d_model must be >0, got {d_model}")
    if n_layers <= 0:
        raise ValueError(f"joint_n_layers must be >0, got {n_layers}")
    if n_heads <= 0:
        raise ValueError(f"joint_n_heads must be >0, got {n_heads}")
    if stride <= 0:
        raise ValueError(f"joint_stride must be >0, got {stride}")
    if res_alpha < 0:
        raise ValueError(f"joint_res_alpha must be >=0, got {res_alpha}")
    return {
        "enabled": enabled,
        "d_model": d_model,
        "n_layers": n_layers,
        "n_heads": n_heads,
        "stride": stride,
        "res_alpha": res_alpha,
        "filter_trigger_verbs": filter_trigger_verbs,
    }


def _configure_modifier_trainable_stage_boundary(
    net,
    actdb,
    verb: str,
    active_parts,
    stage_name: str,
    init_mode: str,
    *,
    scratch_branch_ids=None,
    scratch_joint: bool = False,
):
    if str(init_mode) == "scratch":
        info = base._configure_modifier_trainable_stage_scratch(actdb, verb, active_parts)
    else:
        info = base._configure_modifier_trainable_stage(actdb, verb, active_parts, stage_name)
    vmod = actdb.moduleDic[verb]
    vmod.null_boundary_gcond.requires_grad = True
    scratch_branch_ids = [int(x) for x in (scratch_branch_ids or [])]
    if str(init_mode) != "scratch" and scratch_branch_ids:
        for branch_id in scratch_branch_ids:
            lst = vmod.get_lora_per_layer(branch_id)
            if lst is None:
                continue
            for li in range(vmod.n_layers):
                for key in ("q", "v", "ff1"):
                    ab = lst[li][key]
                    ab.A.requires_grad = True
                    ab.B.requires_grad = True
    joint_mod = None
    if hasattr(net, "_get_joint_module"):
        joint_mod = net._get_joint_module(actdb, verb)
    if joint_mod is not None:
        for p in joint_mod.parameters():
            p.requires_grad = True
    info = dict(info)
    info["joint_enabled_for_verb"] = bool(joint_mod is not None)
    info["scratch_branch_ids"] = list(scratch_branch_ids)
    info["scratch_joint"] = bool(scratch_joint and joint_mod is not None)
    info["trainable_params"] = base._trainable_param_count(actdb)
    return info


def _build_optimizer_groups_boundary(
    net,
    actdb,
    verb: str,
    active_parts,
    *,
    scratch_branch_ids=None,
    scratch_joint: bool = False,
):
    vmod = actdb.moduleDic[verb]
    main_params = []
    ab_params = []
    scratch_ab_params = []
    seen = set()

    def _append_params(params, bucket):
        for p in params:
            if id(p) in seen:
                continue
            seen.add(id(p))
            bucket.append(p)

    if vmod.event_mu_head is not None:
        _append_params(vmod.event_mu_head.parameters(), main_params)
    if vmod.event_logsigma_head is not None:
        _append_params(vmod.event_logsigma_head.parameters(), main_params)
    _append_params(vmod.part_gcond_heads.parameters(), main_params)
    _append_params([vmod.z_gate], main_params)

    scratch_branch_ids = {int(x) for x in (scratch_branch_ids or [])}
    for branch_id, flag in enumerate(list(active_parts)):
        if not bool(flag):
            continue
        lst = vmod.get_lora_per_layer(branch_id)
        if lst is None:
            continue
        bucket = scratch_ab_params if branch_id in scratch_branch_ids else ab_params
        for li in range(vmod.n_layers):
            for key in ("q", "v", "ff1"):
                ab = lst[li][key]
                _append_params([ab.A, ab.B], bucket)

    vmod = actdb.moduleDic[verb]
    if vmod.null_boundary_gcond.requires_grad:
        main_params = list(main_params) + [vmod.null_boundary_gcond]
    joint_mod = None
    if hasattr(net, "_get_joint_module"):
        joint_mod = net._get_joint_module(actdb, verb)
    if joint_mod is not None:
        bucket = scratch_ab_params if bool(scratch_joint) else main_params
        for p in joint_mod.parameters():
            if p.requires_grad:
                bucket.append(p)

    seen = set()
    unique_main = []
    unique_ab = []
    unique_scratch_ab = []
    for p in main_params:
        if id(p) in seen:
            continue
        seen.add(id(p))
        unique_main.append(p)
    for p in ab_params:
        if id(p) in seen:
            continue
        seen.add(id(p))
        unique_ab.append(p)
    for p in scratch_ab_params:
        if id(p) in seen:
            continue
        seen.add(id(p))
        unique_scratch_ab.append(p)
    return unique_main, unique_ab, unique_scratch_ab


class BoundaryLitModel(base.LitModel):
    def __init__(
        self,
        opt,
        net,
        actdb,
        act_name,
        active_parts,
        lr,
        stage2_cfg,
        event_cfg,
        *,
        scratch_branch_ids=None,
        scratch_joint: bool = False,
    ):
        super().__init__(opt, net, actdb, act_name, active_parts, lr, stage2_cfg, event_cfg)
        self.scratch_branch_ids = [int(x) for x in (scratch_branch_ids or [])]
        self.scratch_joint = bool(scratch_joint)
        self.scratch_ab_lr_mult = float(getattr(event_cfg, "SCRATCH_AB_LR_MULT", 0.5))

    @staticmethod
    def _cached_t_compatible(t_cached, *, batch_size: int) -> bool:
        if t_cached is None:
            return False
        t_ref = t_cached
        if isinstance(t_ref, (list, tuple)):
            t_ref = None
            for x in t_cached:
                if x is not None:
                    t_ref = x
                    break
            if t_ref is None:
                return False
        if not torch.is_tensor(t_ref):
            t_ref = torch.as_tensor(t_ref)
        if t_ref.ndim == 0:
            return True
        n = int(t_ref.reshape(-1).shape[0])
        return n in (1, int(batch_size))

    def apply_train_stage(self, stage_name: str):
        return _configure_modifier_trainable_stage_boundary(
            self.net,
            self.actdb,
            self.act_name,
            self.active_parts,
            stage_name,
            self.init_mode,
            scratch_branch_ids=self.scratch_branch_ids,
            scratch_joint=self.scratch_joint,
        )

    def configure_optimizers(self):
        main_params, ab_params, scratch_ab_params = _build_optimizer_groups_boundary(
            self.net,
            self.actdb,
            self.act_name,
            self.active_parts,
            scratch_branch_ids=self.scratch_branch_ids,
            scratch_joint=self.scratch_joint,
        )
        groups = [
            {"params": main_params, "lr": self.lr, "weight_decay": 1e-5},
            {"params": ab_params, "lr": self.lr * self.ab_lr_mult, "weight_decay": 1e-5},
        ]
        if scratch_ab_params:
            groups.append(
                {
                    "params": scratch_ab_params,
                    "lr": self.lr * self.scratch_ab_lr_mult,
                    "weight_decay": 1e-5,
                }
            )
        optimizer = base.torch.optim.Adam(groups, lr=self.lr, betas=(0.9, 0.999))
        scheduler = base.CosineWarmupScheduler(
            optimizer=optimizer, warmup=10, max_iters=self.opt.EPOCHS, verbose=True
        )
        return [optimizer], [scheduler]

    def validation_step(self, batch, batch_idx):
        batch_size = int(batch[0].shape[0])
        t_upper = self.val_t_upper if self._cached_t_compatible(self.val_t_upper, batch_size=batch_size) else None
        t_leg = self.val_t_leg if self._cached_t_compatible(self.val_t_leg, batch_size=batch_size) else None
        if t_upper is None or t_leg is None:
            if getattr(self, "trainer", None) is not None and getattr(self.trainer, "is_global_zero", False):
                print(
                    f"[Stage2-Modifier-Boundary-JointV1] reset cached val t due to batch-size mismatch: "
                    f"batch={batch_size}"
                )
        res = self.net.compute_loss(
            batch=batch,
            actdb=self.actdb,
            act_name=self.act_name,
            active_parts=self.active_parts,
            gcond_mode=self.val_gcond_mode,
            p_scalar=self.fixed_p_scalar,
            k_scalar=self.fixed_k_scalar,
            t_upper=t_upper,
            t_leg=t_leg,
        )
        total_loss = res["total_loss"]
        self.val_t_upper = res["t_upper"]
        self.val_t_leg = res["t_leg"]
        self.log("val/loss", total_loss, prog_bar=True, on_epoch=True, sync_dist=True, batch_size=batch_size)
        self._log_part_group_losses("val", res, batch_size=batch_size)
        return {"loss": total_loss}


def main():
    run_start_ts = int(time.time())
    args = parse_args()
    cfg = get_config(args.cfg, merge=False)
    stage2_cfg = cfg.STAGE2
    train_cfg = cfg.TRAIN
    data_cfg = cfg.DATA
    event_cfg_raw = cfg.EVENTCOND
    event_cfg = EventConditionConfig.from_obj(event_cfg_raw)
    if not event_cfg.enabled:
        raise ValueError("EVENTCOND.enabled must be true for modifier-conditioned stage2 training.")
    boundary_cfg = _resolve_boundary_cfg(cfg, args)
    joint_cfg = _resolve_joint_cfg(cfg, args)

    def norm_path(p):
        if p is None:
            return None
        ps = str(p).strip()
        return ps if ps else None

    stage1_modifier_ckpt = norm_path(
        getattr(stage2_cfg, "STAGE1_MODIFIER_CKPT", "") if args.stage1_modifier_ckpt is None else args.stage1_modifier_ckpt
    )
    if not stage1_modifier_ckpt:
        raise ValueError("STAGE1_MODIFIER_CKPT is required.")
    boundary_layout = _infer_boundary_layout_from_stage1_ckpt(stage1_modifier_ckpt)
    if int(boundary_cfg["window_size"]) != int(boundary_layout["boundary_window_size"]):
        print(
            "[Stage2-Modifier-Boundary] boundary_window_size 与 Stage1 ckpt 不一致，"
            f"将自动使用 ckpt 值: cfg={boundary_cfg['window_size']} ckpt={boundary_layout['boundary_window_size']}"
        )
        boundary_cfg["window_size"] = int(boundary_layout["boundary_window_size"])
    print(
        "[Stage2-Modifier-Boundary] boundary layout from stage1 ckpt: "
        f"window={boundary_layout['boundary_window_size']} "
        f"part_dims={boundary_layout['boundary_part_dims']} "
        f"lower_include_root={boundary_layout['lower_boundary_include_root']}"
    )
    actdb_path = norm_path(stage2_cfg.ACTDB_PATH if args.actdb_path is None else args.actdb_path)
    init_mode = base._normalize_init_mode(
        getattr(stage2_cfg, "INIT_MODE", "refine") if args.init_mode is None else args.init_mode
    )
    claim_one = bool(args.claim_one)
    claim_loop = bool(args.claim_loop)
    stage2_init_ckpt_path = norm_path(
        getattr(stage2_cfg, "STAGE2_INIT_CKPT", "") if args.stage2_init_ckpt is None else args.stage2_init_ckpt
    )
    if init_mode == "scratch" and stage2_init_ckpt_path:
        print(f"[Stage2-Modifier-Boundary] INIT_MODE=scratch，忽略 Stage2 初始化权重: {stage2_init_ckpt_path}")
        stage2_init_ckpt_path = None
    require_upper = bool(getattr(stage2_cfg, "REQUIRE_UPPER_PARTS", True))
    donor_init_missing_branches = bool(getattr(stage2_cfg, "DONOR_INIT_MISSING_BRANCHES", False))

    if args.verbs is not None:
        requested_verbs = base._parse_verbs(args.verbs)
    else:
        cfg_verbs = str(getattr(stage2_cfg, "VERBS", "")).strip()
        use_all = False
        if claim_one:
            use_all = True
            print("[Stage2-Modifier-Boundary] claim 模式: 默认从 actdb 全动词池认领 (可用 --verbs 显式覆盖)")
        elif (not cfg_verbs) or (cfg_verbs.lower() in {"all", "auto", "*", "__all__"}):
            use_all = True
        if use_all:
            requested_verbs = base._load_all_verbs_from_actdb(actdb_path)
        else:
            requested_verbs = base._parse_verbs(cfg_verbs)
    requested_verbs = base._filter_verbs_for_fullbody_pool(requested_verbs, require_upper=require_upper)
    if not requested_verbs:
        raise RuntimeError("No eligible verbs remain after filtering.")
    if bool(joint_cfg["enabled"]) and bool(joint_cfg["filter_trigger_verbs"]):
        requested_verbs, skipped_nonjoint_verbs = _filter_joint_trigger_verbs(requested_verbs)
        if skipped_nonjoint_verbs:
            print(
                "[Stage2-Modifier-Boundary-JointV1] 跳过不会触发 joint 的动词: "
                f"{len(skipped_nonjoint_verbs)} -> {sorted(skipped_nonjoint_verbs)}"
            )
        if not requested_verbs:
            print("[Stage2-Modifier-Boundary-JointV1] 当前请求动词均不会触发 joint，任务退出。")
            sys.exit(0)

    dataopt = get_config("configs/datasets.yaml")
    dataopt.dataset_human3d = bool(data_cfg.DATASET_HUMAN3D)
    dataopt.dataset_interx = bool(data_cfg.DATASET_INTERX)
    dataopt.dataset_interhuman = bool(data_cfg.DATASET_INTERHUMAN)
    split_override = norm_path(getattr(data_cfg, "HUMAN3D_SPLIT_DIR", ""))
    if split_override:
        dataopt.human3d_path["split"] = split_override
        print(f"[Stage2-Modifier-Boundary-JointV1] override human3d split dir={split_override}")
    if args.datarate is not None:
        dataopt.datarate = float(args.datarate)
        print(f"[Stage2-Modifier-Boundary] override datarate={dataopt.datarate}")

    diff_cfg = get_config("./configs/diffset.yaml")
    train_opt = diff_cfg.TRAIN
    mot_cfg_path = norm_path(getattr(stage2_cfg, "MOT_CFG", "") if args.mot_cfg is None else args.mot_cfg)
    if mot_cfg_path is None:
        mot_cfg_path = "./configs/mot.yaml"
    model_opt = get_config(mot_cfg_path)
    print(f"[Stage2-Modifier-Boundary-JointV1] mot_cfg={mot_cfg_path} (r={int(model_opt.r)}, alpha={float(model_opt.alpha)})")

    train_opt.BATCH_SIZE = int(train_cfg.BATCH_SIZE)
    train_opt.EPOCHS = int(train_cfg.EPOCHS)
    train_opt.LR = float(train_cfg.LR)
    train_opt.NUM_WORKERS = int(train_cfg.NUM_WORKERS)
    train_drop_last = bool(getattr(train_cfg, "TRAIN_DROP_LAST", True))
    train_pad_to_bs = bool(getattr(train_cfg, "TRAIN_PAD_TO_BS", True))
    train_opt.RESUME = norm_path(train_cfg.RESUME if args.resume is None else args.resume)
    train_opt.CLEAR_LOG_DIR = bool(train_cfg.CLEAR_LOG_DIR if args.clear_log_dir is None else args.clear_log_dir)
    train_opt.LOG_DIR = norm_path(train_cfg.LOG_DIR if args.log_dir is None else args.log_dir)
    if train_opt.LOG_DIR is None:
        train_opt.LOG_DIR = "./checkpoints/newproj/actlearn_fullbody_stage2_modifier_boundary_jointv1_reroll"
    os.makedirs(train_opt.LOG_DIR, exist_ok=True)

    event_cache_train = norm_path(
        getattr(event_cfg_raw, "event_cache_train", None) if args.event_cache_train is None else args.event_cache_train
    )
    event_cache_val = norm_path(
        getattr(event_cfg_raw, "event_cache_val", None) if args.event_cache_val is None else args.event_cache_val
    )
    if not event_cache_train or not os.path.exists(event_cache_train):
        raise FileNotFoundError(f"Missing event_cache_train: {event_cache_train}")
    if not event_cache_val or not os.path.exists(event_cache_val):
        raise FileNotFoundError(f"Missing event_cache_val: {event_cache_val}")

    merged_path = os.path.join(train_opt.LOG_DIR, "merged_last.ckpt")
    if train_opt.RESUME is None and os.path.exists(merged_path):
        train_opt.RESUME = merged_path
        print(f"[Stage2-Modifier-Boundary] 自动接续知识库检查点: {train_opt.RESUME}")
    lock_path = norm_path(args.lock_path)
    if lock_path is None:
        lock_path = os.path.join(train_opt.LOG_DIR, "merged_last.lock")
    claim_registry = norm_path(args.claim_registry)
    if claim_registry is None:
        claim_registry = os.path.join(train_opt.LOG_DIR, "claim_registry.json")
    claim_dir = os.path.join(train_opt.LOG_DIR, "claim_tokens")
    rank, world_size = base._env_rank_world()
    is_primary_rank = rank == 0
    worker_group_id = norm_path(args.worker_id) or base._default_worker_group_id()
    worker_id = f"{worker_group_id}-r{rank}"
    stale_seconds = max(1, int(args.claim_stale_minutes)) * 60
    claim_assign_path = os.path.join(
        train_opt.LOG_DIR,
        f"claim_assign_{re.sub(r'[^A-Za-z0-9_.-]', '_', worker_group_id)}.json",
    )
    if claim_one:
        print(f"[Stage2-Modifier-Boundary] claim_one enabled | rank={rank}/{world_size} | worker_group={worker_group_id}")
        if claim_loop:
            print("[Stage2-Modifier-Boundary] claim_loop enabled: 将连续认领多个动词直至耗尽。")

    if train_opt.RESUME is None and train_opt.CLEAR_LOG_DIR:
        if claim_one:
            raise ValueError("--claim_one 模式下不允许 CLEAR_LOG_DIR=true，否则会破坏并行任务共享知识库。")
        base.clear_folder(train_opt.LOG_DIR)
        os.makedirs(train_opt.LOG_DIR, exist_ok=True)

    trained_verbs = []
    verb_best = {}
    resume_state_dict = None
    resume_state_verbs = []
    if train_opt.RESUME:
        print(f"恢复权重: {train_opt.RESUME}")
        resume_state_dict, trained_verbs, verb_best, resume_state_verbs = base._load_state_dict_and_meta(train_opt.RESUME)
        print(f"恢复权重中检测到actdb动词: {resume_state_verbs}")
        print(f"恢复到已训练动词: {trained_verbs}")
    else:
        print(f"从头训练 Stage2 modifier boundary (init_mode={init_mode})")
        if stage2_init_ckpt_path:
            print(f"[Stage2-Modifier-Boundary] 将使用 Stage2 初始化权重: {stage2_init_ckpt_path}")

    claim_pool_verbs = list(requested_verbs)

    def _claim_next(min_ts: int):
        if is_primary_rank:
            v = base._claim_one_verb(
                requested_verbs=claim_pool_verbs,
                merged_path=merged_path,
                registry_path=claim_registry,
                lock_path=lock_path,
                claim_dir=claim_dir,
                worker_id=worker_group_id,
                stale_seconds=stale_seconds,
            )
            ts = int(time.time())
            assign_obj = {"ready": True, "verb": v, "worker_group": worker_group_id, "ts": ts}
            base._atomic_write_json(claim_assign_path, assign_obj)
            return v, ts
        v, assign_obj = base._wait_for_claim_assignment(claim_assign_path, min_ts=min_ts)
        if assign_obj.get("worker_group") != worker_group_id:
            raise RuntimeError(
                f"Claim assignment worker_group mismatch: expected={worker_group_id}, got={assign_obj.get('worker_group')}"
            )
        return v, int(assign_obj.get("ts", 0))

    claimed_verb = None
    claim_ts_cursor = run_start_ts
    if claim_one and not claim_loop:
        claimed_verb, claim_ts_cursor = _claim_next(min_ts=run_start_ts)
        if claimed_verb is None:
            print("[Stage2-Modifier-Boundary] 无可认领的未训练动词，任务正常退出。")
            sys.exit(0)
        if is_primary_rank:
            print(f"[Stage2-Modifier-Boundary] worker_group={worker_group_id} 认领动词: {claimed_verb}")
        else:
            print(f"[Stage2-Modifier-Boundary] rank{rank} 收到认领动词: {claimed_verb}")
        requested_verbs = [claimed_verb]

    setup_verbs = claim_pool_verbs if (claim_one and claim_loop) else requested_verbs
    actdb_verbs = sorted(set(setup_verbs) | set(resume_state_verbs))
    net = PGenFullBodyStage2ModifierBoundaryJointV1(
        diff_cfg,
        model_opt,
        event_cfg=event_cfg,
        boundary_window_size=boundary_cfg["window_size"],
        boundary_alpha=boundary_cfg["alpha"],
        boundary_part_dims=boundary_layout["boundary_part_dims"],
        lower_boundary_include_root=boundary_layout["lower_boundary_include_root"],
        boundary_null_prob=boundary_cfg["null_prob"],
        boundary_apply_mode=boundary_cfg["apply_mode"],
        boundary_apply_frames=boundary_cfg["apply_frames"],
        boundary_apply_decay_frames=boundary_cfg["apply_decay_frames"],
        joint_enabled=joint_cfg["enabled"],
        joint_d_model=joint_cfg["d_model"],
        joint_n_layers=joint_cfg["n_layers"],
        joint_n_heads=joint_cfg["n_heads"],
        joint_stride=joint_cfg["stride"],
        joint_res_alpha=joint_cfg["res_alpha"],
    )
    net.load_modifier_stage1_checkpoint(stage1_modifier_ckpt)
    net.freeze_backbone()
    net.freeze_shared_modifier()

    actdb = base._build_multi_verb_actdb(model_opt, actdb_path, actdb_verbs, event_cfg=event_cfg)
    print(f"[Stage2-Modifier-Boundary] total actdb params: {sum(p.numel() for p in actdb.parameters())}")
    print(
        "[Stage2-Modifier-Boundary-JointV1] joint_cfg: "
        f"enabled={joint_cfg['enabled']} d_model={joint_cfg['d_model']} "
        f"layers={joint_cfg['n_layers']} heads={joint_cfg['n_heads']} "
        f"stride={joint_cfg['stride']} res_alpha={joint_cfg['res_alpha']} "
        f"filter_trigger_verbs={joint_cfg['filter_trigger_verbs']}"
    )
    if hasattr(net, "prepare_joint_modules"):
        jstats = net.prepare_joint_modules(actdb, actdb_verbs)
        print(
            "[Stage2-Modifier-Boundary-JointV1] prepare_joint_modules: "
            f"enabled={jstats['enabled']} added={jstats['added']} "
            f"existed={jstats['existed']} skipped_single_part={jstats['skipped_single_part']} "
            f"skipped_override={jstats.get('skipped_override', 0)}"
        )

    loaded_null_verbs = set()
    init_source_state_dict = None
    if resume_state_dict is not None:
        base._load_actdb_weights_into_model(actdb, resume_state_dict, tag=f"resume:{train_opt.RESUME}")
        loaded_null_verbs |= _extract_loaded_null_verbs_from_state(resume_state_dict)
        init_source_state_dict = resume_state_dict
    elif stage2_init_ckpt_path:
        init_state_dict, _, _, _ = base._load_state_dict_and_meta(stage2_init_ckpt_path)
        base._load_actdb_weights_into_model(actdb, init_state_dict, tag=f"stage2_init:{stage2_init_ckpt_path}")
        loaded_null_verbs |= _extract_loaded_null_verbs_from_state(init_state_dict)
        init_source_state_dict = init_state_dict

    if donor_init_missing_branches and init_source_state_dict is not None:
        active_parts_by_verb = {str(v): verb_to_active_parts_fullbody(str(v)) for v in actdb_verbs}
        _init_missing_actdb_keys_from_donors(
            actdb,
            source_state_dict=init_source_state_dict,
            verbs=actdb_verbs,
            active_parts_by_verb=active_parts_by_verb,
        )

    stage1_shared_null = _extract_stage1_shared_null_boundary(
        stage1_modifier_ckpt,
        g_dim_hint=int(net.boundary_gcond_dim),
    )
    _init_missing_null_boundary_from_stage1(
        actdb,
        actdb_verbs,
        stage1_shared_null=stage1_shared_null,
        loaded_null_verbs=loaded_null_verbs,
    )

    train_dataset = EventStage2BoundaryDataset(
        dataopt,
        event_cache_train,
        split="train",
        event_cfg=event_cfg,
        boundary_window_size=boundary_cfg["window_size"],
    )
    val_dataset = EventStage2BoundaryDataset(
        dataopt,
        event_cache_val,
        split="val",
        event_cfg=event_cfg,
        boundary_window_size=boundary_cfg["window_size"],
    )

    round_idx = 0
    while True:
        if claim_one and claim_loop:
            claimed_verb, claim_ts_cursor = _claim_next(min_ts=claim_ts_cursor + 1)
            if claimed_verb is None:
                print("[Stage2-Modifier-Boundary] claim_loop: 无剩余未训练动词，结束。")
                break
            if is_primary_rank:
                print(f"[Stage2-Modifier-Boundary] claim_loop 认领动词: {claimed_verb}")
            else:
                print(f"[Stage2-Modifier-Boundary] rank{rank} claim_loop 收到动词: {claimed_verb}")
            verbs_this_round = [claimed_verb]
        else:
            if round_idx > 0:
                break
            verbs_this_round = requested_verbs

        for verb in verbs_this_round:
            claimed_this_verb = bool(claim_one and claimed_verb == verb)
            try:
                if verb in trained_verbs:
                    print(f"\n[Stage2-Modifier-Boundary] 跳过已训练动词: {verb}")
                    if claimed_this_verb and is_primary_rank:
                        base._release_claim(claim_registry, lock_path, claim_dir, verb, worker_group_id, status="already_trained")
                    continue

                if (
                    bool(joint_cfg["enabled"])
                    and bool(joint_cfg["filter_trigger_verbs"])
                    and (not _verb_triggers_joint(verb))
                ):
                    print(f"\n[Stage2-Modifier-Boundary-JointV1] 跳过不触发 joint 的动词: {verb}")
                    if claimed_this_verb and is_primary_rank:
                        base._release_claim(
                            claim_registry,
                            lock_path,
                            claim_dir,
                            verb,
                            worker_group_id,
                            status="skip_non_joint_verb",
                        )
                    continue

                active_parts = verb_to_active_parts_fullbody(verb)
                scratch_branch_ids = []
                scratch_joint = False
                if init_source_state_dict is not None:
                    scratch_branch_ids = _infer_scratch_branch_ids_from_source_state(
                        init_source_state_dict,
                        verb,
                        active_parts,
                    )
                    scratch_joint = _infer_scratch_joint_from_source_state(
                        init_source_state_dict,
                        verb,
                        active_parts,
                    )
                print(f"\n[Stage2-Modifier-Boundary] 开始训练动词: {verb} active_parts={active_parts}")
                print(
                    f"[Stage2-Modifier-Boundary] {verb} scratch_branch_ids={scratch_branch_ids} "
                    f"scratch_joint={scratch_joint}"
                )
                val_dataset.update_lst(verb, train_opt.BATCH_SIZE, pad_to_bs=False)
                train_dataset.update_lst(verb, train_opt.BATCH_SIZE, pad_to_bs=train_pad_to_bs)
                base._drop_all_zero_gpmask_samples(train_dataset, split_name="train", verb=verb)
                base._drop_all_zero_gpmask_samples(val_dataset, split_name="val", verb=verb)
                print(f"[{verb}] train/val cached samples: {len(train_dataset)}/{len(val_dataset)}")
                if len(train_dataset) < 1 or len(val_dataset) < 1:
                    print(f"[Stage2-Modifier-Boundary] 跳过 {verb}: cached train/val 为空")
                    if claimed_this_verb and is_primary_rank:
                        base._release_claim(claim_registry, lock_path, claim_dir, verb, worker_group_id, status="empty_cached_dataset")
                    continue

                datamodule = DataModule(
                    train_opt,
                    train_dataset=train_dataset,
                    val_dataset=val_dataset,
                    event_cfg=event_cfg,
                    train_drop_last=train_drop_last,
                    boundary_window_size=boundary_cfg["window_size"],
                )
                litmodel = BoundaryLitModel(
                    train_opt,
                    net,
                    actdb,
                    act_name=verb,
                    active_parts=active_parts,
                    lr=train_opt.LR,
                    stage2_cfg=stage2_cfg,
                    event_cfg=event_cfg_raw,
                    scratch_branch_ids=scratch_branch_ids,
                    scratch_joint=scratch_joint,
                )
                best_callback = base.InMemoryBestCheckpoint(monitor="val/loss", mode="min")
                stage_callback = base.StageTransitionCallback()
                callbacks = [best_callback, stage_callback, TQDMProgressBar()]
                early_stop_patience = int(getattr(train_cfg, "EARLY_STOP_PATIENCE", 25))
                if early_stop_patience > 0:
                    early_stop_callback = EarlyStopping(
                        monitor="val/loss",
                        mode="min",
                        patience=early_stop_patience,
                        strict=True,
                        verbose=True,
                    )
                    callbacks.insert(2, early_stop_callback)
                else:
                    print(
                        f"[Stage2-Modifier-Boundary] EarlyStopping disabled "
                        f"(EARLY_STOP_PATIENCE={early_stop_patience})"
                    )

                trainer = pl.Trainer(
                    max_epochs=train_opt.EPOCHS,
                    accelerator="auto",
                    devices="auto",
                    callbacks=callbacks,
                    check_val_every_n_epoch=int(train_cfg.CHECK_VAL_EVERY_N_EPOCH),
                    default_root_dir=train_opt.LOG_DIR,
                    num_sanity_val_steps=int(train_cfg.NUM_SANITY_VAL_STEPS),
                    strategy=str(train_cfg.DDP_STRATEGY),
                    enable_checkpointing=False,
                )
                trainer.fit(model=litmodel, datamodule=datamodule)

                state_to_save = best_callback.best_state_dict or litmodel.state_dict()
                ckpt_path = os.path.join(train_opt.LOG_DIR, f"verb_{verb}_best.ckpt")
                payload = {
                    "state_dict": state_to_save,
                    "trained_verbs": sorted(set(trained_verbs + [verb])),
                    "last_trained_verb": verb,
                    "verb_best": {**verb_best, verb: float(best_callback.best_value)},
                    "stage1_modifier_ckpt": stage1_modifier_ckpt,
                    "stage2_init_ckpt": stage2_init_ckpt_path,
                    "boundary_window_size": int(boundary_cfg["window_size"]),
                    "boundary_alpha": float(boundary_cfg["alpha"]),
                    "boundary_null_prob": float(boundary_cfg["null_prob"]),
                    "boundary_apply_mode": str(boundary_cfg["apply_mode"]),
                    "boundary_apply_frames": int(boundary_cfg["apply_frames"]),
                    "boundary_apply_decay_frames": int(boundary_cfg["apply_decay_frames"]),
                    "boundary_part_dims": tuple(int(v) for v in boundary_layout["boundary_part_dims"]),
                    "lower_boundary_include_root": bool(boundary_layout["lower_boundary_include_root"]),
                }
                base.torch.save(payload, ckpt_path)
                base._merge_single_verb_checkpoint(ckpt_path, merged_path, verb)
                try:
                    os.remove(ckpt_path)
                except OSError as exc:
                    print(f"[Stage2-Modifier-Boundary] 警告: merge 后删除临时单动词检查点失败 {ckpt_path}: {exc}")
                trained_verbs.append(verb)
                verb_best[verb] = float(best_callback.best_value)
                print(
                    f"[Stage2-Modifier-Boundary] 完成 {verb}: best_val={best_callback.best_value:.6f} "
                    f"epoch={best_callback.best_epoch} -> merged into {merged_path}"
                )
                if claimed_this_verb and is_primary_rank:
                    base._release_claim(claim_registry, lock_path, claim_dir, verb, worker_group_id, status="done")
            except Exception:
                if claimed_this_verb and is_primary_rank:
                    try:
                        base._release_claim(claim_registry, lock_path, claim_dir, verb, worker_group_id, status="failed")
                    except Exception:
                        pass
                raise

        round_idx += 1

    base._cleanup_temp_verb_ckpts(train_opt.LOG_DIR)
    print(f"[Stage2-Modifier-Boundary] merged checkpoint: {merged_path}")


if __name__ == "__main__":
    main()
