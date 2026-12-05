"""Frozen semantic transactions; one attribute may have multiple legacy fields.

Only atomic forward/backward literals are rendered in this first policy. The
closure and expected snapshots are fixed BEFORE rewriting, never learned from
changes in the reparse. No cross-event propagation or free rewrite is provided.
"""
from copy import deepcopy
from dataclasses import dataclass
import re

from .semantic_contract import semantic_contract
from .semantic_roles import (assertion_frame_guard, lateral_direction_attachment, owned_manner_sources,
                             predicate_binding, _modifier_corridors)
from .slot_provenance_types import digest
from .slot_rewrite import (RewriteResult, SourceContextError, _context, _verified_context,
                           _reparse, _same, _overlap, _map_span, _case)

POLICY = "semantic_atomic_v1"
PLAN_SCHEMA = "motion.semantic_edit_plan.v1"
RENDERER = "atomic_forward_backward.v1"
PAIRS = {"forward": "backward", "backward": "forward", "forwards": "backwards", "backwards": "forwards"}
LR_POLICY = "semantic_direction_lr_v1"
LR_RENDERER = "atomic_lateral_direction.v1"
LR_PAIRS = {"left": "right", "right": "left"}


def _profiles(policy):
    return ('slot_lean_v2',) if policy == LR_POLICY else ('legacy_v1',)


@dataclass(frozen=True)
class SemanticEditPlan:
    status: str
    reason_code: str
    original_text: str
    transaction: object = None
    diagnostics: tuple = ()

    def to_dict(self):
        return {"schema": PLAN_SCHEMA, "status": self.status, "reason_code": self.reason_code,
                "original_text": self.original_text, "transaction": deepcopy(self.transaction),
                "diagnostics": deepcopy(list(self.diagnostics))}


def _build_plan(baseline, event_ref, slot_path, new_value, *, policy=POLICY):
    source = baseline.source_context
    original = source["caption"]

    def fail(status, reason, *details):
        return SemanticEditPlan(status, reason, original, diagnostics=tuple(deepcopy(details)))

    if policy not in {POLICY, LR_POLICY}:
        return fail('unsupported_replacement', 'unsupported_semantic_policy')
    lateral = policy == LR_POLICY
    pairs = LR_PAIRS if lateral else PAIRS
    values = set(LR_PAIRS) if lateral else {'forward', 'backward'}
    if type(event_ref) is not str:
        return fail("unsupported_binding", "invalid_event_ref")
    target = next((e for e in baseline.grounded_events if e.event_ref == event_ref), None)
    if target is None:
        return fail("unsupported_binding", "event_ref_not_in_context")
    if slot_path != "/slots/direction":
        return fail("unsupported_replacement", "semantic_renderer_not_supported")
    if type(new_value) is not str or new_value not in values:
        return fail("unsupported_replacement", "invalid_direction_value")
    if "direction" not in target.event["slots"]:
        return fail("no_editable_span", "slot_not_present")
    old = target.event["slots"]["direction"]
    if _same(old, new_value):
        return fail("no_change", "same_value")
    if source["alignment_status"] != "aligned":
        return fail("no_editable_span", "unaligned_source")
    view = semantic_contract(baseline)
    node = next(e for e in view["events"] if e["event_ref"] == event_ref)
    metadata = node["slot_metadata"][slot_path]
    if metadata["semantic_kind"] == "action_core_component":
        return fail("overlapping_slot_dependencies", "protected_action_core")
    if old not in values:
        return fail("unsupported_replacement", "direction_pair_not_supported")
    if metadata["semantic_kind"] != "path_direction":
        return fail("ambiguous_grounding", "unverified_direction_role")
    if not lateral and metadata.get("attachment", {}).get("qualification") != "qualified":
        return fail("ambiguous_grounding", "unverified_direction_attachment")
    if metadata["unresolved"]:
        return fail("ambiguous_grounding", "non_atomic_or_unresolved_attribute", metadata["unresolved"])
    entry = target.slot_provenance[slot_path]
    if entry["origin"] != "explicit" or entry["grounding_status"] != "located":
        return fail("no_editable_span", "no_direct_literal")
    if entry["expression_shape"] != "atomic" or len(entry["evidence"]) != 1 or len(metadata["attribute_refs"]) != 1:
        return fail("ambiguous_grounding", "multiple_direction_occurrences")
    attribute = next(a for a in view["attributes"] if a["attribute_ref"] == metadata["attribute_refs"][0])
    if attribute["semantic_value"] != old:
        return fail("invalid_source_context", "attribute_value_mismatch")
    evidence = entry["evidence"][0]
    a, b = evidence["caption_span"]
    raw = original[a:b]
    if raw != evidence["source_text"] or attribute["caption_span"] != [a, b]:
        return fail("invalid_source_context", "source_span_mismatch")
    if raw.lower() not in pairs:
        return fail("unsupported_replacement", "direction_literal_not_supported")
    if len(evidence["token_indices"]) != 1 or evidence["local_span"] is None:
        return fail("no_editable_span", "nonlocal_or_nonatomic_literal")
    token_index = evidence["token_indices"][0]
    old_lemma = source["tokens"][token_index]["lemma"]
    if old_lemma not in pairs:
        return fail("unsupported_replacement", "direction_lemma_not_supported")
    modifiers = owned_manner_sources(target, source) if lateral else []
    binding = node['binding']
    if lateral and binding['qualification'] != 'qualified':
        corridors = _modifier_corridors(modifiers, original)
        ignored = {i for i, t in enumerate(source['tokens'])
                   if any(a <= t['caption_span'][0] < t['caption_span'][1] <= b for a, b in corridors)}
        binding = predicate_binding(target, source, ignored_modifier_indices=ignored)
    if binding["qualification"] != "qualified":
        return fail("ambiguous_grounding", "unverified_predicate_binding")
    attachment = None
    if lateral:
        following = [g.trigger_provenance['expression_span'][0] for g in baseline.grounded_events
                     if g.trigger_provenance['expression_span'][0] >= target.trigger_provenance['expression_span'][1]
                     and g.event_ref != event_ref]
        attachment = lateral_direction_attachment(target, source, evidence,
                                                  next_expression_start=min(following) if following else None,
                                                  neutral_modifiers=modifiers)
        if attachment['qualification'] != 'qualified':
            return fail('ambiguous_grounding', attachment['reason_code'])
        if attachment['repeat_particle'] and any(
                g.event['verb'] == target.event['verb'] and g.event['trigger_idx'] < target.event['trigger_idx']
                for g in baseline.grounded_events):
            return fail('overlapping_slot_dependencies', 'unmodeled_repeat_dependency')
        if not assertion_frame_guard(original, *target.trigger_provenance['expression_span']):
            return fail('ambiguous_grounding', 'unverified_assertion_scope')
    if not assertion_frame_guard(original, a, b):
        return fail("ambiguous_grounding", "unverified_assertion_scope")
    prefix = original[target.raw_local_caption_span[0]:a]
    if re.search(r"\b(?:more|less|farther|further|closer|too|very|slightly|somewhat|almost|nearly)\s*$", prefix, re.I):
        return fail("ambiguous_grounding", "modified_direction_expression")
    if re.search(r"\b(?:both|other|same|opposite|either|versus|instead|between|alternate|alternating|rather)\b", target.raw_local_text, re.I):
        return fail("ambiguous_grounding", "unsupported_semantic_context")
    try:
        replacement = _case(raw, pairs[raw.lower()])
    except ValueError as error:
        return fail("unsupported_replacement", "unsupported_case_pattern", str(error))
    attribute_ref = attribute["attribute_ref"]
    if any(e["kind"] == "shared_text" and attribute_ref in {e["source"], e["target"]} for e in view["edges"]):
        return fail("overlapping_slot_dependencies", "shared_source_distinct_attributes")
    allowed = []
    expected_slots = deepcopy(target.event["slots"])
    for ref in sorted(attribute["projections"]):
        owner, path = ref.split(":", 1)
        if owner != event_ref:
            return fail("overlapping_slot_dependencies", "cross_event_attribute_projection")
        p = node["slot_metadata"][path]
        if (p["origin"] != "explicit" or p["grounding_status"] != "located" or p["unresolved"]
                or p["source_spans"] != [[a, b]] or p["attribute_refs"] != [attribute_ref]):
            return fail("ambiguous_grounding", "unverified_projection_source", path)
        if path == slot_path:
            expected_slots["direction"] = new_value
            value = new_value
        elif not lateral and re.fullmatch(r"/slots/manner/[0-9]+", path):
            index = int(path.rsplit("/", 1)[1])
            old_manner = expected_slots["manner"][index]
            if old_manner not in PAIRS:
                return fail("unsupported_replacement", "projection_renderer_not_supported", path)
            value = PAIRS[old_manner]
            expected_slots["manner"][index] = value
        else:
            return fail("overlapping_slot_dependencies", "unmodeled_attribute_projection", path)
        allowed.append({"event_ref": event_ref, "field_path": path,
                        "old_value": deepcopy(p["normalized_value"]), "new_value": value,
                        "reason": "same_registered_attribute_projection"})
    field_refs = {event_ref + ":" + x["field_path"] for x in allowed}
    for edge in view["edges"]:
        if (edge["kind"] in {"inherited_field", "inherited_value"}
                and edge["source"].startswith(event_ref + ":")):
            return fail("overlapping_slot_dependencies", "cross_event_dependency_unmodeled", edge)
        if edge["source"] in field_refs and edge["kind"] not in {"attribute_projection", "shared_text"}:
            if edge["kind"] != "list_membership" or edge["target"] != event_ref + ":/slots/manner":
                return fail("overlapping_slot_dependencies", "unmodeled_projection_dependency", edge)
    if any(m["target"] in field_refs for m in view["coverage"]["missing_dependency_endpoints"]):
        return fail("overlapping_slot_dependencies", "missing_projection_dependency")
    for e in baseline.grounded_events:
        expression = e.trigger_provenance.get("expression_span")
        owned_nominal = (lateral and e.event_ref == event_ref and attachment['frame'] == 'owned_nominal_direction'
                         and all(not _overlap([a,b], c['caption_span']) for c in e.trigger_provenance['core_components']))
        if expression is None or (_overlap([a, b], expression) and not owned_nominal):
            return fail("overlapping_slot_dependencies", "protected_trigger_expression")
        if e.event_ref != event_ref and _overlap([a, b], e.raw_local_caption_span):
            return fail("overlapping_slot_dependencies", "shared_event_text")
    patch = {"old_start": a, "old_end": b, "old_text": raw, "new_text": replacement,
             "role": "direction", "source_ref": evidence["source_ref"], "local_span": evidence["local_span"]}
    snapshots = []
    for g in baseline.grounded_events:
        expected = deepcopy(g.event)
        if g.event_ref == event_ref:
            expected["slots"] = expected_slots
            words = expected["local_text"].split()
            local_index = token_index - expected["local_start"]
            if not 0 <= local_index < len(words) or words[local_index] != old_lemma:
                return fail("ambiguous_grounding", "local_projection_not_aligned")
            words[local_index] = pairs[old_lemma]
            expected["local_text"] = " ".join(words)
            modifiers = expected["modifier_text"].split()
            indices = [i for i, word in enumerate(modifiers) if word == old_lemma]
            if len(indices) != 1:
                return fail("ambiguous_grounding", "modifier_projection_not_atomic")
            modifiers[indices[0]] = pairs[old_lemma]
            expected["modifier_text"] = " ".join(modifiers)
        snapshots.append({"before_event_ref": g.event_ref, "expected_event": expected,
                          "expected_core_anchor": _map_span(g.trigger_provenance["core_anchor"], [patch]),
                          "expected_expression_span": _map_span(g.trigger_provenance["expression_span"], [patch]),
                          "expected_raw_window": _map_span(g.raw_local_caption_span, [patch])})
    transaction = {"policy": policy, "renderer_version": LR_RENDERER if lateral else RENDERER, "event_ref": event_ref,
                   "slot_path": slot_path, "new_value": new_value, "old_value": old,
                   "context_ref": source["context_ref"], "runtime": deepcopy(source["runtime"]),
                   "before_digest": digest(baseline.to_dict()), "semantic_attribute_ref": attribute_ref,
                   "semantic_attribute_kind": attribute["kind"], "patches": [patch],
                   "allowed_field_changes": allowed, "expected_events": snapshots,
                   "edited_token_index": token_index, "expected_edited_lemma": pairs[old_lemma],
                   "scope_guard": "bounded_exclusions_not_semantic_proof", "propagation_enabled": False,
                   "permission_frozen_before_patch": True}
    if lateral:
        transaction['attachment_receipt'] = attachment
        transaction['predicate_receipt'] = binding
    transaction["plan_digest"] = digest(transaction)
    return SemanticEditPlan("ready", "frozen_attribute_transaction", original, transaction)


def plan_semantic_edit(context, event_ref, slot_path, new_value, *, policy=POLICY):
    """Authenticate source and freeze the first atomic semantic edit transaction."""
    original = ""
    try:
        original = _context(context).source_context["caption"]
        baseline = _verified_context(context, accepted_profiles=_profiles(policy))
        return _build_plan(baseline, event_ref, slot_path, new_value, policy=policy)
    except SourceContextError as error:
        return SemanticEditPlan(error.status, error.reason, original)
    except Exception as error:
        return SemanticEditPlan("invalid_source_context", "invalid_context_or_request", original,
                                diagnostics=(str(error),))


def execute_semantic_edit(context, plan):
    """Recompute and authenticate the frozen plan; publish only checked output."""
    original, proposed, log = "", None, {"policy": POLICY, "renderer_version": RENDERER, "checks": []}

    def fail(status, reason, *details, proposed=None):
        if proposed is not None and log['policy'] != LR_POLICY:
            log["proposed_text"] = proposed
        log["checks"].append({"pass": False, "reason_code": reason})
        return RewriteResult(status, reason, original, diagnostics=tuple(deepcopy(details)), log=deepcopy(log))

    try:
        original = _context(context).source_context["caption"]
        supplied = plan.to_dict() if isinstance(plan, SemanticEditPlan) else deepcopy(plan)
        if not isinstance(supplied, dict) or supplied.get("schema") != PLAN_SCHEMA or supplied.get("status") != "ready":
            return fail("unsupported_binding", "invalid_edit_plan")
        tx = supplied["transaction"]
        policy = tx.get('policy', POLICY)
        log.update(policy=policy, renderer_version=LR_RENDERER if policy == LR_POLICY else RENDERER)
        baseline = _verified_context(context, accepted_profiles=_profiles(policy))
        rebuilt = _build_plan(baseline, tx["event_ref"], tx["slot_path"], tx["new_value"], policy=policy)
        if rebuilt.status != "ready" or not _same(rebuilt.to_dict(), supplied):
            return fail("invalid_source_context", "frozen_plan_mismatch")
        transaction = deepcopy(rebuilt.transaction)
        log.update(original_raw_line=baseline.source_context["raw_line"], before_digest=transaction["before_digest"],
                   parser_fingerprint=transaction["runtime"], semantic_edit_plan=deepcopy(transaction),
                   modified_fields=deepcopy(transaction["allowed_field_changes"]))
        patch = transaction["patches"][0]
        a, b = patch["old_start"], patch["old_end"]
        proposed = original[:a] + patch["new_text"] + original[b:]
        log["checks"].append({"pass": True, "check": "permission_frozen_and_reauthenticated_before_patch"})
        after = _reparse(baseline, proposed)
        if after.source_context["actual_nlp"] != baseline.source_context["actual_nlp"] or after.source_context["alignment_status"] != "aligned":
            return fail("rewrite_validation_failed", "validation_profile_changed", proposed=proposed)
        if len(after.grounded_events) != len(transaction["expected_events"]):
            return fail("rewrite_validation_failed", "event_count_changed", proposed=proposed)
        mapped, selected = [], None
        for expected, g in zip(transaction["expected_events"], after.grounded_events):
            if (g.trigger_provenance.get("core_anchor") != expected["expected_core_anchor"]
                    or g.trigger_provenance.get("expression_span") != expected["expected_expression_span"]
                    or g.raw_local_caption_span != expected["expected_raw_window"]):
                return fail("rewrite_validation_failed", "event_binding_changed", expected["before_event_ref"], proposed=proposed)
            if not _same(g.event, expected["expected_event"]):
                changed = [k for k in g.event if not _same(g.event[k], expected["expected_event"].get(k))]
                return fail("rewrite_validation_failed", "outside_frozen_event_projection", expected["before_event_ref"], changed, proposed=proposed)
            mapped.append({"before_event_ref": expected["before_event_ref"], "after_event_ref": g.event_ref})
            if expected["before_event_ref"] == transaction["event_ref"]:
                selected = g
        before_tokens, after_tokens = baseline.source_context["tokens"], after.source_context["tokens"]
        if len(before_tokens) != len(after_tokens):
            return fail("rewrite_validation_failed", "token_count_changed", proposed=proposed)
        for i, (before, new) in enumerate(zip(before_tokens, after_tokens)):
            expected_token = deepcopy(before)
            expected_token["caption_span"] = _map_span(before["caption_span"], [patch])
            if i == transaction["edited_token_index"]:
                expected_token["raw"] = patch["new_text"]
                expected_token["lemma"] = transaction["expected_edited_lemma"]
            if not _same(new, expected_token):
                return fail("rewrite_validation_failed", "outside_frozen_token_projection", i, proposed=proposed)
        if selected is None:
            return fail("rewrite_validation_failed", "target_binding_missing", proposed=proposed)
        if policy == LR_POLICY:
            from .compact_rewrite import _body_binding_snapshot, _source_signature
            for before, new in zip(baseline.grounded_events, after.grounded_events):
                if not _same(_body_binding_snapshot(before), _body_binding_snapshot(new)):
                    return fail('rewrite_validation_failed', 'body_binding_changed')
                if before.slot_provenance.keys() != new.slot_provenance.keys():
                    return fail('rewrite_validation_failed', 'source_projection_set_changed')
                for path, entry in before.slot_provenance.items():
                    expected = _source_signature(entry, patch)
                    if before.event_ref == transaction['event_ref'] and path == '/slots/direction':
                        for e in expected['evidence']:
                            e['semantics']['semantic_value'] = transaction['new_value']
                    if not _same(expected, _source_signature(new.slot_provenance[path])):
                        return fail('rewrite_validation_failed', 'source_binding_changed', path)
        contract = semantic_contract(after)
        e = next(e for e in contract["events"] if e["event_ref"] == selected.event_ref)
        refs = e["slot_metadata"]["/slots/direction"]["attribute_refs"]
        attrs = [attr for attr in contract["attributes"] if attr["attribute_ref"] in refs]
        if len(attrs) != 1 or attrs[0]["kind"] != transaction["semantic_attribute_kind"] or attrs[0]["semantic_value"] != transaction["new_value"]:
            return fail("rewrite_validation_failed", "semantic_attribute_changed", proposed=proposed)
        for change in transaction["allowed_field_changes"]:
            if e["slot_metadata"][change["field_path"]]["attribute_refs"] != refs:
                return fail("rewrite_validation_failed", "projection_binding_changed", change["field_path"], proposed=proposed)
        log.update(after_digest=digest(after.to_dict()), original_raw_line_preserved=True,
                   new_source_format="caption_only", target_after_event_ref=selected.event_ref)
        log["checks"].append({"pass": True, "check": "frozen_event_token_attribute_invariants"})
        return RewriteResult("success", "validated_semantic_transaction", original, proposed, proposed,
                             selected, after, (deepcopy(patch),), tuple(mapped), (), deepcopy(log))
    except SourceContextError as error:
        return fail(error.status, error.reason)
    except Exception as error:
        return fail("rewrite_validation_failed", "plan_or_reparse_failed", str(error), proposed=proposed)


def rewrite_semantic_slot(context, event_ref, slot_path, new_value, *, policy=POLICY):
    """Plan then execute the same transaction used by explicit plan/apply callers."""
    plan = plan_semantic_edit(context, event_ref, slot_path, new_value, policy=policy)
    if plan.status != "ready":
        return RewriteResult(plan.status, plan.reason_code, plan.original_text, diagnostics=plan.diagnostics,
                             log={"policy": policy, "renderer_version": LR_RENDERER if policy == LR_POLICY else RENDERER,
                                  "plan_result": plan.to_dict()})
    return execute_semantic_edit(context, plan)
