#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from newproj.trainfile.tools.build_judge_user_study_blockBC_candidate_scores import (
    _load_gt_motion12_for_event,
    _rotroot135_to_motion12,
)
from newproj.trainfile.tools.export_judge_user_study_blockA_media import (
    _ensure_dir,
    _resolve_motion_dirs,
    _render_gif,
    _to_local_joints,
)
from models.smpl_joint import SMPLJoint
from common.rawdatautil import get_config

DEFAULT_SCORES_JSON = Path('datasets/thesis/judge_user_study_blockBC_candidate_scores_v1.json')
DEFAULT_BUNDLE_ROOT = Path('datasets/thesis/user_study/blockBC_v1')


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)


def _resolve_smpl_path() -> Path:
    tools_dir = Path(__file__).resolve().parent
    datasets_root = tools_dir.parents[2]
    candidates = [
        datasets_root / 'models' / 'SMPLX_NEUTRAL.npz',
        Path('datasets/models/SMPLX_NEUTRAL.npz').resolve(),
        Path('models/SMPLX_NEUTRAL.npz').resolve(),
    ]
    for cand in candidates:
        if cand.exists():
            return cand
    raise FileNotFoundError('Could not resolve SMPLX_NEUTRAL.npz')


def _friendly_part_label(part6: Optional[str], phrase_match: Optional[str] = None) -> str:
    if phrase_match:
        return phrase_match
    mapping = {
        'lhand': 'left hand',
        'rhand': 'right hand',
        'lleg': 'left leg',
        'rleg': 'right leg',
        'spine': 'torso/spine',
        'root': 'head/orientation',
    }
    return mapping.get(str(part6 or ''), str(part6 or ''))


def _find_event(info: Dict[str, Any], event_key: str) -> Dict[str, Any]:
    for ev in info.get('events', []):
        if str(ev.get('key')) == str(event_key):
            return ev
    raise KeyError(f'event_key not found under verb block: {event_key}')


def _find_candidate(event: Dict[str, Any], candidate_id: str) -> Dict[str, Any]:
    for cand in event.get('candidates', []):
        if str(cand.get('candidate_id')) == str(candidate_id):
            return cand
    raise KeyError(f'candidate_id not found under event {event.get("key")}: {candidate_id}')


def _resolve_pair_records(verb: str, info: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    rp = dict(info['recommended_trial_pair'])
    high_event_key = str(rp.get('high_event_key') or rp.get('event_key') or '')
    low_event_key = str(rp.get('low_event_key') or rp.get('event_key') or '')
    if not high_event_key or not low_event_key:
        raise ValueError(f'Missing event key(s) in recommended_trial_pair for verb={verb}')
    high_event = _find_event(info, high_event_key)
    low_event = _find_event(info, low_event_key)
    high_cand = _find_candidate(high_event, str(rp['high_candidate_id']))
    low_cand = _find_candidate(low_event, str(rp['low_candidate_id']))
    return rp, high_event, high_cand, low_event, low_cand


def _resolve_event_pair_records(event: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    rp = dict(event.get('recommended_pair') or {})
    if not rp:
        raise ValueError(f'Missing recommended_pair for event={event.get("key")}')
    high_cand = _find_candidate(event, str(rp['high_candidate_id']))
    low_cand = _find_candidate(event, str(rp['low_candidate_id']))
    return rp, high_cand, low_cand


def _load_generated_motion12(npz_path: str, event_key: str) -> np.ndarray:
    with np.load(npz_path, allow_pickle=False) as z:
        if event_key not in z.files:
            raise KeyError(f'{event_key} not found in {npz_path}')
        arr = np.asarray(z[event_key], dtype=np.float32)
    return _rotroot135_to_motion12(arr)


def _export_candidate_media(
    *,
    bundle_root: Path,
    trial_id: str,
    slot: str,
    event: Dict[str, Any],
    candidate: Dict[str, Any],
    motion_dirs: Sequence[Path],
    smpl_model: SMPLJoint,
    fps: int,
) -> Dict[str, Any]:
    media_dir = bundle_root / 'media'
    _ensure_dir(media_dir)
    gif_rel = Path('media') / f'{trial_id}__{slot}.gif'
    gif_path = bundle_root / gif_rel

    cand_type = str(candidate.get('candidate_type'))
    if cand_type == 'gt':
        motion12, gt_meta = _load_gt_motion12_for_event(event, motion_dirs)
        source_info = {
            'candidate_type': 'gt',
            'motion_source_path': gt_meta.get('motion_source_path'),
            'display_seg': list(gt_meta.get('display_seg', [])),
            'anchor_seg': list(gt_meta.get('anchor_seg', [])),
            'length_T': int(motion12.shape[0]),
        }
    else:
        motion12 = _load_generated_motion12(str(candidate['npz_path']), str(candidate['event_key']))
        source_info = {
            'candidate_type': 'generated',
            'npz_path': str(candidate.get('npz_path')),
            'length_T': int(motion12.shape[0]),
        }

    joints = _to_local_joints(motion12, smpl_model)
    _render_gif(joints, gif_path, title=' ', fps=int(fps))
    source_info['gif_relpath'] = str(gif_rel).replace(os.sep, '/')
    return source_info


def build_bundle(*, scores_json: Path, bundle_root: Path, fps: int, limit_verbs: int = 0, only_verb: str = '') -> None:
    payload = _load_json(scores_json)
    bundle_root = bundle_root.resolve()
    _ensure_dir(bundle_root)
    _ensure_dir(bundle_root / 'results')

    motion_dirs = _resolve_motion_dirs()
    smpl_model = SMPLJoint(str(_resolve_smpl_path()))

    verb_items = list(payload.get('verbs', {}).items())
    if str(only_verb).strip():
        verb_items = [(v, info) for v, info in verb_items if v == str(only_verb).strip()]
    if int(limit_verbs) > 0:
        verb_items = verb_items[: int(limit_verbs)]

    trials: List[Dict[str, Any]] = []
    total_events = sum(len(info.get('events', [])) for _, info in verb_items)
    built = 0
    for verb, info in verb_items:
        for event_idx, event in enumerate(info.get('events', []), start=1):
            rp, high_cand, low_cand = _resolve_event_pair_records(event)
            trial_id = f'{verb}__trial_{event_idx}'
            c_target = dict(event.get('c_target') or {})

            high_media = _export_candidate_media(
                bundle_root=bundle_root,
                trial_id=trial_id,
                slot='cand1',
                event=event,
                candidate=high_cand,
                motion_dirs=motion_dirs,
                smpl_model=smpl_model,
                fps=int(fps),
            )
            low_media = _export_candidate_media(
                bundle_root=bundle_root,
                trial_id=trial_id,
                slot='cand2',
                event=event,
                candidate=low_cand,
                motion_dirs=motion_dirs,
                smpl_model=smpl_model,
                fps=int(fps),
            )

            trial = {
                'trial_id': trial_id,
                'verb': verb,
                'prompt_text': verb,
                'source_event_key': str(event.get('key')),
                'pair_selection': {
                    'selection_level': 'same_event',
                    'strategy': rp.get('strategy'),
                    'score_field': rp.get('score_field'),
                    'score_gap': float(rp.get('score_gap', 0.0)),
                    'allow_gt_in_pair': bool(rp.get('allow_gt_in_pair', False)),
                    'triggered_fallback': False,
                },
                'c_enabled': bool(c_target),
                'c_prompt': {
                    'target_part6': (c_target or {}).get('part6'),
                    'target_phrase': _friendly_part_label((c_target or {}).get('part6'), (c_target or {}).get('phrase_match')) if c_target else None,
                    'phrase_match': (c_target or {}).get('phrase_match'),
                } if c_target else None,
                'candidates': [
                    {
                        'slot_id': 'cand1',
                        'quality_role': 'high',
                        'event_key': str(event.get('key')),
                        'candidate_id': str(high_cand.get('candidate_id')),
                        'candidate_type': str(high_cand.get('candidate_type')),
                        'source_label': str(high_cand.get('source_label')),
                        'root_label': high_cand.get('root_label'),
                        'run_name': high_cand.get('run_name'),
                        'local_text': str(event.get('local_text', '')),
                        'caption': str(event.get('caption', '')),
                        'scores': dict(high_cand.get('scores', {})),
                        'judge_part6': dict(high_cand.get('judge_part6', {})) if high_cand.get('judge_part6') else None,
                        'judge_part6_checks': dict(high_cand.get('judge_part6_checks', {})) if high_cand.get('judge_part6_checks') else None,
                        'media': {'gif_relpath': high_media['gif_relpath']},
                        'source_info': high_media,
                    },
                    {
                        'slot_id': 'cand2',
                        'quality_role': 'low',
                        'event_key': str(event.get('key')),
                        'candidate_id': str(low_cand.get('candidate_id')),
                        'candidate_type': str(low_cand.get('candidate_type')),
                        'source_label': str(low_cand.get('source_label')),
                        'root_label': low_cand.get('root_label'),
                        'run_name': low_cand.get('run_name'),
                        'local_text': str(event.get('local_text', '')),
                        'caption': str(event.get('caption', '')),
                        'scores': dict(low_cand.get('scores', {})),
                        'judge_part6': dict(low_cand.get('judge_part6', {})) if low_cand.get('judge_part6') else None,
                        'judge_part6_checks': dict(low_cand.get('judge_part6_checks', {})) if low_cand.get('judge_part6_checks') else None,
                        'media': {'gif_relpath': low_media['gif_relpath']},
                        'source_info': low_media,
                    },
                ],
            }
            trials.append(trial)
            built += 1
            print(
                f"[blockBC-bundle] {built}/{total_events} {verb} event#{event_idx} "
                f"-> gap={trial['pair_selection']['score_gap']:.4f} c={trial['c_enabled']}"
            )

    manifest = {
        'metadata': {
            'generated_at': datetime.now(timezone.utc).isoformat(),
            'study_version': 'blockBC_v2',
            'source_candidate_scores_json': str(scores_json.resolve()),
            'bundle_root': str(bundle_root),
            'num_trials': len(trials),
            'num_c_trials': sum(1 for t in trials if t['c_enabled']),
            'results_format': 'participant-level JSON export',
            'display_policy': 'Two-candidate verb comparison; optional part-match yes/no per candidate when c_enabled.',
        },
        'trials': trials,
    }
    (bundle_root / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[blockBC-bundle] wrote manifest: {bundle_root / "manifest.json"}')


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser('Build the local Block-BC user-study bundle from selected candidate scores.')
    p.add_argument('--scores_json', type=Path, default=DEFAULT_SCORES_JSON)
    p.add_argument('--bundle_root', type=Path, default=DEFAULT_BUNDLE_ROOT)
    p.add_argument('--fps', type=int, default=20)
    p.add_argument('--limit_verbs', type=int, default=0)
    p.add_argument('--only_verb', type=str, default='')
    return p.parse_args()


def main() -> None:
    args = parse_args()
    build_bundle(
        scores_json=args.scores_json,
        bundle_root=args.bundle_root,
        fps=int(args.fps),
        limit_verbs=int(args.limit_verbs),
        only_verb=str(args.only_verb or ''),
    )


if __name__ == '__main__':
    main()
