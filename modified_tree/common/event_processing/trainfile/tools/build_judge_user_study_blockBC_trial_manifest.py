#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_BC_EVENTS = Path("datasets/thesis/judge_user_study_blockBC_event_candidates_v1.json")
DEFAULT_C_EVENTS = Path("datasets/thesis/judge_user_study_blockC_event_candidates_v1.json")
DEFAULT_OUTPUT = Path("datasets/thesis/judge_user_study_blockBC_trial_manifest_v1.json")
DISPLAY_PAD_FRAMES = 20


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _display_seg(core_seg: List[int], fallback_seg: List[int]) -> List[int]:
    if core_seg and len(core_seg) == 2:
        start, end = int(core_seg[0]), int(core_seg[1])
        return [start - DISPLAY_PAD_FRAMES, end + DISPLAY_PAD_FRAMES]
    start, end = int(fallback_seg[0]), int(fallback_seg[1])
    return [start - DISPLAY_PAD_FRAMES, end + DISPLAY_PAD_FRAMES]


def _event_text(ev: Dict[str, Any]) -> str:
    local = str(ev.get("local_text", "") or "").strip()
    if local:
        return local
    return str(ev.get("caption", "") or "").strip()


def _candidate_preview_record(ev: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "key": str(ev.get("key", "")),
        "name": str(ev.get("name", "")),
        "split": str(ev.get("split", "")),
        "seg": [int(x) for x in ev.get("seg", [])],
        "core_seg": [int(x) for x in ev.get("core_seg", [])] if ev.get("core_seg") else None,
        "display_seg": _display_seg(list(ev.get("core_seg") or []), list(ev.get("seg") or [])),
        "event_text": _event_text(ev),
        "score": float(ev.get("score", 0.0)),
        "c_prompt_level": str(ev.get("c_prompt_level", "verb_only")),
        "body_part_prompt_eligible": bool(ev.get("body_part_prompt_eligible", False)),
    }


def build_manifest(bc_payload: Dict[str, Any], c_payload: Dict[str, Any]) -> Dict[str, Any]:
    bc_verbs = dict(bc_payload.get("verbs", {}) or {})
    c_verbs = dict(c_payload.get("verbs", {}) or {})

    trials: List[Dict[str, Any]] = []
    c_enabled_count = 0
    for verb in sorted(bc_verbs.keys()):
        bc_rec = dict(bc_verbs[verb] or {})
        bc_events = list(bc_rec.get("events", []) or [])
        if not bc_events:
            continue

        c_rec: Optional[Dict[str, Any]] = c_verbs.get(verb)
        c_events = list((c_rec or {}).get("events", []) or [])

        if c_events:
            primary = dict(c_events[0])
            c_event_keys = {str(x.get("key", "")) for x in c_events}
            backups = c_events[1:] + [ev for ev in bc_events if str(ev.get("key", "")) not in c_event_keys]
            c_enabled = True
            c_enabled_count += 1
        else:
            primary = dict(bc_events[0])
            backups = bc_events[1:]
            c_enabled = False

        trial = {
            "trial_id": f"{verb}__bc_trial_1",
            "block": "BC",
            "verb": verb,
            "presentation": {
                "show_only_verb_for_ranking": True,
                "combined_bc_flow": c_enabled,
            },
            "source_event": {
                "key": str(primary.get("key", "")),
                "name": str(primary.get("name", "")),
                "split": str(primary.get("split", "")),
                "seg": [int(x) for x in primary.get("seg", [])],
                "core_seg": [int(x) for x in primary.get("core_seg", [])] if primary.get("core_seg") else None,
                "display_seg": _display_seg(list(primary.get("core_seg") or []), list(primary.get("seg") or [])),
                "event_text": _event_text(primary),
                "caption": str(primary.get("caption", "") or "").strip(),
                "score": float(primary.get("score", 0.0)),
                "parts_hint": list(primary.get("parts_hint", []) or []),
                "gp": [int(x) for x in primary.get("gp", [])],
                "body_tokens": list(primary.get("body_tokens", []) or []),
                "side_tokens": list(primary.get("side_tokens", []) or []),
                "c_prompt_level": str(primary.get("c_prompt_level", "verb_only")),
                "body_part_prompt_eligible": bool(primary.get("body_part_prompt_eligible", False)),
                "slots": dict(primary.get("slots", {}) or {}),
            },
            "candidate_generation_plan": {
                "target_candidate_count": 20,
                "selection_plan": {
                    "participant_visible_candidates": 3,
                    "judge_rank_buckets": ["high", "mid", "low"],
                },
                "status": "pending_generation",
            },
            "candidate_media": [],
            "backup_source_events": [_candidate_preview_record(ev) for ev in backups[:4]],
            "c_task": {
                "enabled": c_enabled,
                "target_part6": None,
                "target_phrase": None,
                "judge_target_checks_available": False,
            },
        }
        if c_enabled:
            target = dict(primary.get("c_target", {}) or {})
            trial["c_task"] = {
                "enabled": True,
                "target_part6": target.get("part6"),
                "target_phrase": target.get("phrase_match"),
                "judge_target_checks_available": bool(primary.get("judge_target_checks")),
                "judge_part6_reference": {
                    "pred_part6_by_peak": ((primary.get("judge_bodypart_scores") or {}).get("pred_part6_by_peak")),
                    "pred_part6_by_mean": ((primary.get("judge_bodypart_scores") or {}).get("pred_part6_by_mean")),
                    "part6_match_by_peak": ((primary.get("judge_target_checks") or {}).get("part6_match_by_peak")),
                    "part6_match_by_mean": ((primary.get("judge_target_checks") or {}).get("part6_match_by_mean")),
                    "side_margin_peak": ((primary.get("judge_target_checks") or {}).get("side_margin_peak")),
                    "side_margin_mean": ((primary.get("judge_target_checks") or {}).get("side_margin_mean")),
                },
            }
        trials.append(trial)

    return {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "study_version": "blockBC_trial_manifest_v1",
            "source_bc_events_json": str(DEFAULT_BC_EVENTS),
            "source_c_events_json": str(DEFAULT_C_EVENTS),
            "num_verbs": len(trials),
            "num_trials": len(trials),
            "num_c_enabled_trials": c_enabled_count,
            "display_pad_frames": DISPLAY_PAD_FRAMES,
            "notes": [
                "One BC trial per verb.",
                "Ranking stage displays verb only.",
                "If c_task.enabled is true, the same trial continues to a part6 match judgment stage.",
                "candidate_media is intentionally empty at this stage and will be filled after generation.",
            ],
        },
        "trials": trials,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser("Build BC trial-level manifest from BC/C source-event pools.")
    parser.add_argument("--bc_events_json", type=Path, default=DEFAULT_BC_EVENTS)
    parser.add_argument("--c_events_json", type=Path, default=DEFAULT_C_EVENTS)
    parser.add_argument("--out_json", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    bc_payload = _load_json(args.bc_events_json)
    c_payload = _load_json(args.c_events_json)
    manifest = build_manifest(bc_payload, c_payload)
    args.out_json.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
    print(f"[blockBC-manifest] wrote: {args.out_json}")
    print(
        f"[blockBC-manifest] trials={manifest['metadata']['num_trials']} "
        f"c_enabled={manifest['metadata']['num_c_enabled_trials']}"
    )


if __name__ == "__main__":
    main()
