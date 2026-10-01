#!/usr/bin/env python3
"""Audit non-finite carrier structures for duplicate top-level events.

The audit is caption-only. It checks that a carrier moved into a semantic slot
does not also survive as a top-level event, validates modifier/complement source
indices, and looks for residual carrier-plus-complement pairs that satisfy the
same guarded attachment conditions. It never reads motion arrays or durations.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from typing import Any


SNAPSHOT_ROOT = Path(__file__).resolve().parents[1]
for import_root in (
    SNAPSHOT_ROOT / "modified_tree" / "datasets",
    SNAPSHOT_ROOT / "modified_tree" / "common" / "data_utils",
):
    sys.path.insert(0, str(import_root))

from newproj.data.motion_event_parser import (  # noqa: E402
    BODY_PART_CANONICAL,
    BODY_PART_PURPOSE_CARRIERS,
    COMPLEMENT_HEAD_CARRIERS,
    EXPLICIT_RELATION_TOKENS,
    PEOPLE_WORDS,
    TERMINATION_HEAD_CARRIERS,
    _attached_complement_frame,
    _normalize_surface_token,
    _open_vocab_verb_lemma,
    _raw_tokens_cross_punctuation,
    parse_motion_text_events,
)


RELEVANT_CARRIERS = (
    set(COMPLEMENT_HEAD_CARRIERS)
    | set(BODY_PART_PURPOSE_CARRIERS)
    | set(TERMINATION_HEAD_CARRIERS)
    | {"use"}
)


def _caption_words(caption: str) -> list[str]:
    """Return normalized word tokens aligned with parser caption indices."""

    return [
        _normalize_surface_token(token)
        for token in re.findall(r"[A-Za-z0-9\-']+", caption)
    ]


def _is_relevant_caption(caption: str) -> bool:
    """Cheaply select captions containing at least one audited carrier lemma."""

    return any(
        _open_vocab_verb_lemma(word) in RELEVANT_CARRIERS
        for word in _caption_words(caption)
    )


def audit(texts_root: Path, *, max_examples: int = 30) -> dict[str, Any]:
    """Audit all relevant text lines below a HumanML3D ``texts`` directory.

    Args:
        texts_root: Directory containing HumanML3D ``*.txt`` caption files.
        max_examples: Maximum detailed violations retained in the JSON report.

    Returns:
        JSON-serializable counts, residual summaries, and violation examples.
    """

    if not texts_root.is_dir():
        raise FileNotFoundError(texts_root)

    counts: Counter[str] = Counter()
    residual_pairs: Counter[str] = Counter()
    violations: list[dict[str, Any]] = []

    def record_violation(kind: str, source: str, caption: str, detail: Any) -> None:
        counts[f"violation:{kind}"] += 1
        if len(violations) < max_examples:
            violations.append(
                {
                    "kind": kind,
                    "source": source,
                    "caption": caption,
                    "detail": detail,
                }
            )

    for path in sorted(texts_root.glob("*.txt")):
        for line_idx, raw_line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines()
        ):
            if not raw_line.strip():
                continue
            counts["nonempty_lines"] += 1
            caption = raw_line.split("#", 1)[0].strip()
            if not caption or not _is_relevant_caption(caption):
                continue
            counts["audited_lines"] += 1
            source = f"{path.stem}:{line_idx}"
            record, events = parse_motion_text_events(
                caption,
                open_vocab=True,
                use_caption_nlp=True,
            )
            tokens = list(record.lemma_tokens)
            surfaces = _caption_words(caption)
            if len(tokens) != len(surfaces):
                record_violation(
                    "token_alignment", source, caption, [len(tokens), len(surfaces)]
                )
                continue

            counts["events"] += len(events)
            events_by_trigger: dict[int, list[Any]] = {}
            for event in events:
                events_by_trigger.setdefault(int(event.trigger_idx), []).append(event)
                try:
                    json.dumps(event.to_dict(), sort_keys=True)
                except (TypeError, ValueError) as exc:
                    record_violation("non_json_event", source, caption, repr(exc))
                if (
                    event.local_start is None
                    or event.local_end is None
                    or not (0 <= event.local_start <= event.trigger_idx <= event.local_end < len(tokens))
                ):
                    record_violation(
                        "invalid_span",
                        source,
                        caption,
                        {
                            "verb": event.verb,
                            "trigger": event.trigger_idx,
                            "span": [event.local_start, event.local_end],
                        },
                    )

            for trigger_idx, same_trigger_events in events_by_trigger.items():
                if len(same_trigger_events) > 1:
                    record_violation(
                        "duplicate_top_level_trigger",
                        source,
                        caption,
                        {
                            "trigger": trigger_idx,
                            "verbs": [event.verb for event in same_trigger_events],
                        },
                    )

            for event in events:
                # Reconstruct every nested carrier frame attached to this core.
                probe_idx = int(event.trigger_idx)
                seen_carriers: set[int] = set()
                while True:
                    frame = _attached_complement_frame(
                        tokens,
                        probe_idx,
                        surface_tokens=surfaces,
                        caption=caption,
                    )
                    if frame is None or frame[0] in seen_carriers:
                        break
                    carrier_idx, carrier, slot_name, slot_value = frame
                    seen_carriers.add(carrier_idx)
                    counts[f"frame:{slot_name}"] += 1
                    if carrier_idx in events_by_trigger:
                        record_violation(
                            "carrier_leaked_as_event",
                            source,
                            caption,
                            {
                                "carrier": carrier,
                                "carrier_idx": carrier_idx,
                                "core": event.verb,
                                "core_idx": event.trigger_idx,
                            },
                        )
                    slot_chain = event.slots.get(f"{slot_name}_chain", [])
                    if (
                        event.slots.get(slot_name) != slot_value
                        and slot_value not in slot_chain
                    ):
                        record_violation(
                            "missing_carrier_slot",
                            source,
                            caption,
                            {
                                "carrier": carrier,
                                "expected": [slot_name, slot_value],
                                "actual": event.slots,
                            },
                        )
                    probe_idx = carrier_idx

                for modifier in event.slots.get("modifier_actions", []):
                    if not isinstance(modifier, dict) or modifier.get("construction") != "body_part_purpose_carrier":
                        continue
                    counts["body_part_purpose_modifiers"] += 1
                    modifier_idx = int(modifier.get("trigger_start", -1))
                    if modifier_idx in events_by_trigger:
                        record_violation(
                            "body_carrier_leaked_as_event",
                            source,
                            caption,
                            {"modifier": modifier, "core": event.verb},
                        )

                complement = event.slots.get("complement_action")
                if isinstance(complement, dict):
                    counts["termination_complements"] += 1
                    complement_idx = int(complement.get("trigger_start", -1))
                    if complement_idx in events_by_trigger:
                        record_violation(
                            "termination_complement_leaked_as_event",
                            source,
                            caption,
                            {"head": event.verb, "complement": complement},
                        )

            # Search remaining adjacent top-level pairs for structures that
            # should have been folded by the same guarded rules.
            for previous, current in zip(events, events[1:]):
                previous_idx = int(previous.trigger_idx)
                current_idx = int(current.trigger_idx)
                frame = _attached_complement_frame(
                    tokens,
                    current_idx,
                    surface_tokens=surfaces,
                    caption=caption,
                )
                if frame is not None and frame[0] == previous_idx:
                    residual_pairs[f"catenative:{previous.verb}->{current.verb}"] += 1

                gap = list(tokens[previous_idx + 1 : current_idx])
                body_residual = (
                    previous.verb in BODY_PART_PURPOSE_CARRIERS
                    and gap
                    and gap[-1] == "to"
                    and any(token in BODY_PART_CANONICAL for token in gap)
                    and not any(
                        token in EXPLICIT_RELATION_TOKENS
                        or token in PEOPLE_WORDS
                        or token in {"he", "she", "they"}
                        for token in gap
                    )
                    and not _raw_tokens_cross_punctuation(
                        caption, previous_idx, current_idx
                    )
                )
                if body_residual:
                    residual_pairs[f"body:{previous.verb}->{current.verb}"] += 1

                current_surface = surfaces[current_idx]
                if (
                    previous.verb in TERMINATION_HEAD_CARRIERS
                    and not gap
                    and current_surface.endswith("ing")
                    and not _raw_tokens_cross_punctuation(
                        caption, previous_idx, current_idx
                    )
                ):
                    residual_pairs[f"termination:{previous.verb}->{current.verb}"] += 1

    return {
        "schema_version": "eventgeter.catenative_integrity_audit.v1",
        "texts_root": str(texts_root.resolve()),
        "counts": dict(sorted(counts.items())),
        "residual_top_level_pairs": dict(sorted(residual_pairs.items())),
        "violations": violations,
        "passed": not violations and not residual_pairs,
    }


def main() -> int:
    """Run the corpus audit and return nonzero when an invariant fails."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--texts-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-examples", type=int, default=30)
    args = parser.parse_args()

    report = audit(args.texts_root, max_examples=max(1, args.max_examples))
    rendered = json.dumps(report, indent=2, sort_keys=True)
    print(rendered)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
