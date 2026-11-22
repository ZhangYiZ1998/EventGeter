"""Body-bound predicate edits, never implemented as a different event's side swap."""
from copy import deepcopy
from dataclasses import dataclass
import re

from .body_grounding import (ACTIONS, FORMS, BODY_KEYS, body_assertions,
                             get_body_state, stationary_conflicts, temporal_relation)
from .slot_provenance_types import digest
from .slot_rewrite import (RewriteResult, SourceContextError, _context, _verified_context,
                           _reparse, _same, _overlap, _map_span, _case)

POLICY = "body_bound_action_v1"
SCHEMA = "motion.body_action_rewrite.v1"
RENDERER_VERSION = "body_predicate_5cores.v1"


@dataclass(frozen=True)
class BodyRewriteResult(RewriteResult):
    body_part: object = None
    updated_body_state: object = None
    assertion_map: tuple = ()

    def to_dict(self):
        result = super().to_dict()
        result.update(schema=SCHEMA, body_part=self.body_part,
                      updated_body_state=deepcopy(self.updated_body_state),
                      assertion_map=deepcopy(list(self.assertion_map)))
        return result


def _predicate(fact, new_action):
    """Inflect a supported lexical predicate in its existing syntactic frame."""
    raw = fact["verb_text"]
    word = raw.lower()
    if fact["kind"] == "action":
        _, form = FORMS[word]
    else:
        form = (3 if word in {"keeping", "holding"} else 2 if word in
                {"kept", "held", "remained", "stayed"} else 0 if word in
                {"keep", "hold", "remain", "stay"} else 1)
    if new_action == "stationary":
        if fact["frame"] == "object":
            keep = ("keep", "keeps", "kept", "keeping")[form]
            return _case(raw, keep) + " " + fact["body_text"] + " still"
        if fact["aux_text"]:
            return fact["aux_text"] + " motionless"
        return _case(raw, ("remain", "remains", "remained", "remaining")[form]) + " motionless"
    if fact["frame"] == "subject":
        if fact["kind"] == "stationary" and word.split()[0] in {"is", "was", "are", "were"}:
            return raw.split()[0] + " " + ACTIONS[new_action][3]
        if fact["aux_text"]:
            return fact["aux_text"] + " " + _case(raw, ACTIONS[new_action][3])
        return _case(raw, ACTIONS[new_action][form])
    return _case(raw, ACTIONS[new_action][form]) + " " + fact["body_text"]


def _signature(fact, span=None):
    return {k: deepcopy(fact[k]) for k in ("kind", "value", "body_part", "actor_ref",
            "source_text", "assertion_status")} | {"caption_span": span or fact["caption_span"]}


def _predicate_dependency(caption, fact, event):
    """One ownership gate for structured arguments and raw complements."""
    if event:
        slots = event.event["slots"]
        allowed = {"side", "body_parts", "body_part_subject", "effector"}
        if set(slots) - allowed:
            return "unverified_action_modifiers", sorted(set(slots) - allowed)
        part = fact["body_part"].split("_", 1)[1]
        side = fact["body_part"].split("_", 1)[0]
        trace = event.slot_provenance.get("/slots/side", {})
        if (set(slots.get("body_parts", [])) != {part} or slots.get("side") != side
                or trace.get("expression_shape") == "multiple_mentions"):
            return "unverified_body_argument_ownership", slots
    tail = re.split(r"[,.;!?]|\b(?:while|whilst|as|and|but|then|before|after)\b",
                    caption[fact["caption_span"][1]:], maxsplit=1, flags=re.I)[0]
    if re.search(r"[A-Za-z0-9]", tail):
        return "unbound_predicate_complement", tail
    return None, None


def rewrite_body_action(context, body_part, new_action, *, assertion_ref=None, policy=POLICY):
    """Edit an explicit predicate for the selected body; never infer a still opposite.

    Supports singular left/right hand/arm/foot/leg, five bodily action cores and
    explicit stationary predicates. No unknown-body insertion or free rewriting.
    """
    original = ""
    log = {"policy": policy if isinstance(policy, str) else None, "edit_mode": "body_action",
           "renderer_version": RENDERER_VERSION,
           "body_part": body_part if isinstance(body_part, str) else None,
           "new_action": new_action if isinstance(new_action, str) else None,
           "requested_assertion_ref": assertion_ref if isinstance(assertion_ref, str) else None,
           "checks": []}

    def fail(status, reason, *details, proposed=None):
        log["checks"].append({"pass": False, "reason_code": reason})
        if proposed is not None:
            log["proposed_text"] = proposed
        return BodyRewriteResult(status, reason, original, diagnostics=tuple(details), log=deepcopy(log),
                                 body_part=body_part if isinstance(body_part, str) else None)

    try:
        supplied = _context(context)
        original = supplied.source_context["caption"]
        baseline = _verified_context(supplied)
    except SourceContextError as error:
        return fail(error.status, error.reason)
    except Exception as error:
        return fail("invalid_source_context", "invalid_context", str(error))
    if policy != POLICY:
        return fail("unsupported_replacement", "unsupported_policy")
    if type(body_part) is not str or body_part not in BODY_KEYS:
        return fail("unsupported_binding", "unsupported_body_part")
    if type(new_action) is not str:
        return fail("unsupported_replacement", "invalid_action_value")
    canonical = "stationary" if new_action in {"stationary", "still", "motionless"} else new_action
    if canonical not in ACTIONS and canonical != "stationary":
        return fail("unsupported_replacement", "action_renderer_not_supported")
    if canonical == "wave" and body_part.split("_")[1] not in {"hand", "arm"}:
        return fail("unsupported_replacement", "unsupported_wave_effector")
    source = baseline.source_context
    if source["alignment_status"] != "aligned":
        return fail("no_editable_span", "unaligned_source")
    log.update(context_ref=source["context_ref"], before_digest=digest(baseline.to_dict()),
               original_raw_line=source["raw_line"], parser_fingerprint=source["runtime"],
               canonical_new_action=canonical)
    facts = body_assertions(baseline)["assertions"]
    matches = [f for f in facts if f["body_part"] == body_part]
    if assertion_ref is not None:
        if type(assertion_ref) is not str:
            return fail("unsupported_binding", "invalid_assertion_ref")
        matches = [f for f in matches if f["assertion_ref"] == assertion_ref]
        if not matches:
            return fail("unsupported_binding", "assertion_ref_not_in_context")
    if not matches:
        return fail("no_editable_span", "no_explicit_body_assertion")
    if len(matches) != 1:
        return fail("ambiguous_grounding", "multiple_body_assertions")
    fact = matches[0]
    log.update(target_assertion_ref=fact["assertion_ref"], old_action=fact["value"], target_before=deepcopy(fact))
    if fact["assertion_status"] != "explicit":
        return fail("ambiguous_grounding", "unasserted_body_predicate")
    if fact["value"] == canonical:
        return BodyRewriteResult("no_change", "same_value", original, log=deepcopy(log), body_part=body_part)
    selected_ref = fact["event_ref"]
    selected_old = next((e for e in baseline.grounded_events if e.event_ref == selected_ref), None)
    dependency, detail = _predicate_dependency(original, fact, selected_old)
    if dependency:
        return fail("overlapping_slot_dependencies", dependency, detail)
    if canonical != "stationary":
        conflicts = stationary_conflicts(baseline, fact, body_part, exclude_ref=fact["assertion_ref"])
        if conflicts:
            return fail("overlapping_slot_dependencies", conflicts[0]["reason"], conflicts)
    a, b = fact["predicate_span"]
    try:
        replacement = _predicate(fact, canonical)
    except (ValueError, KeyError) as error:
        return fail("unsupported_replacement", "renderer_failed", str(error))
    patch = {"old_start": a, "old_end": b, "old_text": original[a:b], "new_text": replacement,
             "role": "body_action", "source_ref": fact["assertion_ref"], "body_part": body_part}
    for event in baseline.grounded_events:
        if event.event_ref == selected_ref:
            continue
        protected = event.trigger_provenance.get("expression_span")
        if protected is None or _overlap([a, b], protected) or _overlap([a, b], event.raw_local_caption_span):
            return fail("overlapping_slot_dependencies", "protected_other_event_text")
        if selected_ref and any(d.get("event_ref") == selected_ref for d in
                                event.field_provenance["/parts_hint"]["depends_on"]):
            return fail("overlapping_slot_dependencies", "cross_event_parts_dependency")
    for other in facts:
        if other["assertion_ref"] != fact["assertion_ref"] and _overlap([a, b], other["caption_span"]):
            return fail("overlapping_slot_dependencies", "shared_body_assertion_source")
    proposed = original[:a] + replacement + original[b:]
    log["checks"].append({"pass": True, "check": "explicit_body_predicate_patch_authorized"})
    try:
        after = _reparse(baseline, proposed)
        if after.source_context["actual_nlp"] != source["actual_nlp"]:
            return fail("rewrite_validation_failed", "validation_profile_changed", proposed=proposed)
        after_facts = body_assertions(after)["assertions"]
        new_range = [a, a + len(replacement)]
        targets = [f for f in after_facts if f["body_part"] == body_part and f["value"] == canonical
                   and f["assertion_status"] == "explicit" and _overlap(new_range, f["predicate_span"])
                   and f["body_text"] == fact["body_text"] and f["actor_ref"] == fact["actor_ref"]]
        if len(targets) != 1:
            return fail("rewrite_validation_failed", "target_body_predicate_changed", proposed=proposed)
        updated_fact = targets[0]
        target_event = next((e for e in after.grounded_events if e.event_ref == updated_fact["event_ref"]), None)
        if target_event is None or target_event.event["slots"].get("side") != body_part.split("_")[0]:
            return fail("rewrite_validation_failed", "target_event_body_binding_failed", proposed=proposed)
        if body_part.split("_")[1] not in target_event.event["slots"].get("body_parts", []):
            return fail("rewrite_validation_failed", "target_anatomy_binding_failed", proposed=proposed)
        if canonical != "stationary" and target_event.event["verb"] != canonical:
            return fail("rewrite_validation_failed", "target_action_core_failed", proposed=proposed)
        old_others = [e for e in baseline.grounded_events if e.event_ref != selected_ref]
        new_others = [e for e in after.grounded_events if e.event_ref != target_event.event_ref]
        if len(old_others) != len(new_others):
            return fail("rewrite_validation_failed", "other_event_count_changed", proposed=proposed)
        mapped, structure = [], []
        by_anchor = {tuple(e.trigger_provenance["core_anchor"]): e for e in new_others}
        if len(by_anchor) != len(new_others):
            return fail("rewrite_validation_failed", "ambiguous_other_event_anchor", proposed=proposed)
        used = set()
        for old in old_others:
            anchor = tuple(_map_span(old.trigger_provenance["core_anchor"], [patch]))
            new = by_anchor.get(anchor)
            if new is None or new.event_ref in used:
                return fail("rewrite_validation_failed", "other_event_binding_changed", proposed=proposed)
            used.add(new.event_ref)
            if new.trigger_provenance["expression_span"] != _map_span(old.trigger_provenance["expression_span"], [patch]):
                return fail("rewrite_validation_failed", "other_trigger_expression_changed", proposed=proposed)
            for key in ("verb", "trigger_lemma", "slots", "parts_hint", "modifier_text"):
                if not _same(old.event[key], new.event[key]):
                    return fail("rewrite_validation_failed", "unrequested_event_field_changed", key, proposed=proposed)
            if old.event["relation_to_prev"] != new.event["relation_to_prev"]:
                # Adding a previously omitted explicit state/action may encode
                # its existing temporal link to the formerly first legacy event.
                relation = temporal_relation(original, fact, {"caption_span": old.trigger_provenance["expression_span"]})
                permissible = (selected_old is None and old.event["relation_to_prev"] is None
                               and ((relation == "concurrent" and new.event["relation_to_prev"] == "parallel")
                                    or (relation == "sequential" and new.event["relation_to_prev"] in {"then", "seq", "before", "after"})))
                if not permissible:
                    return fail("rewrite_validation_failed", "other_temporal_binding_changed", proposed=proposed)
                structure.append({"event_ref": new.event_ref, "field": "relation_to_prev", "before": None,
                                  "after": new.event["relation_to_prev"], "reason": "previously_omitted_explicit_body_predicate"})
            mapped.append({"before_event_ref": old.event_ref, "after_event_ref": new.event_ref})
        other_before_facts = [f for f in facts if f["assertion_ref"] != fact["assertion_ref"]]
        other_after_facts = [f for f in after_facts if f["assertion_ref"] != updated_fact["assertion_ref"]]
        expected_facts = [_signature(f, _map_span(f["caption_span"], [patch])) for f in other_before_facts]
        actual_facts = [_signature(f) for f in other_after_facts]
        if not _same(expected_facts, actual_facts):
            return fail("rewrite_validation_failed", "unrequested_body_assertion_changed", proposed=proposed)
        if canonical != "stationary" and stationary_conflicts(after, updated_fact, body_part):
            return fail("rewrite_validation_failed", "post_edit_body_state_conflict", proposed=proposed)
        mapped.append({"before_event_ref": selected_ref, "after_event_ref": target_event.event_ref,
                       "role": "requested_body_action"})
        log.update(after_digest=digest(after.to_dict()), modified_body=body_part,
                   target_after=deepcopy(updated_fact), structural_changes=structure,
                   original_raw_line_preserved=True, new_source_format="caption_only",
                   no_unrequested_side_swap=True, no_unmentioned_inactivity_inferred=True)
        log["checks"].append({"pass": True, "check": "body_target_and_untouched_event_assertion_invariants"})
        return BodyRewriteResult("success", "validated", original, proposed, proposed, target_event, after,
                                 (patch,), tuple(mapped), (), deepcopy(log), body_part,
                                 get_body_state(after, body_part, assertion_ref=updated_fact["assertion_ref"]),
                                 tuple([{"before_assertion_ref": old["assertion_ref"], "after_assertion_ref": new["assertion_ref"]}
                                        for old, new in zip(other_before_facts, other_after_facts)] +
                                       [{"before_assertion_ref": fact["assertion_ref"], "after_assertion_ref": updated_fact["assertion_ref"],
                                         "role": "requested_body_action"}]))
    except Exception as error:
        return fail("rewrite_validation_failed", "reparse_or_binding_failed", str(error), proposed=proposed)
