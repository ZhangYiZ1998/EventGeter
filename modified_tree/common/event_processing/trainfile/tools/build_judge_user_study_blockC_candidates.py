#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import torch

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from common.action_segment_extract import PART6_TO_GROUP5
from common.part_assign import phrase2part
from newproj.data.traindis_utils import seg_to_crop_bounds
from newproj.trainfile.infer.infer_chain_stage2_root import _load_judge_for_guidance
from newproj.trainfile.tools.build_judge_user_study_blockBC_event_candidates import C_VERB_POOL
from newproj.trainfile.tools.build_judge_user_study_blockBC_score_review_bundle import (
    DEFAULT_CKPT,
    DEFAULT_CFG,
    _ensure_human3d_stats_env,
    _load_json,
    _pushd,
    _refresh_judge_head_masks,
    _score_event,
)
from newproj.trainfile.tools.export_judge_user_study_blockA_media import _load_motion12, _resolve_motion_dirs


DEFAULT_EVENTS = Path("datasets/thesis/judge_user_study_blockBC_event_candidates_v1.json")
DEFAULT_OUTPUT = Path("datasets/thesis/judge_user_study_blockC_event_candidates_v1.json")

PART6_NAMES = ["spine", "lhand", "rhand", "lleg", "rleg", "root"]
GROUP5_NAMES = ["spine", "left_hand", "right_hand", "legs", "orientation"]
FAMILY4_NAMES = ["spine", "hands", "legs", "orientation"]

HAND_TOKENS = {
    "arm", "arms", "hand", "hands", "shoulder", "shoulders", "elbow", "elbows",
    "wrist", "wrists", "finger", "fingers", "thumb", "thumbs", "palm", "palms",
}
LEG_TOKENS = {
    "leg", "legs", "foot", "feet", "knee", "knees", "thigh", "thighs",
    "ankle", "ankles", "calf", "calves", "shin", "shins", "toe", "toes", "heel", "heels",
}
SPINE_TOKENS = {
    "torso", "chest", "waist", "back", "belly", "hip", "hips", "trunk", "spine",
    "neck", "stomach", "abdomen", "core", "midsection",
}
ORIENTATION_TOKENS = {"head", "heads", "face", "gaze", "eyes"}
PART7_NAMES = ["spine", "lhand", "rhand", "lleg", "rleg", "orient", "traj"]
_SKIP_PHRASES = {"left ", "right "}
_C_PHRASE_BLACKLIST = {"back"}
_PHRASE_ITEMS = sorted(
    [
        (str(key).lower(), [int(v) for v in value])
        for key, value in phrase2part.items()
        if str(key).lower() not in _SKIP_PHRASES and str(key).lower() not in _C_PHRASE_BLACKLIST
    ],
    key=lambda kv: (-len(kv[0]), kv[0]),
)


def _families_from_body_tokens(tokens: List[str]) -> List[str]:
    body_tokens = set(tokens or [])
    out: List[str] = []
    if body_tokens & HAND_TOKENS:
        out.append("hands")
    if body_tokens & LEG_TOKENS:
        out.append("legs")
    if body_tokens & SPINE_TOKENS:
        out.append("spine")
    if body_tokens & ORIENTATION_TOKENS:
        out.append("orientation")
    return out


def _families_from_mask7(mask7: List[int]) -> List[str]:
    fams: List[str] = []
    if bool(mask7[0]):
        fams.append("spine")
    if bool(mask7[1] or mask7[2]):
        fams.append("hands")
    if bool(mask7[3] or mask7[4]):
        fams.append("legs")
    if bool(mask7[5]):
        fams.append("orientation")
    return fams


def _collect_phrase_matches_from_local_text(ev: Dict[str, Any]) -> List[Dict[str, Any]]:
    local_text = str(ev.get("local_text", "") or "").strip().lower()
    if not local_text:
        return []
    blob = f" {local_text} "
    kept: List[Dict[str, Any]] = []
    for phrase, mask7 in _PHRASE_ITEMS:
        if phrase in blob:
            families = _families_from_mask7(mask7)
            # Ignore pure trajectory matches for C; this block is for body-part response.
            if not families:
                continue
            # Prefer longer/specific phrases and suppress generic substrings such as
            # "hand" once "right hand" has already matched.
            if any(phrase in str(item["phrase"]) for item in kept):
                continue
            kept.append({
                "phrase": phrase,
                "mask7": list(mask7),
                "families": families,
            })
    return kept


def _target_from_phrase_matches(matches: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not matches:
        return None
    union = [0] * 7
    for m in matches:
        mask7 = list(m["mask7"])
        for i, v in enumerate(mask7):
            if int(v):
                union[i] = 1

    active_part6 = [PART6_NAMES[i] for i in range(6) if union[i]]
    # We only keep C events with a unique part6 target after considering all matched phrases.
    if len(active_part6) != 1:
        return None
    target_part6 = active_part6[0]
    if target_part6 == "lhand":
        family = "hands"
        target_group5 = "left_hand"
        side_tokens = ["left"]
        body_tokens = ["hand"]
    elif target_part6 == "rhand":
        family = "hands"
        target_group5 = "right_hand"
        side_tokens = ["right"]
        body_tokens = ["hand"]
    elif target_part6 == "lleg":
        family = "legs"
        target_group5 = "legs"
        side_tokens = ["left"]
        body_tokens = ["leg"]
    elif target_part6 == "rleg":
        family = "legs"
        target_group5 = "legs"
        side_tokens = ["right"]
        body_tokens = ["leg"]
    elif target_part6 == "spine":
        family = "spine"
        target_group5 = "spine"
        side_tokens = []
        body_tokens = ["spine"]
    elif target_part6 == "root":
        family = "orientation"
        target_group5 = "orientation"
        side_tokens = []
        body_tokens = ["head"]
    else:
        return None

    return {
        "family4": family,
        "families_detected": [family],
        "group5": target_group5,
        "part6": target_part6,
        "side_tokens": side_tokens,
        "body_tokens": body_tokens,
        "phrase_match": str(matches[0]["phrase"]),
        "phrase_mask7": list(union),
        "phrase_matches_all": [str(m["phrase"]) for m in matches],
    }


def _family_from_event(ev: Dict[str, Any]) -> Optional[str]:
    body_tokens = set(ev.get("body_tokens") or [])
    parts_hint = set(ev.get("parts_hint") or [])
    if body_tokens & HAND_TOKENS:
        return "hands"
    if body_tokens & LEG_TOKENS:
        return "legs"
    if body_tokens & SPINE_TOKENS:
        return "spine"
    if body_tokens & ORIENTATION_TOKENS:
        return "orientation"
    if {"lhand", "rhand"} & parts_hint:
        return "hands"
    if {"lleg", "rleg", "lower"} & parts_hint:
        return "legs"
    if "spine" in parts_hint:
        return "spine"
    if "root" in parts_hint:
        return "orientation"
    return None


def _target_part6_from_event(ev: Dict[str, Any], family: Optional[str]) -> Optional[str]:
    if family not in {"hands", "legs"}:
        return None
    side_tokens = list(ev.get("side_tokens") or [])
    parts_hint = set(ev.get("parts_hint") or [])
    if family == "hands":
        if side_tokens == ["left"] or parts_hint == {"lhand"}:
            return "lhand"
        if side_tokens == ["right"] or parts_hint == {"rhand"}:
            return "rhand"
    if family == "legs":
        if side_tokens == ["left"] or parts_hint == {"lleg"}:
            return "lleg"
        if side_tokens == ["right"] or parts_hint == {"rleg"}:
            return "rleg"
    return None


def _target_group5_from_event(family: Optional[str], target_part6: Optional[str]) -> Optional[str]:
    if target_part6 == "lhand":
        return "left_hand"
    if target_part6 == "rhand":
        return "right_hand"
    if target_part6 in {"lleg", "rleg"}:
        return "legs"
    if family == "spine":
        return "spine"
    if family == "hands":
        return None
    if family == "legs":
        return "legs"
    if family == "orientation":
        return "orientation"
    return None


def _family4_from_part_values(part_values: List[float]) -> Dict[str, float]:
    return {
        "spine": float(part_values[0]),
        "hands": float(max(part_values[1], part_values[2])),
        "legs": float(max(part_values[3], part_values[4])),
        "orientation": float(part_values[5]),
    }


def _group5_from_part_values(part_values: List[float]) -> Dict[str, float]:
    group_values = {name: 0.0 for name in GROUP5_NAMES}
    for idx, value in enumerate(part_values):
        group_values[GROUP5_NAMES[PART6_TO_GROUP5[idx]]] = max(
            group_values[GROUP5_NAMES[PART6_TO_GROUP5[idx]]], float(value)
        )
    return group_values


def _judge_bodypart_result(judge, verb: str, motion12, *, device: torch.device) -> Dict[str, Any]:
    motion = torch.from_numpy(motion12[:, :22, :12]).unsqueeze(0).to(device=device, dtype=torch.float32)
    T = int(motion.shape[1])
    time_mask = torch.ones((1, T), dtype=torch.bool, device=device)
    with torch.no_grad():
        out = judge(motion, act=[verb], time_mask=time_mask)
    probs = out["probs_map"][0].detach().cpu()
    part6_mean = probs.mean(dim=0).tolist()
    part6_peak = probs.max(dim=0).values.tolist()
    part6_mean_named = {PART6_NAMES[i]: float(part6_mean[i]) for i in range(6)}
    part6_peak_named = {PART6_NAMES[i]: float(part6_peak[i]) for i in range(6)}
    family4_mean = _family4_from_part_values(part6_mean)
    family4_peak = _family4_from_part_values(part6_peak)
    group5_mean = _group5_from_part_values(part6_mean)
    group5_peak = _group5_from_part_values(part6_peak)

    def _argmax_name(d: Dict[str, float]) -> str:
        return max(d.items(), key=lambda kv: kv[1])[0]

    return {
        "T": T,
        "part6_mean_prob": part6_mean_named,
        "part6_peak_prob": part6_peak_named,
        "group5_mean_prob": group5_mean,
        "group5_peak_prob": group5_peak,
        "family4_mean_prob": family4_mean,
        "family4_peak_prob": family4_peak,
        "pred_part6_by_mean": _argmax_name(part6_mean_named),
        "pred_part6_by_peak": _argmax_name(part6_peak_named),
        "pred_group5_by_mean": _argmax_name(group5_mean),
        "pred_group5_by_peak": _argmax_name(group5_peak),
        "pred_family4_by_mean": _argmax_name(family4_mean),
        "pred_family4_by_peak": _argmax_name(family4_peak),
    }


def build_c_candidates(
    *,
    events_json: Path,
    out_json: Path,
    judge_cfg: Path,
    judge_ckpt: Path,
) -> None:
    events_json = events_json.resolve()
    out_json = out_json.resolve()
    judge_cfg = judge_cfg.resolve()
    judge_ckpt = judge_ckpt.resolve()
    payload = _load_json(events_json)
    motion_dirs = _resolve_motion_dirs()
    _ensure_human3d_stats_env()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    datasets_root = Path(__file__).resolve().parents[4] / "datasets"
    with _pushd(datasets_root):
        judge = _load_judge_for_guidance(
            device=device,
            judge_cfg_path=str(judge_cfg),
            judge_ckpt_path=str(judge_ckpt),
        )
    _refresh_judge_head_masks(judge)

    output: Dict[str, Any] = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_events_json": str(events_json),
            "study_version": "blockC_event_candidates_v1",
            "judge_cfg": str(judge_cfg.resolve()),
            "judge_ckpt": str(judge_ckpt.resolve()),
            "selection_policy": (
                "Select from current BC source-event pool. Keep only verbs in C_VERB_POOL "
                "and only events whose prompt can be resolved to a body family target "
                "(spine/hands/legs/orientation), with optional side-specific target for hands/legs. "
                "Precompute judge event scores and body-part response summaries on display window = core_seg ± 20."
            ),
            "c_verb_pool": sorted(C_VERB_POOL),
        },
        "verbs": {},
    }

    selected_events = 0
    tier_counter: Counter[str] = Counter()
    family_counter: Counter[str] = Counter()
    manual_review_counter = 0

    for verb in payload["metadata"]["verb_pool"]:
        info = payload["verbs"][verb]
        verb_out_events: List[Dict[str, Any]] = []
        for ev in info["events"]:
            if verb not in C_VERB_POOL:
                continue
            phrase_matches = _collect_phrase_matches_from_local_text(ev)
            if not phrase_matches:
                continue
            target = _target_from_phrase_matches(phrase_matches)
            if target is None:
                continue
            family = target["family4"]
            families_detected = list(target["families_detected"])
            target_part6 = target["part6"]
            target_group5 = target["group5"]

            name = str(ev["name"])
            motion12_all, _motion_path = _load_motion12(name, motion_dirs)
            seq_len = int(motion12_all.shape[0])
            core_seg = list(ev.get("core_seg") or ev["seg"])
            start, end = seg_to_crop_bounds(core_seg, seq_len, context_frames=20)
            motion12 = motion12_all[start:end].copy()

            event_scores = _score_event(judge, verb, motion12, device=device)
            bodypart_scores = _judge_bodypart_result(judge, verb, motion12, device=device)

            selection_tier = "part6_specific"

            side_margin_peak = None
            side_margin_mean = None
            if target_part6 in {"lhand", "rhand"}:
                left_peak = bodypart_scores["part6_peak_prob"]["lhand"]
                right_peak = bodypart_scores["part6_peak_prob"]["rhand"]
                left_mean = bodypart_scores["part6_mean_prob"]["lhand"]
                right_mean = bodypart_scores["part6_mean_prob"]["rhand"]
                side_margin_peak = float(right_peak - left_peak) if target_part6 == "rhand" else float(left_peak - right_peak)
                side_margin_mean = float(right_mean - left_mean) if target_part6 == "rhand" else float(left_mean - right_mean)
            elif target_part6 in {"lleg", "rleg"}:
                left_peak = bodypart_scores["part6_peak_prob"]["lleg"]
                right_peak = bodypart_scores["part6_peak_prob"]["rleg"]
                left_mean = bodypart_scores["part6_mean_prob"]["lleg"]
                right_mean = bodypart_scores["part6_mean_prob"]["rleg"]
                side_margin_peak = float(right_peak - left_peak) if target_part6 == "rleg" else float(left_peak - right_peak)
                side_margin_mean = float(right_mean - left_mean) if target_part6 == "rleg" else float(left_mean - right_mean)

            event_out = dict(ev)
            event_out["display_seg"] = [int(start), int(end)]
            event_out["c_selected"] = True
            event_out["c_selection_tier"] = selection_tier
            event_out["c_target"] = dict(target)
            event_out["c_target"]["parts_hint"] = list(ev.get("parts_hint") or [])
            event_out["c_clean_target"] = True
            event_out["c_manual_review_recommended"] = False
            event_out["judge_event_scores"] = event_scores
            event_out["judge_bodypart_scores"] = bodypart_scores
            event_out["judge_target_checks"] = {
                "family4_match_by_peak": bool(bodypart_scores["pred_family4_by_peak"] == family),
                "family4_match_by_mean": bool(bodypart_scores["pred_family4_by_mean"] == family),
                "group5_match_by_peak": (
                    bool(bodypart_scores["pred_group5_by_peak"] == target_group5) if target_group5 is not None else None
                ),
                "group5_match_by_mean": (
                    bool(bodypart_scores["pred_group5_by_mean"] == target_group5) if target_group5 is not None else None
                ),
                "part6_match_by_peak": (
                    bool(bodypart_scores["pred_part6_by_peak"] == target_part6) if target_part6 is not None else None
                ),
                "part6_match_by_mean": (
                    bool(bodypart_scores["pred_part6_by_mean"] == target_part6) if target_part6 is not None else None
                ),
                "side_margin_peak": side_margin_peak,
                "side_margin_mean": side_margin_mean,
            }
            verb_out_events.append(event_out)
            selected_events += 1
            tier_counter[selection_tier] += 1
            family_counter[family] += 1
            if len(families_detected) > 1:
                manual_review_counter += 1

        if verb_out_events:
            output["verbs"][verb] = {
                "selected_count": len(verb_out_events),
                "events": verb_out_events,
            }

    output["metadata"]["num_verbs"] = len(output["verbs"])
    output["metadata"]["num_events"] = selected_events
    output["metadata"]["tier_counts"] = dict(tier_counter)
    output["metadata"]["family_counts"] = dict(family_counter)
    output["metadata"]["manual_review_recommended"] = int(manual_review_counter)

    out_json.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[blockC-events] wrote {out_json}")
    print(json.dumps(output["metadata"], indent=2, ensure_ascii=False))


def main() -> None:
    build_c_candidates(
        events_json=DEFAULT_EVENTS,
        out_json=DEFAULT_OUTPUT,
        judge_cfg=DEFAULT_CFG,
        judge_ckpt=DEFAULT_CKPT,
    )


if __name__ == "__main__":
    main()
