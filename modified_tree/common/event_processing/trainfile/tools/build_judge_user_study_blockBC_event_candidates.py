#!/usr/bin/env python3
from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence


CACHE_DIR = Path(
    "datasets/animation/newproj/motion_event_cache_raw30_v3_partassign6_20260513_oldmotionsplit"
)
BLOCKA_INDEX_SCRIPT = Path(
    "datasets/newproj/trainfile/tools/build_judge_user_study_blockA_index.py"
)
DEFAULT_OUTPUT = Path("datasets/thesis/judge_user_study_blockBC_event_candidates_v1.json")
SPLITS = ("train", "val", "test")
TARGET_PER_VERB = 3
C_VERB_POOL = {
    "wave",
    "throw",
    "kick",
    "lift",
    "wipe",
    "punch",
    "push",
    "hit",
    "scratch",
    "point",
    "wash",
    "hop",
    "jump",
    "slide",
    "rub",
    "twist",
    "lean",
    "stumble",
    "clap",
    "spread",
}

SIDE_TOKENS = {"left", "right"}
BODY_TOKENS = {
    "arm",
    "arms",
    "hand",
    "hands",
    "leg",
    "legs",
    "foot",
    "feet",
    "torso",
    "spine",
    "back",
    "head",
    "heads",
    "shoulder",
    "shoulders",
    "hip",
    "hips",
    "knee",
    "knees",
    "elbow",
    "elbows",
    "wrist",
    "wrists",
}
POSSESSIVE_TOKENS = {"his", "her", "their"}


@dataclass(frozen=True)
class Candidate:
    key: str
    split: str
    item: Dict[str, Any]
    local_text: str
    tokens: Sequence[str]
    parts_hint: Sequence[str]
    gp: Sequence[int]
    body_tokens: Sequence[str]
    side_tokens: Sequence[str]
    c_prompt_level: str
    b_score_tuple: Sequence[Any]
    bc_score_tuple: Sequence[Any]
    template_key: str


def _load_verb_pool() -> List[str]:
    module = ast.parse(BLOCKA_INDEX_SCRIPT.read_text())
    for node in module.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "VERB_POOL_41":
                    return list(ast.literal_eval(node.value))
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "VERB_POOL_41"
        ):
            return list(ast.literal_eval(node.value))
    raise RuntimeError("VERB_POOL_41 not found")


def _is_mirror_item(item: Dict[str, Any]) -> bool:
    return bool(
        item.get("mirror_augmented")
        or item.get("mirror_base_name")
        or str(item.get("name", "")).startswith("M")
    )


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z']+", text.lower())


def _normalize_template(tokens: Sequence[str]) -> str:
    norm: List[str] = []
    for tok in tokens:
        if tok in SIDE_TOKENS:
            norm.append("<side>")
        elif tok in POSSESSIVE_TOKENS:
            norm.append("<poss>")
        else:
            norm.append(tok)
    return " ".join(norm)


def _iter_items() -> Iterable[tuple[str, Dict[str, Any]]]:
    for split in SPLITS:
        payload = json.loads((CACHE_DIR / f"motion_event_cache_{split}.json").read_text())
        for key, item in payload["items"].items():
            copied = dict(item)
            copied["_split"] = split
            yield key, copied


def _candidate_from_item(key: str, item: Dict[str, Any]) -> Candidate | None:
    event = item.get("event", {})
    local_text = (event.get("local_text") or "").strip()
    if not local_text:
        return None
    parts_hint = list(event.get("parts_hint") or [])
    tokens = _tokenize(local_text)
    if len(tokens) < 2:
        return None
    body_tokens = sorted({tok for tok in tokens if tok in BODY_TOKENS})
    side_tokens = sorted({tok for tok in tokens if tok in SIDE_TOKENS})
    if side_tokens and body_tokens:
        c_prompt_level = "side_specific"
    elif body_tokens:
        c_prompt_level = "body_specific"
    elif parts_hint:
        c_prompt_level = "group_only"
    else:
        c_prompt_level = "verb_only"

    n_words = len(tokens)
    moderate_len = 1 if 4 <= n_words <= 14 else 0
    too_long_penalty = -1 if n_words > 18 else 0
    template_key = _normalize_template(tokens)
    gp = list(item.get("gp") or [])
    b_score_tuple = (
        moderate_len,
        too_long_penalty,
        float(item.get("score", 0.0)),
        n_words,
        local_text,
    )
    bc_score_tuple = (
        1 if c_prompt_level == "side_specific" else 0,
        1 if c_prompt_level == "body_specific" else 0,
        1 if len(parts_hint) >= 2 else 0,
        moderate_len,
        too_long_penalty,
        float(item.get("score", 0.0)),
        n_words,
        local_text,
    )
    return Candidate(
        key=key,
        split=item["_split"],
        item=item,
        local_text=local_text,
        tokens=tokens,
        parts_hint=parts_hint,
        gp=gp,
        body_tokens=body_tokens,
        side_tokens=side_tokens,
        c_prompt_level=c_prompt_level,
        b_score_tuple=b_score_tuple,
        bc_score_tuple=bc_score_tuple,
        template_key=template_key,
    )


def _select_candidates(candidates: Sequence[Candidate], target_n: int, prefer_c_prompts: bool) -> List[Candidate]:
    ordered = sorted(
        candidates,
        key=lambda c: c.bc_score_tuple if prefer_c_prompts else c.b_score_tuple,
        reverse=True,
    )
    chosen: List[Candidate] = []
    used_names: set[str] = set()
    used_templates: set[str] = set()

    def passes(c: Candidate, enforce_name: bool, enforce_template: bool) -> bool:
        if enforce_name and c.item.get("name") in used_names:
            return False
        if enforce_template and c.template_key in used_templates:
            return False
        return True

    for enforce_name, enforce_template in (
        (True, True),
        (True, False),
        (False, True),
        (False, False),
    ):
        for cand in ordered:
            if cand.key in {c.key for c in chosen}:
                continue
            if not passes(cand, enforce_name=enforce_name, enforce_template=enforce_template):
                continue
            chosen.append(cand)
            used_names.add(str(cand.item.get("name")))
            used_templates.add(cand.template_key)
            if len(chosen) >= target_n:
                return chosen
    return chosen


def main() -> None:
    verb_pool = _load_verb_pool()
    per_verb_candidates: dict[str, list[Candidate]] = defaultdict(list)
    for key, item in _iter_items():
        if _is_mirror_item(item):
            continue
        verb = item.get("act")
        if verb not in verb_pool:
            continue
        candidate = _candidate_from_item(key, item)
        if candidate is None:
            continue
        per_verb_candidates[verb].append(candidate)

    output: Dict[str, Any] = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_cache_dir": str(CACHE_DIR),
            "verb_pool_size": len(verb_pool),
            "verb_pool": verb_pool,
            "splits": list(SPLITS),
            "mirror_filtered": True,
            "body_part_requirement": "No hard requirement for BC source selection. Explicit body-part cues are treated as a soft preference and are marked for later C-block reuse.",
            "selection_policy": (
                "Merged train/val/test pool. Deterministic per-verb top-k selection. "
                "For verbs in the C-focused pool, prefer explicit side/body-part cues; "
                "for all other verbs, select by general event typicality without forcing "
                "body-part specificity. Enforce template/name diversity when possible."
            ),
            "target_per_verb": TARGET_PER_VERB,
            "c_focus_verbs": sorted(C_VERB_POOL),
        },
        "verbs": {},
    }

    for verb in verb_pool:
        selected = _select_candidates(
            per_verb_candidates[verb],
            TARGET_PER_VERB,
            prefer_c_prompts=verb in C_VERB_POOL,
        )
        all_candidates = per_verb_candidates[verb]
        output["verbs"][verb] = {
            "available_candidates": len(all_candidates),
            "available_c_prompt_candidates": sum(
                1 for c in all_candidates if c.c_prompt_level in {"side_specific", "body_specific", "group_only"}
            ),
            "selected_count": len(selected),
            "c_focus_verb": verb in C_VERB_POOL,
            "events": [
                {
                    "key": cand.key,
                    "verb": verb,
                    "name": cand.item.get("name"),
                    "split": cand.split,
                    "seg": cand.item.get("seg"),
                    "core_seg": cand.item.get("core_seg"),
                    "score": cand.item.get("score"),
                    "caption": cand.item.get("caption"),
                    "local_text": cand.local_text,
                    "modifier_text": cand.item.get("event", {}).get("modifier_text"),
                    "parts_hint": list(cand.parts_hint),
                    "gp": list(cand.gp),
                    "body_tokens": list(cand.body_tokens),
                    "side_tokens": list(cand.side_tokens),
                    "c_prompt_level": cand.c_prompt_level,
                    "body_part_prompt_eligible": cand.c_prompt_level != "verb_only",
                    "template_key": cand.template_key,
                    "slots": cand.item.get("event", {}).get("slots"),
                }
                for cand in selected
            ],
        }

    DEFAULT_OUTPUT.write_text(json.dumps(output, indent=2, ensure_ascii=False))
    print(f"[blockBC-events] wrote {DEFAULT_OUTPUT}")
    for verb in verb_pool:
        info = output["verbs"][verb]
        print(
            f"{verb:10s} selected={info['selected_count']} available={info['available_candidates']}"
        )


if __name__ == "__main__":
    main()
