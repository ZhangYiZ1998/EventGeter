"""Train a root-motion predictor from aligned lower-body motion cues.

Versions V1--V4 consume normalized rotations from padded 30-fps motion sequences and
supervise different root-position, root-velocity, global-motion, contact, or foot-motion
objectives. The entry point selects the architecture and loss weights from YAML.

Inputs: Root-predictor YAML plus Human3D-style train/validation motions loaded by
    ``OnePersonDataset``; optionally a Lightning or model-only checkpoint.
Outputs: ``best-*.ckpt`` selected by ``val/loss`` and ``last.ckpt`` under the configured
    log directory. Lightning checkpoints store ``state_dict`` keys under ``net.`` and full
    trainer state; raw model mappings are also accepted for weight-only initialization.

Example:
    python common/event_processing/trainfile/train/train_root_predictor.py \
        --cfg common/event_processing/configs/root_predictor.yaml --version v4
"""

import argparse
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

import lightning.pytorch as pl
import torch
from lightning.pytorch.callbacks import ModelCheckpoint, TQDMProgressBar
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader, Dataset

from common.datautil import align_start_full_joints, clear_folder, get_optimizer
from common.rawdatautil import get_config
from data.datasetutil import MotionNormalizer
from data.motiondataset import CosineWarmupScheduler, OnePersonDataset
from newproj.models.root_predictor import LEG_JOINT_IDS_NO_ROOT, RootMotionPredictorV2, RootMotionPredictorV3, RootMotionPredictorV4, RootPosPredictorV1

torch.set_float32_matmul_precision("high")


def _cfg_get(cfg, key, default):
    return getattr(cfg, key, default)


def parse_args():
    parser = argparse.ArgumentParser("Train root predictor from aligned lower-body motion cues")
    parser.add_argument(
        "--cfg",
        type=str,
        default="newproj/configs/root_predictor.yaml",
        help="Root predictor config YAML path.",
    )
    parser.add_argument("--version", type=str, default=None, choices=["v1", "v2", "v3", "v4"])
    parser.add_argument("--log_dir", type=str, default=None)
    parser.add_argument("--resume", type=str, default=None)
    parser.add_argument("--onlyweights", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--clear_log_dir", action=argparse.BooleanOptionalAction, default=None)
    return parser.parse_args()


class RootPredictorDataset(Dataset):
    """Expose motion tensors from ``OnePersonDataset`` with all-real time masks.

    Args:
        opt: Dataset configuration consumed by ``OnePersonDataset``.
        split: Dataset split name, normally ``"train"`` or ``"val"``.

    Returns:
        Individual indexing yields ``(motion, timemask)``. ``motion`` is a floating tensor
        ``[T,J,C]`` at the source 30-fps rate, and bool ``timemask[T]`` is true for every
        unpadded frame. Padding is introduced only by :func:`collate`.
    """

    def __init__(self, opt, split="train"):
        base = OnePersonDataset(opt, split=split)
        self.data = base.data

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        move = self.data[idx]
        motion = move["motion"]
        timemask = torch.ones(motion.shape[0], dtype=torch.bool)
        return motion, timemask


def collate(batch):
    """Pad, crop, and start-align a batch of root-predictor motions.

    Args:
        batch: Sequence of ``(motion[T,J,C], timemask[T])`` pairs. Motion channels follow
            ``position[0:3] + velocity[3:6] + rot6d[6:12]``.

    Returns:
        A floating motion tensor ``[B,T_max,22,12]`` and bool validity mask
        ``[B,T_max]``. True denotes a real frame and false denotes right padding. Motions
        are aligned to their valid starting pose after zero padding.
    """

    motion, timemask = zip(*batch)
    motion = pad_sequence(motion, batch_first=True)
    motion = motion[:, :, :22, :12]
    timemask = pad_sequence(timemask, batch_first=True)
    motion = align_start_full_joints(motion, timemask=timemask)
    return motion, timemask


class DataModule(pl.LightningDataModule):
    """Construct padded train and validation loaders for root prediction."""

    def __init__(self, train_opt, data_opt):
        super().__init__()
        self.opt = train_opt
        self.data_opt = data_opt

    def setup(self, stage=None):
        self.train_dataset = RootPredictorDataset(self.data_opt, split="train")
        self.val_dataset = RootPredictorDataset(self.data_opt, split="val")

    def train_dataloader(self):
        return DataLoader(
            self.train_dataset,
            batch_size=self.opt.BATCH_SIZE,
            num_workers=self.opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=True,
            drop_last=True,
            collate_fn=collate,
        )

    def val_dataloader(self):
        return DataLoader(
            self.val_dataset,
            batch_size=self.opt.BATCH_SIZE,
            num_workers=self.opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=False,
            drop_last=False,
            collate_fn=collate,
        )


def build_contact_ids(motion_raw: torch.Tensor, timemask: torch.Tensor, y_th: float, v_th: float) -> torch.Tensor:
    """Classify four foot joints as airborne, contact, or supporting.

    Args:
        motion_raw: Unnormalized float motion ``[B,T,22,12]`` with joint position in
            channels ``0:3`` and velocity in ``3:6``.
        timemask: Bool validity mask ``[B,T]`` where true marks a real frame.
        y_th: Maximum foot height above the frame's lowest joint for contact.
        v_th: Maximum velocity norm for a contacted foot to count as support.

    Returns:
        Int64 contact IDs ``[B,T,4]`` ordered by joints ``[7,8,10,11]``: ``0`` airborne
        (and padding), ``1`` contact, and ``2`` support.

    Notes:
        The thresholds and class definition intentionally match
        ``newproj.models.legrot_contact`` so training and inference encode support
        identically.
    """

    pos = motion_raw[:, :, :22, 0:3]
    vel = motion_raw[:, :, :22, 3:6]
    y0 = pos[:, :, :, 1].min(dim=2).values  # [B,T]
    foot_joint_ids = [7, 8, 10, 11]
    foot_y = pos[:, :, foot_joint_ids, 1]  # [B,T,4]
    foot_speed = torch.linalg.norm(vel[:, :, foot_joint_ids, :], dim=-1)  # [B,T,4]
    contact = (foot_y - y0.unsqueeze(-1)) < float(y_th)
    support = contact & (foot_speed < float(v_th))
    out = torch.zeros_like(foot_speed, dtype=torch.long)
    out[contact] = 1
    out[support] = 2
    out = out.masked_fill(~timemask.unsqueeze(-1), 0)
    return out


class LitRootPredictor(pl.LightningModule):
    """Prepare normalized motion cues and dispatch version-specific root losses.

    V1 predicts root position from leg/root rotations and discrete contact; V2 predicts
    root motion from leg rotations and contact; V3 predicts root velocity from leg, spine,
    and root rotations; V4 predicts a frame-0-relative trajectory and applies SMPL FK.
    V3's implemented foot terms are support-weighted root translation/velocity surrogates,
    whereas V4 evaluates reconstructed foot motion through FK.
    """

    def __init__(self, train_opt, model_version: str, lr: float, model_cfg):
        super().__init__()
        self.opt = train_opt
        self.model_version = model_version
        self.lr = lr
        self.normalizer = MotionNormalizer("human3d")

        base_kwargs = dict(
            d_model=int(model_cfg.D_MODEL),
            n_heads=int(model_cfg.N_HEADS),
            n_layers=int(model_cfg.N_LAYERS),
            d_ff=int(model_cfg.D_FF),
            dropout=float(model_cfg.DROPOUT),
            contact_y_th=float(model_cfg.CONTACT_Y_TH),
            contact_v_th=float(model_cfg.CONTACT_V_TH),
            contact_tau_y=float(model_cfg.CONTACT_TAU_Y),
            contact_tau_v=float(model_cfg.CONTACT_TAU_V),
            smpl_model_path=str(model_cfg.SMPL_MODEL_PATH),
        )
        if self.model_version == "v1":
            self.net = RootPosPredictorV1(
                root_pos_is_normalized=bool(_cfg_get(model_cfg, "ROOT_POS_IS_NORMALIZED", True)),
                contact_emb_dim=int(_cfg_get(model_cfg, "CONTACT_EMB_DIM", 16)),
                **base_kwargs,
            )
        elif self.model_version == "v2":
            self.net = RootMotionPredictorV2(
                project_rot6d=bool(_cfg_get(model_cfg, "PROJECT_ROT6D", False)),
                root_delta_is_normalized=bool(_cfg_get(model_cfg, "ROOT_DELTA_IS_NORMALIZED", True)),
                contact_emb_dim=int(_cfg_get(model_cfg, "CONTACT_EMB_DIM", 16)),
                **base_kwargs,
            )
        elif self.model_version == "v3":
            self.net = RootMotionPredictorV3(
                root_vel_is_normalized=bool(_cfg_get(model_cfg, "ROOT_VEL_IS_NORMALIZED", True)),
                include_root_rot6d_input=bool(_cfg_get(model_cfg, "INCLUDE_ROOT_ROT6D_INPUT", True)),
                foot_loss_floor=float(_cfg_get(model_cfg, "FOOT_LOSS_FLOOR", 0.1)),
                **base_kwargs,
            )
        elif self.model_version == "v4":
            self.net = RootMotionPredictorV4(
                include_root_rot6d_input=bool(_cfg_get(model_cfg, "INCLUDE_ROOT_ROT6D_INPUT", True)),
                foot_loss_floor=float(_cfg_get(model_cfg, "FOOT_LOSS_FLOOR", 0.1)),
                **base_kwargs,
            )
        else:
            raise ValueError(f"Unsupported model_version: {self.model_version}")

    def _prepare_inputs(self, batch):
        """Normalize motion and derive architecture-specific rotation/contact inputs.

        Args:
            batch: ``(motion_raw, timemask)`` from :func:`collate`, with float
                ``motion_raw[B,T,22,12]`` and bool ``timemask[B,T]`` true at valid frames.

        Returns:
            Dictionary on the input device containing raw and normalized motion plus the
            validity mask. V1/V2 add normalized leg ``[B,T,8,6]`` and root ``[B,T,6]``
            rotations and int64 contacts ``[B,T,4]``. V3/V4 instead add normalized spine
            ``[B,T,5,6]``, leg, and root rotations and do not build contact IDs here.
        """

        motion_raw, timemask = batch
        motion_raw = motion_raw[:, :, :22, :12].contiguous()
        mean = self.normalizer.motion_mean.to(device=motion_raw.device, dtype=motion_raw.dtype)[..., : motion_raw.shape[-1]]
        std = self.normalizer.motion_std.to(device=motion_raw.device, dtype=motion_raw.dtype)[..., : motion_raw.shape[-1]].clamp_min(1e-8)
        motion_norm = (motion_raw - mean) / std
        timemask = timemask.bool()
        inputs = {
            "motion_raw": motion_raw,
            "motion_norm": motion_norm,
            "timemask": timemask,
        }
        if self.model_version in {"v3", "v4"}:
            spine_rot6d_norm, leg_rot6d_norm, root_rot6d_norm = RootMotionPredictorV3.extract_inputs_from_motion_norm(
                motion_norm
            )
            inputs.update(
                spine_rot6d_norm=spine_rot6d_norm,
                leg_rot6d_norm=leg_rot6d_norm,
                root_rot6d_norm=root_rot6d_norm,
            )
            return inputs

        leg_rot6d_norm = motion_norm[:, :, LEG_JOINT_IDS_NO_ROOT, 6:12].contiguous()
        root_rot6d_norm = motion_norm[:, :, 0, 6:12].contiguous()
        contact_ids = build_contact_ids(
            motion_raw=motion_raw,
            timemask=timemask,
            y_th=float(self.net.contact_y_th),
            v_th=float(self.net.contact_v_th),
        )
        inputs.update(
            leg_rot6d_norm=leg_rot6d_norm,
            root_rot6d_norm=root_rot6d_norm,
            contact_ids=contact_ids,
        )
        return inputs

    def _compute_loss(self, batch):
        """Run the selected root architecture and its configured weighted losses.

        Args:
            batch: Padded raw motion and true-for-valid time mask from :func:`collate`.

        Returns:
            Tuple ``(loss, losses)`` containing a scalar differentiable total and a mapping
            of scalar component metrics. V1/V2 expose ``d18_global_pos_mse`` as the primary
            progress metric; V3/V4 expose ``root_pos_mse``.

        Notes:
            V3 currently receives rotation and normalized-motion arguments required by the
            shared model API, but its implemented loss does not use them for SMPL FK. V4
            does reconstruct rotations and uses FK for foot losses.
        """

        inputs = self._prepare_inputs(batch)

        if self.model_version == "v1":
            _, loss, losses = self.net.forward_with_loss(
                leg_rot6d=inputs["leg_rot6d_norm"],
                root_rot6d=inputs["root_rot6d_norm"],
                motion_gt=inputs["motion_raw"],
                motion_gt_norm=inputs["motion_norm"],
                contact_ids=inputs["contact_ids"],
                key_padding_mask=inputs["timemask"],
                w_global_pos=float(self.opt.W_GLOBAL_POS),
                w_global_vel=float(self.opt.W_GLOBAL_VEL),
                w_contact=float(self.opt.W_CONTACT),
                w_root_pos=float(self.opt.W_ROOT_POS),
            )
        elif self.model_version == "v2":
            _, loss, losses = self.net.forward_with_loss(
                leg_rot6d=inputs["leg_rot6d_norm"],
                motion_gt=inputs["motion_raw"],
                motion_gt_norm=inputs["motion_norm"],
                contact_ids=inputs["contact_ids"],
                key_padding_mask=inputs["timemask"],
                w_global_pos=float(self.opt.W_GLOBAL_POS),
                w_global_vel=float(self.opt.W_GLOBAL_VEL),
                w_contact=float(self.opt.W_CONTACT),
                w_rot6d=float(self.opt.W_ROT6D),
            )
        else:
            _, loss, losses = self.net.forward_with_loss(
                leg_rot6d=inputs["leg_rot6d_norm"],
                spine_rot6d=inputs["spine_rot6d_norm"],
                root_rot6d=inputs["root_rot6d_norm"],
                motion_gt=inputs["motion_raw"],
                motion_gt_norm=inputs["motion_norm"],
                key_padding_mask=inputs["timemask"],
                w_root_pos=float(self.opt.W_ROOT_POS),
                w_root_vel=float(self.opt.W_ROOT_VEL),
                w_foot_pos=float(self.opt.W_FOOT_POS),
                w_foot_vel=float(self.opt.W_FOOT_VEL),
                w_smooth=float(self.opt.W_SMOOTH),
            )
        return loss, losses

    def _primary_metric_name(self) -> str:
        if self.model_version in {"v3", "v4"}:
            return "root_pos_mse"
        return "d18_global_pos_mse"

    def training_step(self, batch, batch_idx):
        loss, losses = self._compute_loss(batch)
        primary_metric = self._primary_metric_name()
        self.log("train/loss", loss, prog_bar=True, on_epoch=True, sync_dist=True)
        for k, v in losses.items():
            self.log(f"train/{k}", v, prog_bar=(k == primary_metric), on_epoch=True, sync_dist=True)
        return loss

    def validation_step(self, batch, batch_idx):
        loss, losses = self._compute_loss(batch)
        primary_metric = self._primary_metric_name()
        self.log("val/loss", loss, prog_bar=True, on_epoch=True, sync_dist=True)
        for k, v in losses.items():
            self.log(f"val/{k}", v, prog_bar=(k == primary_metric), on_epoch=True, sync_dist=True)
        return loss

    def configure_optimizers(self):
        optimizer = get_optimizer(self.net, self.lr, 1e-5)
        scheduler = CosineWarmupScheduler(
            optimizer=optimizer, warmup=10, max_iters=self.opt.EPOCHS, verbose=True
        )
        return [optimizer], [scheduler]


def main():
    """Resolve configs, initialize/resume a model version, and run Lightning training.

    A weight-only resume strips ``net.`` when present, loads with ``strict=False``, prints
    missing/unexpected counts, and starts fresh optimizer state; it does not reject zero
    compatible tensors. A full resume passes the checkpoint to Lightning. Fresh runs may
    clear the configured log directory and save best-``val/loss`` plus last checkpoints.

    Raises:
        ValueError: If the requested model version is outside V1--V4.
    """

    args = parse_args()
    root_cfg = get_config(args.cfg, merge=False)
    model_cfg = root_cfg.MODEL
    train_cfg = root_cfg.TRAIN
    loss_cfg = root_cfg.LOSS
    data_cfg = root_cfg.DATA

    def norm_path(p):
        if p is None:
            return None
        ps = str(p).strip()
        return ps if ps else None

    dataopt = get_config("configs/datasets.yaml")
    dataopt.dataset_human3d = bool(data_cfg.DATASET_HUMAN3D)
    dataopt.dataset_interx = bool(data_cfg.DATASET_INTERX)
    dataopt.dataset_interhuman = bool(data_cfg.DATASET_INTERHUMAN)

    diff_cfg = get_config("./configs/diffset.yaml")
    train_opt = diff_cfg.TRAIN

    model_version = str(model_cfg.VERSION if args.version is None else args.version)
    if model_version not in {"v1", "v2", "v3", "v4"}:
        raise ValueError(f"MODEL.VERSION must be v1, v2, v3 or v4, got: {model_version}")

    train_opt.BATCH_SIZE = int(train_cfg.BATCH_SIZE)
    train_opt.EPOCHS = int(train_cfg.EPOCHS)
    train_opt.LR = float(train_cfg.LR)
    train_opt.NUM_WORKERS = int(train_cfg.NUM_WORKERS)
    train_opt.RESUME = norm_path(train_cfg.RESUME if args.resume is None else args.resume)
    train_opt.ONLYWEIGHTS = bool(train_cfg.ONLYWEIGHTS if args.onlyweights is None else args.onlyweights)
    train_opt.CLEAR_LOG_DIR = bool(train_cfg.CLEAR_LOG_DIR if args.clear_log_dir is None else args.clear_log_dir)

    train_opt.W_GLOBAL_POS = float(_cfg_get(loss_cfg, "W_GLOBAL_POS", 1.0))
    train_opt.W_GLOBAL_VEL = float(_cfg_get(loss_cfg, "W_GLOBAL_VEL", 1.0))
    train_opt.W_CONTACT = float(_cfg_get(loss_cfg, "W_CONTACT", 0.5))
    train_opt.W_ROOT_POS = float(_cfg_get(loss_cfg, "W_ROOT_POS", 1.0))
    train_opt.W_ROT6D = float(_cfg_get(loss_cfg, "W_ROT6D", 0.25))
    train_opt.W_ROOT_VEL = float(_cfg_get(loss_cfg, "W_ROOT_VEL", 1.0))
    train_opt.W_FOOT_POS = float(_cfg_get(loss_cfg, "W_FOOT_POS", 1.0))
    train_opt.W_FOOT_VEL = float(_cfg_get(loss_cfg, "W_FOOT_VEL", 1.0))
    train_opt.W_SMOOTH = float(_cfg_get(loss_cfg, "W_SMOOTH", 0.0))

    train_opt.LOG_DIR = norm_path(train_cfg.LOG_DIR if args.log_dir is None else args.log_dir)
    if train_opt.LOG_DIR is None:
        train_opt.LOG_DIR = f"./checkpoints/newproj/root_predictor_{model_version}"

    litmodel = LitRootPredictor(train_opt, model_version=model_version, lr=train_opt.LR, model_cfg=model_cfg)

    if train_opt.RESUME:
        if train_opt.ONLYWEIGHTS:
            print(f"[rootpred] 仅恢复权重: {train_opt.RESUME}")
            ckpt = torch.load(train_opt.RESUME, map_location="cpu")
            state = ckpt.get("state_dict", ckpt)
            if any(k.startswith("net.") for k in state.keys()):
                state = {k[len('net.'):]: v for k, v in state.items() if k.startswith("net.")}
            missing, unexpected = litmodel.net.load_state_dict(state, strict=False)
            print(f"[rootpred] missing={len(missing)}, unexpected={len(unexpected)}")
            resume_ckpt = None
        else:
            print(f"[rootpred] 完整恢复训练: {train_opt.RESUME}")
            resume_ckpt = train_opt.RESUME
    else:
        print("[rootpred] 从头训练")
        if train_opt.CLEAR_LOG_DIR:
            print(f"[rootpred] clear log dir: {train_opt.LOG_DIR}")
            clear_folder(train_opt.LOG_DIR)
        else:
            os.makedirs(train_opt.LOG_DIR, exist_ok=True)
            print(f"[rootpred] 保留已有日志目录内容: {train_opt.LOG_DIR}")
        resume_ckpt = None

    datamodule = DataModule(train_opt, dataopt)
    best_ckpt = ModelCheckpoint(
        dirpath=train_opt.LOG_DIR,
        filename="best-{epoch:02d}-{val_loss:.6f}",
        monitor="val/loss",
        mode="min",
        save_top_k=1,
        auto_insert_metric_name=False,
    )
    last_ckpt = ModelCheckpoint(
        dirpath=train_opt.LOG_DIR,
        filename="last",
        save_top_k=0,
        save_last=True,
    )

    trainer = pl.Trainer(
        max_epochs=train_opt.EPOCHS,
        accelerator="auto",
        devices="auto",
        callbacks=[best_ckpt, last_ckpt, TQDMProgressBar()],
        check_val_every_n_epoch=int(train_cfg.CHECK_VAL_EVERY_N_EPOCH),
        default_root_dir=train_opt.LOG_DIR,
        num_sanity_val_steps=int(train_cfg.NUM_SANITY_VAL_STEPS),
        strategy=str(train_cfg.DDP_STRATEGY),
    )
    trainer.fit(model=litmodel, datamodule=datamodule, ckpt_path=resume_ckpt)


if __name__ == "__main__":
    main()
