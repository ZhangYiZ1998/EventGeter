# PURPOSE-ARGUMENT-01.v1 handoff

C2b2 shares complete object-NP evidence before purpose admission and explicit
argument binding. `uses hand/tool to ...` uses one grammatical corridor, with
separate gates for occurrence, lexical admission and explicit body evidence.
A tool alone supplies no hand. Ordinary nouns retire before competing body or
spatial bindings; finite verbs and subsequent direction words keep their scope.
The existing flat Event/13-slot API, default legacy profile and edit policies remain.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person uses the right hand to arrange leaves.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["arrange"]
assert ctx.grounded_events[0].event["slots"]["body_parts"] == ["right_hand"]

ctx = parse_motion_text_events_traced(
    "A person uses a stick to move small blocks.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["move"]
assert "body_parts" not in ctx.grounded_events[0].event["slots"]

ctx = parse_motion_text_events_traced("A person lifts three blocks.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["lift"]
assert "repeat_count" not in ctx.grounded_events[0].event["slots"]

caption = "the man bends forward and places a yoga block on the floor with his right hand."
ctx = parse_motion_text_events_traced(caption, **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["bend", "place"]
place = ctx.grounded_events[1]
result = rewrite_slot(ctx, place.event_ref, "/slots/body_parts/0", "left_hand",
                      policy="compact_side_v2")
assert result.status == "success"
assert result.rewritten_caption == caption.replace("right hand", "left hand")
assert len(result.replacements) == 1
```

Use the same traced/rewrite APIs. Inspect status, reason_code and provenance for
each request; located spans and improved extraction are not edit authorization.
The example uses the existing compact writer, without propagation or new policies.
`scope="event_local"` still returns only local text/Event, with no caption artifact.

Rebuild contexts, event refs, exports and caches with version/options/source IDs.
The yoga-block example retires a false block frame and moves explicit arguments
back to place. Its old failed request is reviewed separately; no old successful
edit is silently rebound. Verb/local_text equality and ordinal are not migration IDs.
Legacy defaults remain compatible; select slot_lean_v2 explicitly for these changes.

Known limits: complete riding/high-jump approach posture names, unknown mass-object
purpose predicates (shave/sift/clear), old pseudo brush/roof/place, some manner
prefixes and compound granularity. Broad actor/assertion parsing remains bounded.
Developer goals do not certify full-caption semantics, corpus accuracy or final
Human Validation. No LLM, runtime WordNet or new corpus dependency is introduced.

See PURPOSE_ARGUMENT_STATUS.md for exact acceptance, retained failures and rollback.
The original deployed sibling and frozen 6717271 outputs are unchanged.
