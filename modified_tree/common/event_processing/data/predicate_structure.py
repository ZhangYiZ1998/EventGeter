"""Candidate-stage predicate roles, followed by an opt-in semantic-unit view.

Inputs are actual candidate/owner decisions, not reverse searches for final slot
values. This bounded interpretation is not an assertion or entity parser and
never grants editing permission or infers an unmentioned body's inactivity.
"""
from copy import deepcopy
import re
from .caption_frames import LEGACY_DETERMINERS

SCHEMA = "motion.predicate_structure.v1"
POLICY = "predicate_roles_v1"
DETERMINERS = LEGACY_DETERMINERS
PEOPLE = {"person", "man", "woman", "human", "someone", "somebody", "figure"}
SUBJECTS = PEOPLE | {"he", "she", "they", "i", "we", "you"}
BOUNDARY_WORDS = {"and", "but", "or", "then", "while", "whilst", "before", "after", "as", "if"}
ORIENTATIONS = {"left", "right", "forward", "forwards", "backward", "backwards", "front"}
POSTURE_FORMS = {"standing", "sitting", "seated", "lying", "kneeling", "crouching", "crouched", "squatting"}
CONFIGURATIONS = {"relaxed": "relax"}
ACTION_NOUN_CARRIERS = {"take", "do", "perform", "make", "repeat", "throw", "have"}


def determined_participle(tokens, idx, surface, *, determiners=None):
    """The historical immediate frame, shared without widening its conditions."""
    return (surface.endswith(("ing", "ed")) and idx > 0
            and tokens[idx - 1] in (DETERMINERS if determiners is None else determiners))


class PredicateCollector:
    """Receipt collector used only during a complete caption-NLP parse."""

    def __init__(self):
        self.claims = {}
        self.candidates = []
        self.retained = set()
        self.subjects = {}

    def claim(self, idx, core, role, owner, rule, start=None, end=None, **extra):
        self.claims[idx] = {"trigger_idx": idx, "canonical_core": core,
            "discourse_role": role, "owner_token_index": owner, "rule_id": rule,
            "token_start": idx if start is None else start,
            "token_end": idx if end is None else end, **deepcopy(extra)}

    def source(self, idx, core, receipt):
        self.claim(idx, core, "source_state", receipt["governor"],
                   "actual_transition_source_posture", receipt["start"], receipt["end"],
                   semantic_kind="state", semantic_family="posture", specificity="specified")

    def nominal_attribute(self, idx, core, owner):
        self.claim(idx, core, "action_attribute", owner, "actual_nominal_attribute_owner",
                   semantic_kind="state" if core in {"stand", "sit", "lie", "kneel", "crouch", "squat"}
                   else "action", semantic_family="action_type_attribute", specificity="specified")

    def effector_carrier(self, carrier, owner, body_idx):
        self.claim(carrier, "use", "light_carrier", owner, "actual_use_effector_recovery",
                   carrier, owner - 1, semantic_kind="unresolved", semantic_family="effector_carrier",
                   specificity="core_supplied_by_complement", body_token_index=body_idx,
                   binding_certainty="legacy_writer_reported_not_entity_verified")

    def body_subject(self, owner, receipt):
        self.subjects[owner] = deepcopy(receipt)

    def skipped_subject_attribute(self, idx, core, tokens, surfaces):
        if (idx + 1 < len(tokens) and determined_participle(tokens, idx, surfaces[idx])
                and tokens[idx + 1] in PEOPLE):
            self.claim(idx, core, "subject_attribute", None, "actual_attributive_candidate_filter",
                       semantic_kind="state" if surfaces[idx] in POSTURE_FORMS else "action",
                       semantic_family="subject_description", specificity="specified",
                       subject_token_index=idx + 1)

    def observe(self, candidates, tokens, surfaces, caption, body_parts, manner_words,
                *, word_matches=None, surface_normalizer=str.lower):
        """Interpret before contextual pruning; do not mutate the candidates."""
        self.candidates = [deepcopy(c.__dict__) for c in candidates]
        if len({c["trigger_idx"] for c in self.candidates}) != len(self.candidates):
            raise ValueError("predicate_structure_ambiguous_candidate_anchor")
        self.tokens, self.surfaces, self.caption = list(tokens), list(surfaces), caption
        self.body_parts, self.manner_words = body_parts, manner_words
        matches = list(word_matches) if word_matches is not None else list(re.finditer(r"[A-Za-z0-9\-']+", caption))
        self.matches = matches if len(matches) == len(tokens) and all(
            surface_normalizer(m.group()) == s for m, s in zip(matches, surfaces)) else []
        if not self.matches:
            return
        for c in self.candidates:
            i, lo, hi = c["trigger_idx"], c["trigger_span_start"], c["trigger_span_end"]
            if i not in self.claims:
                self.claim(i, c["canonical_verb"], "independent", None, "actual_trigger_candidate",
                           lo, hi)
        ordered = sorted(self.candidates, key=lambda c: c["trigger_idx"])
        for c in ordered:
            i = c["trigger_idx"]
            if (determined_participle(tokens, i, surfaces[i]) and i + 1 < len(tokens)
                    and tokens[i + 1] in PEOPLE):
                self.claim(i, c["canonical_verb"], "subject_attribute", None,
                           "determined_subject_participle", semantic_kind="state" if surfaces[i] in POSTURE_FORMS
                           else "action", semantic_family="subject_description", specificity="specified",
                           subject_token_index=i + 1)
            if c["canonical_verb"] == "face":
                previous = next((p for p in reversed(ordered) if p["trigger_idx"] < i), None)
                if (previous and previous["canonical_verb"] == "turn"
                        and tokens[previous["trigger_span_end"] + 1:i] == ["to"]
                        and i + 1 < len(tokens) and tokens[i + 1] in ORIENTATIONS
                        and not self._punct(previous["trigger_span_end"], i + 1)):
                    self.claim(i, "face", "result_state", previous["trigger_idx"],
                               "turn_to_orientation_result", i, i + 1, semantic_kind="state",
                               semantic_family="orientation", specificity="specified")
                    self.claims[previous["trigger_idx"]].update(semantic_kind="transition",
                        semantic_family="orientation_transition", specificity="specified")
            if surfaces[i] in CONFIGURATIONS:
                previous = next((p for p in reversed(ordered) if p["trigger_idx"] < i), None)
                if (previous and previous["canonical_verb"] in {"stand", "sit", "lie", "kneel", "crouch", "squat"}
                        and i == previous["trigger_span_end"] + 1 and not self._punct(i - 1, i)):
                    self.claim(i, CONFIGURATIONS[surfaces[i]], "state_attribute", previous["trigger_idx"],
                               "posture_configuration_attribute", semantic_kind="state",
                               semantic_family="configuration", specificity="specified")
        # A subject attribute attaches only through an adjacent same-subject
        # predicate frame, never a nearest-action search across other clauses.
        for claim in self.claims.values():
            if claim["discourse_role"] != "subject_attribute":
                continue
            subject = claim["subject_token_index"]
            next_c = next((c for c in ordered if c["trigger_span_start"] > subject), None)
            if next_c is None:
                continue
            anchor = next_c["trigger_span_start"]
            gap = tokens[subject + 1:anchor]
            if (anchor - subject <= 4 and all(t in {"am", "is", "are", "was", "were"} | manner_words for t in gap)
                    and not self._punct(claim["trigger_idx"], anchor)):
                claim["owner_token_index"] = next_c["trigger_idx"]
                claim["rule_id"] += ":adjacent_subject_predicate"

    def _punct(self, lo, hi):
        return bool(re.search(r"[,.!?;:]", self.caption[self.matches[lo].end():self.matches[hi].start()]))

    def finish_candidates(self, retained):
        self.retained = {(c.trigger_idx, c.canonical_verb) for c in retained}

    def _classify(self, claim, candidate):
        core, i = claim["canonical_core"], claim["trigger_idx"]
        kind, family, specificity = "unresolved", "unmodeled", "unresolved"
        alternatives = []
        expression = self.tokens[candidate["trigger_span_start"]:candidate["trigger_span_end"] + 1] if candidate else []
        carrier = self.claims.get(candidate["trigger_span_start"], {}) if candidate else {}
        if candidate and candidate["extra_slots"].get("static_configuration"):
            kind, family, specificity = "state", "body_configuration", "specified"
        elif (candidate and expression[-1:] in [["exercise"], ["exercises"]]
                and carrier.get("canonical_core") in {"do", "perform", "repeat"}
                and carrier.get("discourse_role") == "light_carrier"):
            kind, family, specificity = "action", "named_exercise", "specified"
            alternatives = ["exercise_execution_may_include_held_postures"]
        elif core in {"stand_up", "get_up", "rise"} or (core == "sit" and "down" in expression):
            kind, family, specificity = "transition", "posture_transition", "specified"
            if core == "rise" and i in self.subjects:
                family = "body_part_elevation_change"
        elif core == "stand" or self.surfaces[i] in POSTURE_FORMS:
            kind, family, specificity = "state", "posture", "specified"
            if self.surfaces[i] not in POSTURE_FORMS:
                alternatives = ["posture_entry_not_disambiguated"]
        elif core == "face":
            kind, family, specificity = "state", "orientation", "specified"
        elif core == "hold":
            # Hold out/off/back are not automatically persistent object holding.
            nxt = self.tokens[i + 1:i + 2]
            if nxt and nxt[0] not in {"out", "off", "back", "up", "on"}:
                kind, family, specificity = "state", "holding", "specified"
            else:
                family = "holding_or_motion"
        elif core in {"come", "go"}:
            kind, family, specificity = "action", "generic_displacement", "underspecified"
        elif core in {"move", "use", "do", "exercise"}:
            kind, family, specificity = "action", "generic_activity", "underspecified"
        elif core in {"sit", "lie", "kneel", "crouch", "squat"}:
            family, specificity = "posture_or_transition", "partially_specified"
            alternatives = ["state", "transition"]
        elif candidate:
            kind, family, specificity = "action", "legacy_action_candidate", "not_assessed"
        return {"semantic_kind": claim.get("semantic_kind", kind),
                "semantic_family": claim.get("semantic_family", family),
                "specificity": claim.get("specificity", specificity), "alternatives": alternatives}

    def export(self, tokens, grounded, context_ref):
        """Use aligned tokens and actual emitted Events for final references."""
        from .slot_provenance_types import digest
        cands = {c["trigger_idx"]: c for c in self.candidates}
        emitted = {g.event["trigger_idx"]: g for g in grounded}
        aligned = bool(tokens) and len(tokens) == len(getattr(self, "tokens", [])) and bool(getattr(self, "matches", []))
        predicates = []
        for i, claim in sorted(self.claims.items()):
            c = cands.get(i)
            p = deepcopy(claim)
            lo, hi = p.pop("token_start"), p.pop("token_end")
            span = [tokens[lo]["caption_span"][0], tokens[hi]["caption_span"][1]] if aligned else None
            p.update(self._classify(p, c))
            p.update(predicate_ref=digest([context_ref, POLICY, i, p["canonical_core"], p["discourse_role"]]),
                     expression_span=span, source_text=self.caption[span[0]:span[1]] if span else None,
                     token_span=[lo, hi], stage="candidate_interpretation_before_contextual_pruning",
                     legacy_event_ref=emitted[i].event_ref if i in emitted else None,
                     legacy_emission="emitted" if i in emitted else "candidate_pruned" if c else "attached_or_filtered_expression",
                     candidate_retained=(i, c["canonical_verb"]) in self.retained if c else None,
                     role_basis="bounded_frame_receipt" if p["discourse_role"] != "independent"
                     else "legacy_candidate_without_resolved_attachment",
                     assertion_scope="unmodeled", actor_ref=None, editing_authorized=False,
                     qualification="bounded_frame_not_semantic_gold" if aligned else "unaligned",
                     arguments=self._arguments(i, c, tokens) if aligned and c and
                     p["discourse_role"] in {"independent", "result_state"} else [])
            roles = {a["role"] for a in p["arguments"]}
            if p["discourse_role"] == "independent" and p["canonical_core"] == "move":
                if roles & {"body_object", "body_subject"}:
                    p.update(semantic_family="body_part_motion", specificity="partially_specified")
                elif "object_candidate" in roles:
                    p["semantic_family"] = "object_motion_candidate"
                elif "direction_expression" in roles:
                    p["semantic_family"] = "generic_displacement"
            predicates.append(p)
        # Owners come from exact token receipts or bounded expression containment,
        # not matching final verbs/slots by value.
        by_index = {p["trigger_idx"]: p for p in predicates}
        for p in predicates:
            idx = p["owner_token_index"]
            owner = by_index.get(idx) if idx is not None else None
            if owner is None and idx is not None:
                matching = [q for q in predicates if q["discourse_role"] == "independent"
                            and q["token_span"][0] <= idx <= q["token_span"][1]]
                owner = matching[0] if len(matching) == 1 else None
            p["owner_predicate_ref"] = owner["predicate_ref"] if owner and owner is not p else None
            p["attachment_status"] = "not_applicable" if p["discourse_role"] == "independent" else (
                "bounded_owner" if p["owner_predicate_ref"] else "unresolved_owner")
        return {"schema": SCHEMA, "policy": POLICY, "predicates": predicates,
                "coverage": {"complete": False, "actor_and_assertion_scope_modeled": False,
                             "filtered_inventory": False, "alignment_status": "aligned" if aligned else "unaligned"},
                "editing_authorized": False}

    def _arguments(self, i, candidate, tokens):
        """Only bounded direct expressions; anatomy in later with-PP is not object."""
        start = candidate["trigger_span_end"] + 1
        later = [c["trigger_span_start"] for c in self.candidates if c["trigger_span_start"] >= start]
        end = min(min(later, default=len(tokens)), start + 7)
        args, direct = [], []
        for j in range(start, end):
            direction_coordination = (self.tokens[j] == "and" and j > start and j + 1 < end
                and self.tokens[j - 1] in ORIENTATIONS | {"up", "down", "back"}
                and self.tokens[j + 1] in ORIENTATIONS | {"up", "down", "back"})
            if (self.tokens[j] in BOUNDARY_WORDS and not direction_coordination or self._punct(max(start - 1, 0), j)
                    or self.tokens[j] in {"with", "to", "from", "on", "in", "at", "for", "by", "of"}):
                break
            direct.append(j)
        anatomy = [j for j in direct if self.tokens[j] in self.body_parts]
        if anatomy:
            anatomy_expression = list(anatomy)
            for j in anatomy:
                if j - 1 in direct and self.tokens[j - 1] in {"left", "right", "both"}:
                    anatomy_expression.append(j - 1)
            args.append(("body_object", sorted(anatomy_expression), "bounded_direct_anatomy_expression"))
        elif direct and self.tokens[direct[0]] not in ORIENTATIONS | {"up", "down", "back", "around", "together"}:
            # Unknown noun/pronoun identity is not an ontology assertion.
            content = [j for j in direct if self.tokens[j] not in DETERMINERS | self.manner_words]
            if content:
                args.append(("object_candidate", content, "surface_object_type_unverified"))
        directions = [j for j in direct if self.tokens[j] in ORIENTATIONS | {"up", "down", "back"}
                      and not (self.tokens[j] in {"left", "right"} and any(
                          b > j and b - j <= 2 and all(self.tokens[k] in {"upper", "lower"} for k in range(j + 1, b))
                          for b in anatomy))]
        if directions:
            args.append(("orientation" if candidate["canonical_verb"] == "face" else "direction_expression",
                         directions, "surface_direction_not_full_role_proof"))
        if i in self.subjects:
            args.append(("body_subject", [self.subjects[i]["body_idx"]], "actual_body_subject_recovery"))
        if (candidate["extra_slots"].get("static_configuration")
                and self.tokens[candidate["trigger_span_start"]] in self.body_parts):
            args.append(("configured_body", [candidate["trigger_span_start"]], "actual_static_configuration_seed"))
        result = []
        for role, indices, basis in args:
            span = [tokens[min(indices)]["caption_span"][0], tokens[max(indices)]["caption_span"][1]]
            result.append({"role": role, "token_indices": indices, "caption_span": span,
                           "source_text": self.caption[span[0]:span[1]], "basis": basis})
        return result


def predicate_unit_view(context, *, include_trace=False):
    """Project a recorded inventory without changing any legacy Event fields."""
    from .slot_provenance_types import digest
    from .semantic_contract import semantic_contract
    data = context.to_dict() if hasattr(context, "to_dict") else deepcopy(context)
    if not isinstance(data, dict) or data.get("schema") != "motion.slot_provenance.v1":
        raise ValueError("invalid_context_schema")
    source = data["source_context"]
    structure = source.get("predicate_structure")
    if structure is None:
        raise ValueError("predicate_inventory_not_recorded")
    if structure.get("schema") != SCHEMA or structure.get("policy") != POLICY:
        raise ValueError("unsupported_predicate_structure")
    predicates = deepcopy(structure["predicates"])
    by_ref = {p["predicate_ref"]: p for p in predicates}
    units, unresolved = [], []
    for p in predicates:
        if p["discourse_role"] == "independent" and p["legacy_event_ref"] is not None:
            g = next(g for g in data["grounded_events"] if g["event_ref"] == p["legacy_event_ref"])
            units.append({"unit_ref": digest([source["context_ref"], POLICY, p["predicate_ref"]]),
                          "predicate_ref": p["predicate_ref"], "semantic_kind": p["semantic_kind"],
                          "canonical_core": p["canonical_core"], "legacy_event_ref": p["legacy_event_ref"],
                          "local_caption_span": deepcopy(g["raw_local_caption_span"]),
                          "raw_local_text": g["raw_local_text"], "attached_predicate_refs": [],
                          "slot_projection": "legacy_reference_not_rebound", "editing_authorized": False})
    roots = {u["predicate_ref"]: u for u in units}
    for p in predicates:
        if p["discourse_role"] == "independent":
            continue
        owner, visited = p["owner_predicate_ref"], {p["predicate_ref"]}
        while owner in by_ref and owner not in roots and owner not in visited:
            visited.add(owner)
            owner = by_ref[owner]["owner_predicate_ref"]
        if owner in roots:
            roots[owner]["attached_predicate_refs"].append(p["predicate_ref"])
        else:
            unresolved.append(p["predicate_ref"])
    legacy = semantic_contract(context)
    legacy.pop("predicate_structure", None)
    return {"schema": "motion.predicate_units.v1", "policy": POLICY, "caption": source["caption"],
            "context_ref": source["context_ref"], "predicate_structure": deepcopy(structure), "units": units,
            "action_unit_refs": [u["unit_ref"] for u in units if u["semantic_kind"] in {"action", "transition"}],
            "state_unit_refs": [u["unit_ref"] for u in units if u["semantic_kind"] == "state"],
            "unresolved_unit_refs": [u["unit_ref"] for u in units if u["semantic_kind"] == "unresolved"],
            "unresolved_attachment_refs": unresolved, "legacy_contract": legacy,
            "coverage": {**deepcopy(structure["coverage"]), "semantic_graph_complete": False,
                         "new_unit_slot_binding_complete": False,
                         "new_unit_temporal_relations_complete": False}, "editing_authorized": False,
            **({"traced_context": deepcopy(data)} if include_trace else {})}


def parse_motion_text_units(raw_line, *, source_id=None, file_id=None, line_idx=None, include_trace=False):
    """Parse once with the full caption profile; old Events remain available."""
    from .slot_provenance import parse_motion_text_events_traced
    context = parse_motion_text_events_traced(raw_line, source_id=source_id, file_id=file_id,
        line_idx=line_idx, open_vocab=True, use_caption_nlp=True, include_predicates=True)
    return predicate_unit_view(context, include_trace=include_trace)
