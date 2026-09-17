"""Train the caption-to-total-duration distribution predictor.

The model uses frozen CLIP caption features to predict a Gaussian mean and scale in
natural-log duration space. Ground truth and reported errors are raw 30-fps frame counts.

Inputs: A YAML config, train/validation JSONL datasets, and optionally a Lightning or
    model-only checkpoint. Each JSONL row minimally contains ``caption`` and positive
    ``total_dura``.
Outputs: Best-``val/loss`` and last Lightning checkpoints under ``TRAIN.LOG_DIR`` with a
    ``state_dict`` (normally ``model.*`` keys) and full trainer state.

Example:
    python common/event_processing/trainfile/train/train_text_total_dura_predictor.py \
        --cfg common/event_processing/configs/archive_20260506/text_total_dura_raw30.yaml
"""

import argparse
import json
import os
import sys
from typing import Any, Dict, List

import lightning.pytorch as pl
import torch
from lightning.pytorch.callbacks import EarlyStopping, ModelCheckpoint, TQDMProgressBar
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
from torch.utils.data import DataLoader, Dataset

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from common.datautil import clear_folder, get_config
from newproj.models.text_total_dura_predictor import TextTotalDuraPredictor, total_dura_distribution_loss


def parse_args():
    parser = argparse.ArgumentParser('Train text->total_dura predictor')
    parser.add_argument('--cfg', type=str, default='newproj/configs/text_total_dura_raw30.yaml')
    parser.add_argument('--log_dir', type=str, default=None)
    parser.add_argument('--resume', type=str, default=None)
    parser.add_argument('--onlyweights', action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument('--clear_log_dir', action=argparse.BooleanOptionalAction, default=None)
    return parser.parse_args()


class TextTotalDuraDataset(Dataset):
    """Load valid caption/total-frame records from UTF-8 JSONL.

    Args:
        jsonl_path: JSONL path whose rows contain a nonblank ``caption`` and positive
            ``total_dura`` measured in raw 30-fps frames.
        max_samples: Positive values keep the first records; nonpositive values keep all
            valid rows.

    Raises:
        FileNotFoundError: If ``jsonl_path`` does not exist.
        RuntimeError: If filtering leaves no records.
    """

    def __init__(self, jsonl_path: str, max_samples: int = -1):
        if not os.path.exists(jsonl_path):
            raise FileNotFoundError(jsonl_path)
        self.records: List[Dict[str, Any]] = []
        with open(jsonl_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if int(rec.get('total_dura', 0)) <= 0:
                    continue
                if not str(rec.get('caption', '')).strip():
                    continue
                self.records.append(rec)
        if max_samples > 0:
            self.records = self.records[: int(max_samples)]
        if not self.records:
            raise RuntimeError(f'No valid samples found in {jsonl_path}')

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        return self.records[idx]


def collate_fn(batch: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Collate total-duration records without temporal padding.

    Args:
        batch: JSONL records containing ``caption`` and raw-frame ``total_dura`` plus
            optional ``name`` and ``source_line_idx`` metadata.

    Returns:
        Dictionary with caption/name lists, integer line-index metadata, and float32 CPU
        ``total_dura[B]`` in raw 30-fps frames. The model also uses this tensor to choose
        its execution device.
    """

    return {
        'captions': [str(x['caption']) for x in batch],
        'total_dura': torch.tensor([float(x['total_dura']) for x in batch], dtype=torch.float32),
        'names': [str(x.get('name', '')) for x in batch],
        'line_indices': [int(x.get('source_line_idx', -1)) for x in batch],
    }


class PredictorDataModule(pl.LightningDataModule):
    """Construct train and validation loaders for total-duration regression."""

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.train_ds = None
        self.val_ds = None

    def setup(self, stage=None):
        self.train_ds = TextTotalDuraDataset(str(self.cfg.DATA.TRAIN_JSONL), int(self.cfg.DATA.MAX_TRAIN_SAMPLES))
        self.val_ds = TextTotalDuraDataset(str(self.cfg.DATA.VAL_JSONL), int(self.cfg.DATA.MAX_VAL_SAMPLES))

    def train_dataloader(self):
        return DataLoader(self.train_ds, batch_size=int(self.cfg.TRAIN.BATCH_SIZE), shuffle=True, drop_last=True, pin_memory=True, num_workers=int(self.cfg.TRAIN.NUM_WORKERS), collate_fn=collate_fn)

    def val_dataloader(self):
        return DataLoader(self.val_ds, batch_size=int(self.cfg.TRAIN.BATCH_SIZE), shuffle=False, drop_last=False, pin_memory=True, num_workers=int(self.cfg.TRAIN.NUM_WORKERS), collate_fn=collate_fn)


class LitPredictor(pl.LightningModule):
    """Optimize Gaussian log-duration NLL and log frame-domain diagnostics."""

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.model = TextTotalDuraPredictor(cfg)

    def _forward_batch(self, batch: Dict[str, Any]) -> Dict[str, torch.Tensor]:
        device_batch = {k: (v.to(self.device) if torch.is_tensor(v) else v) for k, v in batch.items()}
        return self.model(device_batch)

    def _shared_step(self, batch: Dict[str, Any], prefix: str) -> torch.Tensor:
        """Evaluate and log one total-duration training or validation batch.

        Args:
            batch: Collated dictionary with captions and float32 ``total_dura[B]`` raw
                30-fps frame counts.
            prefix: Lightning metric namespace, normally ``"train"`` or ``"val"``.

        Returns:
            Scalar Gaussian negative-log-likelihood in natural-log frame space. Logged MAE
            is in raw frames and ``mean_sigma_log_dura`` is dimensionless log-space scale.
        """

        out = self._forward_batch(batch)
        losses = total_dura_distribution_loss(out['total_log_dura_mu'], out['total_log_dura_sigma'], batch['total_dura'].to(self.device))
        self.log(f'{prefix}/loss', losses['loss'], prog_bar=(prefix == 'val'), on_epoch=True, sync_dist=True)
        self.log(f'{prefix}/mae_total_dura', losses['mae_total_dura'], on_epoch=True, sync_dist=True)
        self.log(f'{prefix}/mean_sigma_log_dura', losses['mean_sigma_log_dura'], on_epoch=True, sync_dist=True)
        return losses['loss']

    def training_step(self, batch, batch_idx):
        return self._shared_step(batch, 'train')

    def validation_step(self, batch, batch_idx):
        return self._shared_step(batch, 'val')

    def configure_optimizers(self):
        lr = float(self.cfg.TRAIN.LR)
        wd = float(self.cfg.TRAIN.WEIGHT_DECAY)
        optimizer = AdamW([p for p in self.model.parameters() if p.requires_grad], lr=lr, weight_decay=wd)
        scheduler = CosineAnnealingLR(optimizer, T_max=max(1, int(self.cfg.TRAIN.EPOCHS)), eta_min=lr * 0.1)
        return [optimizer], [scheduler]


def _strip_module_prefix(state_dict: Dict[str, torch.Tensor]) -> Dict[str, torch.Tensor]:
    if not any(k.startswith('module.') for k in state_dict.keys()):
        return state_dict
    return {k[7:] if k.startswith('module.') else k: v for k, v in state_dict.items()}


def _load_only_weights(module: LitPredictor, ckpt_path: str):
    """Initialize predictor tensors from a checkpoint without trainer state.

    Args:
        module: Destination Lightning wrapper.
        ckpt_path: Lightning checkpoint with ``state_dict`` or a raw tensor mapping.
            ``module.`` and ``model.`` prefixes are removed when present.

    Notes:
        Loading runs on CPU with ``strict=False`` and only reports missing/unexpected
        counts; zero compatible predictor tensors are not rejected.

    Raises:
        ValueError: If the checkpoint payload is not a mapping.
    """

    ckpt = torch.load(ckpt_path, map_location='cpu')
    raw = ckpt.get('state_dict', ckpt)
    if not isinstance(raw, dict):
        raise ValueError(f'Invalid checkpoint format: {ckpt_path}')
    raw = _strip_module_prefix(raw)
    model_state = {k[len('model.'):]: v for k, v in raw.items() if k.startswith('model.')}
    if not model_state:
        model_state = raw
    missing, unexpected = module.model.load_state_dict(model_state, strict=False)
    print(f'[text-total-dura] load-onlyweights: loaded={len(model_state)} missing={len(missing)} unexpected={len(unexpected)}')


def _bool_override(curr: bool, new_val):
    if new_val is None:
        return curr
    return bool(new_val)


def main():
    """Configure data, checkpoint policy, callbacks, devices, and training.

    Weight-only resume starts new optimizer/scheduler state after a permissive load; full
    resume delegates trainer-state restoration to Lightning. Fresh runs can clear the log
    directory. Best-``val/loss`` and last checkpoints are retained.
    """

    args = parse_args()
    cfg = get_config(args.cfg)
    if args.log_dir is not None:
        cfg.TRAIN.LOG_DIR = str(args.log_dir)
    if args.resume is not None:
        cfg.TRAIN.RESUME = str(args.resume)
    cfg.TRAIN.ONLYWEIGHTS = _bool_override(bool(cfg.TRAIN.ONLYWEIGHTS), args.onlyweights)
    cfg.TRAIN.CLEAR_LOG_DIR = _bool_override(bool(cfg.TRAIN.CLEAR_LOG_DIR), args.clear_log_dir)

    pl.seed_everything(int(cfg.TRAIN.SEED), workers=True)
    log_dir = str(cfg.TRAIN.LOG_DIR)
    resume = str(cfg.TRAIN.RESUME) if str(cfg.TRAIN.RESUME) else ''
    onlyweights = bool(cfg.TRAIN.ONLYWEIGHTS)
    clear_log_dir = bool(cfg.TRAIN.CLEAR_LOG_DIR)
    if clear_log_dir and (not resume):
        clear_folder(log_dir)
    os.makedirs(log_dir, exist_ok=True)

    dm = PredictorDataModule(cfg)
    dm.setup('fit')
    print(f'[text-total-dura] train samples: {len(dm.train_ds)}')
    print(f'[text-total-dura] val samples:   {len(dm.val_ds)}')

    lit = LitPredictor(cfg)
    if resume and onlyweights:
        _load_only_weights(lit, resume)
        resume_for_trainer = None
    else:
        resume_for_trainer = resume if resume else None

    ckpt_cb = ModelCheckpoint(dirpath=log_dir, monitor='val/loss', mode='min', save_top_k=1, save_last=True, filename='best-{epoch:03d}-{val_loss:.6f}', auto_insert_metric_name=False)
    es_cb = EarlyStopping(monitor='val/loss', mode='min', patience=int(getattr(cfg.TRAIN, 'EARLY_STOPPING_PATIENCE', 10)), min_delta=float(getattr(cfg.TRAIN, 'EARLY_STOPPING_MIN_DELTA', 5e-4)))

    gpus = int(cfg.TRAIN.GPUS)
    use_gpu = torch.cuda.is_available() and gpus > 0
    accelerator = 'gpu' if use_gpu else 'cpu'
    devices = gpus if use_gpu else 1
    strategy = str(cfg.TRAIN.DDP_STRATEGY) if (use_gpu and gpus > 1) else 'auto'

    trainer = pl.Trainer(
        max_epochs=int(cfg.TRAIN.EPOCHS),
        default_root_dir=log_dir,
        check_val_every_n_epoch=int(cfg.TRAIN.CHECK_VAL_EVERY_N_EPOCH),
        callbacks=[ckpt_cb, es_cb, TQDMProgressBar(refresh_rate=100)],
        num_sanity_val_steps=int(cfg.TRAIN.NUM_SANITY_VAL_STEPS),
        accelerator=accelerator,
        devices=devices,
        strategy=strategy,
        log_every_n_steps=50,
    )
    trainer.fit(lit, datamodule=dm, ckpt_path=resume_for_trainer)


if __name__ == '__main__':
    main()
