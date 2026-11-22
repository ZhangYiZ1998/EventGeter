# CONCEPT-ADMISSION-01.v1 handoff

This C2b1 release makes complete registered concepts effective before word-level
fallback. It reuses shared nominal-tail grammar and qualifies guarding words by
local grammatical evidence. Modern profiles keep the flat Event/13-slot API;
legacy defaults, body priors and edit policies remain unchanged.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person demonstrates a tap dance repeatedly.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["tap_dance"]
assert "repeat_count" not in ctx.grounded_events[0].event["slots"]

ctx = parse_motion_text_events_traced(
    "The prepared person demonstrates a tap dance.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["tap_dance"]
assert not parse_motion_text_events_traced(
    "A person is preparing to demonstrate a tap dance.", **options).grounded_events

ctx = parse_motion_text_events_traced("A person demonstrates three kicks.", **options)
assert ctx.grounded_events[0].event["verb"] == "kick"
assert ctx.grounded_events[0].event["slots"]["repeat_count"] == 3
```

Use the existing traced/rewrite APIs and inspect every edit status and capability.
A known name or located span does not independently authorize editing. Nonquantified
repetition never supplies an exact repeat_count. No LLM/runtime corpus is added.

Known limits: bare-plural/object purpose admission, tool versus body evidence,
ordinary prepare-to verb leakage, complete stance modifiers and static specificity,
adjustments, and compound granularity. The scoped developer checks do not certify
whole-caption semantics, independent accuracy or a final Human Validation Protocol.

Rebuild contexts, references, exports and caches with version/options/source IDs.
A complete noun phrase can move the core anchor while retaining slots (paddling
stroke); do not silently rebind successful old edits. Full-corpus actor/assertion
scope remains incomplete. The original deployed sibling and frozen 6717271 are
unchanged. See CONCEPT_ADMISSION_STATUS.md for actual gate evidence and rollout.
