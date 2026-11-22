"""Partial shared semantic contract projected from actual writer operations.

This is an interpretation view, not new editing permission, complete English
semantics, a dense motion mask, or an alternative candidate detector.
"""
from copy import deepcopy

from .semantic_roles import predicate_binding, direction_attachment
from .slot_provenance_types import digest

SCHEMA = "motion.semantic_contract.v1"


def _overlap(a, b):
    return a is not None and b is not None and max(a[0], b[0]) < min(a[1], b[1])


def semantic_contract(context):
    """Create a detached view; contexts must come from the current traced parser.

    Classification consumes writer claims, not reverse searches for equal words.
    This read-only function does not authenticate a serialized input for editing.
    """
    data = context.to_dict() if hasattr(context, "to_dict") else deepcopy(context)
    if not isinstance(data, dict) or data.get("schema") != "motion.slot_provenance.v1":
        raise ValueError("invalid_context_schema")
    source, grounded = data["source_context"], data["grounded_events"]
    attributes, fields, output_events, edges, missing = {}, {}, [], [], []
    for g in grounded:
        event_ref, claims = g["event_ref"], {}
        for op in g["history"]:
            if op.get("operation") != "recognize":
                continue
            indices = op["indices"]
            valid = bool(indices) and all(0 <= i < len(source["tokens"]) for i in indices)
            span = [source["tokens"][min(indices)]["caption_span"][0],
                    source["tokens"][max(indices)]["caption_span"][1]] if valid else None
            semantics = deepcopy(op.get("semantics", {"kind": "unmodeled", "role": "unmodeled",
                                        "semantic_value": op["value"], "classification_basis": "missing_writer_annotation"}))
            # Preserve the writer value while distinguishing particles inside the
            # selected core expression from independent path-direction claims.
            if source["options"].get("event_profile") not in {"role_bound_v1","slot_lean_v1","slot_lean_v2"} and semantics["kind"] in {"path_direction", "rotation_direction"} and _overlap(span, g["trigger_provenance"].get("expression_span")):
                semantics.update(kind="action_core_component", role="core_expression")
            if span is None:
                semantics.update(kind="unmodeled", role="unmodeled", classification_basis="unaligned_claim")
            # Unknown role claims cannot be certified equivalent merely because
            # the final values/spans happen to match.
            uncertain_claim = op["operation_id"] if semantics["kind"] in {"unmodeled", "unresolved_lateral"} else None
            attribute_id = digest([event_ref, semantics, span, uncertain_claim])
            attribute = attributes.setdefault(attribute_id, {
                "attribute_ref": attribute_id, "owner_event_ref": event_ref, **semantics,
                "caption_span": span, "source_text": source["caption"][span[0]:span[1]] if span else None,
                "claim_refs": [], "projections": [], "assertion_scope": "unmodeled",
                "actor_ref": None, "certainty": "writer_recognition_not_semantic_gold"})
            if semantics["kind"] == "path_direction":
                attribute["attachment"] = direction_attachment(g, source, span)
            attribute["claim_refs"].append(op["operation_id"])
            claims[op["operation_id"]] = attribute_id
        metadata = {}
        direction_candidates = {digest(a["semantic_value"]) for a in attributes.values()
                                if a["owner_event_ref"] == event_ref and a["kind"] in {"path_direction", "rotation_direction"}}
        unresolved_lateral = any(a["owner_event_ref"] == event_ref and a["kind"] == "unresolved_lateral"
                                 for a in attributes.values())
        for path, p in g["slot_provenance"].items():
            field_ref = event_ref + ":" + path
            refs = sorted({claims[e["source_ref"]] for e in p["evidence"] if e["source_ref"] in claims})
            kinds = sorted({attributes[r]["kind"] for r in refs})
            semantic_kind = kinds[0] if len(kinds) == 1 else "mixed" if kinds else "unmodeled"
            if p.get('composition_kind')=='body_part_binding' and refs and all(
                    attributes[r]['kind'] in {'body_part_name','body_laterality','target_body_laterality','body_region'}
                    for r in refs):
                semantic_kind='body_part_binding'
            elif p.get('composition_kind')=='body_part_binding' and path=='/slots/target' and refs and all(
                    attributes[r]['kind'] in {'spatial_relation','target_body_laterality'} for r in refs):
                semantic_kind='body_target_binding'
            unknown = []
            if p["grounding_status"] not in {"located", "derived_chain"}:
                unknown.append("source_not_fully_grounded")
            if semantic_kind in {"unmodeled", "mixed", "unresolved_lateral"}:
                unknown.append("semantic_role_not_fully_modeled")
            if semantic_kind in {"path_direction", "rotation_direction"} and len(direction_candidates) > 1:
                unknown.append("non_atomic_direction_claims")
            if semantic_kind in {"path_direction", "rotation_direction"} and unresolved_lateral:
                unknown.append("unresolved_related_spatial_role")
            item = {"field_ref": field_ref, "slot_path": path, "normalized_value": deepcopy(p["normalized_value"]),
                    "semantic_kind": semantic_kind, "attribute_refs": refs,
                    "origin": p["origin"], "grounding_status": p["grounding_status"],
                    "source_scope": "local_literal" if p["evidence"] and all(e["local_span"] is not None for e in p["evidence"])
                                    else "external_literal" if p["evidence"] else "recorded_dependency" if p["depends_on"] else "unresolved",
                    "capability": p["capability"], "capability_is_edit_permission": False,
                    "depends_on": deepcopy(p["depends_on"]), "unresolved": unknown,
                    "source_spans": [deepcopy(e["caption_span"]) for e in p["evidence"]]}
            if semantic_kind == "path_direction" and len(refs) == 1:
                item["attachment"] = deepcopy(attributes[refs[0]]["attachment"])
            metadata[path] = item
            fields[field_ref] = item
            for ref in refs:
                attributes[ref]["projections"].append(field_ref)
                edges.append({"kind": "attribute_projection", "source": ref, "target": field_ref,
                              "basis": "selected_writer_source"})
        # Writer dependencies may refer to a whole list; keep a container node
        # instead of misreporting /slots/body_parts as a missing endpoint.
        containers=[('/slots/'+k,v) for k,v in g['event']['slots'].items() if isinstance(v,list)]
        if source['options'].get('event_profile') in {'slot_lean_v1','slot_lean_v2'}:
            for path in g['slot_provenance']:
                if '/body_parts/' in path and path.count('/')>3:
                    parent=path.rsplit('/',1)[0]
                    from .compact_slots import slot_value
                    if not any(p==parent for p,_ in containers):
                        containers.append((parent,slot_value(g['event'],parent)))
        for path,value in containers:
            ref = event_ref + ":" + path
            fields[ref] = {"field_ref": ref, "slot_path": path, "normalized_value": deepcopy(value),
                           "origin": "aggregate_projection", "projection_kind": "list_container",
                           "depends_on": [{"event_ref": event_ref, "field_path": path + "/" + str(i)}
                                          for i in range(len(value))]}
        parts_path = event_ref + ":/parts_hint"
        fields[parts_path] = {"field_ref": parts_path, "slot_path": "/parts_hint",
                              "normalized_value": deepcopy(g["event"]["parts_hint"]),
                              **deepcopy(g["field_provenance"]["/parts_hint"])}
        output_events.append({"event_ref": event_ref, "event": deepcopy(g["event"]),
                              "slot_metadata": metadata, "binding": predicate_binding(g, source),
                              "anchor": {"caption_digest": source["content_digest"],
                                         "core_span": deepcopy(g["trigger_provenance"].get("core_anchor")),
                                         "expression_span": deepcopy(g["trigger_provenance"].get("expression_span")),
                                         "canonical_verb": g["event"]["verb"], "cross_version_identity_guaranteed": False}})
    for target, field in fields.items():
        for dependency in field.get("depends_on", []):
            parent = dependency["event_ref"] + ":" + dependency["field_path"]
            if parent not in fields:
                missing.append({"target": target, "source": parent})
            edges.append({"kind": "list_membership" if field.get("projection_kind") == "list_container"
                          else "local_derivation" if dependency["event_ref"] == target.split(":", 1)[0]
                          else "inherited_field" if field["slot_path"] == "/parts_hint" else "inherited_value",
                          "source": parent, "target": target, "basis": "writer_declared_not_entity_verified"})
    values = list(attributes.values())
    for i, a in enumerate(values):
        for b in values[i+1:]:
            if _overlap(a["caption_span"], b["caption_span"]):
                edges.append({"kind": "shared_text", "source": a["attribute_ref"], "target": b["attribute_ref"],
                              "basis": "overlap_is_not_semantic_equivalence"})
    return {"schema": SCHEMA, "context_ref": source["context_ref"], "source_id": source["source_id"],
            "caption": source["caption"], "runtime": deepcopy(source["runtime"]),
            "events": output_events, "attributes": values, "fields": list(fields.values()), "edges": edges,
            "coverage": {"semantic_graph_complete": False, "actor_and_assertion_scope_modeled": False,
                         "dependency_endpoints_present": not missing, "missing_dependency_endpoints": missing,
                         "unresolved_slot_fields": sum(bool(f.get("unresolved")) for f in fields.values()),
                         "filtered_event_view": source["options"]["allowed_verbs"] is not None},
            "editing_authorized": False,
            **({"predicate_structure": deepcopy(source["predicate_structure"])}
               if "predicate_structure" in source else {})}


def parse_motion_text_events_semantic(raw_line, *, include_trace=False, **options):
    """Parse once to expose legacy events with shared interpretation metadata.

    Pass include_trace=True to retain the context needed by existing editors.
    No new edit renderer or automatic inheritance propagation is enabled.
    """
    from .slot_provenance import parse_motion_text_events_traced
    context = parse_motion_text_events_traced(raw_line, **options)
    result = semantic_contract(context)
    if include_trace:
        result["traced_context"] = context.to_dict()
    return result
