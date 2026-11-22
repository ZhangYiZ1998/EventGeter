"""Explicit, bounded body assertions; absence never means inactivity.

This sidecar does not change MotionEvent, body masks, or legacy extraction.
It recognizes supported bodily predicate frames, not arbitrary English states.
"""
from copy import deepcopy
import re

from .slot_provenance_types import digest
from .semantic_roles import assertion_frame_guard as _asserted
from .caption_frames import BODY_ACTOR_NOUNS

SCHEMA = "motion.body_assertions.v1"
ACTIONS = {
    "wave": ("wave", "waves", "waved", "waving"),
    "move": ("move", "moves", "moved", "moving"),
    "shake": ("shake", "shakes", "shook", "shaking"),
    "rotate": ("rotate", "rotates", "rotated", "rotating"),
    "swing": ("swing", "swings", "swung", "swinging"),
}
FORMS = {form: (verb, i) for verb, forms in ACTIONS.items() for i, form in enumerate(forms)}
BODY_KEYS = {s + "_" + p for s in ("left", "right") for p in ("hand", "arm", "foot", "leg")}
_PEOPLE = "|".join(BODY_ACTOR_NOUNS)
_OWNER = rf"(?:(?:a|the)\s+)?(?:{_PEOPLE})['’]s|his|her|their|my|your|our|the"
_BODY = rf"(?:(?P<owner>{_OWNER})\s+)?(?P<side>left|right)\s+(?P<part>hand|arm|foot|leg)"
_DEGREE = r"(?:(?:completely|entirely|perfectly|totally)\s+)?"
_STATIC_VERB = r"remains?|remained|stays?|stayed|(?:is|was|are|were)(?:\s+(?:kept|held))?"
_STATIC_SUBJECT = re.compile(rf"\b{_BODY}\s+(?P<predicate>(?P<verb>{_STATIC_VERB})\s+{_DEGREE}(?P<state>motionless|still))\b", re.I)
_STATIC_OBJECT = re.compile(rf"\b(?P<verb>keeps?|kept|keeping|holds?|held|holding)\s+{_BODY}\s+{_DEGREE}(?P<state>motionless|still)\b", re.I)
_ACTION_WORDS = "|".join(sorted(FORMS, key=len, reverse=True))
_ACTION_SUBJECT = re.compile(rf"\b{_BODY}\s+(?P<predicate>(?:(?P<aux>is|was|are|were)\s+)?(?P<verb>{_ACTION_WORDS}))\b", re.I)
_ACTION_OBJECT = re.compile(rf"\b(?P<verb>{_ACTION_WORDS})\s+{_BODY}\b", re.I)
_MENTIONS = re.compile(rf"\b{_BODY}\b", re.I)
_ACTORS = re.compile(rf"\b(?:(?:a|the)\s+)?(?P<noun>{_PEOPLE})\b", re.I)


def _parts(context):
    if hasattr(context, "source_context"):
        return context.source_context, [e.to_dict() for e in context.grounded_events]
    if isinstance(context, dict) and context.get("schema") == "motion.slot_provenance.v1":
        return context["source_context"], context["grounded_events"]
    raise ValueError("invalid_context_schema")


def _actor(caption, owner, at):
    """Resolve only unambiguous lexical/pronominal owners; no entity guessing."""
    actors = list(_ACTORS.finditer(caption))
    owner = (owner or "").lower().replace("’", "'")
    gender = {"man": "male", "boy": "male", "woman": "female", "girl": "female"}
    if owner.endswith("'s"):
        noun = owner[:-2].split()[-1]
        candidates = [i for i, a in enumerate(actors) if a["noun"].lower() == noun and a.start() <= at]
        return "actor:" + str(candidates[-1]) if candidates else None
    group = {"his": "male", "her": "female", "their": "plural", "my": "self", "your": "addressee", "our": "self_plural"}.get(owner)
    if group in {"male", "female"}:
        candidates = [i for i, a in enumerate(actors) if gender.get(a["noun"].lower()) == group]
        if len(candidates) == 1:
            return "actor:" + str(candidates[0])
        if len(candidates) > 1:
            return None
        if len(actors) == 1 and actors[0]["noun"].lower() not in gender:
            return "actor:0"
        return "implicit:" + group if not actors or all(a["noun"].lower() in gender for a in actors) else None
    if group:
        return "implicit:" + group
    if len(actors) == 1:
        return "actor:0"
    if actors:
        return None
    pronouns = set(re.findall(r"\b(?:his|he|her|she|their|they)\b", caption.lower()))
    groups = ({"male"} if pronouns & {"his", "he"} else set()) | ({"female"} if pronouns & {"her", "she"} else set()) | ({"plural"} if pronouns & {"their", "they"} else set())
    return "implicit:" + next(iter(groups)) if len(groups) == 1 else None


def body_assertions(context):
    """Detached explicit assertions, plus unqualified mentions; no dense mask."""
    source, events = _parts(context)
    caption = source["caption"]
    assertions = []
    for kind, frame, pattern in [("stationary", "subject", _STATIC_SUBJECT),
                                 ("stationary", "object", _STATIC_OBJECT),
                                 ("action", "subject", _ACTION_SUBJECT),
                                 ("action", "object", _ACTION_OBJECT)]:
        for match in pattern.finditer(caption):
            verb_span = list(match.span("verb"))
            bound = [e for e in events if e.get("trigger_provenance", {}).get("core_anchor")
                     and verb_span[0] <= e["trigger_provenance"]["core_anchor"][0]
                     and e["trigger_provenance"]["core_anchor"][1] <= verb_span[1]]
            eligible = _asserted(caption, match.start(), match.end())
            if frame == "subject":
                word = match["verb"].lower()
                if kind == "stationary" and word.split()[0] in {"are", "were", "remain", "stay"}:
                    eligible = False
                if kind == "action" and (FORMS[word][1] == 0 or
                                        match.groupdict().get("aux") and FORMS[word][1] != 3):
                    eligible = False
            if kind == "action" and not bound:
                eligible = False
            body_start = match.start("owner") if match["owner"] else match.start("side")
            body_span = [body_start, match.end("part")]
            predicate_span = list(match.span("predicate")) if frame == "subject" else [match.start(), match.end()]
            assertion = {"assertion_ref": digest([source["context_ref"], kind, frame, list(match.span())]),
                         "context_ref": source["context_ref"], "kind": kind,
                         "value": "stationary" if kind == "stationary" else FORMS[match["verb"].lower()][0],
                         "body_part": match["side"].lower() + "_" + match["part"].lower(),
                         "actor_ref": _actor(caption, match["owner"], match.start()),
                         "owner_text": match["owner"], "frame": frame,
                         "caption_span": list(match.span()), "source_text": match.group(),
                         "body_span": body_span, "body_text": caption[body_span[0]:body_span[1]],
                         "side_span": list(match.span("side")), "predicate_span": predicate_span,
                         "verb_span": verb_span, "verb_text": match["verb"],
                         "aux_text": match.groupdict().get("aux"),
                         "state_span": list(match.span("state")) if kind == "stationary" else None,
                         "event_ref": bound[0]["event_ref"] if len(bound) == 1 else None,
                         "assertion_status": "explicit" if eligible else "unverified"}
            assertions.append(assertion)
    assertions.sort(key=lambda a: (a["caption_span"][0], a["caption_span"][1], a["kind"]))
    mentions = [{"body_part": m["side"].lower() + "_" + m["part"].lower(),
                 "caption_span": list(m.span()), "source_text": m.group()} for m in _MENTIONS.finditer(caption)]
    return {"schema": SCHEMA, "context_ref": source["context_ref"], "offset_unit": "unicode_code_point",
            "assertions": deepcopy(assertions), "mentions": mentions,
            "missing_assertion_semantics": "unknown_not_stationary"}


def get_body_state(context, body_part, *, assertion_ref=None):
    if type(body_part) is not str or body_part not in BODY_KEYS:
        raise ValueError("unsupported_body_part")
    view = body_assertions(context)
    facts = [a for a in view["assertions"] if a["body_part"] == body_part and a["assertion_status"] == "explicit"]
    if assertion_ref is not None:
        if type(assertion_ref) is not str:
            raise ValueError("invalid_assertion_ref")
        facts = [a for a in facts if a["assertion_ref"] == assertion_ref]
    state = ("stationary" if facts[0]["kind"] == "stationary" else "moving") if len(facts) == 1 else "unknown"
    mentioned = any(m["body_part"] == body_part for m in view["mentions"])
    return {"body_part": body_part, "motion_state": state, "assertions": facts, "mentioned": mentioned,
            "scope": "selected_assertion" if assertion_ref is not None else "all_matching_body_mentions",
            "reason_code": "explicit_assertion" if len(facts) == 1 else "multiple_scopes" if facts else
            "assertion_ref_not_in_context" if assertion_ref is not None else
            "unqualified_body_mention" if mentioned else "no_explicit_assertion",
            "context_ref": view["context_ref"]}


def temporal_relation(caption, first, second):
    a, b = sorted([first["caption_span"], second["caption_span"]])
    if b[0] < a[1]:
        return "overlapping"
    bridge = caption[a[1]:b[0]]
    concurrent = bool(re.search(r"\b(?:while|whilst|as)\b", bridge, re.I))
    time_word = bool(re.search(r"\b(?:then|before|after|earlier|later|now)\b", bridge, re.I))
    if concurrent and time_word:
        return "unresolved"
    if concurrent:
        return "concurrent"
    if re.search(r"\bthen\s+(?:he\s+|she\s+|they\s+)?$", bridge, re.I):
        return "sequential"
    # 'before a mirror' is spatial, not proof of temporal separation.
    if re.search(r"\b(?:before|after)\s+(?:(?:he|she|they)\s+)?$", bridge, re.I):
        return "sequential"
    return "unresolved"


def stationary_conflicts(context, selected, body_part, *, exclude_ref=None):
    """Return conflicts/uncertainty, never rewrite the other body's state."""
    source, _ = _parts(context)
    conflicts = []
    for fact in body_assertions(context)["assertions"]:
        if (fact["kind"] != "stationary" or fact["body_part"] != body_part
                or fact["assertion_ref"] == exclude_ref):
            continue
        relation = temporal_relation(source["caption"], selected, fact)
        if relation == "sequential":
            continue
        if selected["actor_ref"] and fact["actor_ref"] and selected["actor_ref"] != fact["actor_ref"]:
            continue
        conflicts.append({"assertion_ref": fact["assertion_ref"], "body_part": body_part,
                          "source_text": fact["source_text"], "caption_span": fact["caption_span"],
                          "reason": "explicit_stationary_conflict" if relation == "concurrent" and
                          selected["actor_ref"] == fact["actor_ref"] and selected["actor_ref"] and
                          fact["assertion_status"] == "explicit" else "unverified_body_state_scope"})
    return conflicts


def side_edit_conflicts(context, event_ref, new_side):
    for fact in body_assertions(context)["assertions"]:
        if fact["kind"] == "action" and fact["event_ref"] == event_ref and fact["assertion_status"] == "explicit":
            body = new_side + "_" + fact["body_part"].split("_", 1)[1]
            return stationary_conflicts(context, fact, body)
    return []
