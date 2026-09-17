"""Build a deterministic, parser-blind caption sample for label auditing.

The sampler may use the current export to locate diagnostic strata, but it writes
only record identity and verbatim caption text. Annotators therefore receive no
parser events, tokenization, POS tags, dictionaries, or motion-derived evidence.
Existing adjudicated record IDs and HumanML3D mirror IDs are excluded.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence


SCHEMA_VERSION = "text_event_gold.training_audit.v0.1"
DEFAULT_SEED = 20260918

PILOT_DIAGNOSTIC_IDS = (
    "humanml3d:v1:004396:l000",  # pronoun-to-leg part inheritance
    "humanml3d:v1:003326:l001",  # ``running motion`` modifier scope
    "humanml3d:v1:012186:l000",  # ``tilted style`` modifier scope
    "humanml3d:v1:013517:l001",  # walk/step umbrella overlap
    "humanml3d:v1:014356:l001",  # repeated arm coreference
    "humanml3d:v1:009728:l002",  # misspelled predicate, no event
    "humanml3d:v1:007721:l002",  # damaged anatomy/action spelling
)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read nonblank JSON objects from one JSONL file.

    Args:
        path: UTF-8 JSONL input path.

    Returns:
        Parsed objects in source order.
    """

    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _known_gold_ids(gold_root: Path) -> set[str]:
    """Collect record IDs already exposed in adjudicated annotation files.

    Args:
        gold_root: Root containing prior text-event gold directories.

    Returns:
        Record IDs found in files whose names contain ``adjudicated`` or equal
        the pilot filename ``adjudicated.jsonl``.
    """

    ids: set[str] = set()
    for path in sorted(gold_root.rglob("*.jsonl")):
        if "adjudicated" not in path.name:
            continue
        for row in _read_jsonl(path):
            record_id = row.get("record_id")
            if record_id:
                ids.add(str(record_id))
    return ids


def _sample_stratum(
    rows: Sequence[dict[str, Any]],
    predicate: Callable[[dict[str, Any]], bool],
    count: int,
    rng: random.Random,
    used: set[str],
) -> list[dict[str, Any]]:
    """Sample one mutually exclusive stratum without reusing record IDs.

    Args:
        rows: Eligible non-mirror corpus records.
        predicate: Membership test for the requested stratum.
        count: Number of records to select.
        rng: Seeded random generator.
        used: Record IDs already assigned to earlier strata.

    Returns:
        Selected records in deterministic random order.

    Raises:
        ValueError: If fewer than ``count`` eligible records remain.
    """

    eligible = [
        row for row in rows if row["record_id"] not in used and predicate(row)
    ]
    if len(eligible) < count:
        raise ValueError(f"requested {count} records from only {len(eligible)} eligible")
    selected = rng.sample(eligible, count)
    used.update(row["record_id"] for row in selected)
    return selected


def build_pilot(
    export_path: Path,
    gold_root: Path,
    output_path: Path,
    manifest_path: Path,
    seed: int,
    pilot: str = "pilot_001",
    excluded_input_paths: Sequence[Path] = (),
) -> dict[str, Any]:
    """Build one prompt-tuning pilot and its sampling manifest.

    Args:
        export_path: Current full text-event export used only for stratification.
        gold_root: Prior annotation root whose record IDs must be excluded.
        output_path: Parser-blind JSONL destination.
        manifest_path: JSON destination for sampling provenance and strata.
        seed: Deterministic random seed.
        pilot: Sampling design name, ``pilot_001`` or ``pilot_002``.
        excluded_input_paths: Prior blind-input JSONLs whose IDs must not recur.

    Returns:
        The manifest object written to ``manifest_path``.
    """

    prior_ids = _known_gold_ids(gold_root)
    for path in excluded_input_paths:
        prior_ids.update(str(row["record_id"]) for row in _read_jsonl(path))
    rows = [
        row
        for row in _read_jsonl(export_path)
        if not str(row["motion_id"]).startswith("M")
        and row["record_id"] not in prior_ids
    ]
    by_id = {row["record_id"]: row for row in rows}
    rng = random.Random(seed)
    used: set[str] = set()
    selected: list[tuple[str, dict[str, Any]]] = []

    coreference_re = re.compile(r"\b(it|them|again|same|his arm|her arm|their arm)\b", re.I)
    modifier_re = re.compile(
        r"\b(?:running|walking|kicking|punching|tilted?|leaning)\s+"
        r"(?:motion|movement|style|pose|position)\b",
        re.I,
    )
    umbrella_re = re.compile(
        r"\b(?:walk\w*|run\w*|jog\w*)\b.{0,45}\b(?:steps?|strides?|paces?)\b"
        r"|\b(?:steps?|strides?|paces?)\b.{0,45}\b(?:walk\w*|run\w*|jog\w*)\b",
        re.I,
    )

    if pilot == "pilot_001":
        missing = [record_id for record_id in PILOT_DIAGNOSTIC_IDS if record_id not in by_id]
        if missing:
            raise ValueError(f"diagnostic records missing or previously adjudicated: {missing}")
        used.update(PILOT_DIAGNOSTIC_IDS)
        selected.extend(
            ("diagnostic", by_id[record_id]) for record_id in PILOT_DIAGNOSTIC_IDS
        )
        strata: list[tuple[str, int, Callable[[dict[str, Any]], bool]]] = [
            ("no_event", 2, lambda row: not row["events"]),
            ("modifier_scope", 2, lambda row: bool(modifier_re.search(row["caption"]))),
            ("umbrella_overlap", 1, lambda row: bool(umbrella_re.search(row["caption"]))),
            (
                "coreference",
                3,
                lambda row: bool(coreference_re.search(row["caption"]))
                and len(row["events"]) >= 2,
            ),
            ("parallel", 4, lambda row: bool(row["parallel_groups"])),
            ("uniform", 5, lambda row: True),
        ]
    elif pilot in {"pilot_002", "wave_001"}:
        light_carrier_re = re.compile(
            r"\b(?:do|does|doing|make|makes|making|take|takes|taking|have|has|had)\b"
            r".{0,55}\b(?:motion|position|pose|seat|steps?|turn|drink)\b",
            re.I,
        )
        content_verb_re = re.compile(
            r"\b(?:put|puts|putting|bring|brings|bringing|return|returns|returning)\b",
            re.I,
        )
        supplementary_re = re.compile(r",\s*(?:and\s+)?\w+ing\b", re.I)
        anatomy_role_re = re.compile(
            r"\b(?:arm|arms|back|chest|elbow|elbows|hand|hands|head|hip|hips|"
            r"knee|knees|leg|legs)\b.{0,25}\b(?:above|against|at|near|on|under)\b"
            r"|\b(?:above|against|at|near|on|under)\b.{0,25}\b(?:arm|arms|back|"
            r"chest|hand|hands|head|hip|hips|knee|knees|leg|legs)\b",
            re.I,
        )
        if pilot == "pilot_002":
            strata = [
                ("light_carrier", 4, lambda row: bool(light_carrier_re.search(row["caption"]))),
                ("content_verb", 4, lambda row: bool(content_verb_re.search(row["caption"]))),
                ("supplementary_participle", 4, lambda row: bool(supplementary_re.search(row["caption"]))),
                ("anatomy_role", 3, lambda row: bool(anatomy_role_re.search(row["caption"]))),
                ("modifier_scope", 3, lambda row: bool(modifier_re.search(row["caption"]))),
                ("uniform", 2, lambda row: True),
            ]
        else:
            strata = [
                ("no_event", 10, lambda row: not row["events"]),
                ("modifier_scope", 10, lambda row: bool(modifier_re.search(row["caption"]))),
                ("umbrella_overlap", 10, lambda row: bool(umbrella_re.search(row["caption"]))),
                ("light_carrier", 5, lambda row: bool(light_carrier_re.search(row["caption"]))),
                ("supplementary_participle", 5, lambda row: bool(supplementary_re.search(row["caption"]))),
                (
                    "coreference",
                    15,
                    lambda row: bool(coreference_re.search(row["caption"]))
                    and len(row["events"]) >= 2,
                ),
                ("parallel", 15, lambda row: bool(row["parallel_groups"])),
                ("uniform", 30, lambda row: True),
            ]
    else:
        raise ValueError(f"unknown pilot design: {pilot}")
    for name, count, predicate in strata:
        selected.extend(
            (name, row)
            for row in _sample_stratum(rows, predicate, count, rng, used)
        )

    rng.shuffle(selected)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for _, row in selected:
            blind = {
                "schema_version": SCHEMA_VERSION,
                "record_id": row["record_id"],
                "caption": row["caption"],
            }
            handle.write(json.dumps(blind, ensure_ascii=False, separators=(",", ":")) + "\n")

    counts = Counter(name for name, _ in selected)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "purpose": "prompt_tuning_pilot_for_training_label_quality",
        "pilot": pilot,
        "seed": seed,
        "records": len(selected),
        "mirror_ids_excluded": True,
        "prior_adjudicated_ids_excluded": True,
        "annotator_visibility": ["schema_version", "record_id", "caption"],
        "stratum_counts": dict(sorted(counts.items())),
        "assignments": [
            {"record_id": row["record_id"], "stratum": name}
            for name, row in selected
        ],
    }
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    return manifest


def _parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the deterministic audit sampler."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", required=True, type=Path)
    parser.add_argument("--gold-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--pilot",
        choices=("pilot_001", "pilot_002", "wave_001"),
        default="pilot_001",
    )
    parser.add_argument("--exclude-input", action="append", default=[], type=Path)
    return parser.parse_args(argv)


def main(argv: Iterable[str] | None = None) -> int:
    """Build the requested pilot and print its compact stratum summary."""

    args = _parse_args(argv)
    manifest = build_pilot(
        args.export,
        args.gold_root,
        args.output,
        args.manifest,
        args.seed,
        pilot=args.pilot,
        excluded_input_paths=args.exclude_input,
    )
    print(json.dumps({"records": manifest["records"], "strata": manifest["stratum_counts"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
