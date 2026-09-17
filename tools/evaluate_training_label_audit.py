"""Evaluate the current caption-only parser on an audit adjudication JSONL."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence


SNAPSHOT_ROOT = Path(__file__).resolve().parents[1]
for root in (
    SNAPSHOT_ROOT / "modified_tree" / "datasets",
    SNAPSHOT_ROOT / "modified_tree" / "common" / "data_utils",
    SNAPSHOT_ROOT / "modified_tree" / "common" / "event_processing",
):
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

from newproj.data.motion_event_parser import parse_motion_text_events  # noqa: E402


PARSER_PARTS = {"spine": "spine", "lhand": "left_hand", "rhand": "right_hand", "lower": "lower"}
GOLD_PARTS = {
    "spine": "spine",
    "left_hand": "left_hand",
    "right_hand": "right_hand",
    "left_leg": "lower",
    "right_leg": "lower",
    "orientation": "lower",
    "trajectory": "lower",
}

VERB_MASK_FLAGS = {"ambiguous_eventhood", "ambiguous_lemma"}
RELATION_MASK_FLAGS = {"ambiguous_relation", "complex_relation_scope"}
PART_MASK_FLAGS = {"ambiguous_active_parts", "ambiguous_body_part"}


def _load(path: Path) -> list[dict[str, Any]]:
    """Load nonblank JSONL records from ``path``."""

    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def evaluate(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Return raw and ambiguity-masked parser agreement metrics.

    The raw counts preserve the original strict comparison.  Mask-aware verb
    accuracy excludes a whole record when its inventory or lemma is flagged as
    uncertain.  Relation and part denominators then exclude only the affected
    aligned fields, unless the corresponding uncertainty is record-wide.
    """

    counts = {
        "records": len(rows),
        "verb_exact_records": 0,
        "aligned_events": 0,
        "relation_exact_events": 0,
        "part_set_exact_events": 0,
        "repeat_exact_events": 0,
    }
    masked_counts = {
        "verb_eligible_records": 0,
        "verb_exact_records": 0,
        "aligned_events": 0,
        "relation_eligible_events": 0,
        "relation_exact_events": 0,
        "part_eligible_events": 0,
        "part_set_exact_events": 0,
        "repeat_eligible_events": 0,
        "repeat_exact_events": 0,
    }
    mismatches: list[dict[str, Any]] = []
    for row in rows:
        _, predicted = parse_motion_text_events(
            str(row["caption"]), open_vocab=True, use_caption_nlp=True
        )
        gold = row["events"]
        gold_verbs = [event["verb"] for event in gold]
        predicted_verbs = [event.verb for event in predicted]
        record_flags = set(row["record_review_flags"])
        verb_masked = bool(record_flags & VERB_MASK_FLAGS) or any(
            set(event["review_flags"]) & VERB_MASK_FLAGS for event in gold
        )
        if not verb_masked:
            masked_counts["verb_eligible_records"] += 1
        if gold_verbs != predicted_verbs:
            mismatches.append(
                {
                    "record_id": row["record_id"],
                    "gold_verbs": gold_verbs,
                    "predicted_verbs": predicted_verbs,
                }
            )
            continue
        counts["verb_exact_records"] += 1
        counts["aligned_events"] += len(gold)
        if not verb_masked:
            masked_counts["verb_exact_records"] += 1
            masked_counts["aligned_events"] += len(gold)
        for gold_event, predicted_event in zip(gold, predicted):
            counts["relation_exact_events"] += int(
                gold_event["relation_to_prev"] == predicted_event.relation_to_prev
            )
            gold_parts = {
                GOLD_PARTS[part]
                for part in gold_event["active_parts"]
                if part in GOLD_PARTS
            }
            predicted_parts = {
                PARSER_PARTS[part]
                for part in predicted_event.parts_hint
                if part in PARSER_PARTS
            }
            counts["part_set_exact_events"] += int(gold_parts == predicted_parts)
            counts["repeat_exact_events"] += int(
                predicted_event.slots.get("repeat_count") == gold_event["repeat_count"]
            )
            if verb_masked:
                continue
            event_flags = set(gold_event["review_flags"])
            relation_masked = bool(record_flags & RELATION_MASK_FLAGS) or bool(
                event_flags & RELATION_MASK_FLAGS
            )
            if not relation_masked:
                masked_counts["relation_eligible_events"] += 1
                masked_counts["relation_exact_events"] += int(
                    gold_event["relation_to_prev"] == predicted_event.relation_to_prev
                )
            parts_masked = bool(record_flags & PART_MASK_FLAGS) or bool(
                event_flags & PART_MASK_FLAGS
            )
            if not parts_masked:
                masked_counts["part_eligible_events"] += 1
                masked_counts["part_set_exact_events"] += int(
                    gold_parts == predicted_parts
                )
            masked_counts["repeat_eligible_events"] += 1
            masked_counts["repeat_exact_events"] += int(
                predicted_event.slots.get("repeat_count") == gold_event["repeat_count"]
            )
    return {
        "counts": counts,
        "mask_aware_counts": masked_counts,
        "mask_policy": {
            "verb_record_flags": sorted(VERB_MASK_FLAGS),
            "relation_flags": sorted(RELATION_MASK_FLAGS),
            "part_flags": sorted(PART_MASK_FLAGS),
        },
        "verb_mismatches": mismatches,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Evaluate one adjudicated audit file and optionally save the report."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adjudicated", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = evaluate(_load(args.adjudicated))
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
