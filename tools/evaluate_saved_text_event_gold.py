#!/usr/bin/env python3
"""Replay the parser against the saved 218-record text-event gold set.

This evaluator is caption-only. It never opens HumanML3D motion arrays, frame
ranges, or duration data. Metrics beyond verb sequence are computed only for
records whose predicted and gold verb sequences match exactly.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys
from typing import Any, Iterable


SNAPSHOT_ROOT = Path(__file__).resolve().parents[1]
for import_root in (
    SNAPSHOT_ROOT / "modified_tree" / "datasets",
    SNAPSHOT_ROOT / "modified_tree" / "common" / "data_utils",
    SNAPSHOT_ROOT / "modified_tree" / "common" / "event_processing",
):
    import_path = str(import_root)
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

from newproj.data.motion_event_parser import parse_motion_text_events  # noqa: E402


PARSER_HINT_TO_PART4 = {
    "spine": "spine",
    "lhand": "left_hand",
    "rhand": "right_hand",
    "lower": "lower",
}
GOLD_PART_TO_PART4 = {
    "spine": "spine",
    "left_hand": "left_hand",
    "right_hand": "right_hand",
    "left_leg": "lower",
    "right_leg": "lower",
    "orientation": "lower",
    "trajectory": "lower",
}


def _gold_paths(gold_root: Path) -> list[Path]:
    """Return the ordered adjudicated shard paths for bulk waves 1--10."""

    paths = sorted(gold_root.glob("bulk_v0_5_*/shard_*_adjudicated.jsonl"))
    if not paths:
        raise FileNotFoundError(f"No adjudicated shards found below {gold_root}")
    return paths


def _records(paths: Iterable[Path]) -> Iterable[dict[str, Any]]:
    """Yield nonblank JSON records from adjudicated shard files."""

    for path in paths:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON at {path}:{line_number}") from exc


def _gold_part_set(event: dict[str, Any]) -> set[str]:
    """Project seven-part gold labels onto the generator's four-part space."""

    return {
        GOLD_PART_TO_PART4[part]
        for part in event.get("active_parts", [])
        if part in GOLD_PART_TO_PART4
    }


def _predicted_part_set(event: Any) -> set[str]:
    """Project parser ``parts_hint`` onto the adjudication's four-part space.

    The ten-wave checkpoint evaluated the parser's semantic part prediction
    directly. It intentionally did not run the downstream active-parts resolver,
    which can add verb priors and anatomy recovered from modifier slots.
    """

    return {
        PARSER_HINT_TO_PART4[part]
        for part in event.parts_hint
        if part in PARSER_HINT_TO_PART4
    }


def evaluate(gold_root: Path, *, policy_overrides: Path | None = None) -> dict[str, Any]:
    """Evaluate the current parser against saved adjudications and optional policy deltas.

    Args:
        gold_root: Directory containing the frozen adjudicated JSONL shards.
        policy_overrides: Optional caption-free policy file that changes only
            explicitly enumerated core-verb labels without mutating the gold.

    Returns:
        Exact-match counts and the remaining verb-mismatch record IDs.
    """

    overrides: dict[str, Any] = {}
    if policy_overrides is not None:
        payload = json.loads(policy_overrides.read_text(encoding="utf-8"))
        if payload.get("schema_version") != "text_event_gold.policy_overrides.v2":
            raise ValueError("unsupported policy override schema")
        overrides = dict(payload.get("overrides", {}))

    total_records = 0
    verb_exact_records = 0
    aligned_events = 0
    relation_exact_events = 0
    relation_exact_records = 0
    part_set_exact_events = 0
    repeat_exact_events = 0
    verb_mismatches: list[str] = []

    for record in _records(_gold_paths(gold_root)):
        total_records += 1
        caption = str(record["caption"])
        _, predicted = parse_motion_text_events(
            caption,
            open_vocab=True,
            use_caption_nlp=True,
        )
        gold_events = list(record.get("events", []))
        policy_delta = overrides.get(str(record.get("record_id", "")))
        if policy_delta is not None:
            gold_events = copy.deepcopy(gold_events)
            event_id = str(policy_delta["event_id"])
            target = next((event for event in gold_events if event.get("event_id") == event_id), None)
            if target is None or target.get("verb") != policy_delta["old_core_verb"]:
                raise ValueError("policy override does not match frozen gold")
            target["verb"] = str(policy_delta["new_core_verb"])
        predicted_verbs = [event.verb for event in predicted]
        gold_verbs = [str(event.get("verb", "")) for event in gold_events]
        if predicted_verbs != gold_verbs:
            verb_mismatches.append(str(record.get("record_id", "")))
            continue

        verb_exact_records += 1
        aligned_events += len(gold_events)
        relation_flags: list[bool] = []
        for gold_event, predicted_event in zip(gold_events, predicted):
            relation_ok = predicted_event.relation_to_prev == gold_event.get("relation_to_prev")
            relation_flags.append(relation_ok)
            relation_exact_events += int(relation_ok)
            part_set_exact_events += int(
                _predicted_part_set(predicted_event) == _gold_part_set(gold_event)
            )
            repeat_exact_events += int(
                predicted_event.slots.get("repeat_count") == gold_event.get("repeat_count")
            )
        relation_exact_records += int(all(relation_flags))

    return {
        "records": total_records,
        "verb_exact_records": verb_exact_records,
        "aligned_events": aligned_events,
        "relation_exact_records": relation_exact_records,
        "relation_exact_events": relation_exact_events,
        "part_set_exact_events": part_set_exact_events,
        "repeat_exact_events": repeat_exact_events,
        "verb_mismatch_record_ids": verb_mismatches,
    }


def main() -> int:
    """Run the saved-gold replay and print a stable JSON summary."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gold-root",
        type=Path,
        default=SNAPSHOT_ROOT / "artifacts" / "text_event_gold",
        help="Directory containing bulk_v0_5_* adjudicated shards.",
    )
    parser.add_argument(
        "--expect-final-checkpoint",
        action="store_true",
        help="Fail unless the four published final-checkpoint metrics match.",
    )
    parser.add_argument(
        "--policy-v2",
        action="store_true",
        help="Apply the documented modifier-action core-verb policy delta.",
    )
    args = parser.parse_args()
    policy_path = (
        SNAPSHOT_ROOT / "artifacts" / "text_event_gold" / "policy_v2_overrides.json"
        if args.policy_v2
        else None
    )
    result = evaluate(args.gold_root.resolve(), policy_overrides=policy_path)
    print(json.dumps(result, indent=2, sort_keys=True))

    if args.expect_final_checkpoint:
        expected = {
            "records": 218,
            "verb_exact_records": 207,
            "aligned_events": 491,
            "relation_exact_records": 186,
            "relation_exact_events": 465,
            "part_set_exact_events": 483,
            "repeat_exact_events": 490,
        }
        mismatches = {
            key: {"expected": value, "actual": result.get(key)}
            for key, value in expected.items()
            if result.get(key) != value
        }
        if mismatches:
            print(json.dumps({"checkpoint_mismatches": mismatches}, indent=2), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
