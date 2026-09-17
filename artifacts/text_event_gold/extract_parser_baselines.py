"""Collect pure-text parser outputs for local annotation comparisons."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from newproj.data.motion_event_parser import parse_motion_text_events


def load_inputs(paths: list[Path]) -> list[dict[str, Any]]:
    """Load input records from one or more JSONL files."""

    rows: list[dict[str, Any]] = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def source_line(record_id: str, texts_dir: Path) -> str:
    """Resolve a stable record ID to its HumanML3D source line."""

    fields = record_id.split(":")
    if len(fields) != 4 or fields[:2] != ["humanml3d", "v1"] or not fields[3].startswith("l"):
        raise ValueError(f"unsupported record_id: {record_id}")
    motion_id = fields[2]
    line_idx = int(fields[3][1:])
    lines = (texts_dir / f"{motion_id}.txt").read_text(encoding="utf-8").splitlines()
    return lines[line_idx]


def parsed_payload(
    raw_text: str,
    *,
    file_id: str,
    line_idx: int,
    open_vocab: bool = False,
    use_caption_nlp: bool = False,
) -> dict[str, Any]:
    """Serialize parser token evidence and events for one text input."""

    record, events = parse_motion_text_events(
        raw_text,
        file_id=file_id,
        line_idx=line_idx,
        open_vocab=open_vocab,
        use_caption_nlp=use_caption_nlp,
    )
    return {
        "lemma_tokens": record.lemma_tokens,
        "pos_tags": record.pos_tags,
        "events": [event.to_dict() for event in events],
    }


def main() -> int:
    """Write caption-only and HumanML-reference parser results as JSONL."""

    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--texts-dir", type=Path, default=Path("datasets/HumanML3D/texts"))
    args = parser.parse_args()

    outputs: list[str] = []
    for source in load_inputs(args.inputs):
        record_id = str(source["record_id"])
        caption = str(source["caption"])
        fields = record_id.split(":")
        motion_id = fields[2]
        line_idx = int(fields[3][1:])
        raw_line = source_line(record_id, args.texts_dir)
        raw_caption = raw_line.split("#", 1)[0].strip()
        if raw_caption != caption:
            raise ValueError(f"caption drift for {record_id}")
        result = {
            "record_id": record_id,
            "caption": caption,
            "caption_local_nlp": parsed_payload(caption, file_id=motion_id, line_idx=line_idx),
            "humanml_reference": parsed_payload(raw_line, file_id=motion_id, line_idx=line_idx),
            "caption_local_nlp_open_vocab": parsed_payload(
                caption,
                file_id=motion_id,
                line_idx=line_idx,
                open_vocab=True,
            ),
            "humanml_reparsed_open_vocab": parsed_payload(
                raw_line,
                file_id=motion_id,
                line_idx=line_idx,
                open_vocab=True,
                use_caption_nlp=True,
            ),
        }
        outputs.append(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(outputs) + "\n", encoding="utf-8")
    print(f"wrote {len(outputs)} records to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
