"""Validate the local pilot text-event JSONL files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


TOP_KEYS = {
    "schema_version",
    "record_id",
    "caption",
    "events",
    "parallel_groups",
    "record_review_flags",
}
EVENT_KEYS = {
    "event_id",
    "verb",
    "trigger_text",
    "local_text",
    "active_parts",
    "explicit_body_parts",
    "relation_to_prev",
    "is_parallel",
    "parallel_group_id",
    "review_flags",
}
EVENT_KEYS_V04 = EVENT_KEYS | {"relation_cue", "repeat_count", "repeat_text"}
BODY_KEYS = {"text", "part", "side", "role"}
GROUP_KEYS = {"group_id", "event_ids", "core_verbs", "cue_text"}
ACTIVE_PARTS = {
    "spine",
    "left_hand",
    "right_hand",
    "left_leg",
    "right_leg",
    "orientation",
    "trajectory",
}
RELATIONS = {None, "parallel", "then", "before", "after", "seq"}
SIDES = {"left", "right", "both", "unspecified"}
BODY_ROLES = {"effector", "target", "posture_reference", "unknown"}
REVIEW_FLAGS = {
    "ambiguous_eventhood",
    "ambiguous_lemma",
    "ambiguous_local_text",
    "ambiguous_relation",
    "ambiguous_active_parts",
    "ambiguous_body_part",
    "complex_relation_scope",
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load nonempty JSONL records from ``path``."""

    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise ValueError(f"{path}:{line_no}: blank line")
        value = json.loads(line)
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{line_no}: record must be an object")
        rows.append(value)
    return rows


def require(condition: bool, message: str, errors: list[str]) -> None:
    """Append ``message`` when ``condition`` is false."""

    if not condition:
        errors.append(message)


def validate_record(source: dict[str, Any], row: dict[str, Any]) -> list[str]:
    """Return structural and evidence errors for one annotation record."""

    rid = str(source.get("record_id"))
    errors: list[str] = []
    prefix = f"{rid}: "
    require(set(row) == TOP_KEYS, prefix + f"top keys {sorted(set(row))}", errors)
    require(row.get("schema_version") == source.get("schema_version"), prefix + "schema mismatch", errors)
    require(row.get("record_id") == source.get("record_id"), prefix + "record_id mismatch", errors)
    require(row.get("caption") == source.get("caption"), prefix + "caption mismatch", errors)
    caption = str(source.get("caption", ""))
    events = row.get("events")
    groups = row.get("parallel_groups")
    require(isinstance(events, list), prefix + "events must be a list", errors)
    require(isinstance(groups, list), prefix + "parallel_groups must be a list", errors)
    record_flags = row.get("record_review_flags")
    require(
        isinstance(record_flags, list) and set(record_flags) <= REVIEW_FLAGS,
        prefix + "invalid record_review_flags",
        errors,
    )
    if not isinstance(events, list) or not isinstance(groups, list):
        return errors

    by_id: dict[str, dict[str, Any]] = {}
    for idx, event in enumerate(events):
        ep = prefix + f"event[{idx}]: "
        require(isinstance(event, dict), ep + "must be an object", errors)
        if not isinstance(event, dict):
            continue
        expected_event_keys = (
            EVENT_KEYS_V04
            if source.get("schema_version")
            in {"text_event_gold.pilot.v0.4", "text_event_gold.pilot.v0.5"}
            else EVENT_KEYS
        )
        require(set(event) == expected_event_keys, ep + f"keys {sorted(set(event))}", errors)
        expected_id = f"e{idx}"
        require(event.get("event_id") == expected_id, ep + f"expected id {expected_id}", errors)
        if isinstance(event.get("event_id"), str):
            by_id[event["event_id"]] = event
        verb = event.get("verb")
        require(isinstance(verb, str) and bool(verb) and verb == verb.lower(), ep + "invalid verb", errors)
        for key in ("trigger_text", "local_text"):
            value = event.get(key)
            require(isinstance(value, str) and bool(value) and value in caption, ep + f"invalid {key}", errors)
        trigger = event.get("trigger_text")
        local = event.get("local_text")
        if isinstance(trigger, str) and isinstance(local, str):
            require(trigger in local, ep + "trigger_text is outside local_text", errors)
        parts = event.get("active_parts")
        require(isinstance(parts, list) and bool(parts), ep + "active_parts must be nonempty", errors)
        if isinstance(parts, list):
            require(len(parts) == len(set(parts)), ep + "duplicate active_parts", errors)
            require(set(parts) <= ACTIVE_PARTS, ep + "unknown active_parts", errors)
        body_parts = event.get("explicit_body_parts")
        require(isinstance(body_parts, list), ep + "explicit_body_parts must be a list", errors)
        if isinstance(body_parts, list):
            for body_idx, body in enumerate(body_parts):
                bp = ep + f"body[{body_idx}]: "
                require(isinstance(body, dict) and set(body) == BODY_KEYS, bp + "invalid keys", errors)
                if not isinstance(body, dict):
                    continue
                require(isinstance(body.get("text"), str) and body["text"] in caption, bp + "text not in caption", errors)
                require(isinstance(body.get("part"), str) and body["part"] == body["part"].lower(), bp + "invalid part", errors)
                require(body.get("side") in SIDES, bp + "invalid side", errors)
                require(body.get("role") in BODY_ROLES, bp + "invalid role", errors)
        require(event.get("relation_to_prev") in RELATIONS, ep + "invalid relation", errors)
        if expected_event_keys == EVENT_KEYS_V04:
            relation_cue = event.get("relation_cue")
            require(
                relation_cue is None or (isinstance(relation_cue, str) and bool(relation_cue) and relation_cue in caption),
                ep + "invalid relation_cue",
                errors,
            )
            repeat_count = event.get("repeat_count")
            repeat_text = event.get("repeat_text")
            require(
                repeat_count is None or (isinstance(repeat_count, int) and not isinstance(repeat_count, bool) and repeat_count >= 1),
                ep + "invalid repeat_count",
                errors,
            )
            require(
                repeat_text is None or (isinstance(repeat_text, str) and bool(repeat_text) and repeat_text in caption),
                ep + "invalid repeat_text",
                errors,
            )
            require(repeat_count is None or repeat_text is not None, ep + "repeat_count needs repeat_text", errors)
        if idx == 0:
            require(event.get("relation_to_prev") is None, ep + "first relation must be null", errors)
        require(isinstance(event.get("is_parallel"), bool), ep + "is_parallel must be boolean", errors)
        flags = event.get("review_flags")
        require(isinstance(flags, list) and set(flags) <= REVIEW_FLAGS, ep + "invalid review_flags", errors)

    group_ids: set[str] = set()
    grouped_event_ids: set[str] = set()
    for group_idx, group in enumerate(groups):
        gp = prefix + f"group[{group_idx}]: "
        require(isinstance(group, dict) and set(group) == GROUP_KEYS, gp + "invalid keys", errors)
        if not isinstance(group, dict):
            continue
        group_id = group.get("group_id")
        require(isinstance(group_id, str) and bool(group_id), gp + "invalid group_id", errors)
        if isinstance(group_id, str):
            require(group_id not in group_ids, gp + "duplicate group_id", errors)
            group_ids.add(group_id)
        event_ids = group.get("event_ids")
        verbs = group.get("core_verbs")
        require(isinstance(event_ids, list) and len(event_ids) >= 2, gp + "needs at least two events", errors)
        require(isinstance(verbs, list) and isinstance(event_ids, list) and len(verbs) == len(event_ids), gp + "verb/event length mismatch", errors)
        require(isinstance(group.get("cue_text"), str) and group["cue_text"] in caption, gp + "invalid cue_text", errors)
        if isinstance(event_ids, list):
            for member_idx, event_id in enumerate(event_ids):
                require(event_id in by_id, gp + f"unknown event {event_id}", errors)
                if event_id not in by_id:
                    continue
                event = by_id[event_id]
                grouped_event_ids.add(event_id)
                require(event.get("is_parallel") is True, gp + f"{event_id} not marked parallel", errors)
                require(event.get("parallel_group_id") == group_id, gp + f"{event_id} group mismatch", errors)
                if isinstance(verbs, list) and member_idx < len(verbs):
                    require(verbs[member_idx] == event.get("verb"), gp + f"{event_id} verb mismatch", errors)
                if member_idx > 0:
                    require(event.get("relation_to_prev") == "parallel", gp + f"{event_id} relation is not parallel", errors)

    for event_id, event in by_id.items():
        is_parallel = event.get("is_parallel") is True
        require(is_parallel == (event_id in grouped_event_ids), prefix + f"{event_id}: parallel membership mismatch", errors)
        require((event.get("parallel_group_id") is not None) == is_parallel, prefix + f"{event_id}: parallel_group_id mismatch", errors)
    return errors


def main() -> int:
    """Validate an annotation JSONL against the pilot input JSONL."""

    parser = argparse.ArgumentParser()
    parser.add_argument("annotation", type=Path)
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("input.jsonl"))
    args = parser.parse_args()
    sources = load_jsonl(args.input)
    rows = load_jsonl(args.annotation)
    errors: list[str] = []
    if len(rows) != len(sources):
        errors.append(f"record count: expected {len(sources)}, got {len(rows)}")
    for source, row in zip(sources, rows):
        errors.extend(validate_record(source, row))
    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"validated {len(rows)} records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
