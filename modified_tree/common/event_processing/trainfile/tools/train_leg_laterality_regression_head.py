#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from newproj.trainfile.tools.build_judge_user_study_blockBC_candidate_scores import (
    DEFAULT_CFG,
    DEFAULT_CKPT,
    _ensure_human3d_stats_env,
    _load_gt_motion12_for_event,
    _refresh_judge_head_masks,
    _rotroot135_to_motion12,
)
from newproj.trainfile.infer.infer_chain_stage2_root import _load_judge_for_guidance
from newproj.trainfile.tools.export_judge_user_study_blockA_media import _resolve_motion_dirs
from newproj.trainfile.tools.build_judge_user_study_blockBC_source_events_v2 import _is_mirror_item

DEFAULT_CACHE_ROOT = Path('datasets/animation/newproj/motion_event_cache_raw30_v3')
DEFAULT_OUT_DIR = Path('datasets/checkpoints/actdis/leg_laterality_regression_head_v1')
DEFAULT_VERBS = 'kick,hop,jump'
LABEL_TO_VALUE = {'lleg': 0.0, 'left': 0.0, 'both': 0.5, 'unclear': 0.5, 'rleg': 1.0, 'right': 1.0}


def _extract_leg_target(local_text: str) -> str | None:
    text = ' ' + re.sub(r'[^a-zA-Z]+', ' ', str(local_text).lower()) + ' '
    patterns = [
        ('lleg', [r'\bleft\s+(?:leg|foot)\b', r'\bon\s+(?:his|her|their|the)?\s*left\s+foot\b']),
        ('rleg', [r'\bright\s+(?:leg|foot)\b', r'\bon\s+(?:his|her|their|the)?\s*right\s+foot\b']),
    ]
    hits = []
    for part, pats in patterns:
        for pat in pats:
            m = re.search(pat, text)
            if m:
                hits.append((m.start(), -(m.end() - m.start()), part, m.group(0).strip()))
                break
    if not hits:
        return None
    parts = {h[2] for h in hits}
    if len(parts) > 1:
        return None
    return sorted(hits)[0][2]


def _load_clean_events(
    cache_root: Path,
    splits: Sequence[str],
    verbs: set[str],
    *,
    max_per_split: int = 0,
    include_mirror_train: bool = True,
    include_mirror_eval: bool = False,
    flip_mirror_label: bool = False,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for split in splits:
        path = cache_root / f'motion_event_cache_{split}.json'
        payload = json.loads(path.read_text(encoding='utf-8'))
        n_split = 0
        for key, item in payload.get('items', {}).items():
            is_mirror = _is_mirror_item(item)
            include_mirror = bool(include_mirror_train) if split == 'train' else bool(include_mirror_eval)
            if is_mirror and not include_mirror:
                continue
            verb = str(item.get('act') or '').strip()
            if verb not in verbs:
                continue
            local_text = str((item.get('event') or {}).get('local_text') or '')
            target = _extract_leg_target(local_text)
            if target not in {'lleg', 'rleg'}:
                continue
            if is_mirror and flip_mirror_label:
                target = 'rleg' if target == 'lleg' else 'lleg'
            ev = dict(item)
            ev['key'] = str(key)
            ev['verb'] = verb
            ev['local_text'] = local_text
            ev['laterality_label'] = target
            ev['laterality_value'] = float(LABEL_TO_VALUE[target])
            ev['laterality_source'] = 'clean_event_cache'
            ev['laterality_from_mirror'] = bool(is_mirror)
            ev['cache_split'] = split
            rows.append(ev)
            n_split += 1
            if max_per_split and n_split >= int(max_per_split):
                break
    return rows


def _stable_bucket(text: str) -> float:
    h = hashlib.md5(text.encode('utf-8')).hexdigest()
    return int(h[:8], 16) / 0xffffffff


def _extra_split(key: str, train_frac: float, val_frac: float) -> str:
    x = _stable_bucket(key)
    if x < train_frac:
        return 'train'
    if x < train_frac + val_frac:
        return 'val'
    return 'test'


def _load_extra_review_events(
    paths: Sequence[Path],
    verbs: set[str],
    *,
    repeat_train: int,
    train_frac: float,
    val_frac: float,
    include_bad_as_unclear: bool,
    split_group: str,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for path in paths:
        if not path:
            continue
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        raw_rows = payload.get('rows') if isinstance(payload, dict) else []
        for rec in raw_rows or []:
            label = str(rec.get('manual_label') or rec.get('label') or '').strip().lower()
            if label == 'bad' and include_bad_as_unclear:
                label = 'unclear'
            if label == 'bad':
                continue
            if label not in LABEL_TO_VALUE:
                continue
            case = rec.get('case') or rec
            verb = str(case.get('verb') or '').strip()
            if verb not in verbs:
                continue
            npz_path = str(case.get('npz_path') or '').strip()
            event_key = str(case.get('event_key') or '').strip()
            if not npz_path or not event_key:
                continue
            rid = str(case.get('review_id') or rec.get('review_id') or event_key)
            if split_group == 'review_id':
                group_key = f'{Path(path).name}:review:{rid}'
            elif split_group == 'event_key':
                group_key = f'{Path(path).name}:event:{event_key}'
            elif split_group == 'event_text':
                group_key = f"{Path(path).name}:text:{verb}:{case.get('target_part') or ''}:{case.get('local_text') or ''}"
            else:
                raise ValueError(f'Unsupported --extra_split_group: {split_group}')
            split = _extra_split(group_key, train_frac, val_frac)
            ev = {
                'key': f'extra_review::{Path(path).stem}::{rid}',
                'verb': verb,
                'local_text': str(case.get('local_text') or ''),
                'laterality_label': label,
                'laterality_value': float(LABEL_TO_VALUE[label]),
                'laterality_source': 'manual_review_generated',
                'laterality_from_mirror': False,
                'cache_split': split,
                'generated_npz_path': npz_path,
                'generated_event_key': event_key,
                'extra_review_source': str(path),
                'extra_review_id': rid,
                'extra_split_group': str(split_group),
                'extra_split_group_key': str(group_key),
                'extra_notes': str(rec.get('notes') or ''),
            }
            reps = max(1, int(repeat_train)) if split == 'train' else 1
            for _ in range(reps):
                rows.append(dict(ev))
    return rows


class LegLateralityRegressionDataset(Dataset):
    def __init__(self, events: Sequence[Dict[str, Any]], motion_dirs: Sequence[Path]):
        self.events = list(events)
        self.motion_dirs = list(motion_dirs)

    def __len__(self) -> int:
        return len(self.events)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        ev = self.events[idx]
        if ev.get('generated_npz_path'):
            npz_path = Path(str(ev['generated_npz_path']))
            event_key = str(ev.get('generated_event_key') or ev.get('event_key') or ev.get('key'))
            with np.load(npz_path, allow_pickle=False) as bank:
                if event_key not in bank.files:
                    raise KeyError(f'{event_key} missing in {npz_path}')
                motion12 = _rotroot135_to_motion12(np.asarray(bank[event_key], dtype=np.float32))
            meta = {'generated_npz_path': str(npz_path), 'event_key': event_key}
        else:
            motion12, meta = _load_gt_motion12_for_event(ev, self.motion_dirs)
        return {
            'motion12': motion12.astype(np.float32),
            'length': int(motion12.shape[0]),
            'verb': str(ev['verb']),
            'y': float(ev['laterality_value']),
            'label': str(ev.get('laterality_label') or ''),
            'key': str(ev['key']),
            'local_text': str(ev.get('local_text') or ''),
            'source': str(ev.get('laterality_source') or ''),
            'meta': meta,
        }


def _collate(batch: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    max_t = max(int(x['length']) for x in batch)
    arr = np.zeros((len(batch), max_t, 22, 12), dtype=np.float32)
    mask = np.zeros((len(batch), max_t), dtype=bool)
    for i, rec in enumerate(batch):
        t = int(rec['length'])
        arr[i, :t] = rec['motion12'][:, :22, :12]
        mask[i, :t] = True
    return {
        'motion': torch.from_numpy(arr),
        'time_mask': torch.from_numpy(mask),
        'verb': [str(x['verb']) for x in batch],
        'y': torch.tensor([float(x['y']) for x in batch], dtype=torch.float32),
        'label': [str(x['label']) for x in batch],
        'key': [str(x['key']) for x in batch],
        'local_text': [str(x['local_text']) for x in batch],
        'source': [str(x['source']) for x in batch],
    }


def _pool_leg_features(feat: torch.Tensor, time_mask: torch.Tensor) -> torch.Tensor:
    leg = feat[:, :, 3:5, :]
    m = time_mask[:, :, None, None].to(dtype=feat.dtype)
    denom = m.sum(dim=1).clamp_min(1.0)
    mean_pool = (leg * m).sum(dim=1) / denom
    fill = torch.finfo(feat.dtype).min / 4
    max_pool = leg.masked_fill(~time_mask[:, :, None, None], fill).amax(dim=1)
    return torch.cat([mean_pool.reshape(feat.shape[0], -1), max_pool.reshape(feat.shape[0], -1)], dim=-1)


class VerbLateralityRegressionHeads(nn.Module):
    def __init__(self, hidden_dim: int, verbs: Sequence[str], head_dim: int = 128, dropout: float = 0.1):
        super().__init__()
        self.verbs = list(verbs)
        self.heads = nn.ModuleDict({
            v: nn.Sequential(
                nn.LayerNorm(hidden_dim * 4),
                nn.Linear(hidden_dim * 4, head_dim),
                nn.GELU(),
                nn.Dropout(dropout),
                nn.Linear(head_dim, 1),
            )
            for v in self.verbs
        })

    def forward_pooled(self, pooled: torch.Tensor, verbs: Sequence[str]) -> torch.Tensor:
        logits = pooled.new_empty((pooled.shape[0],))
        for v in sorted(set(verbs)):
            idx = torch.tensor([i for i, vv in enumerate(verbs) if vv == v], device=pooled.device, dtype=torch.long)
            logits[idx] = self.heads[str(v)](pooled.index_select(0, idx)).squeeze(-1)
        return torch.sigmoid(logits)

    def forward(self, feat: torch.Tensor, time_mask: torch.Tensor, verbs: Sequence[str]) -> torch.Tensor:
        pooled = _pool_leg_features(feat, time_mask)
        return self.forward_pooled(pooled, verbs)


class LegLateralityRegressionModel(nn.Module):
    def __init__(self, judge, verbs: Sequence[str], *, head_dim: int, dropout: float, finetune_backbone: bool):
        super().__init__()
        self.judge = judge
        self.heads = VerbLateralityRegressionHeads(int(judge.cfg.hidden_dim), verbs, head_dim=head_dim, dropout=dropout)
        for p in self.judge.parameters():
            p.requires_grad_(bool(finetune_backbone))
        if not finetune_backbone:
            self.judge.eval()

    def forward(self, motion: torch.Tensor, time_mask: torch.Tensor, verbs: Sequence[str]) -> torch.Tensor:
        x = self.judge._prepare_input(motion)
        feat = self.judge.backbone(x, time_mask=time_mask.bool())
        return self.heads(feat, time_mask.bool(), verbs)


def _bin_label(v: float, left_thr: float, right_thr: float) -> str:
    if v <= left_thr:
        return 'lleg'
    if v >= right_thr:
        return 'rleg'
    return 'both'


def _metrics(pred: Sequence[float], y: Sequence[float], labels: Sequence[str], verbs: Sequence[str], *, left_thr: float, right_thr: float) -> Dict[str, Any]:
    n = len(y)
    if not n:
        return {'n': 0}
    pred_arr = np.asarray(pred, dtype=np.float64)
    y_arr = np.asarray(y, dtype=np.float64)
    mae = float(np.mean(np.abs(pred_arr - y_arr)))
    rmse = float(np.sqrt(np.mean((pred_arr - y_arr) ** 2)))
    pred_cls = [_bin_label(float(p), left_thr, right_thr) for p in pred]
    true_cls = [_bin_label(float(t), 0.25, 0.75) if lab not in {'lleg', 'rleg', 'both', 'unclear'} else ('both' if lab in {'both', 'unclear'} else lab) for t, lab in zip(y, labels)]
    cls_acc = float(sum(p == t for p, t in zip(pred_cls, true_cls)) / n)
    lr_idx = [i for i, t in enumerate(true_cls) if t in {'lleg', 'rleg'}]
    lr_acc = float(sum(pred_cls[i] == true_cls[i] for i in lr_idx) / len(lr_idx)) if lr_idx else 0.0
    both_idx = [i for i, t in enumerate(true_cls) if t == 'both']
    both_acc = float(sum(pred_cls[i] == 'both' for i in both_idx) / len(both_idx)) if both_idx else 0.0
    confusion = Counter(f'{t}_as_{p}' for p, t in zip(pred_cls, true_cls))
    return {
        'n': n,
        'mae': mae,
        'rmse': rmse,
        'three_class_accuracy': cls_acc,
        'lr_accuracy': lr_acc,
        'both_accuracy': both_acc,
        'pred_mean': float(pred_arr.mean()),
        'pred_std': float(pred_arr.std()),
        'label_counts': dict(Counter(true_cls)),
        'pred_counts': dict(Counter(pred_cls)),
        'confusion': dict(sorted(confusion.items())),
    }


def _evaluate(model: LegLateralityRegressionModel, loader: DataLoader, device: torch.device, *, left_thr: float, right_thr: float) -> Dict[str, Any]:
    model.eval()
    all_pred: List[float] = []
    all_y: List[float] = []
    all_labels: List[str] = []
    all_verbs: List[str] = []
    all_sources: List[str] = []
    by_verb: Dict[str, Dict[str, List[Any]]] = defaultdict(lambda: {'pred': [], 'y': [], 'label': [], 'verb': [], 'source': []})
    by_source: Dict[str, Dict[str, List[Any]]] = defaultdict(lambda: {'pred': [], 'y': [], 'label': [], 'verb': [], 'source': []})
    with torch.no_grad():
        for batch in loader:
            motion = batch['motion'].to(device=device, dtype=torch.float32)
            mask = batch['time_mask'].to(device=device, dtype=torch.bool)
            pred = model(motion, mask, batch['verb']).detach().cpu().tolist()
            y = batch['y'].detach().cpu().tolist()
            labels = list(batch['label'])
            verbs = list(batch['verb'])
            sources = list(batch['source'])
            all_pred.extend(float(x) for x in pred)
            all_y.extend(float(x) for x in y)
            all_labels.extend(labels)
            all_verbs.extend(verbs)
            all_sources.extend(sources)
            for v, s, p, t, lab in zip(verbs, sources, pred, y, labels):
                by_verb[str(v)]['pred'].append(float(p)); by_verb[str(v)]['y'].append(float(t)); by_verb[str(v)]['label'].append(str(lab)); by_verb[str(v)]['verb'].append(str(v)); by_verb[str(v)]['source'].append(str(s))
                by_source[str(s)]['pred'].append(float(p)); by_source[str(s)]['y'].append(float(t)); by_source[str(s)]['label'].append(str(lab)); by_source[str(s)]['verb'].append(str(v)); by_source[str(s)]['source'].append(str(s))
    return {
        'overall': _metrics(all_pred, all_y, all_labels, all_verbs, left_thr=left_thr, right_thr=right_thr),
        'by_verb': {v: _metrics(r['pred'], r['y'], r['label'], r['verb'], left_thr=left_thr, right_thr=right_thr) for v, r in sorted(by_verb.items())},
        'by_source': {s: _metrics(r['pred'], r['y'], r['label'], r['verb'], left_thr=left_thr, right_thr=right_thr) for s, r in sorted(by_source.items())},
    }


class PooledFeatureDataset(Dataset):
    def __init__(self, rows: Sequence[Dict[str, Any]]):
        self.rows = list(rows)

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        return self.rows[idx]


def _collate_pooled(batch: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        'pooled': torch.stack([x['pooled'] for x in batch], dim=0),
        'verb': [str(x['verb']) for x in batch],
        'y': torch.tensor([float(x['y']) for x in batch], dtype=torch.float32),
        'label': [str(x['label']) for x in batch],
        'source': [str(x['source']) for x in batch],
    }


def _precompute_pooled(model: LegLateralityRegressionModel, loader: DataLoader, device: torch.device, split_name: str) -> List[Dict[str, Any]]:
    model.eval()
    rows: List[Dict[str, Any]] = []
    with torch.no_grad():
        for batch in loader:
            motion = batch['motion'].to(device=device, dtype=torch.float32)
            mask = batch['time_mask'].to(device=device, dtype=torch.bool)
            x = model.judge._prepare_input(motion)
            feat = model.judge.backbone(x, time_mask=mask)
            pooled = _pool_leg_features(feat, mask).detach().cpu()
            for i in range(pooled.shape[0]):
                rows.append({
                    'pooled': pooled[i],
                    'verb': str(batch['verb'][i]),
                    'y': float(batch['y'][i].item()),
                    'label': str(batch['label'][i]),
                    'source': str(batch['source'][i]),
                })
    print(f'[leg-reg] precomputed pooled features for {split_name}: {len(rows)}', flush=True)
    return rows


def _evaluate_pooled(heads: VerbLateralityRegressionHeads, loader: DataLoader, device: torch.device, *, left_thr: float, right_thr: float) -> Dict[str, Any]:
    heads.eval()
    all_pred: List[float] = []
    all_y: List[float] = []
    all_labels: List[str] = []
    all_verbs: List[str] = []
    by_verb: Dict[str, Dict[str, List[Any]]] = defaultdict(lambda: {'pred': [], 'y': [], 'label': [], 'verb': [], 'source': []})
    by_source: Dict[str, Dict[str, List[Any]]] = defaultdict(lambda: {'pred': [], 'y': [], 'label': [], 'verb': [], 'source': []})
    with torch.no_grad():
        for batch in loader:
            pooled = batch['pooled'].to(device=device, dtype=torch.float32)
            pred = heads.forward_pooled(pooled, batch['verb']).detach().cpu().tolist()
            y = batch['y'].detach().cpu().tolist()
            labels = list(batch['label']); verbs = list(batch['verb']); sources = list(batch['source'])
            all_pred.extend(float(x) for x in pred); all_y.extend(float(x) for x in y); all_labels.extend(labels); all_verbs.extend(verbs)
            for v, s, p0, t, lab in zip(verbs, sources, pred, y, labels):
                by_verb[str(v)]['pred'].append(float(p0)); by_verb[str(v)]['y'].append(float(t)); by_verb[str(v)]['label'].append(str(lab)); by_verb[str(v)]['verb'].append(str(v)); by_verb[str(v)]['source'].append(str(s))
                by_source[str(s)]['pred'].append(float(p0)); by_source[str(s)]['y'].append(float(t)); by_source[str(s)]['label'].append(str(lab)); by_source[str(s)]['verb'].append(str(v)); by_source[str(s)]['source'].append(str(s))
    return {
        'overall': _metrics(all_pred, all_y, all_labels, all_verbs, left_thr=left_thr, right_thr=right_thr),
        'by_verb': {v: _metrics(r['pred'], r['y'], r['label'], r['verb'], left_thr=left_thr, right_thr=right_thr) for v, r in sorted(by_verb.items())},
        'by_source': {s: _metrics(r['pred'], r['y'], r['label'], r['verb'], left_thr=left_thr, right_thr=right_thr) for s, r in sorted(by_source.items())},
    }


def _train(args: argparse.Namespace) -> None:
    random.seed(int(args.seed)); np.random.seed(int(args.seed)); torch.manual_seed(int(args.seed))
    _ensure_human3d_stats_env()
    args.cache_root = args.cache_root.resolve(); args.judge_cfg = args.judge_cfg.resolve(); args.judge_ckpt = args.judge_ckpt.resolve(); args.out_dir = args.out_dir.resolve()
    verbs = [v.strip() for v in str(args.verbs).split(',') if v.strip()]
    events = _load_clean_events(
        args.cache_root, ['train', 'val', 'test'], set(verbs), max_per_split=int(args.max_per_split),
        include_mirror_train=not bool(args.no_mirror_train), include_mirror_eval=bool(args.include_mirror_eval), flip_mirror_label=bool(args.flip_mirror_label),
    )
    extra = _load_extra_review_events(
        args.extra_manifest or [], set(verbs), repeat_train=int(args.extra_train_repeat), train_frac=float(args.extra_train_frac),
        val_frac=float(args.extra_val_frac), include_bad_as_unclear=bool(args.include_bad_as_unclear), split_group=str(args.extra_split_group),
    )
    if extra:
        print(f'[leg-reg] loaded extra manual labels: {len(extra)} rows from {[str(p) for p in args.extra_manifest]}', flush=True)
        events.extend(extra)
    split_rows = {s: [e for e in events if e['cache_split'] == s] for s in ['train', 'val', 'test']}
    counts = {
        s: {f'{verb}:{label}:{source}': int(n) for (verb, label, source), n in sorted(Counter((e['verb'], e['laterality_label'], e.get('laterality_source', '')) for e in rows).items())}
        for s, rows in split_rows.items()
    }
    mirror_counts = {s: int(sum(1 for e in rows if e.get('laterality_from_mirror'))) for s, rows in split_rows.items()}
    extra_group_counts = {s: len({str(e.get('extra_split_group_key')) for e in rows if e.get('laterality_source') == 'manual_review_generated'}) for s, rows in split_rows.items()}
    extra_group_overlap = {
        'train_val': len({str(e.get('extra_split_group_key')) for e in split_rows['train'] if e.get('laterality_source') == 'manual_review_generated'} & {str(e.get('extra_split_group_key')) for e in split_rows['val'] if e.get('laterality_source') == 'manual_review_generated'}),
        'train_test': len({str(e.get('extra_split_group_key')) for e in split_rows['train'] if e.get('laterality_source') == 'manual_review_generated'} & {str(e.get('extra_split_group_key')) for e in split_rows['test'] if e.get('laterality_source') == 'manual_review_generated'}),
        'val_test': len({str(e.get('extra_split_group_key')) for e in split_rows['val'] if e.get('laterality_source') == 'manual_review_generated'} & {str(e.get('extra_split_group_key')) for e in split_rows['test'] if e.get('laterality_source') == 'manual_review_generated'}),
    }
    print('[leg-reg] dataset counts:', json.dumps(counts, ensure_ascii=False), flush=True)
    print('[leg-reg] extra group counts:', json.dumps(extra_group_counts, ensure_ascii=False), 'overlap:', json.dumps(extra_group_overlap), flush=True)
    if not split_rows['train']:
        raise RuntimeError('No training events found.')

    motion_dirs = _resolve_motion_dirs()
    train_loader = DataLoader(LegLateralityRegressionDataset(split_rows['train'], motion_dirs), batch_size=int(args.batch_size), shuffle=True, num_workers=int(args.num_workers), collate_fn=_collate)
    val_loader = DataLoader(LegLateralityRegressionDataset(split_rows['val'], motion_dirs), batch_size=int(args.batch_size), shuffle=False, num_workers=int(args.num_workers), collate_fn=_collate)
    test_loader = DataLoader(LegLateralityRegressionDataset(split_rows['test'], motion_dirs), batch_size=int(args.batch_size), shuffle=False, num_workers=int(args.num_workers), collate_fn=_collate)

    device = torch.device('cuda' if torch.cuda.is_available() and not args.cpu else 'cpu')
    datasets_root = Path(__file__).resolve().parents[4] / "datasets"
    prev = Path.cwd(); os.chdir(datasets_root)
    try:
        judge = _load_judge_for_guidance(device=device, judge_cfg_path=str(args.judge_cfg), judge_ckpt_path=str(args.judge_ckpt))
    finally:
        os.chdir(prev)
    _refresh_judge_head_masks(judge)
    model = LegLateralityRegressionModel(judge, verbs, head_dim=int(args.head_dim), dropout=float(args.dropout), finetune_backbone=bool(args.finetune_backbone)).to(device)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=float(args.lr), weight_decay=float(args.weight_decay))

    use_pooled = (not bool(args.finetune_backbone)) and (not bool(args.no_precompute_features))
    if use_pooled:
        train_rows = _precompute_pooled(model, train_loader, device, 'train')
        val_rows = _precompute_pooled(model, val_loader, device, 'val') if split_rows['val'] else []
        test_rows = _precompute_pooled(model, test_loader, device, 'test') if split_rows['test'] else []
        train_loader_eff = DataLoader(PooledFeatureDataset(train_rows), batch_size=int(args.batch_size), shuffle=True, num_workers=0, collate_fn=_collate_pooled)
        val_loader_eff = DataLoader(PooledFeatureDataset(val_rows), batch_size=int(args.batch_size), shuffle=False, num_workers=0, collate_fn=_collate_pooled)
        test_loader_eff = DataLoader(PooledFeatureDataset(test_rows), batch_size=int(args.batch_size), shuffle=False, num_workers=0, collate_fn=_collate_pooled)
    else:
        train_loader_eff = train_loader
        val_loader_eff = val_loader
        test_loader_eff = test_loader

    best = {'val_score': math.inf, 'epoch': -1, 'state': None, 'val': None}
    for epoch in range(1, int(args.epochs) + 1):
        model.heads.train()
        if bool(args.finetune_backbone):
            model.train()
        else:
            model.judge.eval()
        total_loss = 0.0; total_n = 0
        for batch in train_loader_eff:
            y = batch['y'].to(device=device)
            if use_pooled:
                pooled = batch['pooled'].to(device=device, dtype=torch.float32)
                pred = model.heads.forward_pooled(pooled, batch['verb'])
            else:
                motion = batch['motion'].to(device=device, dtype=torch.float32)
                mask = batch['time_mask'].to(device=device, dtype=torch.bool)
                pred = model(motion, mask, batch['verb'])
            if args.loss == 'mse':
                loss = F.mse_loss(pred, y)
            else:
                loss = F.smooth_l1_loss(pred, y, beta=float(args.smooth_l1_beta))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            total_loss += float(loss.detach().cpu().item()) * int(y.numel())
            total_n += int(y.numel())
        if split_rows['val']:
            val = _evaluate_pooled(model.heads, val_loader_eff, device, left_thr=float(args.left_thr), right_thr=float(args.right_thr)) if use_pooled else _evaluate(model, val_loader_eff, device, left_thr=float(args.left_thr), right_thr=float(args.right_thr))
        else:
            val = {'overall': {'mae': 0.0}, 'by_verb': {}, 'by_source': {}}
        val_score = float(val['overall'].get('mae', 0.0))
        print(f"[leg-reg] epoch {epoch:03d} loss={total_loss/max(total_n,1):.5f} val_mae={val_score:.4f} val_acc={val['overall'].get('three_class_accuracy', 0.0):.4f}", flush=True)
        if val_score < best['val_score']:
            best = {'val_score': val_score, 'epoch': epoch, 'state': model.heads.state_dict(), 'val': val}

    if best['state'] is not None:
        model.heads.load_state_dict(best['state'])
    if split_rows['test']:
        test = _evaluate_pooled(model.heads, test_loader_eff, device, left_thr=float(args.left_thr), right_thr=float(args.right_thr)) if use_pooled else _evaluate(model, test_loader_eff, device, left_thr=float(args.left_thr), right_thr=float(args.right_thr))
    else:
        test = {'overall': {}, 'by_verb': {}, 'by_source': {}}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    ckpt = {
        'state_dict': model.heads.state_dict(),
        'verbs': verbs,
        'head_dim': int(args.head_dim),
        'dropout': float(args.dropout),
        'judge_cfg': str(args.judge_cfg),
        'judge_ckpt': str(args.judge_ckpt),
        'best_epoch': int(best['epoch']),
        'best_val': best['val'],
        'test': test,
        'label_values': {'lleg': 0.0, 'both_or_unclear': 0.5, 'rleg': 1.0},
        'thresholds': {'left_thr': float(args.left_thr), 'right_thr': float(args.right_thr)},
    }
    torch.save(ckpt, args.out_dir / 'leg_laterality_regression_heads.pt')
    args_json = {k: (str(v) if isinstance(v, Path) else [str(x) if isinstance(x, Path) else x for x in v] if isinstance(v, list) else v) for k, v in vars(args).items()}
    report = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'args': args_json,
        'counts': counts,
        'mirror_counts': mirror_counts,
        'extra_split_group_counts': extra_group_counts,
        'extra_split_group_overlap': extra_group_overlap,
        'best_epoch': best['epoch'],
        'best_val': best['val'],
        'test': test,
        'label_values': {'lleg': 0.0, 'both': 0.5, 'unclear': 0.5, 'rleg': 1.0, 'bad': 'excluded_by_default'},
        'thresholds': {'left_thr': float(args.left_thr), 'right_thr': float(args.right_thr)},
        'note': 'Leg laterality regression head. Output s in [0,1]: 0=left leg, 0.5=both/ambiguous, 1=right leg. Bad clips are excluded unless --include_bad_as_unclear is set.',
    }
    (args.out_dir / 'train_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"[leg-reg] wrote {args.out_dir / 'leg_laterality_regression_heads.pt'}", flush=True)
    print(f"[leg-reg] wrote {args.out_dir / 'train_report.json'}", flush=True)
    print('[leg-reg] test:', json.dumps(test, ensure_ascii=False, indent=2), flush=True)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description='Train verb-specific continuous leg laterality regression heads.')
    ap.add_argument('--cache_root', type=Path, default=DEFAULT_CACHE_ROOT)
    ap.add_argument('--judge_cfg', type=Path, default=DEFAULT_CFG)
    ap.add_argument('--judge_ckpt', type=Path, default=DEFAULT_CKPT)
    ap.add_argument('--out_dir', type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument('--verbs', type=str, default=DEFAULT_VERBS)
    ap.add_argument('--epochs', type=int, default=30)
    ap.add_argument('--batch_size', type=int, default=32)
    ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--weight_decay', type=float, default=1e-4)
    ap.add_argument('--head_dim', type=int, default=128)
    ap.add_argument('--dropout', type=float, default=0.1)
    ap.add_argument('--num_workers', type=int, default=0)
    ap.add_argument('--seed', type=int, default=20260616)
    ap.add_argument('--max_per_split', type=int, default=0)
    ap.add_argument('--extra_manifest', nargs='*', type=Path, default=[], help='Manual review JSON(s). Labels: lleg/rleg/both/unclear are used; bad is excluded by default.')
    ap.add_argument('--extra_train_repeat', type=int, default=1)
    ap.add_argument('--extra_train_frac', type=float, default=0.70)
    ap.add_argument('--extra_val_frac', type=float, default=0.15)
    ap.add_argument('--extra_split_group', choices=['event_key', 'review_id', 'event_text'], default='event_key', help='How to split manual review labels. Default event_key prevents same source event leaking across train/val/test.')
    ap.add_argument('--include_bad_as_unclear', action='store_true')
    ap.add_argument('--left_thr', type=float, default=0.35)
    ap.add_argument('--right_thr', type=float, default=0.65)
    ap.add_argument('--loss', choices=['smooth_l1', 'mse'], default='smooth_l1')
    ap.add_argument('--smooth_l1_beta', type=float, default=0.1)
    ap.add_argument('--no_mirror_train', action='store_true')
    ap.add_argument('--include_mirror_eval', action='store_true')
    ap.add_argument('--flip_mirror_label', action='store_true')
    ap.add_argument('--finetune_backbone', action='store_true')
    ap.add_argument('--no_precompute_features', action='store_true', help='Disable pooled feature caching for frozen-backbone training.')
    ap.add_argument('--cpu', action='store_true')
    return ap.parse_args()


def main() -> None:
    _train(parse_args())


if __name__ == '__main__':
    main()
