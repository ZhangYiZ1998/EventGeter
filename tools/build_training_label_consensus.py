"""Merge audit annotations while preserving provenance and field-level masks.

Baseline annotations may overlap on a shared calibration prefix.  Every
conflicting baseline record must therefore be replaced by an adjudicated or
reviewed overlay before the final labels are written.  Semantic labels retain
the frozen audit schema; provenance and training eligibility live in a separate
caption-free sidecar.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from typing import Any, Iterable, Sequence


EVENTHOOD_FLAGS = {"ambiguous_eventhood"}
VERB_FLAGS = {"ambiguous_eventhood", "ambiguous_lemma"}
SPAN_FLAGS = {"ambiguous_local_text"}
PART_FLAGS = {"ambiguous_active_parts", "ambiguous_body_part"}
RELATION_FLAGS = {"ambiguous_relation", "complex_relation_scope"}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load nonblank JSON objects from one UTF-8 JSONL file."""

    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def _write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    """Write compact UTF-8 JSON objects, one per line."""

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            )


def _event_masks(
    event: dict[str, Any], record_flags: set[str]
) -> dict[str, bool]:
    """Derive conservative trainability masks from localized review flags."""

    flags = set(event["review_flags"])
    eventhood = not bool((flags | record_flags) & EVENTHOOD_FLAGS)
    verb = not bool((flags | record_flags) & VERB_FLAGS)
    span = not bool((flags | record_flags) & SPAN_FLAGS)
    parts = not bool((flags | record_flags) & PART_FLAGS)
    relation = not bool((flags | record_flags) & RELATION_FLAGS)
    return {
        "eventhood": eventhood,
        "verb": verb,
        "local_text": span,
        "parts": parts,
        "relation": relation,
        "repeat": span and eventhood,
    }


def build_consensus(
    inputs: Sequence[dict[str, Any]],
    baseline_files: Sequence[Path],
    adjudicated_files: Sequence[Path],
    reviewed_files: Sequence[Path],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Merge labels in input order and construct a quality sidecar.

    Args:
        inputs: Blind input records that define identity and output order.
        baseline_files: Singly annotated shards; shared records may conflict.
        adjudicated_files: Dual-annotation adjudications with highest provenance.
        reviewed_files: Independently reviewed single-annotation subsets.

    Returns:
        Final semantic rows, caption-free quality rows, and aggregate summary.

    Raises:
        ValueError: If coverage, identity, or conflict-resolution invariants fail.
    """

    expected = {str(row["record_id"]): row for row in inputs}
    if len(expected) != len(inputs):
        raise ValueError("blind input contains duplicate record IDs")

    baseline_versions: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in baseline_files:
        for row in _load_jsonl(path):
            record_id = str(row["record_id"])
            if record_id in expected:
                baseline_versions[record_id].append(row)

    resolved: dict[str, dict[str, Any]] = {}
    provenance: dict[str, str] = {}
    for record_id, versions in baseline_versions.items():
        resolved[record_id] = versions[0]
        provenance[record_id] = "single_annotated_unreviewed"

    overlay_ids: set[str] = set()
    for tier, paths in (
        ("single_annotated_sample_reviewed", reviewed_files),
        ("double_annotated_adjudicated", adjudicated_files),
    ):
        for path in paths:
            for row in _load_jsonl(path):
                record_id = str(row["record_id"])
                if record_id not in expected:
                    raise ValueError(f"overlay record is absent from input: {record_id}")
                if record_id in overlay_ids:
                    raise ValueError(f"record appears in multiple overlays: {record_id}")
                overlay_ids.add(record_id)
                resolved[record_id] = row
                provenance[record_id] = tier

    conflicts = {
        record_id
        for record_id, versions in baseline_versions.items()
        if any(row != versions[0] for row in versions[1:])
    }
    unresolved_conflicts = conflicts - overlay_ids
    if unresolved_conflicts:
        raise ValueError(
            "conflicting baseline labels lack an overlay: "
            + ", ".join(sorted(unresolved_conflicts))
        )
    missing = set(expected) - set(resolved)
    if missing:
        raise ValueError("records lack labels: " + ", ".join(sorted(missing)))

    labels: list[dict[str, Any]] = []
    quality: list[dict[str, Any]] = []
    tier_counts: Counter[str] = Counter()
    mask_counts: Counter[str] = Counter()
    event_count = 0
    for source in inputs:
        record_id = str(source["record_id"])
        row = resolved[record_id]
        if row.get("caption") != source.get("caption"):
            raise ValueError(f"caption mismatch for {record_id}")
        labels.append(row)
        tier = provenance[record_id]
        tier_counts[tier] += 1
        record_flags = set(row["record_review_flags"])
        event_masks = []
        for event in row["events"]:
            masks = _event_masks(event, record_flags)
            event_count += 1
            for name, eligible in masks.items():
                mask_counts[f"{name}_eligible_events"] += int(eligible)
            event_masks.append({"event_id": event["event_id"], "train_mask": masks})
        inventory_eligible = not bool(record_flags & VERB_FLAGS) and not any(
            set(event["review_flags"]) & VERB_FLAGS for event in row["events"]
        )
        mask_counts["inventory_eligible_records"] += int(inventory_eligible)
        quality.append(
            {
                "schema_version": "text_event_gold.training_quality.v0.1",
                "record_id": record_id,
                "provenance": tier,
                "inventory_train_mask": inventory_eligible,
                "events": event_masks,
            }
        )

    summary = {
        "schema_version": "text_event_gold.training_quality.summary.v0.1",
        "records": len(labels),
        "events": event_count,
        "baseline_conflicts_resolved": len(conflicts),
        "provenance_counts": dict(sorted(tier_counts.items())),
        "mask_counts": dict(sorted(mask_counts.items())),
        "policy": {
            "eventhood_mask_flags": sorted(EVENTHOOD_FLAGS),
            "verb_and_inventory_mask_flags": sorted(VERB_FLAGS),
            "local_text_mask_flags": sorted(SPAN_FLAGS),
            "part_mask_flags": sorted(PART_FLAGS),
            "relation_mask_flags": sorted(RELATION_FLAGS),
            "repeat_mask_flags": sorted(EVENTHOOD_FLAGS | SPAN_FLAGS),
        },
    }
    return labels, quality, summary


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse consensus-builder command-line arguments."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--baseline", action="append", required=True, type=Path)
    parser.add_argument("--adjudicated", action="append", default=[], type=Path)
    parser.add_argument("--reviewed", action="append", default=[], type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--quality-output", required=True, type=Path)
    parser.add_argument("--summary", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Build final labels, provenance masks, and an aggregate summary."""

    args = _parse_args(argv)
    labels, quality, summary = build_consensus(
        _load_jsonl(args.input),
        args.baseline,
        args.adjudicated,
        args.reviewed,
    )
    _write_jsonl(args.output, labels)
    _write_jsonl(args.quality_output, quality)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
