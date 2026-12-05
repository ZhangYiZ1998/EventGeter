"""Subset of the original two-stage ActionDis training script used by the Judge training entry points
(stage1.py / stage2.py / aux_arms.py): the multiple-instance datasets and collate functions, the data modules, the
stage-2 freeze / activate helpers and the Lightning trainer. build_motion_dict and load_action_dict are replaced by the
entry point (stage1.py) with the run's motion dictionary and action_dic."""
import os
import random
from types import SimpleNamespace
from typing import List, Optional, Sequence, Set
import lightning.pytorch as pl
import torch
from lightning.pytorch.callbacks import ModelCheckpoint, TQDMProgressBar
from lightning.pytorch.callbacks.early_stopping import EarlyStopping
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader, Dataset
from eventgeter.judge.action_judge import PartWiseWTALSingleVerb

torch.set_float32_matmul_precision("high")


def make_stage_opt(
    batch_size: int,
    epochs: int,
    lr: float,
    log_dir: str,
    num_workers: int,
    early_stopping_patience: int,
    weight_decay: float,
):
    return SimpleNamespace(
        BATCH_SIZE=batch_size,
        EPOCHS=epochs,
        LR=lr,
        LOG_DIR=log_dir,
        NUM_WORKERS=num_workers,
        EARLY_STOPPING_PATIENCE=early_stopping_patience,
        WEIGHT_DECAY=weight_decay,
    )


def _repeat_to_min_size(items: Sequence[str], min_size: int) -> List[str]:
    items = list(items)
    if not items:
        return items
    while len(items) < min_size:
        items.extend(items[: max(1, min_size - len(items))])
    return items


def load_action_dict(action_dic_path=None):
    """Replaced by the training entry point (stage1.py) with the run's action_dic."""
    raise RuntimeError('actdis.load_action_dict is set by eventgeter.judge.training.stage1')



def build_motion_dict(opt, split: str):
    """Replaced by the training entry point (stage1.py) with the run's motion dictionary."""
    raise RuntimeError('actdis.build_motion_dict is set by eventgeter.judge.training.stage1')



class ActJudgeDataset(Dataset):
    """Stage-1 dataset: a batch may mix several verbs."""

    def __init__(
        self,
        opt=None,
        split: str = "train",
        allowed_verbs: Optional[Set[str]] = None,
        data_dic: Optional[dict] = None,
        act_dic: Optional[dict] = None,
    ):
        super().__init__()
        if data_dic is None:
            if opt is None:
                raise ValueError("opt is required when data_dic is not given.")
            data_dic = build_motion_dict(opt, split=split)
        self.data_dic = data_dic
        self.act_dic = load_action_dict() if act_dic is None else act_dic

        self.idxlst = []
        self.neg_motion_by_act = {}
        all_motion_names = set(self.data_dic.keys())
        for act, motions in self.act_dic.items():
            if allowed_verbs is not None and act not in allowed_verbs:
                continue
            pos_set = set(motion_name for motion_name in motions if motion_name in self.data_dic)
            if not pos_set:
                continue
            neg_list = list(all_motion_names - pos_set)
            if not neg_list:
                continue
            self.neg_motion_by_act[act] = neg_list
            for motion_name in motions:
                if motion_name in self.data_dic:
                    self.idxlst.append((act, motion_name))

    def __len__(self):
        return len(self.idxlst)

    def __getitem__(self, idx):
        act, motion_name = self.idxlst[idx]
        pos_motion = self.data_dic[motion_name]["motion"][:, :22, :12]

        neg_motion_name = random.choice(self.neg_motion_by_act[act])
        neg_motion = self.data_dic[neg_motion_name]["motion"][:, :22, :12]
        return pos_motion, act, neg_motion


def collate_stage1(batch):
    pos_motion, act, neg_motion = zip(*batch)
    batch_size = len(pos_motion)

    all_motion_list = list(pos_motion) + list(neg_motion)
    lengths = torch.tensor([motion.shape[0] for motion in all_motion_list], dtype=torch.long)
    all_motion = pad_sequence(all_motion_list, batch_first=True)
    all_act = list(act) + list(act)
    time_mask = torch.arange(all_motion.shape[1]).unsqueeze(0) < lengths.unsqueeze(1)
    labels = torch.cat(
        [torch.ones(batch_size, dtype=torch.float32), torch.zeros(batch_size, dtype=torch.float32)],
        dim=0,
    )

    shuffle_idx = torch.randperm(all_motion.shape[0])
    all_act = [all_act[i] for i in shuffle_idx.tolist()]
    return all_motion[shuffle_idx], time_mask[shuffle_idx], all_act, labels[shuffle_idx]


class GlobalActDataModule(pl.LightningDataModule):
    def __init__(self, data_opt, stage_opt, allowed_verbs: Optional[Set[str]] = None):
        super().__init__()
        self.data_opt = data_opt
        self.stage_opt = stage_opt
        self.allowed_verbs = allowed_verbs
        self.act_dic = load_action_dict()
        self.train_data_dic = None
        self.val_data_dic = None

    def setup(self, stage=None):
        if self.train_data_dic is None:
            self.train_data_dic = build_motion_dict(self.data_opt, split="train")
        if self.val_data_dic is None:
            self.val_data_dic = build_motion_dict(self.data_opt, split="val")
        self.train_dataset = ActJudgeDataset(
            opt=self.data_opt,
            allowed_verbs=self.allowed_verbs,
            data_dic=self.train_data_dic,
            act_dic=self.act_dic,
        )
        self.val_dataset = ActJudgeDataset(
            opt=self.data_opt,
            allowed_verbs=self.allowed_verbs,
            data_dic=self.val_data_dic,
            act_dic=self.act_dic,
        )

    def train_dataloader(self):
        return DataLoader(
            self.train_dataset,
            batch_size=self.stage_opt.BATCH_SIZE,
            num_workers=self.stage_opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=True,
            drop_last=False,
            collate_fn=collate_stage1,
        )

    def val_dataloader(self):
        return DataLoader(
            self.val_dataset,
            batch_size=self.stage_opt.BATCH_SIZE,
            num_workers=self.stage_opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=False,
            drop_last=False,
            collate_fn=collate_stage1,
        )


class SingleVerbActJudgeDataset(Dataset):
    """Stage-2 dataset: the current batch serves a single verb head."""

    def __init__(self, act_name: str, data_dic: dict, act_dic: dict, split: str = "train", min_size: int = 1):
        super().__init__()
        self.act_name = act_name
        self.data_dic = data_dic
        self.act_dic = act_dic

        if act_name not in self.act_dic:
            raise KeyError(f"action '{act_name}' is not in action_dic.pkl.")

        pos_motion_names = []
        seen = set()
        for motion_name in self.act_dic[act_name]:
            if motion_name in self.data_dic and motion_name not in seen:
                pos_motion_names.append(motion_name)
                seen.add(motion_name)

        if not pos_motion_names:
            raise ValueError(f"action '{act_name}' has no usable positive samples in split='{split}'.")

        all_motion_names = set(self.data_dic.keys())
        neg_pool = list(all_motion_names - set(pos_motion_names))
        if not neg_pool:
            raise ValueError(f"action '{act_name}' has no usable negative samples in split='{split}'.")

        self.pos_motion_names = _repeat_to_min_size(pos_motion_names, min_size)
        self.neg_motion_names = neg_pool

    def __len__(self):
        return len(self.pos_motion_names)

    def __getitem__(self, idx):
        pos_name = self.pos_motion_names[idx]
        pos_motion = self.data_dic[pos_name]["motion"][:, :22, :12]

        neg_name = random.choice(self.neg_motion_names)
        neg_motion = self.data_dic[neg_name]["motion"][:, :22, :12]
        return pos_motion, neg_motion


def collate_stage2(batch):
    pos_motion, neg_motion = zip(*batch)
    batch_size = len(pos_motion)

    all_motion_list = list(pos_motion) + list(neg_motion)
    lengths = torch.tensor([motion.shape[0] for motion in all_motion_list], dtype=torch.long)
    all_motion = pad_sequence(all_motion_list, batch_first=True)
    time_mask = torch.arange(all_motion.shape[1]).unsqueeze(0) < lengths.unsqueeze(1)
    labels = torch.cat(
        [torch.ones(batch_size, dtype=torch.float32), torch.zeros(batch_size, dtype=torch.float32)],
        dim=0,
    )

    shuffle_idx = torch.randperm(all_motion.shape[0])
    return all_motion[shuffle_idx], time_mask[shuffle_idx], labels[shuffle_idx]


class SingleVerbDataModule(pl.LightningDataModule):
    def __init__(self, data_opt, stage_opt, act_name: str, train_data_dic: dict, val_data_dic: dict, act_dic: dict):
        super().__init__()
        self.data_opt = data_opt
        self.stage_opt = stage_opt
        self.act_name = act_name
        self.train_data_dic = train_data_dic
        self.val_data_dic = val_data_dic
        self.act_dic = act_dic
        self.train_dataset = None
        self.val_dataset = None

    def setup(self, stage=None):
        self.train_dataset = SingleVerbActJudgeDataset(
            act_name=self.act_name,
            data_dic=self.train_data_dic,
            act_dic=self.act_dic,
            split="train",
            min_size=self.stage_opt.BATCH_SIZE,
        )
        self.val_dataset = SingleVerbActJudgeDataset(
            act_name=self.act_name,
            data_dic=self.val_data_dic,
            act_dic=self.act_dic,
            split="val",
            min_size=self.stage_opt.BATCH_SIZE,
        )

    def train_dataloader(self):
        return DataLoader(
            self.train_dataset,
            batch_size=self.stage_opt.BATCH_SIZE,
            num_workers=self.stage_opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=True,
            drop_last=False,
            collate_fn=collate_stage2,
        )

    def val_dataloader(self):
        return DataLoader(
            self.val_dataset,
            batch_size=self.stage_opt.BATCH_SIZE,
            num_workers=self.stage_opt.NUM_WORKERS,
            pin_memory=True,
            shuffle=False,
            drop_last=False,
            collate_fn=collate_stage2,
        )


def get_stage2_head_verbs(net: PartWiseWTALSingleVerb) -> List[str]:
    return [verb for verb in net.actdic.keys() if verb in net.heads]


def freeze_shared_extractor(net: PartWiseWTALSingleVerb):
    for param in net.raw_part_encoder.parameters():
        param.requires_grad = False
    for param in net.backbone.parameters():
        param.requires_grad = False


def activate_only_one_head(net: PartWiseWTALSingleVerb, act_name: str):
    if act_name not in net.heads:
        raise KeyError(f"action '{act_name}' is not among the model heads.")
    for name, head in net.heads.items():
        trainable = name == act_name
        for param in head.parameters():
            param.requires_grad = trainable


def set_stage2_module_modes(net: PartWiseWTALSingleVerb, act_name: str, training: bool):
    net.raw_part_encoder.eval()
    net.backbone.eval()
    for name, head in net.heads.items():
        if name == act_name:
            head.train(training)
        else:
            head.eval()


def count_trainable_params(net: torch.nn.Module) -> int:
    return sum(param.numel() for param in net.parameters() if param.requires_grad)


def build_trainer(log_dir: str, max_epochs: int, patience: int):
    strategy = "ddp_find_unused_parameters_true" if torch.cuda.device_count() > 1 else "auto"
    os.makedirs(log_dir, exist_ok=True)
    early_stop_callback = EarlyStopping(
        monitor="val/loss",
        patience=patience,
        mode="min",
    )
    best_checkpoint_callback = ModelCheckpoint(
        dirpath=log_dir,
        filename="best",
        monitor="val/loss",
        mode="min",
        save_top_k=1,
    )
    last_checkpoint_callback = ModelCheckpoint(
        dirpath=log_dir,
        filename="last",
        save_top_k=0,
        save_last=True,
    )
    trainer = pl.Trainer(
        max_epochs=max_epochs,
        accelerator="auto",
        devices="auto",
        callbacks=[
            early_stop_callback,
            best_checkpoint_callback,
            last_checkpoint_callback,
            TQDMProgressBar(),
        ],
        check_val_every_n_epoch=2,
        default_root_dir=log_dir,
        num_sanity_val_steps=0,
        strategy=strategy,
    )
    return trainer, best_checkpoint_callback
