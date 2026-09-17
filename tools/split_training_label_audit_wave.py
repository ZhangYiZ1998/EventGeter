"""Split a sampled audit wave into shared calibration and disjoint shards."""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any, Sequence


DEFAULT_SHARED_COUNTS = {
    "uniform": 6,
    "parallel": 3,
    "coreference": 3,
    "modifier_scope": 2,
    "umbrella_overlap": 2,
    "no_event": 2,
    "light_carrier": 1,
    "supplementary_participle": 1,
}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load nonblank JSON objects from one UTF-8 JSONL file."""

    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _write_jsonl(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    """Write compact JSONL records for one new audit shard."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            for row in rows
        ),
        encoding="utf-8",
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Create two 60-record inputs with 20 shared and 40 unique records each."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--sampling-manifest", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20260920)
    args = parser.parse_args(argv)

    rows = _load_jsonl(args.input)
    by_id = {row["record_id"]: row for row in rows}
    manifest = json.loads(args.sampling_manifest.read_text(encoding="utf-8"))
    strata: dict[str, list[str]] = defaultdict(list)
    for assignment in manifest["assignments"]:
        strata[str(assignment["stratum"])].append(str(assignment["record_id"]))

    rng = random.Random(args.seed)
    shared_ids: list[str] = []
    for stratum, count in DEFAULT_SHARED_COUNTS.items():
        candidates = strata.get(stratum, [])
        if len(candidates) < count:
            raise ValueError(f"{stratum}: need {count} shared from {len(candidates)}")
        shared_ids.extend(rng.sample(candidates, count))
    shared_set = set(shared_ids)
    remaining = [row["record_id"] for row in rows if row["record_id"] not in shared_set]
    rng.shuffle(remaining)
    if len(shared_ids) != 20 or len(remaining) != 80:
        raise ValueError("wave must contain 20 shared plus 80 unique records")
    unique_a = remaining[:40]
    unique_b = remaining[40:]

    shared_rows = [by_id[record_id] for record_id in shared_ids]
    rows_a = shared_rows + [by_id[record_id] for record_id in unique_a]
    rows_b = shared_rows + [by_id[record_id] for record_id in unique_b]
    _write_jsonl(args.output_dir / "shared_input.jsonl", shared_rows)
    _write_jsonl(args.output_dir / "shard_a_input.jsonl", rows_a)
    _write_jsonl(args.output_dir / "shard_b_input.jsonl", rows_b)

    assignment_manifest = {
        "schema_version": "text_event_gold.training_audit.assignment.v0.1",
        "seed": args.seed,
        "shared_records": shared_ids,
        "unique_a_records": unique_a,
        "unique_b_records": unique_b,
        "counts": {"shared": 20, "unique_a": 40, "unique_b": 40, "per_shard": 60},
    }
    (args.output_dir / "assignment_manifest.json").write_text(
        json.dumps(assignment_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(assignment_manifest["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
