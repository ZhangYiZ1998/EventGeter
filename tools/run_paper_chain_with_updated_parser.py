#!/usr/bin/env python3
"""Run the parent repository's chain inference with this snapshot's text parser.

The parent code and checkpoints are unchanged. Only its planner's parser and
event-to-body-part resolver are replaced in memory before the existing batched
inference entry point executes. The opt-in wrapper is intended for controlled
qualitative reruns, not for silently changing published evaluation artifacts.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import sys
from typing import Any


SNAPSHOT_ROOT = Path(__file__).resolve().parents[1]
PARSER_PATH = (
    SNAPSHOT_ROOT
    / "modified_tree/common/event_processing/data/motion_event_parser.py"
)
PARTS_PATH = SNAPSHOT_ROOT / "modified_tree/common/event_processing/active_parts.py"


def _load_module(name: str, path: Path) -> Any:
    """Load a source file under a private name without replacing parent modules."""

    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _read_inputs(batch_args: list[str]) -> list[dict[str, str]]:
    """Read just the text options used by the original batch CLI for preflight."""

    texts: list[dict[str, str]] = []
    if "--input-jsonl" in batch_args:
        index = batch_args.index("--input-jsonl")
        path = Path(batch_args[index + 1])
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                row = line
            if isinstance(row, dict):
                texts.append({"name": str(row.get("name", len(texts))), "text": str(row["text"])})
            else:
                texts.append({"name": str(len(texts)), "text": str(row)})
        return texts
    for index, value in enumerate(batch_args):
        if value == "--text":
            texts.append({"name": str(len(texts)), "text": str(batch_args[index + 1])})
    if not texts:
        raise ValueError("Provide --input-jsonl or at least one --text to the batch entry point")
    return texts


def main() -> int:
    """Patch only text planning, emit a provenance preview, then run old inference."""

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--paper-root", type=Path, required=True)
    cli.add_argument("--plan-preview", type=Path, required=True)
    cli.add_argument("--dry-run", action="store_true")
    args, batch_args = cli.parse_known_args()
    if batch_args and batch_args[0] == "--":
        batch_args.pop(0)

    paper_root = args.paper_root.resolve()
    batch_script = paper_root / "motionlab/infer_custom138_freetext_chain_batch.py"
    for required in (batch_script, PARSER_PATH, PARTS_PATH):
        if not required.is_file():
            raise FileNotFoundError(required)

    # Match the parent entry point's package resolution. It also inserts its
    # datasets path on import; pre-importing planner lets us patch its function
    # references before the generation script calls them.
    for path in (
        paper_root / "common/data_utils",
        paper_root / "datasets",
        paper_root / "motionlab",
    ):
        sys.path.insert(0, str(path))
    import newproj.event_sequence_plan as planner

    revised_parser = _load_module("_eventgeter_revised_parser", PARSER_PATH)
    revised_parts = _load_module("_eventgeter_revised_parts", PARTS_PATH)
    def parse_for_chain(text: str, **kwargs: Any):
        kwargs["open_vocab"] = True
        kwargs["use_caption_nlp"] = True
        # Preserve the reviewed deterministic path even if NLTK is installed.
        kwargs["use_optional_nltk"] = False
        return revised_parser.parse_motion_text_events(text, **kwargs)

    planner.parse_motion_text_events = parse_for_chain
    planner.event_to_active_parts_mask4 = revised_parts.event_to_active_parts_mask4

    preview: dict[str, Any] = {
        "schema_version": "eventgeter.chain_parser_preview.v1",
        "parser_sha256": hashlib.sha256(PARSER_PATH.read_bytes()).hexdigest(),
        "parts_sha256": hashlib.sha256(PARTS_PATH.read_bytes()).hexdigest(),
        "parser_options": {
            "open_vocab": True,
            "use_caption_nlp": True,
            "use_optional_nltk": False,
        },
        "records": [],
    }
    for row in _read_inputs(batch_args):
        _, events = parse_for_chain(row["text"])
        if not events:
            raise RuntimeError(f"No events extracted for {row['name']}")
        ordered, chunks = planner.build_chunks_from_events([event.to_dict() for event in events])
        chunks = planner._resolve_parallel_conflicts(chunks, ordered)
        preview["records"].append(
            {
                **row,
                "events": [
                    {
                        "verb": event["verb"],
                        "local_text": event["local_text"],
                        "relation_to_prev": event["relation_to_prev"],
                        "slots": event.get("slots", {}),
                        "active_parts_mask4": planner._safe_active_parts_mask4(event),
                    }
                    for event in ordered
                ],
                "chunks": chunks,
            }
        )
    args.plan_preview.parent.mkdir(parents=True, exist_ok=True)
    args.plan_preview.write_text(
        json.dumps(preview, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[updated-parser] preview: {args.plan_preview}", flush=True)
    for row in preview["records"]:
        print(
            f"[updated-parser] {row['name']}: "
            f"{[event['verb'] for event in row['events']]} "
            f"{[chunk['mode'] for chunk in row['chunks']]}",
            flush=True,
        )
    if args.dry_run:
        return 0

    original_argv = sys.argv
    try:
        sys.argv = [str(batch_script), *batch_args]
        runpy.run_path(str(batch_script), run_name="__main__")
    finally:
        sys.argv = original_argv
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
