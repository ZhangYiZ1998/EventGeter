"""Validate training-label audit annotations against their blind input JSONL."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Sequence


AUDIT_SCHEMA = "text_event_gold.training_audit.v0.1"


def _load_base_validator(path: Path) -> ModuleType:
    """Load the frozen v0.5-compatible validator without editing gold artifacts.

    Args:
        path: Filesystem path to ``pilot_v0_1/validate.py``.

    Returns:
        Imported validator module.

    Raises:
        RuntimeError: If Python cannot construct or execute the module spec.
    """

    spec = importlib.util.spec_from_file_location("text_event_gold_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load validator from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv: Sequence[str] | None = None) -> int:
    """Validate schema, identity, evidence, relations, and group consistency."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotation", type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument(
        "--base-validator",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "artifacts"
        / "text_event_gold"
        / "pilot_v0_1"
        / "validate.py",
    )
    args = parser.parse_args(argv)

    base = _load_base_validator(args.base_validator)
    sources = base.load_jsonl(args.input)
    rows = base.load_jsonl(args.annotation)
    errors: list[str] = []
    if len(rows) != len(sources):
        errors.append(f"record count: expected {len(sources)}, got {len(rows)}")
    for source, row in zip(sources, rows):
        record_id = source.get("record_id", "<unknown>")
        if source.get("schema_version") != AUDIT_SCHEMA:
            errors.append(f"{record_id}: input schema is not {AUDIT_SCHEMA}")
        if row.get("schema_version") != AUDIT_SCHEMA:
            errors.append(f"{record_id}: annotation schema is not {AUDIT_SCHEMA}")

        # The audit intentionally reuses the mature v0.5 event schema. Present
        # schema-only proxies to the frozen structural validator so the original
        # annotation artifacts and their validator remain unchanged.
        source_proxy = dict(source)
        row_proxy = dict(row)
        source_proxy["schema_version"] = "text_event_gold.pilot.v0.5"
        row_proxy["schema_version"] = "text_event_gold.pilot.v0.5"
        errors.extend(base.validate_record(source_proxy, row_proxy))

    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"validated {len(rows)} training-label audit records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
