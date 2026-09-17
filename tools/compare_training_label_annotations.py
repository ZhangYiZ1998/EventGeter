"""Compare two parser-blind training-label annotation JSONL files."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Sequence


def _load(path: Path) -> list[dict[str, Any]]:
    """Load nonblank JSON objects from ``path`` in file order."""

    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def compare(
    annotation_a: Sequence[dict[str, Any]],
    annotation_b: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Compute record/event agreement and material disagreement categories.

    Args:
        annotation_a: First annotation records in blind-input order.
        annotation_b: Second annotation records in the same order.

    Returns:
        JSON-serializable aggregate metrics plus per-record disagreements.

    Raises:
        ValueError: If record counts or identities differ.
    """

    if len(annotation_a) != len(annotation_b):
        raise ValueError("annotation record counts differ")
    totals = Counter(records=len(annotation_a))
    disagreements: list[dict[str, Any]] = []
    for row_a, row_b in zip(annotation_a, annotation_b):
        record_id = str(row_a.get("record_id"))
        if record_id != row_b.get("record_id") or row_a.get("caption") != row_b.get("caption"):
            raise ValueError(f"identity/order mismatch at {record_id}")
        events_a = row_a["events"]
        events_b = row_b["events"]
        verbs_a = [event["verb"] for event in events_a]
        verbs_b = [event["verb"] for event in events_b]
        kinds: list[str] = []
        if len(events_a) == len(events_b):
            totals["event_count_exact_records"] += 1
        else:
            kinds.append("event_count")
        if verbs_a == verbs_b:
            totals["verb_sequence_exact_records"] += 1
            totals["aligned_events"] += len(events_a)
            for event_a, event_b in zip(events_a, events_b):
                if event_a["trigger_text"] == event_b["trigger_text"]:
                    totals["trigger_exact_events"] += 1
                else:
                    kinds.append("trigger_text")
                if event_a["local_text"] == event_b["local_text"]:
                    totals["local_text_exact_events"] += 1
                else:
                    kinds.append("local_text")
                if set(event_a["active_parts"]) == set(event_b["active_parts"]):
                    totals["active_parts_exact_events"] += 1
                else:
                    kinds.append("active_parts")
                if event_a["explicit_body_parts"] == event_b["explicit_body_parts"]:
                    totals["body_parts_exact_events"] += 1
                else:
                    kinds.append("explicit_body_parts")
                roles_a = [
                    (part["part"], part["side"], part["role"])
                    for part in event_a["explicit_body_parts"]
                ]
                roles_b = [
                    (part["part"], part["side"], part["role"])
                    for part in event_b["explicit_body_parts"]
                ]
                if roles_a == roles_b:
                    totals["body_part_roles_exact_events"] += 1
                else:
                    kinds.append("body_part_roles")
                if event_a["relation_to_prev"] == event_b["relation_to_prev"]:
                    totals["relation_exact_events"] += 1
                else:
                    kinds.append("relation")
                if event_a["relation_cue"] == event_b["relation_cue"]:
                    totals["relation_cue_exact_events"] += 1
                else:
                    kinds.append("relation_cue")
                if (
                    event_a["repeat_count"],
                    event_a["repeat_text"],
                ) == (
                    event_b["repeat_count"],
                    event_b["repeat_text"],
                ):
                    totals["repeat_exact_events"] += 1
                else:
                    kinds.append("repeat")
                if event_a["review_flags"] != event_b["review_flags"]:
                    kinds.append("event_flags")
        else:
            kinds.append("verb_sequence")
        if row_a["parallel_groups"] != row_b["parallel_groups"]:
            kinds.append("parallel_groups")
        if row_a["record_review_flags"] != row_b["record_review_flags"]:
            kinds.append("record_flags")
        if row_a == row_b:
            totals["fully_exact_records"] += 1
        if kinds:
            disagreements.append(
                {
                    "record_id": record_id,
                    "kinds": sorted(set(kinds)),
                    "verbs_a": verbs_a,
                    "verbs_b": verbs_b,
                }
            )
    return {
        "counts": dict(sorted(totals.items())),
        "disagreement_records": disagreements,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Compare two files and write a deterministic JSON report."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotation_a", type=Path)
    parser.add_argument("annotation_b", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--shared-prefix",
        type=int,
        default=None,
        help="Compare only the first N records from shared calibration prefixes.",
    )
    args = parser.parse_args(argv)
    rows_a = _load(args.annotation_a)
    rows_b = _load(args.annotation_b)
    if args.shared_prefix is not None:
        rows_a = rows_a[: args.shared_prefix]
        rows_b = rows_b[: args.shared_prefix]
    report = compare(rows_a, rows_b)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
