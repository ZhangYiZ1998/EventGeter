#!/usr/bin/env python3
"""Writes the Judge dataset configuration of FrankenStein (eventgeter/judge/training/dataset.py, schema
judge-dataset-cfg-v1), the settings of the paper's EventWeaver labels arm:
  mirror = feature (the mirror of a train sample is its 141D feature mirrored, with the sample's labels copied);
  splits = the official split after the 1-20 s filter (label_adapter.py --labels frankenmotion);
  vocabulary: data-driven head set, threshold N = 20 original train positives, masks reused from the HumanML3D v3 table,
  derive_empty_top = drop, and 15 verbs without a definite body movement excluded by semantic class (perception /
  orientation: look face; rest / holding: pause rest maintain; abstract / light verbs: come go use take change lead
  regain exercise gesture move; stop and recover are kept).
Default locations are under $EVENTGETER_FM_WORK: judge_inputs/ (judge_inputs.py, parse_texts.py, posture_split.py),
adapters/frankenmotion/annotations/splits/ and judge/ (the artifacts written by judge_vocab / judge_norm /
judge_dir_frames).
usage: python -m examples.frankenstein.judge_config [--out judge/frankenstein.json]
       [--motion-dir DIR] [--parser-export JSONL] [--posture-split JSONL] [--splits-dir DIR] [--artifact-dir DIR]"""
import argparse
import json
from pathlib import Path

from eventgeter.judge.training.dataset import SCHEMA
from eventgeter.judge import factory as JF
from examples.frankenstein import paths

EXCLUDE_VERBS = ['look', 'face', 'pause', 'rest', 'maintain', 'come', 'go', 'use', 'take', 'change', 'lead', 'regain',
                 'exercise', 'gesture', 'move']


def config(motion_dir, parser_export, posture_split, splits_dir, artifact_dir):
    return {
        'schema': SCHEMA, 'name': 'frankenstein',
        'motion_dir': str(motion_dir),
        'splits': {s: str(Path(splits_dir) / f'{s}.txt') for s in ('train', 'val', 'test')},
        'mirror': 'feature', 'mirror_prefix': 'M', 'skip_missing': False, 'min_joints': 22,
        'parser_export': str(parser_export), 'posture_split': str(posture_split),
        'expect': {'train': 25644, 'val': 1651},
        'artifacts': {'action_dic': str(Path(artifact_dir) / 'action_dic_frankenstein.pkl'),
                      'mask_file': str(Path(artifact_dir) / 'verb_gpmask_frankenstein.json'),
                      'norm': str(Path(artifact_dir) / 'feat141_judge_norm.npz'),
                      'dir_frames': str(Path(artifact_dir) / 'dir_frames.pkl')},
        'vocab': {'head_rule': 'data', 'min_known': 10, 'min_pos': 20, 'mask_reuse': str(JF.MASK_SETS['g141v3']),
                  'derive_empty_top': 'drop', 'exclude_verbs': EXCLUDE_VERBS},
    }


def main():
    w = paths.work_dir()
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', type=Path, default=w / 'judge' / 'frankenstein.json')
    ap.add_argument('--motion-dir', type=Path, default=w / 'judge_inputs' / 'motion16')
    ap.add_argument('--parser-export', type=Path, default=w / 'judge_inputs' / 'parser_export.jsonl')
    ap.add_argument('--posture-split', type=Path, default=w / 'judge_inputs' / 'posture_split.jsonl')
    ap.add_argument('--splits-dir', type=Path, default=w / 'adapters' / 'frankenmotion' / 'annotations' / 'splits')
    ap.add_argument('--artifact-dir', type=Path, default=w / 'judge')
    a = ap.parse_args()
    c = config(a.motion_dir.resolve(), a.parser_export.resolve(), a.posture_split.resolve(), a.splits_dir.resolve(),
               a.artifact_dir.resolve())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(c, indent=1) + '\n')
    print('written', a.out)


if __name__ == '__main__':
    main()
