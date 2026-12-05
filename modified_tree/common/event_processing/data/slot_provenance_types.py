"""Versioned, opt-in source tracing structures; no parser imports."""
from copy import deepcopy
from dataclasses import asdict, dataclass
import hashlib
import json

from .semantic_roles import recognition_semantics

SCHEMA = "motion.slot_provenance.v1"
TOKEN_PATTERN = r"[A-Za-z0-9\-']+"


def digest(value):
    """Hash exact strings or deterministic JSON; never normalize source text."""
    data = value if isinstance(value, str) else json.dumps(value, sort_keys=True, ensure_ascii=False,
                                                         separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class GroundedEvent:
    event_ref: str
    event: dict
    context_ref: str
    raw_local_text: object
    raw_local_caption_span: object
    slot_provenance: dict
    trigger_provenance: dict
    field_provenance: dict
    history: tuple = ()

    def to_dict(self):
        return deepcopy(asdict(self))


@dataclass(frozen=True)
class TracedParseResult:
    source_context: dict
    grounded_events: tuple
    schema: str = SCHEMA

    def to_dict(self):
        return {"schema": self.schema, "source_context": deepcopy(self.source_context),
                "grounded_events": [event.to_dict() for event in self.grounded_events]}


def unresolved_slot(path,value):
    return {"slot_path":path,"normalized_value":deepcopy(value),"origin":"unresolved",
            "grounding_status":"unresolved","evidence":[],"edit_spans":[],"depends_on":[],
            "capability":"blocked","reason_code":"writer_not_instrumented"}


def unresolved_slots(event):
    result = {}
    for key, value in event["slots"].items():
        entries = list(enumerate(value)) if isinstance(value, list) else [(None, value)]
        for idx, item in entries:
            path = "/slots/" + key + ("/" + str(idx) if idx is not None else "")
            result[path] = unresolved_slot(path,item)
    return result


class TraceCollector:
    """Side-channel recognition/assignment history, never a replacement dict."""

    def __init__(self):
        self.frames = []
        self.actual_nlp = {"input": "external_tags", "tagger": "unused", "lemmatizer": "unused"}

    def begin(self, local_start, extra_slots):
        self.frames.append({"local_start": local_start, "records": {}, "history": [], "recognitions": {},
                            "parts": None})
        for key, value in extra_slots.items():
            self.assign(key, value, [], "candidate_seed_uninstrumented", origin="unresolved")

    @property
    def frame(self):
        return self.frames[-1]

    def recognize(self, key, value, indices, rule, *, role=None, body_head_index=None):
        item = {"operation_id": f"e{len(self.frames)-1}:op{len(self.frame['history'])}",
                "operation": "recognize", "key": key, "value": deepcopy(value),
                "indices": [self.frame["local_start"] + i for i in indices], "rule_id": rule, "role": role}
        item["semantics"] = recognition_semantics(key, value, rule, role=role)
        if body_head_index is not None:
            item["body_head_index"] = body_head_index
        self.frame["history"].append(item)
        self.frame["recognitions"].setdefault(key, []).append(item)
        return item

    def assign(self, key, value, matches, rule, *, origin="explicit", depends_on=()):
        # Matches are already selected by the ACTUAL writer, not reverse matches
        # inferred from equality with a final slot after parsing.
        self.frame["history"].append({
            "operation_id": f"e{len(self.frames)-1}:op{len(self.frame['history'])}",
            "operation": "assign" if origin == "explicit" else origin, "key": key,
            "value": deepcopy(value), "rule_id": rule,
            "input_refs": [m["operation_id"] for m in matches]})
        self.frame["records"][key] = {"value": deepcopy(value), "origin": origin,
                                     "matches": deepcopy(matches), "rule_id": rule,
                                     "depends_on": deepcopy(list(depends_on))}

    def delete(self, key):
        self.frame["history"].append({"operation": "delete", "key": key,
                                     "operation_id": f"e{len(self.frames)-1}:op{len(self.frame['history'])}"})
        self.frame["records"].pop(key, None)

    def post(self, key, value, rule, source_index=None, field_path=None):
        deps = ([{"event_index": source_index, "field_path": field_path or "/slots/"+key}]
                if source_index is not None else [])
        self.assign(key, value, [], rule, origin="inherited" if deps else "unresolved", depends_on=deps)

    def parts(self, origin, source_index=None):
        deps = ([{"event_index": source_index, "field_path": "/parts_hint"}] if source_index is not None else [])
        self.frame["parts"] = {"origin": origin, "depends_on": deps}

    def complete(self, slots, parts_hint, base_parts):
        for key, value in slots.items():
            record = self.frame["records"].get(key)
            if record is None or type(record["value"]) is not type(value) or record["value"] != value:
                self.post(key, value, "postprocess_writer_uninstrumented")
        for key in list(self.frame["records"]):
            if key not in slots:
                self.delete(key)
        if self.frame["parts"] is None:
            origin = "local_derivation" if parts_hint == base_parts else "unresolved"
            self.parts(origin)
        self.frame["base_parts"] = deepcopy(base_parts)
