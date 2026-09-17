#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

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
DEFAULT_OUT_DIR = Path('datasets/checkpoints/actdis/leg_laterality_head_v1')
DEFAULT_VERBS = 'kick,hop,jump'
PART_TO_ID = {'lleg': 0, 'rleg': 1}


def _extract_leg_target(local_text: str) -> str | None:
    text = ' ' + re.sub(r'[^a-zA-Z]+', ' ', str(local_text).lower()) + ' '
    # Length/phrase priority. Avoid broad "left" without leg/foot nearby.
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
    # If both sides explicitly appear, skip: this is not a single-leg laterality label.
    parts = {h[2] for h in hits}
    if len(parts) > 1:
        return None
    return sorted(hits)[0][2]


def _flip_leg_target(target: str) -> str:
    if target == 'lleg':
        return 'rleg'
    if target == 'rleg':
        return 'lleg'
    return target


def _load_events(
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
            if target not in PART_TO_ID:
                continue
            if is_mirror and flip_mirror_label:
                # Some caches keep original text for mirrored motion. raw30_v3 already
                # swaps left/right text in mirror rows, so this is off by default.
                target = _flip_leg_target(target)
            ev = dict(item)
            ev['key'] = str(key)
            ev['verb'] = verb
            ev['local_text'] = local_text
            ev['laterality_label'] = target
            ev['laterality_y'] = PART_TO_ID[target]
            ev['laterality_from_mirror'] = bool(is_mirror)
            ev['cache_split'] = split
            rows.append(ev)
            n_split += 1
            if max_per_split and n_split >= int(max_per_split):
                break
    return rows




def _load_extra_train_events(paths: Sequence[Path], verbs: set[str], *, repeat: int) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for path in paths:
        if not path:
            continue
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        raw_rows = payload.get('rows') if isinstance(payload, dict) else None
        if raw_rows is None:
            raw_rows = payload.get('samples') if isinstance(payload, dict) else []
        for rec in raw_rows or []:
            label = str(rec.get('manual_label') or rec.get('label') or '').strip()
            if label not in PART_TO_ID:
                continue
            case = rec.get('case') or rec
            verb = str(case.get('verb') or '').strip()
            if verb not in verbs:
                continue
            npz_path = str(case.get('npz_path') or '').strip()
            event_key = str(case.get('event_key') or '').strip()
            if not npz_path or not event_key:
                continue
            ev = {
                'key': f"generated::{Path(path).stem}::{case.get('review_id') or event_key}",
                'verb': verb,
                'local_text': str(case.get('local_text') or ''),
                'laterality_label': label,
                'laterality_y': PART_TO_ID[label],
                'laterality_from_mirror': False,
                'cache_split': 'train',
                'generated_npz_path': npz_path,
                'generated_event_key': event_key,
                'extra_train_source': str(path),
                'extra_review_id': str(case.get('review_id') or rec.get('review_id') or ''),
                'extra_notes': str(rec.get('notes') or ''),
            }
            for _ in range(max(1, int(repeat))):
                rows.append(dict(ev))
    return rows

class LegLateralityDataset(Dataset):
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
            'y': int(ev['laterality_y']),
            'key': str(ev['key']),
            'local_text': str(ev.get('local_text') or ''),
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
        'y': torch.tensor([int(x['y']) for x in batch], dtype=torch.long),
        'key': [str(x['key']) for x in batch],
        'local_text': [str(x['local_text']) for x in batch],
    }


class VerbLateralityHeads(nn.Module):
    def __init__(self, hidden_dim: int, verbs: Sequence[str], head_dim: int = 128, dropout: float = 0.1):
        super().__init__()
        self.verbs = list(verbs)
        self.heads = nn.ModuleDict({
            v: nn.Sequential(
                nn.LayerNorm(hidden_dim * 4),
                nn.Linear(hidden_dim * 4, head_dim),
                nn.GELU(),
                nn.Dropout(dropout),
                nn.Linear(head_dim, 2),
            )
            for v in self.verbs
        })

    def forward(self, feat: torch.Tensor, time_mask: torch.Tensor, verbs: Sequence[str]) -> torch.Tensor:
        # feat: (B,T,6,H). Use both leg parts and their temporal max/mean pooled features.
        leg = feat[:, :, 3:5, :]  # (B,T,2,H)
        m = time_mask[:, :, None, None].to(dtype=feat.dtype)
        denom = m.sum(dim=1).clamp_min(1.0)  # (B,1,1)
        mean_pool = (leg * m).sum(dim=1) / denom  # (B,2,H)
        fill = torch.finfo(feat.dtype).min / 4
        max_pool = leg.masked_fill(~time_mask[:, :, None, None], fill).amax(dim=1)  # (B,2,H)
        pooled = torch.cat([mean_pool.reshape(feat.shape[0], -1), max_pool.reshape(feat.shape[0], -1)], dim=-1)
        logits = feat.new_empty((feat.shape[0], 2))
        for v in sorted(set(verbs)):
            idx = torch.tensor([i for i, vv in enumerate(verbs) if vv == v], device=feat.device, dtype=torch.long)
            logits[idx] = self.heads[str(v)](pooled.index_select(0, idx))
        return logits


class LegLateralityModel(nn.Module):
    def __init__(self, judge, verbs: Sequence[str], *, head_dim: int, dropout: float, finetune_backbone: bool):
        super().__init__()
        self.judge = judge
        self.heads = VerbLateralityHeads(int(judge.cfg.hidden_dim), verbs, head_dim=head_dim, dropout=dropout)
        for p in self.judge.parameters():
            p.requires_grad_(bool(finetune_backbone))
        if not finetune_backbone:
            self.judge.eval()

    def forward(self, motion: torch.Tensor, time_mask: torch.Tensor, verbs: Sequence[str]) -> torch.Tensor:
        x = self.judge._prepare_input(motion)
        feat = self.judge.backbone(x, time_mask=time_mask.bool())
        return self.heads(feat, time_mask.bool(), verbs)


def _metrics(pred: Sequence[int], y: Sequence[int]) -> Dict[str, Any]:
    c = Counter()
    for p, t in zip(pred, y):
        if p == 1 and t == 1: c['rr'] += 1
        elif p == 0 and t == 0: c['ll'] += 1
        elif p == 1 and t == 0: c['l_as_r'] += 1
        elif p == 0 and t == 1: c['r_as_l'] += 1
    n = len(y)
    return {
        'n': n,
        'accuracy': (c['rr'] + c['ll']) / n if n else 0.0,
        'left_acc': c['ll'] / (c['ll'] + c['l_as_r']) if c['ll'] + c['l_as_r'] else 0.0,
        'right_acc': c['rr'] / (c['rr'] + c['r_as_l']) if c['rr'] + c['r_as_l'] else 0.0,
        'confusion': dict(c),
    }


def _evaluate(model: LegLateralityModel, loader: DataLoader, device: torch.device) -> Dict[str, Any]:
    model.eval()
    all_pred: List[int] = []
    all_y: List[int] = []
    by_verb: Dict[str, Dict[str, List[int]]] = defaultdict(lambda: {'pred': [], 'y': []})
    with torch.no_grad():
        for batch in loader:
            motion = batch['motion'].to(device=device, dtype=torch.float32)
            mask = batch['time_mask'].to(device=device, dtype=torch.bool)
            y = batch['y'].to(device=device)
            logits = model(motion, mask, batch['verb'])
            pred = logits.argmax(dim=-1)
            all_pred.extend(pred.cpu().tolist())
            all_y.extend(y.cpu().tolist())
            for v, p, t in zip(batch['verb'], pred.cpu().tolist(), y.cpu().tolist()):
                by_verb[str(v)]['pred'].append(int(p))
                by_verb[str(v)]['y'].append(int(t))
    return {
        'overall': _metrics(all_pred, all_y),
        'by_verb': {v: _metrics(rec['pred'], rec['y']) for v, rec in sorted(by_verb.items())},
    }


def _train(args: argparse.Namespace) -> None:
    random.seed(int(args.seed)); np.random.seed(int(args.seed)); torch.manual_seed(int(args.seed))
    _ensure_human3d_stats_env()
    args.cache_root = args.cache_root.resolve()
    args.judge_cfg = args.judge_cfg.resolve()
    args.judge_ckpt = args.judge_ckpt.resolve()
    args.out_dir = args.out_dir.resolve()
    verbs = [v.strip() for v in str(args.verbs).split(',') if v.strip()]
    events = _load_events(
        args.cache_root,
        ['train', 'val', 'test'],
        set(verbs),
        max_per_split=int(args.max_per_split),
        include_mirror_train=not bool(args.no_mirror_train),
        include_mirror_eval=bool(args.include_mirror_eval),
        flip_mirror_label=bool(args.flip_mirror_label),
    )
    extra_train = _load_extra_train_events(args.extra_train_manifest or [], set(verbs), repeat=int(args.extra_train_repeat))
    if extra_train:
        print(f'[leg-lat] loaded extra generated train labels: {len(extra_train)} rows from {[str(p) for p in args.extra_train_manifest]}', flush=True)
        events.extend(extra_train)
    split_rows = {s: [e for e in events if e['cache_split'] == s] for s in ['train', 'val', 'test']}
    counts = {
        s: {f'{verb}:{label}': int(n) for (verb, label), n in sorted(Counter((e['verb'], e['laterality_label']) for e in rows).items())}
        for s, rows in split_rows.items()
    }
    mirror_counts = {s: int(sum(1 for e in rows if e.get('laterality_from_mirror'))) for s, rows in split_rows.items()}
    print('[leg-lat] dataset counts:', counts, flush=True)
    if not split_rows['train']:
        raise RuntimeError('No training events found. Check cache path / verbs / target parser.')

    motion_dirs = _resolve_motion_dirs()
    train_loader = DataLoader(LegLateralityDataset(split_rows['train'], motion_dirs), batch_size=int(args.batch_size), shuffle=True, num_workers=int(args.num_workers), collate_fn=_collate)
    val_loader = DataLoader(LegLateralityDataset(split_rows['val'], motion_dirs), batch_size=int(args.batch_size), shuffle=False, num_workers=int(args.num_workers), collate_fn=_collate)
    test_loader = DataLoader(LegLateralityDataset(split_rows['test'], motion_dirs), batch_size=int(args.batch_size), shuffle=False, num_workers=int(args.num_workers), collate_fn=_collate)

    device = torch.device('cuda' if torch.cuda.is_available() and not args.cpu else 'cpu')
    datasets_root = Path(__file__).resolve().parents[4] / "datasets"
    prev = Path.cwd(); os.chdir(datasets_root)
    try:
        judge = _load_judge_for_guidance(device=device, judge_cfg_path=str(args.judge_cfg), judge_ckpt_path=str(args.judge_ckpt))
    finally:
        os.chdir(prev)
    _refresh_judge_head_masks(judge)
    model = LegLateralityModel(judge, verbs, head_dim=int(args.head_dim), dropout=float(args.dropout), finetune_backbone=bool(args.finetune_backbone)).to(device)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=float(args.lr), weight_decay=float(args.weight_decay))
    y_counts = Counter(int(e['laterality_y']) for e in split_rows['train'])
    if args.balanced_loss:
        weights = []
        total_y = sum(y_counts.values())
        for cls in [0, 1]:
            weights.append(total_y / max(1, 2 * int(y_counts.get(cls, 0))))
        class_weight = torch.tensor(weights, dtype=torch.float32, device=device)
    else:
        class_weight = None

    best = {'val_acc': -1.0, 'epoch': -1, 'state': None, 'val': None}
    for epoch in range(1, int(args.epochs) + 1):
        model.train()
        if not args.finetune_backbone:
            model.judge.eval()
        total_loss = 0.0; total_n = 0
        for batch in train_loader:
            motion = batch['motion'].to(device=device, dtype=torch.float32)
            mask = batch['time_mask'].to(device=device, dtype=torch.bool)
            y = batch['y'].to(device=device)
            logits = model(motion, mask, batch['verb'])
            loss = F.cross_entropy(logits, y, weight=class_weight)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            total_loss += float(loss.detach().cpu().item()) * int(y.numel())
            total_n += int(y.numel())
        val = _evaluate(model, val_loader, device) if split_rows['val'] else {'overall': {'accuracy': 0.0}, 'by_verb': {}}
        val_acc = float(val['overall'].get('accuracy', 0.0))
        print(f"[leg-lat] epoch {epoch:03d} loss={total_loss/max(total_n,1):.5f} val_acc={val_acc:.4f} val={json.dumps(val['by_verb'], ensure_ascii=False)}", flush=True)
        if val_acc > best['val_acc']:
            best = {'val_acc': val_acc, 'epoch': epoch, 'state': model.heads.state_dict(), 'val': val}

    if best['state'] is not None:
        model.heads.load_state_dict(best['state'])
    test = _evaluate(model, test_loader, device) if split_rows['test'] else {'overall': {}, 'by_verb': {}}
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
    }
    torch.save(ckpt, args.out_dir / 'leg_laterality_heads.pt')
    args_json = {}
    for k, v in vars(args).items():
        if isinstance(v, Path):
            args_json[k] = str(v)
        elif isinstance(v, list):
            args_json[k] = [str(x) if isinstance(x, Path) else x for x in v]
        else:
            args_json[k] = v
    report = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'args': args_json,
        'counts': counts,
        'mirror_counts': mirror_counts,
        'best_epoch': best['epoch'],
        'best_val': best['val'],
        'test': test,
        'label_map': {'lleg': 0, 'rleg': 1},
        'extra_train_manifest': [str(p) for p in (args.extra_train_manifest or [])],
        'extra_train_repeat': int(args.extra_train_repeat),
        'note': 'Prototype leg laterality classifier. Judge backbone is frozen by default; only verb-specific heads are trained. Optional generated labels can be appended to train split via --extra_train_manifest.',
    }
    (args.out_dir / 'train_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"[leg-lat] wrote {args.out_dir / 'leg_laterality_heads.pt'}", flush=True)
    print(f"[leg-lat] wrote {args.out_dir / 'train_report.json'}", flush=True)
    print('[leg-lat] test:', json.dumps(test, ensure_ascii=False, indent=2), flush=True)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description='Train verb-specific left/right leg laterality heads on clean event clips.')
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
    ap.add_argument('--seed', type=int, default=20260615)
    ap.add_argument('--max_per_split', type=int, default=0)
    ap.add_argument('--extra_train_manifest', nargs='*', type=Path, default=[], help='Optional review-result JSON(s) from generated hop/jump laterality labeling. Only manual_label in {lleg,rleg} is used.')
    ap.add_argument('--extra_train_repeat', type=int, default=1, help='Repeat accepted extra generated labels in train split.')
    ap.add_argument('--no_mirror_train', action='store_true', help='Do not use mirrored train-cache events.')
    ap.add_argument('--include_mirror_eval', action='store_true', help='Also include mirrored val/test cache events if present.')
    ap.add_argument('--flip_mirror_label', action='store_true', help='Flip mirror labels only for caches whose mirror text was not left/right swapped.')
    ap.add_argument('--finetune_backbone', action='store_true')
    ap.add_argument('--no_balanced_loss', dest='balanced_loss', action='store_false')
    ap.set_defaults(balanced_loss=True)
    ap.add_argument('--cpu', action='store_true')
    return ap.parse_args()


def main() -> None:
    _train(parse_args())


if __name__ == '__main__':
    main()
