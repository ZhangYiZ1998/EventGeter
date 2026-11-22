"""Deterministic strict slot edits with exact-source and full-context validation."""
from copy import deepcopy
from dataclasses import dataclass, replace
import re

from . import motion_event_parser as parser
from .slot_provenance import parse_motion_text_events_traced, runtime_fingerprint
from .slot_provenance_types import TracedParseResult, GroundedEvent, digest
from .semantic_roles import predicate_binding, unsupported_support_side_context

SCHEMA = "motion.slot_rewrite.v1"
POLICY = "strict_fields_v1"
RENDERER_VERSION = "side_target_count.v1"
PAIRED_PARTS = {"hand", "arm", "forearm", "elbow", "shoulder", "hip", "leg", "knee", "foot", "ankle"}
INT_WORDS = {v: k for k, v in parser.NUMBER_WORD_TO_INT.items() if k not in {"once", "twice", "thrice"}}


@dataclass(frozen=True)
class RewriteResult:
    status: str
    reason_code: str
    original_text: str
    rewritten_text: object = None
    rewritten_caption: object = None
    updated_event: object = None
    updated_context: object = None
    replacements: tuple = ()
    event_map: tuple = ()
    diagnostics: tuple = ()
    log: object = None

    def to_dict(self):
        return {"schema": SCHEMA, "status": self.status, "reason_code": self.reason_code,
                "original_text": self.original_text, "rewritten_text": self.rewritten_text,
                "rewritten_caption": self.rewritten_caption,
                "updated_event": self.updated_event.to_dict() if self.updated_event else None,
                "updated_context": self.updated_context.to_dict() if self.updated_context else None,
                "replacements": deepcopy(list(self.replacements)), "event_map": deepcopy(list(self.event_map)),
                "diagnostics": deepcopy(list(self.diagnostics)), "log": deepcopy(self.log)}


def _context(value):
    if isinstance(value, TracedParseResult):
        return value
    if not isinstance(value, dict) or value.get("schema") != "motion.slot_provenance.v1":
        raise ValueError("invalid_context_schema")
    items = []
    for original in value["grounded_events"]:
        item = deepcopy(original)
        item["history"] = tuple(item.get("history", []))
        items.append(GroundedEvent(**item))
    return TracedParseResult(deepcopy(value["source_context"]), tuple(items))


def _reparse(context, text=None):
    source = context.source_context
    return parse_motion_text_events_traced(
        source["raw_line"] if text is None else text, source_id=source["source_id"], **source["options"])


class SourceContextError(ValueError):
    def __init__(self, status, reason, detail=None):
        super().__init__(reason)
        self.status, self.reason, self.detail = status, reason, detail


def _verified_context(context, *, accepted_profiles=("legacy_v1",)):
    """Common exact-source gate for slot and body-bound predicate editors."""
    supplied = _context(context)
    source = supplied.source_context
    if source["runtime"] != runtime_fingerprint():
        raise SourceContextError("invalid_source_context", "runtime_fingerprint_changed")
    opts = source["options"]
    if opts.get("event_profile", "legacy_v1") not in accepted_profiles:
        raise SourceContextError("unsupported_replacement", "unsupported_macro_edit_profile")
    if (source["actual_nlp"]["input"] != "actual_caption_nlp" or not opts["open_vocab"]
            or opts["allowed_verbs"] is not None):
        raise SourceContextError("unsupported_replacement", "unsupported_validation_profile")
    if source["actual_nlp"].get("wordnet_token_failures"):
        raise SourceContextError("unsupported_replacement", "mixed_nlp_fallback")
    baseline = _reparse(supplied)
    if not _same(supplied.to_dict(), baseline.to_dict()):
        raise SourceContextError("invalid_source_context", "source_snapshot_mismatch")
    return baseline


def _same(a, b):
    return digest(a) == digest(b)  # Includes JSON types, not Python's True == 1.


def _overlap(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])


def _case(original, value):
    if original.islower() or original.isdigit():
        return value
    if original.isupper():
        return value.upper()
    if original.istitle():
        return value.capitalize()
    raise ValueError("unsupported_case_pattern")


def _map_span(span, patches):
    result = []
    for position in span:
        delta = 0
        for patch in patches:
            if position >= patch["old_end"]:
                delta += len(patch["new_text"]) - (patch["old_end"]-patch["old_start"])
            elif position > patch["old_start"]:
                raise ValueError("anchor_inside_patch")
        result.append(position + delta)
    return result


def rewrite_slot(context, event_ref, slot_path, new_value, *, policy=POLICY, scope='caption'):
    """Return a new trace only after validation; never mutate caller input.

    MVP: explicit left/right side or target_side and numeric/one-ten time(s)
    counts. No child/list/free-text/LLM rewrites. Serialized contexts accepted.
    """
    if type(scope) is not str or scope not in {'caption','event_local'}:
        return RewriteResult('unsupported_replacement','unsupported_edit_scope','')
    if scope == 'event_local':
        from .compact_rewrite import rewrite_compact_side, LocalRewriteResult
        if policy not in ('compact_side_v1','compact_side_v2'):
            return LocalRewriteResult('unsupported_replacement','unsupported_scope_policy','')
        return rewrite_compact_side(context,event_ref,slot_path,new_value,policy=policy,scope=scope)
    if policy == "manner_literal_v1":
        from .manner_rewrite import rewrite_manner
        return rewrite_manner(context,event_ref,slot_path,new_value)
    if policy in {"semantic_atomic_v1", "semantic_direction_lr_v1"}:
        from .semantic_rewrite import rewrite_semantic_slot
        return rewrite_semantic_slot(context, event_ref, slot_path, new_value, policy=policy)
    if policy in {"compact_side_v1", "compact_side_v2"}:
        from .compact_rewrite import rewrite_compact_side
        return rewrite_compact_side(context, event_ref, slot_path, new_value, policy=policy)
    original = ""
    invalid_value = False
    try:
        digest(new_value)
        saved_value = deepcopy(new_value)
    except (TypeError, ValueError):
        saved_value = {"unsupported_type": type(new_value).__name__}
        invalid_value = True
    log = {"policy": policy, "renderer_version": RENDERER_VERSION,
           "event_ref": event_ref if type(event_ref) is str else None,
           "slot_path": slot_path if type(slot_path) is str else None,
           "new_value": saved_value, "checks": []}

    def fail(status, reason, *details, proposed=None):
        log["checks"].append({"pass": False, "reason_code": reason})
        if proposed is not None:
            log["proposed_text"] = proposed
        return RewriteResult(status, reason, original, diagnostics=tuple(details), log=deepcopy(log))

    try:
        supplied = _context(context)
        source = supplied.source_context
        original = source["caption"]
        if policy != POLICY:
            return fail("unsupported_replacement", "unsupported_policy")
        baseline = _verified_context(supplied)
        log.update(context_ref=source["context_ref"], before_digest=digest(baseline.to_dict()),
                   original_raw_line=source["raw_line"], parser_fingerprint=source["runtime"])
    except SourceContextError as error:
        return fail(error.status, error.reason)
    except Exception as error:
        return fail("invalid_source_context", "invalid_context", str(error))
    if baseline.source_context["alignment_status"] != "aligned":
        return fail("no_editable_span", "unaligned_source")
    if type(event_ref) is not str:
        return fail("unsupported_binding", "invalid_event_ref")
    target = next((e for e in baseline.grounded_events if e.event_ref == event_ref), None)
    if target is None:
        return fail("unsupported_binding", "event_ref_not_in_context")
    if not isinstance(slot_path, str):
        return fail("unsupported_replacement", "invalid_slot_path")
    if "child" in slot_path or "parent" in slot_path:
        return fail("unsupported_binding", "child_binding_not_supported")
    match = re.fullmatch(r"/slots/([a-z_]+)(?:/([0-9]+))?", slot_path)
    if match is None:
        return fail("unsupported_replacement", "invalid_slot_path")
    key, index = match.groups()
    if invalid_value:
        return fail("unsupported_replacement", "non_json_requested_value")
    if key not in target.event["slots"]:
        return fail("no_editable_span", "slot_not_present")
    old = target.event["slots"][key]
    if index is not None:
        if not isinstance(old, list) or int(index) >= len(old):
            return fail("unsupported_replacement", "invalid_list_index")
        old = old[int(index)]
    log["old_value"] = deepcopy(old)
    if _same(old, new_value):
        return RewriteResult("no_change", "same_value", original, log=deepcopy(log))
    if key not in {"side", "target_side", "repeat_count"} or index is not None:
        entry = target.slot_provenance.get(slot_path, {})
        if entry.get("shared_with"):
            return fail("overlapping_slot_dependencies", "shared_slot_source", entry["shared_with"])
        return fail("unsupported_replacement", "renderer_not_supported")
    if key in {"side", "target_side"}:
        if type(new_value) is not str or new_value not in {"left", "right"}:
            return fail("unsupported_replacement", "invalid_side_value")
    elif type(new_value) is not int or not 1 <= new_value <= 10:
        return fail("unsupported_replacement", "invalid_repeat_count")
    entry = target.slot_provenance.get(slot_path, {})
    if entry.get("origin") != "explicit" or entry.get("grounding_status") != "located":
        return fail("no_editable_span", "no_direct_literal")
    if entry.get("expression_shape") != "atomic" or len(entry.get("evidence", [])) != 1:
        return fail("ambiguous_grounding", "multiple_source_occurrences")
    if entry.get("capability") != "candidate" or len(entry.get("edit_spans", [])) != 1:
        return fail("no_editable_span", "writer_not_authorized")
    if entry.get("shared_with"):
        return fail("overlapping_slot_dependencies", "shared_slot_source", entry["shared_with"])
    evidence = entry["evidence"][0]
    a, b = evidence["caption_span"]
    raw = original[a:b]
    if raw != evidence["source_text"] or not 0 <= a < b <= len(original):
        return fail("invalid_source_context", "source_span_mismatch")
    local = target.raw_local_text
    if predicate_binding(target, source)["qualification"] != "qualified":
        return fail("ambiguous_grounding", "unverified_predicate_binding")
    # Conservative expression guards do not normalize/reinterpret legacy slots.
    if re.search(r"\b(both|other|same|opposite|either|versus|instead|between|alternate|alternating)\b",
                 local, re.I):
        return fail("ambiguous_grounding", "unsupported_semantic_context")
    tokens = source["tokens"]
    indices = evidence["token_indices"]
    try:
        if key in {"side", "target_side"}:
            i = indices[0]
            if len(indices) != 1 or i+1 >= len(tokens):
                return fail("no_editable_span", "missing_anatomy_binding")
            body = tokens[i+1]
            if (parser.BODY_PART_CANONICAL.get(body["lemma"]) not in PAIRED_PARTS
                    or not original[b:body["caption_span"][0]].isspace()):
                return fail("ambiguous_grounding", "unsupported_anatomy_frame")
            if body["caption_span"][1] > target.raw_local_caption_span[1]:
                return fail("no_editable_span", "external_anatomy_binding")
            if raw.lower() != old or type(old) is not str:
                return fail("invalid_source_context", "side_literal_mismatch")
            if key == "side":
                from .body_grounding import side_edit_conflicts
                conflicts = side_edit_conflicts(baseline, event_ref, new_value)
                if conflicts:
                    return fail("overlapping_slot_dependencies", conflicts[0]["reason"], conflicts)
            bridge = original[target.trigger_provenance["expression_span"][1]:a]
            if re.search(r"\b(and|or|but|then|talks?|explains?|describes?)\b", bridge, re.I):
                return fail("ambiguous_grounding", "unverified_argument_ownership")
            if key == "target_side" and unsupported_support_side_context(target.event['slots']):
                return fail("ambiguous_grounding", "unsupported_support_side_context")
            # Coarse lower-body masks cannot reveal a source and destination
            # becoming the same side of the same named part. Do not guess actor
            # identity to authorize this potentially self-colliding frame.
            source_side = target.slot_provenance.get("/slots/side", {})
            source_matches = source_side.get("evidence", [])
            if source_matches and target.event["slots"].get("target_side"):
                source_idx = source_matches[0]["token_indices"][0]
                source_part = parser.BODY_PART_CANONICAL.get(tokens[source_idx+1]["lemma"])
                side_after = new_value if key == "side" else target.event["slots"].get("side")
                target_after = new_value if key == "target_side" else target.event["slots"].get("target_side")
                if source_part == target.event["slots"].get("target") and side_after == target_after:
                    return fail("ambiguous_grounding", "same_side_same_part_target")
            replacement = _case(raw, new_value)
        else:
            if len(indices) != 2 or indices[1] != indices[0]+1:
                return fail("ambiguous_grounding", "unsupported_count_frame")
            first, unit = [tokens[i] for i in indices]
            previous = tokens[indices[0]-1]["raw"].lower() if indices[0] > 0 else ""
            before_previous = tokens[indices[0]-2]["raw"].lower() if indices[0] > 1 else ""
            if previous in {"or","and","to","through"} and (
                    before_previous in parser.NUMBER_WORD_TO_INT or before_previous.isdigit()):
                return fail("ambiguous_grounding", "compound_count_expression")
            prefix = original[target.raw_local_caption_span[0]:a]
            suffix = original[b:target.raw_local_caption_span[1]]
            if (re.search(r"\b(at\s+least|at\s+most|up\s+to|about|around|approximately|roughly|nearly|almost|more\s+than|less\s+than)\s*$",
                          prefix, re.I) or re.match(r"\s+or\s+so\b", suffix, re.I)):
                return fail("ambiguous_grounding", "non_exact_count_expression")
            if unit["raw"].lower() not in {"time", "times"}:
                return fail("ambiguous_grounding", "unsupported_count_unit")
            count = first["raw"].lower()
            expected = int(count) if re.fullmatch(r"[0-9]+", count) else parser.NUMBER_WORD_TO_INT.get(count)
            if expected != old or count in {"once", "twice", "thrice"}:
                return fail("ambiguous_grounding", "count_literal_mismatch")
            if (old == 1) != (unit["raw"].lower() == "time"):
                return fail("ambiguous_grounding", "original_count_grammar_invalid")
            gap = original[first["caption_span"][1]:unit["caption_span"][0]]
            if not gap.isspace():
                return fail("ambiguous_grounding", "unsupported_count_separator")
            number = str(new_value) if first["raw"].isdigit() else _case(first["raw"], INT_WORDS[new_value])
            replacement = number + gap + _case(unit["raw"], "time" if new_value == 1 else "times")
    except (IndexError, KeyError, ValueError) as error:
        return fail("unsupported_replacement", "renderer_failed", str(error))
    patch = {"old_start": a, "old_end": b, "old_text": raw, "new_text": replacement,
             "role": key, "source_ref": evidence["source_ref"], "local_span": evidence["local_span"]}
    patches = [patch]
    for event in baseline.grounded_events:
        protected = event.trigger_provenance.get("expression_span")
        if protected is None or _overlap([a,b], protected):
            return fail("overlapping_slot_dependencies", "protected_trigger_expression")
        if event.event_ref != event_ref and _overlap([a,b], event.raw_local_caption_span):
            return fail("overlapping_slot_dependencies", "shared_event_text")
        dependencies = event.field_provenance["/parts_hint"]["depends_on"]
        if event.event_ref != event_ref and any(d.get("event_ref") == event_ref for d in dependencies):
            return fail("overlapping_slot_dependencies", "cross_event_parts_dependency")
    proposed = original[:a] + replacement + original[b:]
    log["checks"].append({"pass": True, "check": "source_grounding_and_patch_authorized"})
    try:
        after = _reparse(baseline, proposed)
        if after.source_context["actual_nlp"] != source["actual_nlp"]:
            return fail("rewrite_validation_failed", "validation_profile_changed", proposed=proposed)
        if len(after.grounded_events) != len(baseline.grounded_events):
            return fail("rewrite_validation_failed", "event_count_changed", proposed=proposed)
        mapped = []
        selected = None
        for before_event, after_event in zip(baseline.grounded_events, after.grounded_events):
            expected_anchor = _map_span(before_event.trigger_provenance["core_anchor"], patches)
            expected_expression = _map_span(before_event.trigger_provenance["expression_span"], patches)
            if (after_event.trigger_provenance.get("core_anchor") != expected_anchor
                    or after_event.trigger_provenance.get("expression_span") != expected_expression):
                return fail("rewrite_validation_failed", "event_binding_changed", proposed=proposed)
            be, ae = before_event.event, after_event.event
            if any(not _same(be[k], ae[k]) for k in ("verb", "trigger_lemma", "relation_to_prev")):
                return fail("rewrite_validation_failed", "core_or_relation_changed", proposed=proposed)
            expected_slots = deepcopy(be["slots"])
            expected_parts = be["parts_hint"]
            if before_event.event_ref == event_ref:
                expected_slots[key] = deepcopy(new_value)
                if key == "side":
                    field = before_event.field_provenance["/parts_hint"]
                    if field["origin"] != "local_derivation":
                        return fail("rewrite_validation_failed", "unverified_parts_derivation", proposed=proposed)
                    expected_parts = parser._parts_hint_from_event(be["verb"], expected_slots)
                    if ([p for p in expected_parts if p not in {"lhand","rhand"}]
                            != [p for p in be["parts_hint"] if p not in {"lhand","rhand"}]):
                        return fail("rewrite_validation_failed", "unexpected_parts_derivation", proposed=proposed)
                selected = after_event
            if not _same(ae["slots"], expected_slots):
                return fail("rewrite_validation_failed", "other_slot_changed", ae["slots"], proposed=proposed)
            if not _same(ae["parts_hint"], expected_parts):
                return fail("rewrite_validation_failed", "other_parts_changed", proposed=proposed)
            mapped.append({"before_event_ref": before_event.event_ref, "after_event_ref": after_event.event_ref})
        if selected is None:
            return fail("rewrite_validation_failed", "target_binding_missing", proposed=proposed)
        log.update(after_digest=digest(after.to_dict()), modified_fields=[slot_path],
                   derived_fields=(["/parts_hint"] if selected.event["parts_hint"] != target.event["parts_hint"] else []),
                   original_raw_line_preserved=True, new_source_format="caption_only",
                   target_after_event_ref=selected.event_ref)
        log["checks"].append({"pass": True, "check": "full_context_event_slot_parts_invariants"})
        return RewriteResult("success", "validated", original, proposed, proposed, selected, after,
                             tuple(patches), tuple(mapped), (), deepcopy(log))
    except Exception as error:
        return fail("rewrite_validation_failed", "reparse_or_binding_failed", str(error), proposed=proposed)


def rewrite_slot_text(text, grounded_event, slot_path, new_value, *, context, scope="local", policy=POLICY):
    """Checked local/caption view adapter, using the same full-context workflow."""
    try:
        ctx = _context(context)
        stored = next(e for e in ctx.grounded_events if e.event_ref == grounded_event.event_ref)
        if not _same(stored.to_dict(), grounded_event.to_dict()):
            raise ValueError("event_snapshot_mismatch")
        expected = stored.raw_local_text if scope == "local" else ctx.source_context["caption"] if scope == "caption" else None
        if expected is None or text != expected:
            raise ValueError("text_scope_mismatch")
    except (ValueError, KeyError, TypeError, StopIteration, AttributeError) as error:
        return RewriteResult("invalid_source_context", "text_or_event_scope_mismatch", text,
                             diagnostics=(str(error),))
    result = rewrite_slot(ctx, stored.event_ref, slot_path, new_value, policy=policy)
    new_text = (result.updated_event.raw_local_text if scope == "local" else result.rewritten_caption) if result.status == "success" else None
    return replace(result, original_text=text, rewritten_text=new_text)
