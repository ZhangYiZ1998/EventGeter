#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


INDEX_ROLE_SPECS = [
    ("positive_high", "positive", 1),
    ("positive_near", "positive", 2),
    ("negative_semantic_hard", "negative", 1),
    ("negative_boundary_failure", "negative", 2),
]

DISPLAY_PAD_FRAMES = 20


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _sample_id(verb: str, role: str, variant: int) -> str:
    return f"{verb}__{role}_{int(variant)}"


def _display_seg(seg: List[int], role: str) -> List[int]:
    start, end = int(seg[0]), int(seg[1])
    return [start - DISPLAY_PAD_FRAMES, end + DISPLAY_PAD_FRAMES]


def _event_text_from_clip(clip: Dict[str, Any]) -> str:
    local = str(clip.get("local_text", "") or "").strip()
    if local:
        return local
    cap = str(clip.get("caption", "") or "").strip()
    return cap


def _event_text_from_source_event(source_event: Dict[str, Any]) -> str:
    local = str(source_event.get("local_text", "") or "").strip()
    if local:
        return local
    return str(source_event.get("caption", "") or "").strip()


def build_manifest(index_payload: Dict[str, Any], *, study_root: Path) -> Dict[str, Any]:
    verbs = dict(index_payload.get("verbs", {}) or {})
    samples: List[Dict[str, Any]] = []
    for verb in sorted(verbs.keys()):
        rec = dict(verbs[verb] or {})
        pos_high_clip = dict(rec.get("positive_high", {}) or {})
        pos_near_clip = dict(rec.get("positive_near", {}) or {})
        pos_high_text = _event_text_from_clip(pos_high_clip)
        pos_near_text = _event_text_from_clip(pos_near_clip)
        for index_role, manifest_role, variant in INDEX_ROLE_SPECS:
            clip = dict(rec.get(index_role, {}) or {})
            if not clip:
                continue
            sample_id = _sample_id(verb, manifest_role, variant)
            media_dir = Path("media") / verb
            display_text = ""
            if index_role == "positive_high":
                display_text = pos_high_text
            elif index_role == "positive_near":
                display_text = pos_near_text
            else:
                source_event = dict(clip.get("prompt_source_event", {}) or {})
                display_text = _event_text_from_source_event(source_event)
                if not display_text:
                    display_text = pos_high_text or pos_near_text or verb
            sample = {
                "sample_id": sample_id,
                "block": "A",
                "verb": verb,
                "role": manifest_role,
                "variant": int(variant),
                "source_role": index_role,
                "polarity": manifest_role,
                "prompt": {
                    "target_verb": verb,
                },
                "display": {
                    "event_text": display_text,
                },
                "clip": {
                    "source_type": str(clip.get("source_type", "event_kept")),
                    "key": str(clip.get("key", "")),
                    "id": str(clip.get("id", clip.get("key", sample_id))),
                    "name": str(clip.get("name", "")),
                    "seg": [int(clip["seg"][0]), int(clip["seg"][1])],
                    "seg_display": _display_seg(list(clip["seg"]), manifest_role),
                    "core_seg": [int(x) for x in clip.get("core_seg", [])] if clip.get("core_seg") else None,
                    "length": int(clip.get("length", 0)),
                    "score": float(clip.get("score", 0.0)),
                    "parts_hint": list(clip.get("parts_hint", []) or []),
                    "gp": [int(x) for x in clip.get("gp", [])],
                },
                "media": {
                    "gif_relpath": str(media_dir / f"{sample_id}.gif"),
                    "npz_relpath": str(media_dir / f"{sample_id}.npz"),
                    "meta_relpath": str(media_dir / f"{sample_id}.json"),
                },
                "provenance": clip,
            }
            samples.append(sample)

    manifest = {
        "metadata": {
            "block": "A",
            "study_version": "blockA_v1",
            "generated_at": datetime.now(timezone.utc).isoformat(),
                    "study_root": str(study_root),
                    "source_index": "datasets/thesis/judge_user_study_blockA_index_v1.json",
                    "num_verbs": len(verbs),
                    "num_samples": len(samples),
                    "role_order": ["positive", "negative"],
                    "variant_order": [1, 2],
                    "display_pad_frames": int(DISPLAY_PAD_FRAMES),
            "questions": [
                {
                    "id": "contains_target_verb",
                    "type": "single_choice",
                    "required": True,
                    "prompt_template": "Does this clip match the action described by the text for '{verb}'?",
                    "options": [
                        {"value": "yes", "label": "Yes"},
                        {"value": "no", "label": "No"},
                        {"value": "unsure", "label": "Unsure"},
                    ],
                },
                {
                    "id": "notes",
                    "type": "free_text",
                    "required": False,
                    "prompt_template": "Optional notes",
                },
            ],
        },
        "samples": samples,
    }
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser("Build a flat Block-A manifest from the current JSON index.")
    parser.add_argument(
        "--index_json",
        type=Path,
        default=Path("datasets/thesis/judge_user_study_blockA_index_v1.json"),
    )
    parser.add_argument(
        "--study_root",
        type=Path,
        default=Path("datasets/thesis/user_study/blockA_v1"),
    )
    parser.add_argument(
        "--out_manifest",
        type=Path,
        default=None,
        help="Optional explicit output path. Defaults to <study_root>/manifest.json",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    payload = _load_json(args.index_json)
    _ensure_dir(args.study_root)
    _ensure_dir(args.study_root / "media")
    _ensure_dir(args.study_root / "results")
    manifest = build_manifest(payload, study_root=args.study_root)
    out_manifest = args.out_manifest or (args.study_root / "manifest.json")
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
    print(f"[blockA-manifest] wrote manifest: {out_manifest}")
    print(f"[blockA-manifest] verbs={manifest['metadata']['num_verbs']} samples={manifest['metadata']['num_samples']}")


if __name__ == "__main__":
    main()
