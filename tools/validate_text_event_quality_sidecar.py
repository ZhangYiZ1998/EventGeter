#!/usr/bin/env python3
"""Validate a semantic-event JSONL file and its caption-free quality sidecar."""

from __future__ import annotations

import argparse
import hashlib
import json
from itertools import zip_longest
from pathlib import Path
from typing import Any, Iterator, Sequence

from text_event_quality_policy import validate_quality_record


def _sha256_file(path: Path) -> str:
    """Return the lowercase SHA-256 digest of one file."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jsonl_rows(path: Path) -> Iterator[tuple[int, dict[str, Any]]]:
    """Yield ``(line_number, mapping)`` pairs from a nonblank JSONL file."""

    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                raise ValueError(f"blank JSONL line at {path}:{line_number}")
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON at {path}:{line_number}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"JSONL row is not an object at {path}:{line_number}")
            yield line_number, value


def validate_files(
    semantic_path: Path,
    quality_path: Path,
    quality_manifest_path: Path | None = None,
) -> dict[str, int]:
    """Validate row identity, hashes, order, and optional manifest bindings.

    Args:
        semantic_path: Semantic event-label JSONL file.
        quality_path: Caption-free automatic quality-sidecar JSONL file.
        quality_manifest_path: Optional quality manifest whose file hashes and
            record/event counts must match both JSONL inputs.

    Returns:
        Validated record and event counts.

    Raises:
        ValueError: If either stream or its binding metadata is inconsistent.
    """

    counts = {"records": 0, "events": 0}
    semantic_rows = _jsonl_rows(semantic_path)
    quality_rows = _jsonl_rows(quality_path)
    for semantic_item, quality_item in zip_longest(semantic_rows, quality_rows):
        if semantic_item is None or quality_item is None:
            raise ValueError("semantic and quality JSONL record counts differ")
        semantic_line, semantic_record = semantic_item
        quality_line, quality_record = quality_item
        if semantic_line != quality_line:
            raise ValueError("semantic and quality JSONL ordering differs")
        try:
            validate_quality_record(semantic_record, quality_record)
        except ValueError as exc:
            raise ValueError(
                f"quality validation failed at record line {semantic_line}: {exc}"
            ) from exc
        counts["records"] += 1
        counts["events"] += len(semantic_record.get("events", []))

    if quality_manifest_path is not None:
        manifest = json.loads(quality_manifest_path.read_text(encoding="utf-8"))
        semantic_binding = manifest.get("semantic_binding", {})
        quality_binding = manifest.get("output", {})
        expected = {
            "semantic filename": (semantic_binding.get("filename"), semantic_path.name),
            "semantic hash": (semantic_binding.get("sha256"), _sha256_file(semantic_path)),
            "semantic records": (semantic_binding.get("records"), counts["records"]),
            "semantic events": (semantic_binding.get("events"), counts["events"]),
            "quality filename": (quality_binding.get("filename"), quality_path.name),
            "quality hash": (quality_binding.get("sha256"), _sha256_file(quality_path)),
        }
        mismatches = {
            name: {"manifest": actual, "observed": observed}
            for name, (actual, observed) in expected.items()
            if actual != observed
        }
        if mismatches:
            raise ValueError(f"quality manifest binding mismatch: {mismatches}")
    return counts


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True, type=Path)
    parser.add_argument("--quality", required=True, type=Path)
    parser.add_argument("--quality-manifest", type=Path)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Run validation and print a compact count summary."""

    args = _parse_args(argv)
    counts = validate_files(
        args.events.resolve(),
        args.quality.resolve(),
        args.quality_manifest.resolve() if args.quality_manifest else None,
    )
    print(json.dumps({"status": "ok", **counts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
