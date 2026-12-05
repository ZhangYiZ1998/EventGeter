"""Optional raw-text provenance wrapping the unchanged MotionEvent schema."""
from copy import deepcopy
from pathlib import Path
import hashlib
import platform
import re

from . import motion_event_parser as parser
from .slot_provenance_types import (GroundedEvent, TracedParseResult, TOKEN_PATTERN,
                                    TraceCollector, digest, unresolved_slots, unresolved_slot)


def _ground_slots(event, frame, tokens, local_span):
    result = unresolved_slots(event)
    exact=frame.get("slot_records",{})
    if exact:
        from .compact_slots import slot_value
        for path,record in exact.items():
            value=slot_value(event,path)
            if type(value) is not type(record['value']) or value!=record['value']:
                raise ValueError('compact_provenance_value_mismatch')
            result[path]=unresolved_slot(path,value)
    for path, entry in result.items():
        key = path.split("/")[2]
        record = exact.get(path,frame["records"].get(key))
        if record is None:
            continue
        item = entry["normalized_value"]
        matches = record["matches"]
        if path not in exact and isinstance(record["value"], list):
            if key == "manner":
                idx = int(path.rsplit("/",1)[1])
                matches = matches[idx:idx+1]
            else:
                matches = [m for m in matches if type(m["value"]) is type(item) and m["value"] == item]
        evidence = []
        for match in matches:
            indices = match["indices"]
            if not indices or not tokens or any(i < 0 or i >= len(tokens) for i in indices):
                continue
            a, b = tokens[min(indices)]["caption_span"][0], tokens[max(indices)]["caption_span"][1]
            local = ([a-local_span[0], b-local_span[0]]
                     if local_span and local_span[0] <= a <= b <= local_span[1] else None)
            evidence.append({"caption_span": [a,b], "local_span": local,
                             "token_indices": indices, "rule_id": match["rule_id"],
                             "role": match.get("role"), "source_ref": match["operation_id"],
                             "semantics": deepcopy(match["semantics"])})
            if "body_head_index" in match:
                evidence[-1]["body_head_index"] = match["body_head_index"]
            if "component" in match:
                evidence[-1]["component"] = match["component"]
        origin = record["origin"]
        if key == "side" and item == "both" and matches and not any(m["value"] == "both" for m in matches):
            origin = "derived"
        entry.update(origin=origin, evidence=evidence, depends_on=record["depends_on"],
                     rule_id=record["rule_id"],
                     grounding_status=("located" if evidence else "derived_chain" if origin in {"derived","inherited"}
                                       else "unaligned" if matches and not tokens else "unresolved"),
                     reason_code="no_supported_renderer")
        editable_rule = (key == "side" and len(evidence) == 1 and len(matches) == 1
                         and matches[0]["rule_id"] == "side_anatomy" and item in {"left","right"}
                         or key == "target_side" and len(evidence) == 1
                         and record["rule_id"] == "target_side_selected"
                         or key == "repeat_count" and len(evidence) == 1 and record["rule_id"] == "count_times")
        if editable_rule and origin == "explicit" and evidence[0]["local_span"] is not None:
            entry.update(edit_spans=[evidence[0]["caption_span"]], capability="candidate",
                         reason_code="request_guards_required")
        all_recognized = frame["recognitions"].get(key, [])
        entry["expression_shape"] = "atomic" if len(all_recognized) <= 1 else "multiple_mentions"
        if frame.get('unified_manner') and key=='manner':
            entry['expression_shape']='atomic' if len(matches)==1 else 'multiple_mentions'
        if "composition_kind" in record:
            heads={m.get('body_head_index') for m in matches}-{None}
            entry.update(composition_kind=record['composition_kind'],components=deepcopy(record['components']),
                expression_shape='multiple_mentions' if len(heads)>1 else 'composed',
                capability='blocked',edit_spans=[],reason_code='compact_renderer_not_enabled')
    if 'slot_records' in frame:
        for entry in result.values():
            entry.update(capability='blocked',edit_spans=[],reason_code='compact_renderer_not_enabled')
            from .compact_slots import side_edit_source, SIDE_POLICY, ROLE_SIDE_POLICY
            selected = side_edit_source(entry)
            policy = SIDE_POLICY
            if not selected:
                selected = side_edit_source(entry, policy=ROLE_SIDE_POLICY)
                policy = ROLE_SIDE_POLICY
            if selected:
                entry.update(capability='candidate', edit_policy=policy,
                             edit_spans=[selected['side']['caption_span']],
                             reason_code='compact_side_request_guards_required')
            if entry.get('composition_kind')=='body_part_binding':
                from .compact_slots import side_edit_preflight
                # Do not duplicate coordinates in policy metadata: the shared
                # evidence already owns the one side span and all renderers map it.
                entry['scope_capabilities']={scope:{k:v for k,v in
                    side_edit_preflight(entry,policy=policy,scope=scope).items() if k!='edit_spans'}
                    for scope in ('caption','event_local')}
            if frame.get('unified_manner'):
                from .compact_slots import manner_edit_source,MANNER_POLICY
                selected=manner_edit_source(entry)
                if selected:
                    entry.update(capability='candidate',edit_policy=MANNER_POLICY,
                        edit_spans=[selected['caption_span']],reason_code='manner_request_guards_required')
    return result


def runtime_fingerprint():
    paths = [Path(parser.__file__), Path(__file__), Path(__file__).with_name("slot_provenance_types.py")]
    rewrite = Path(__file__).with_name("slot_rewrite.py")
    if rewrite.exists():
        paths.append(rewrite)
    for name in ("body_grounding.py", "body_action_rewrite.py", "semantic_roles.py", "semantic_contract.py", "semantic_rewrite.py", "predicate_structure.py", "action_concepts.py", "extraction_roles.py", "compact_slots.py", "compact_rewrite.py", "manner_rewrite.py", "manner_expressions.py", "lexical_forms.py", "caption_frames.py"):
        module = Path(__file__).with_name(name)
        if module.exists():
            paths.append(module)
    from common import part_assign
    paths.append(Path(part_assign.__file__))
    from .action_concepts import REGISTRY_PATH
    paths.append(REGISTRY_PATH)
    from .action_concepts import ACTION_NAMES_PATH
    paths.append(ACTION_NAMES_PATH)
    from .lexical_forms import REGISTRY_PATH as LEXICAL_PATH
    paths.append(LEXICAL_PATH)
    paths.append(Path(__file__).resolve().parent.parent/'configs/manner_edit_edges_v1.json')
    return {"python": platform.python_version(),
            "sources": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
            "verb_prior": digest(parser.verb2parts),
            "nltk_version": getattr(parser.nltk, "__version__", None)}


def _alignment(record, caption_nlp):
    matches = list(re.finditer(TOKEN_PATTERN, record.caption))
    if (len(matches) != len(record.lemma_tokens)
            or any(not token for token in record.lemma_tokens)):
        return [], "unaligned"
    tokens = []
    for i, (match, lemma) in enumerate(zip(matches, record.lemma_tokens)):
        surface = parser._normalize_surface_token(match.group())
        if caption_nlp:
            if i >= len(record.tagged_tokens) or record.tagged_tokens[i] != match.group():
                return [], "unaligned"
        elif lemma not in {surface, parser._heuristic_verb_lemma(surface),
                           parser._IRREGULAR_VERB_FORMS.get(surface),
                           parser.BODY_PART_CANONICAL.get(surface)}:
            return [], "unaligned"
        tokens.append({"index": i, "raw": match.group(), "lemma": lemma,
                       "caption_span": [match.start(), match.end()]})
    return tokens, "aligned"


def parse_motion_text_events_traced(raw_line, *, source_id=None, file_id=None, line_idx=None,
                                    allowed_verbs=None, open_vocab=False, use_caption_nlp=False,
                                    include_predicates=False, event_profile="legacy_v1",
                                    generic_body_motion=None):
    """Return a detached context; original parser callers and outputs are unchanged."""
    normalized = parser._normalize_allowed_verbs(allowed_verbs)
    allowed = None if normalized is None else sorted(normalized)
    from .extraction_roles import validate_generic_body_motion
    generic_body_motion = validate_generic_body_motion(generic_body_motion,event_profile)
    if include_predicates and (allowed is not None or not open_vocab or not use_caption_nlp):
        raise ValueError("predicate_structure_requires_full_caption_profile")
    if include_predicates and event_profile != "legacy_v1":
        raise ValueError("predicate_inventory_not_supported_for_macro_profile")
    collector = TraceCollector()
    if include_predicates:
        from .predicate_structure import PredicateCollector
        collector.predicates = PredicateCollector()
    record, events = parser.parse_motion_text_events(
        raw_line, file_id=file_id, line_idx=line_idx, allowed_verbs=allowed,
        open_vocab=open_vocab, use_caption_nlp=use_caption_nlp, event_profile=event_profile,
        generic_body_motion=generic_body_motion, _trace=collector)
    fields = raw_line.rstrip("\n").split("#")
    caption_nlp = bool(record.caption and (use_caption_nlp or len(fields) < 2 or not fields[1].strip()))
    tokens, alignment = _alignment(record, caption_nlp)
    source_ref = source_id if source_id is not None else "ephemeral:" + digest(raw_line)
    options = {"allowed_verbs": allowed, "open_vocab": open_vocab, "use_caption_nlp": use_caption_nlp,
               "file_id": file_id, "line_idx": line_idx}
    if include_predicates:
        options["include_predicates"] = True
    if event_profile != "legacy_v1":
        options["event_profile"] = event_profile
    if generic_body_motion is not None:
        options["generic_body_motion"] = generic_body_motion
    ref = digest([source_ref, raw_line, options])
    raw_caption = fields[0]
    leading = len(raw_caption) - len(raw_caption.lstrip())
    source = {"context_ref": ref, "source_id": source_id, "ephemeral_context": source_id is None,
              "raw_line": raw_line, "caption": record.caption, "content_digest": digest(record.caption),
              "raw_line_digest": digest(raw_line), "caption_raw_line_span": [leading, leading+len(record.caption)],
              "offset_unit": "unicode_code_point", "span_convention": "half_open",
              "tokens": tokens, "alignment_status": alignment, "options": options,
              "input_mode": "actual_caption_nlp" if caption_nlp else "external_tags",
              "runtime": runtime_fingerprint(), "actual_nlp": collector.actual_nlp,
              "trace_stage": "P1b"}
    grounded = []
    for i, obj in enumerate(events):
        event = obj.to_dict()
        event_ref = digest([ref, i, event["trigger_idx"], event["verb"]])
        valid = alignment == "aligned" and 0 <= event["local_start"] <= event["local_end"] < len(tokens)
        span = ([tokens[event["local_start"]]["caption_span"][0],
                 tokens[event["local_end"]]["caption_span"][1]] if valid else None)
        trigger = {}
        if valid:
            anchor = tokens[event["trigger_idx"]]["caption_span"]
            lo = event["local_start"] + event["trigger_local_start"]
            hi = event["local_start"] + event["trigger_local_end"]
            trigger = {"core_anchor": anchor,
                       "expression_span": [tokens[lo]["caption_span"][0], tokens[hi]["caption_span"][1]],
                       "canonical_verb": event["verb"]}
        frame = collector.frames[i]
        if "core_token_indices" in frame and tokens:
            indices = list(frame["core_token_indices"])
            trigger["core_token_indices"] = indices
            trigger["core_components"] = [{"token_index": j, "caption_span": tokens[j]["caption_span"],
                                          "source_text": tokens[j]["raw"]} for j in indices]
        provenance = _ground_slots(event, frame, tokens, span)
        for entry in provenance.values():
            for evidence in entry["evidence"]:
                a,b = evidence["caption_span"]
                evidence["source_text"] = record.caption[a:b]
            entry["value_ref"] = digest([event_ref, entry["slot_path"], entry["normalized_value"]])
            entry["owner_event_ref"] = event_ref
        for path, entry in provenance.items():
            spans = {tuple(e["caption_span"]) for e in entry["evidence"]}
            entry["shared_with"] = [other for other, peer in provenance.items() if other != path
                                    and spans.intersection(tuple(e["caption_span"]) for e in peer["evidence"])]
        field = deepcopy(frame["parts"])
        if field["origin"] == "local_derivation":
            field["depends_on"] = [{"event_index": i, "field_path": "/slots/"+k}
                                  for k in ("side","effector","body_parts","target_side","target","terrain")
                                  if k in event["slots"]]
        for entry in list(provenance.values()) + [field]:
            for dep in entry["depends_on"]:
                idx = dep.get("event_index", i)
                dep["event_ref"] = digest([ref, idx, events[idx].trigger_idx, events[idx].verb])
        grounded.append(GroundedEvent(
            event_ref, deepcopy(event), ref, record.caption[span[0]:span[1]] if span else None,
            span, provenance, trigger, {"/parts_hint": field}, tuple(deepcopy(frame["history"]))))
    if include_predicates:
        source["predicate_structure"] = collector.predicates.export(tokens, grounded, ref)
    return TracedParseResult(source, tuple(grounded))
