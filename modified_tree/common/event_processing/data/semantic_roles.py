"""Shared interpretation of actual writer claims, not a second text parser.

Kinds describe recorded roles, not editing permission or observed motion.
Predicate qualification deliberately retains the old bounded editor conditions.
"""
import re

_BOUNDARY = re.compile(r"[,.;!?]|\b(?:while|whilst|as|then|and|but|before|after)\b", re.I)
_UNVERIFIED = re.compile(r"\b(?:not|never|without|no|if|unless|may|might|could|would|should|can|will|must|whether|asks?|asked|tells?|told|says?|said|mentions?|words?|sign)\b", re.I)

DIRECTION_VALUES = {"forward": "forward", "forwards": "forward", "back": "backward",
                    "backward": "backward", "backwards": "backward", "up": "up", "down": "down",
                    "left": "left", "right": "right", "front": "front",
                    "clockwise": "clockwise", "counterclockwise": "counterclockwise"}


def owned_manner_sources(target, source):
    """Authenticate already-written independent manner receipts, not raw words.

    This is only a corridor input. It neither extracts new facts nor grants an
    edit. Extent expressions and sources shared with another semantic role are
    deliberately not neutral to direction. Caller authenticates the context.
    """
    from .manner_expressions import FAMILIES
    extent = set().union(*FAMILIES['extent'])
    tokens, caption = source['tokens'], source['caption']
    claims = {op['operation_id']: op for op in target.history if op.get('operation') == 'recognize'}
    result = []
    core = target.trigger_provenance['expression_span']
    for path, p in target.slot_provenance.items():
        if (not re.fullmatch(r'/slots/manner/\d+', path) or p['origin'] != 'explicit'
                or p['grounding_status'] != 'located' or p['depends_on'] or len(p['evidence']) != 1):
            continue
        e = p['evidence'][0]
        op = claims.get(e['source_ref'])
        semantics = e.get('semantics', {})
        indices, span = e['token_indices'], e['caption_span']
        if (not op or op.get('key') != 'manner' or op.get('indices') != indices or op.get('semantics') != semantics
                or e.get('rule_id') != op.get('rule_id') or not e.get('rule_id', '').startswith('role_bound_')
                or semantics.get('kind') != 'manner' or e.get('role') != semantics.get('role')
                or e.get('role') not in {'motion_manner', 'qualified_manner', 'manner_expression'}
                or op.get('value') != p['normalized_value'] or e['local_span'] is None
                or not indices or indices != list(range(indices[0], indices[-1] + 1))
                or span != [tokens[indices[0]]['caption_span'][0], tokens[indices[-1]]['caption_span'][1]]
                or caption[span[0]:span[1]] != e['source_text']
                or max(span[0], core[0]) < min(span[1], core[1])
                or extent.intersection(re.findall(r'[a-z]+', str(p['normalized_value']).lower()))):
            continue
        if any(not re.fullmatch(r'\s+', caption[tokens[i]['caption_span'][1]:tokens[i+1]['caption_span'][0]])
               for i in indices[:-1]):
            continue
        overlap = lambda other: max(span[0], other[0]) < min(span[1], other[1])
        if any(overlap(v['caption_span']) for other, q in target.slot_provenance.items()
               if not re.fullmatch(r'/slots/manner/\d+', other) for v in q['evidence']):
            continue
        result.append({'slot_path': path, 'source_ref': e['source_ref'], 'caption_span': list(span),
                       'token_indices': list(indices), 'source_text': e['source_text']})
    return result


def _modifier_corridors(modifiers, caption):
    """Only an explicit and between two owned manners joins their corridor."""
    merged = []
    for a, b in sorted(m['caption_span'] for m in modifiers):
        if merged and re.fullmatch(r'\s+and\s+', caption[merged[-1][1]:a], re.I):
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return merged


def _without_owned_manners(caption, start, end, modifiers):
    cursor, pieces = start, []
    for a, b in _modifier_corridors(modifiers, caption):
        if start <= a < b <= end:
            pieces.append(caption[cursor:a]); cursor = b
    pieces.append(caption[cursor:end])
    return re.sub(r'\s+', ' ', ''.join(pieces)).strip().lower()


def lateral_direction_attachment(target, source, evidence, *, next_expression_start=None, neutral_modifiers=()):
    """Bounded whole-person LR receipt for the opt-in v2 transaction only.

    The writer supplies the role; this gate certifies a closed syntactic frame,
    not motion truth or general actor/coreference resolution. No extraction is
    done here and existing direction_attachment/default behavior is unchanged.
    """
    from . import motion_event_parser as parser
    from .extraction_roles import LOCOMOTION
    event, trigger = target.event, target.trigger_provenance
    tokens, caption = source['tokens'], source['caption']
    from .body_grounding import _ACTORS
    if len(list(_ACTORS.finditer(caption))) > 1:
        return {'qualification': 'unverified', 'reason_code': 'unverified_actor_scope'}
    verb = event['verb']
    orient = {'turn', 'pivot', 'spin', 'rotate'}
    whole = LOCOMOTION | orient | {'stumble', 'sidestep', 'shuffle', 'pace'}
    if verb not in whole:
        return {'qualification': 'unverified', 'reason_code': 'whole_motion_not_certified'}
    index = evidence['token_indices'][0]
    core_start, core_end = trigger['expression_span']
    a, b = evidence['caption_span']
    # Body subjects/objects before the direction are not whole-person motion.
    # A later explicit with-configuration does not by itself change the actor.
    begin = event['local_start']
    if event['slots'].get('body_parts') or any(t['lemma'] in parser.BODY_PART_CANONICAL for t in tokens[begin:index]):
        return {'qualification': 'unverified', 'reason_code': 'non_whole_body_direction'}
    if evidence.get('rule_id') != 'role_bound_motion_direction' or evidence.get('role') != 'motion_direction':
        return {'qualification': 'unverified', 'reason_code': 'unverified_direction_role'}
    # The local window can end before an elliptical "then right". Inspect the
    # raw gap up to the next ACTUAL predicate too; do not trust window trimming
    # as proof that a second direction does not exist.
    gap_end = next_expression_start if next_expression_start is not None else len(caption)
    raw_window = re.split(r'[.;!?]', caption[target.raw_local_caption_span[0]:gap_end], maxsplit=1)[0]
    if len(re.findall(r'\b(?:left|right)\b', raw_window, re.I)) != 1:
        return {'qualification': 'unverified', 'reason_code': 'multiple_direction_occurrences'}
    gap_tail = caption[b:gap_end]
    if re.match(r'\s*(?:and|then|or)\s+(?:forward|backward|forwards|backwards|up|down|back|clockwise|counterclockwise)\b', gap_tail, re.I):
        return {'qualification': 'unverified', 'reason_code': 'unresolved_elliptical_direction'}
    frame = None
    if core_start <= a < b <= core_end:
        # Existing nominal writer receipt, e.g. makes a left turn. Never core.
        core_indices = trigger['core_token_indices']
        if (verb == 'turn' and index not in core_indices and index + 1 == event['trigger_idx']
                and tokens[event['trigger_idx']]['lemma'] == 'turn'):
            frame = 'owned_nominal_direction'
    elif a >= core_end:
        prefix = _without_owned_manners(caption, core_end, a, neutral_modifiers)
        neutral = r'(?:around\s+)?'
        angle = r'(?:\d+(?:\.\d+)?\s+degrees?\s+)?' if verb in orient else ''
        pp = r'(?:to|toward|towards)\s+(?:(?:a|an|the|his|her|their|its)\s+)?'
        if prefix == '':
            frame = 'direct_whole_direction'
        elif re.fullmatch(neutral + angle + pp, prefix + ' '):
            frame = 'closed_whole_direction_pp'
    if frame is None:
        return {'qualification': 'unverified', 'reason_code': 'unverified_direction_attachment'}
    # A following nominal head/of-complement is location/argument, not an
    # independently editable path adverb. Unknown tails abstain as well.
    end = target.raw_local_caption_span[1]
    tail = _without_owned_manners(caption, b, end, neutral_modifiers)
    if frame == 'owned_nominal_direction':
        tail = _without_owned_manners(caption, core_end, end, neutral_modifiers)
    repeat = bool(re.match(r'^again\b', tail))
    tail = re.sub(r'^again\b\s*', '', tail)
    first = re.match(r'[a-z]+', tail)
    allowed_tail = {'and', 'then', 'while', 'whilst', 'with', 'continues', 'continue', 'diagonally'}
    if first and first.group() not in allowed_tail:
        return {'qualification': 'unverified', 'reason_code': 'unverified_direction_complement'}
    return {'qualification': 'qualified', 'frame': frame,
            'reason_code': 'bounded_whole_direction_frame', 'full_role_binding_proved': False,
            'neutral_modifier_sources': list(neutral_modifiers), 'repeat_particle': 'again' if repeat else None}


def unsupported_support_side_context(slots, *, part=None):
    """Shared existing on+lower-body exclusion, not a stance classifier."""
    return slots.get('target_relation') == 'on' and (
        slots.get('target') if part is None else part) in {'foot', 'leg', 'knee', 'ankle'}


def assertion_frame_guard(caption, start, end):
    """Shared legacy scope exclusions, not a complete assertion classifier.

    Migrated unchanged from body_grounding; True only means these bounded
    negation/condition/mention/quote checks found no exclusion.
    """
    prefix = caption[:start]
    bounds = list(_BOUNDARY.finditer(prefix))
    clause_prefix = prefix[bounds[-1].end():] if bounds else prefix
    if _UNVERIFIED.search(clause_prefix):
        return False
    sentence_prefix = re.split(r"[.;!?]", prefix)[-1]
    if re.search(r"\b(?:if|unless|whether)\b", sentence_prefix, re.I):
        return False
    tail = re.split(r"[.;!?]|\b(?:while|whilst|as|then|and|but|before|after)\b", caption[end:], maxsplit=1, flags=re.I)[0]
    if re.search(r"\b(?:if|unless|whether)\b", tail, re.I):
        return False
    if prefix.count('"') % 2:
        return False
    if re.search(r"(?:^|\s)'[^']*$", prefix):
        return False
    return True


def recognition_semantics(key, value, rule, role=None):
    """Interpret a known writer recognition, never guess from a final slot value."""
    owned_role = role
    kind, role, normalized = "unmodeled", "unmodeled", value
    if rule.startswith("role_bound_"):
        role = owned_role or "unresolved"
        if key == "direction" and role == "motion_direction":
            kind = "rotation_direction" if value in {"clockwise", "counterclockwise"} else "path_direction"
        elif key in {"source_state", "result_state", "manner_state"}:
            kind = "configuration_state"
        elif key in {"target_relation", "target", "target_role"}:
            kind = "spatial_relation"
        elif key == "path_relation":
            kind = "path_relation"
        elif key == "side" and role in {"effector", "support"}:
            kind = "body_laterality"
        elif key == "target_side":
            kind = "target_body_laterality"
        elif key == "body_parts":
            kind = "body_part_name"
        elif key == "style":
            kind = "action_type"
        elif key == "manner":
            kind = "manner"
        elif key == "repeat_count":
            kind = "repetition_count"
    elif rule == "side_anatomy":
        kind, role = "body_laterality", "effector"
    elif rule == "target_side_anatomy":
        kind, role = "target_body_laterality", "target"
    elif rule in {"side_unqualified", "side_both"}:
        kind, role = "unresolved_lateral", "unresolved"
    elif key == "direction" and rule.startswith("direction_"):
        normalized = DIRECTION_VALUES.get(value, value)
        kind = "rotation_direction" if normalized in {"clockwise", "counterclockwise"} else "path_direction"
        role = "motion_direction"
    elif rule == "manner_word":
        if value in DIRECTION_VALUES:
            normalized = DIRECTION_VALUES[value]
            kind = "rotation_direction" if normalized in {"clockwise", "counterclockwise"} else "path_direction"
            role = "motion_direction"
        else:
            kind, role = "manner", "motion_manner"
    elif key == "body_parts":
        kind, role = "body_part_name", "writer_body_argument"
    elif rule == "count_times":
        kind, role = "repetition_count", "repetition"
    return {"kind": kind, "role": role, "semantic_value": normalized,
            "classification_basis": "bounded_expression_role" if rule.startswith("role_bound_")
            else "registered_writer_rule" if kind != "unmodeled" else "unmodeled_writer_rule"}


def predicate_binding(target, source, *, ignored_modifier_indices=()):
    """Return the former editor predicate gate as a reusable diagnostic contract.

    Qualified means admitted by this legacy frame heuristic, NOT proven actor,
    polarity, assertion scope or natural-language correctness.
    """
    from . import motion_event_parser as parser
    tokens = source["tokens"]
    event = target.event if hasattr(target, "event") else target["event"]
    trigger = target.trigger_provenance if hasattr(target, "trigger_provenance") else target["trigger_provenance"]
    base = {"qualification": "unverified", "frame": "unresolved", "actor_ref": None,
            "assertion_scope": "unmodeled", "scope_basis": "not_an_assertion_classifier",
            "reason_code": "unverified_predicate_binding"}
    if not tokens or not trigger.get("expression_span"):
        return base
    idx = event["trigger_idx"]
    if not 0 <= idx < len(tokens):
        return base
    surface = [t["raw"].lower() for t in tokens]
    lemma = [t["lemma"] for t in tokens]
    start = next((i for i, t in enumerate(tokens)
                  if t["caption_span"][0] == trigger["expression_span"][0]), idx)
    people = parser.PEOPLE_WORDS | {"he", "she", "they", "i", "we", "you"}

    def predicate(i):
        if i == 0:
            return surface[i].endswith(("s", "ing", "ed"))
        left = i - 1
        while left in ignored_modifier_indices:
            left -= 1
        if left >= 0 and lemma[left] in parser.MANNER_WORDS:
            left -= 1
        if left >= 0 and lemma[left] in people | parser.AUX_WORDS:
            return True
        gap = source["caption"][tokens[i-1]["caption_span"][1]:tokens[i]["caption_span"][0]]
        if surface[i].endswith("ing") and ("," in gap or lemma[i-1] in {"while", "whilst", "and"}):
            return True
        return lemma[i-1] in {"and", "then"} and surface[i].endswith(("s", "ing", "ed"))

    carrier = None
    if predicate(start):
        frame, anchor = "predicate_frame", start
    else:
        carrier = parser._nominal_light_carrier_idx(lemma, surface, start)
        if carrier is None:
            owners = parser._nominal_action_modifier_owners(lemma, surface, source["caption"])
            if idx in owners:
                carrier = parser._nominal_light_carrier_idx(lemma, surface, owners[idx])
        if carrier is None or not predicate(carrier):
            return base
        frame, anchor = "nominal_carrier_frame", carrier
    return dict(base, qualification="qualified", frame=frame,
                reason_code="owned_modifier_frame_qualified" if ignored_modifier_indices else "legacy_frame_qualified",
                qualification_anchor=tokens[anchor]["caption_span"], carrier_token_index=carrier)


def direction_attachment(target, source, span):
    """Recognize a bounded post-predicate adverb frame, not arbitrary direction.

    The first transaction profile excludes preceding adjunct/prepositional
    attachment and following noun/goal complements. It intentionally misses
    legitimate wider frames instead of certifying labels or companion poses.
    """
    from . import motion_event_parser as parser
    trigger = target.trigger_provenance if hasattr(target, "trigger_provenance") else target["trigger_provenance"]
    expression = trigger.get("expression_span")
    result = {"qualification": "unverified", "frame": "unmodeled_direction_attachment",
              "reason_code": "unverified_direction_attachment", "full_role_binding_proved": False}
    if span is None or expression is None or span[0] < expression[1]:
        return result
    tokens = source["tokens"]
    indices = [i for i, t in enumerate(tokens) if t["caption_span"] == span]
    if len(indices) != 1:
        return result
    between = [t["lemma"] for t in tokens if expression[1] <= t["caption_span"][0] < span[0]]
    if any(t in {"with", "whose", "which", "of", "for", "from", "at", "on", "near", "to",
                 "toward", "towards", "into", "onto", "in", "as", "if", "than"} for t in between):
        return result
    if re.search(r"[,.;!?]", source["caption"][expression[1]:span[0]]):
        return result
    i = indices[0]
    if i + 1 < len(tokens):
        following = tokens[i+1]
        gap = source["caption"][span[1]:following["caption_span"][0]]
        if not re.search(r"[,.;!?]", gap) and following["lemma"] not in (
                parser.MANNER_WORDS | {"and", "but", "while", "whilst", "then", "before", "after"}):
            return result
    return dict(result, qualification="qualified", frame="direct_direction_adverb",
                reason_code="bounded_direction_attachment")
