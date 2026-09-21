"""Build and validate caption-free quality metadata for parser labels.

The policy records how each field was obtained and whether it is eligible for
strict weak-supervision losses.  It intentionally does not emit a numeric
confidence: deterministic parser provenance is not an empirical probability of
correctness.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Sequence


SCHEMA_VERSION = "humanml3d.text_event_quality.v1"

VERB_SOURCES = {
    "anaphoric_inheritance",
    "elliptical_inheritance",
    "guarded_action_nominal",
    "guarded_named_pose",
    "inferred_static_configuration",
    "lexical_phrase_alias",
    "lexical_token",
    "unknown",
}
PARTS_SOURCES = {
    "context_rule",
    "event_inheritance",
    "event_inheritance_refined",
    "explicit_anatomy",
    "explicit_plus_prior",
    "none",
    "unknown",
    "verb_prior",
}
RELATION_SOURCES = {
    "explicit_cue",
    "implicit_clause_rule",
    "implicit_parallel_rule",
    "record_start",
    "unknown",
    "unspecified",
}
REPEAT_SOURCES = {
    "explicit_count",
    "explicit_repeat_cue",
    "inherited",
    "none_detected",
    "unknown",
}
SPAN_SOURCES = {"bounded_token_span", "synthetic_repeat_span", "unknown"}

DIRECT_VERB_SOURCES = {
    "guarded_action_nominal",
    "lexical_phrase_alias",
    "lexical_token",
}

FORBIDDEN_EVENT_PAYLOAD_KEYS = {
    "caption",
    "lemma_tokens",
    "local_text",
    "modifier_text",
    "parts_hint",
    "pos_tags",
    "raw_line",
    "slots",
    "source_file",
    "tagged_tokens",
    "trigger_lemma",
    "verb",
}

QUALITY_FIELD_NAMES = {
    "eventhood",
    "verb",
    "local_text",
    "parts",
    "relation",
    "repeat",
    "modifier_actions",
}


def canonical_sha256(value: Any) -> str:
    """Return SHA-256 over canonical compact UTF-8 JSON."""

    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _evidence_level(source: str) -> str:
    """Map a parser source enum to a non-probabilistic evidence level."""

    if source in {"explicit_anatomy", "explicit_count", "explicit_cue", "explicit_repeat_cue"}:
        return "direct_text"
    if source in {
        "bounded_token_span",
        "guarded_action_nominal",
        "lexical_phrase_alias",
        "lexical_token",
        "none_detected",
        "record_start",
    }:
        return "bounded_text_rule"
    if source in {
        "anaphoric_inheritance",
        "elliptical_inheritance",
        "event_inheritance",
        "event_inheritance_refined",
        "inherited",
        "synthetic_repeat_span",
    }:
        return "inherited_text"
    if source in {
        "context_rule",
        "explicit_plus_prior",
        "guarded_named_pose",
        "implicit_clause_rule",
        "implicit_parallel_rule",
        "inferred_static_configuration",
        "verb_prior",
    }:
        return "heuristic_prior"
    if source in {"none", "unspecified"}:
        return "none"
    return "unknown"


def _span_is_valid(event: Mapping[str, Any]) -> bool:
    """Check serialized token-bound invariants without copying source text."""

    try:
        local_start = int(event["local_start"])
        local_end = int(event["local_end"])
        trigger_start = int(event["trigger_local_start"])
        trigger_end = int(event["trigger_local_end"])
    except (KeyError, TypeError, ValueError):
        return False
    return (
        local_start >= 0
        and local_end >= local_start
        and trigger_start >= 0
        and trigger_end >= trigger_start
        and trigger_end <= local_end - local_start
    )


def build_quality_record(
    semantic_record: Mapping[str, Any], raw_events: Sequence[Any]
) -> dict[str, Any]:
    """Build one caption-free quality row bound to a semantic export record.

    Args:
        semantic_record: Complete serialized event record from the exporter.
        raw_events: Ordered parser ``MotionEvent`` objects for the same record.

    Returns:
        Caption-free quality metadata with conservative per-field masks.

    Raises:
        ValueError: If event counts or provenance enums are inconsistent.
    """

    events = list(semantic_record.get("events", []))
    if len(events) != len(raw_events):
        raise ValueError("semantic/raw event count mismatch")

    quality_events: list[dict[str, Any]] = []
    inventory_flags: list[str] = []
    inventory_eligible = bool(events)
    nonlexical_inventory = False
    modifier_role_unreviewed = False
    for semantic_event, raw_event in zip(events, raw_events):
        provenance = dict(raw_event.provenance_dict())
        verb_source = str(provenance.get("verb_source", "unknown"))
        parts_source = str(provenance.get("parts_source", "unknown"))
        relation_source = str(provenance.get("relation_source", "unknown"))
        repeat_source = str(provenance.get("repeat_source", "unknown"))
        span_source = str(provenance.get("span_source", "unknown"))
        modifier_sources = [
            str(value) for value in provenance.get("modifier_action_sources", [])
        ]
        semantic_modifiers = semantic_event.get("slots", {}).get("modifier_actions", [])
        if not isinstance(semantic_modifiers, list):
            raise ValueError("semantic modifier_actions must be a list")
        if len(modifier_sources) != len(semantic_modifiers):
            raise ValueError("semantic/provenance modifier action count mismatch")

        for value, allowed, name in (
            (verb_source, VERB_SOURCES, "verb_source"),
            (parts_source, PARTS_SOURCES, "parts_source"),
            (relation_source, RELATION_SOURCES, "relation_source"),
            (repeat_source, REPEAT_SOURCES, "repeat_source"),
            (span_source, SPAN_SOURCES, "span_source"),
        ):
            if value not in allowed:
                raise ValueError(f"unknown {name}: {value}")
        if any(source not in VERB_SOURCES for source in modifier_sources):
            raise ValueError("unknown modifier action source")

        eventhood = verb_source in DIRECT_VERB_SOURCES
        verb = verb_source in DIRECT_VERB_SOURCES
        local_text = span_source == "bounded_token_span" and _span_is_valid(semantic_event)
        parts = parts_source == "explicit_anatomy"
        relation = relation_source in {"record_start", "explicit_cue"}
        repeat = repeat_source in {
            "explicit_count",
            "explicit_repeat_cue",
            "none_detected",
        }
        # A directly spelled verb does not establish whether the action is an
        # independent event or an attached manner/unit. That role still needs
        # adjudication before it can be a strict training target.
        modifier_actions = not modifier_sources
        train_mask = {
            "eventhood": eventhood,
            "verb": verb,
            "local_text": local_text,
            "parts": parts,
            "relation": relation,
            "repeat": repeat,
            "modifier_actions": modifier_actions,
        }

        flags: list[str] = []
        if not eventhood:
            flags.append("inferred_or_inherited_event")
        if parts_source in {"none", "unknown"}:
            flags.append("parts_evidence_missing")
        elif not parts:
            flags.append("parts_not_explicit_text")
        if not relation:
            flags.append("relation_not_explicit")
        if not local_text:
            flags.append("span_not_strictly_eligible")
        if modifier_sources and not modifier_actions:
            flags.append("modifier_action_role_unreviewed")

        if all(train_mask.values()):
            tier = "high"
        elif eventhood and verb and local_text:
            tier = "medium"
        else:
            tier = "review"

        field_source = {
            "eventhood": verb_source,
            "verb": verb_source,
            "local_text": span_source,
            "parts": parts_source,
            "relation": relation_source,
            "repeat": repeat_source,
            "modifier_actions": modifier_sources,
        }
        evidence_level = {
            key: (
                [_evidence_level(source) for source in value]
                if isinstance(value, list)
                else _evidence_level(value)
            )
            for key, value in field_source.items()
        }
        quality_events.append(
            {
                "event_id": semantic_event["event_id"],
                "semantic_event_sha256": canonical_sha256(semantic_event),
                "quality_tier": tier,
                "field_source": field_source,
                "evidence_level": evidence_level,
                "train_mask": train_mask,
                "quality_flags": flags,
            }
        )
        if not (eventhood and verb):
            inventory_eligible = False
            nonlexical_inventory = True
        if modifier_sources:
            inventory_eligible = False
            modifier_role_unreviewed = True

    if not events:
        inventory_flags.append("no_event_extracted")
    if nonlexical_inventory:
        inventory_flags.append("nonlexical_or_unknown_event_inventory")
    if modifier_role_unreviewed:
        inventory_flags.append("modifier_action_role_unreviewed")

    row = {
        "schema_version": SCHEMA_VERSION,
        "record_id": semantic_record["record_id"],
        "semantic_record_sha256": canonical_sha256(semantic_record),
        "provenance": "deterministic_parser_unreviewed",
        "evidence_scope": "caption_text_only",
        "numeric_confidence_status": "not_calibrated",
        "inventory_train_mask": inventory_eligible,
        "inventory_flags": inventory_flags,
        "events": quality_events,
    }
    validate_quality_record(semantic_record, row)
    return row


def validate_quality_record(
    semantic_record: Mapping[str, Any], quality_record: Mapping[str, Any]
) -> None:
    """Validate identity, hashes, ordering, masks, and caption-free schema."""

    if quality_record.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported quality schema")
    if quality_record.get("record_id") != semantic_record.get("record_id"):
        raise ValueError("quality record ID mismatch")
    if quality_record.get("semantic_record_sha256") != canonical_sha256(semantic_record):
        raise ValueError("semantic record hash mismatch")
    root_forbidden = set(quality_record) & FORBIDDEN_EVENT_PAYLOAD_KEYS
    if root_forbidden:
        raise ValueError(
            "sidecar repeats semantic text/labels: " + ", ".join(sorted(root_forbidden))
        )

    semantic_events = list(semantic_record.get("events", []))
    quality_events = list(quality_record.get("events", []))
    if quality_record.get("inventory_train_mask") and not semantic_events:
        raise ValueError("empty event inventory cannot be a strict target")
    if len(semantic_events) != len(quality_events):
        raise ValueError("sidecar event count mismatch")
    semantic_ids = [event.get("event_id") for event in semantic_events]
    quality_ids = [event.get("event_id") for event in quality_events]
    if semantic_ids != quality_ids or len(set(quality_ids)) != len(quality_ids):
        raise ValueError("sidecar event IDs are missing, duplicated, or reordered")
    for semantic_event, quality_event in zip(semantic_events, quality_events):
        forbidden = set(quality_event) & FORBIDDEN_EVENT_PAYLOAD_KEYS
        if forbidden:
            raise ValueError(
                "sidecar event repeats semantic text/labels: "
                + ", ".join(sorted(forbidden))
            )
        if quality_event.get("semantic_event_sha256") != canonical_sha256(semantic_event):
            raise ValueError("semantic event hash mismatch")
        masks = quality_event.get("train_mask", {})
        sources = quality_event.get("field_source", {})
        evidence = quality_event.get("evidence_level", {})
        if set(masks) != QUALITY_FIELD_NAMES or not all(
            isinstance(value, bool) for value in masks.values()
        ):
            raise ValueError("sidecar train_mask fields must be complete booleans")
        if set(sources) != QUALITY_FIELD_NAMES or set(evidence) != QUALITY_FIELD_NAMES:
            raise ValueError("sidecar field-source maps are incomplete")
        source_modifiers = sources.get("modifier_actions")
        semantic_modifiers = semantic_event.get("slots", {}).get("modifier_actions", [])
        if (
            not isinstance(source_modifiers, list)
            or not isinstance(semantic_modifiers, list)
            or len(source_modifiers) != len(semantic_modifiers)
            or any(source not in VERB_SOURCES for source in source_modifiers)
        ):
            raise ValueError("sidecar modifier-action sources do not match semantic actions")
        if sources.get("eventhood") not in VERB_SOURCES or sources.get("verb") not in VERB_SOURCES:
            raise ValueError("unknown verb evidence source")
        for field_name, allowed in (
            ("local_text", SPAN_SOURCES),
            ("parts", PARTS_SOURCES),
            ("relation", RELATION_SOURCES),
            ("repeat", REPEAT_SOURCES),
        ):
            if sources.get(field_name) not in allowed:
                raise ValueError(f"unknown {field_name} evidence source")
        if masks.get("parts") and quality_event.get("field_source", {}).get("parts") != "explicit_anatomy":
            raise ValueError("parts mask requires explicit anatomy")
        if sources.get("modifier_actions") and masks.get("modifier_actions"):
            raise ValueError("unreviewed modifier-action role cannot be a strict target")
        if sources.get("modifier_actions") and quality_record.get("inventory_train_mask"):
            raise ValueError("unreviewed modifier action cannot yield a strict inventory")
        relation_source = quality_event.get("field_source", {}).get("relation")
        if masks.get("relation") and relation_source not in {"record_start", "explicit_cue"}:
            raise ValueError("relation mask requires an explicit cue or record start")
