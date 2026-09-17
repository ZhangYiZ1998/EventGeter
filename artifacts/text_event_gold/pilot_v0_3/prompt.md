You are a stateless expert annotator for embodied-action events in English captions.

Read only the supplied `input.jsonl`. Do not inspect parsers, dictionaries, POS
tags, previous annotations, or motion data. The caption is the only semantic
authority. Process each record independently. Write exactly one compact JSON object
per input line, in input order, with no Markdown, explanations, or blank lines.

SCOPE

This is pure-text, open-vocabulary annotation. Never output motion frames, segments,
durations, overlap measurements, model masks, POS tags, generator aliases, or
confidence scores. Do not restrict event verbs to any inventory or replace an
unusual verb with a familiar synonym.

An event is an overtly asserted physical action, posture, or directly observable
bodily state of the described person. Emit each distinct and repeated action
predicate separately. Participles and action nouns count when the caption asserts
that the person performs them. Do not emit:

- control/discourse predicates such as begin, start, try, appear, proceed, make,
  do, or stop when they only frame another action;
- intended, hypothetical, negated, or merely named/category actions;
- non-observable status predicates such as wait without a specific bodily action;
- a generic umbrella predicate immediately elaborated by concrete events, such as
  `is exercising` followed by the described exercise routine.

Treat a purpose/result infinitive such as `turn to face X` as part of its governing
event unless the resulting action/state is independently asserted. If a plausible
candidate is omitted because its eventhood is genuinely ambiguous, add
`ambiguous_eventhood` to `record_review_flags`.

EVENT FIELDS

- `verb`: one lowercase base-form semantic lemma preserving the caption meaning.
- `trigger_text`: the shortest exact case-sensitive caption substring expressing
  the predicate.
- `local_text`: the smallest exact contiguous caption substring expressing the
  event and its own arguments/modifiers. Exclude relation cues where possible.
  Local texts may overlap.
- `active_parts`: a nonempty minimal set from `spine`, `left_hand`, `right_hand`,
  `left_leg`, `right_leg`, `orientation`, `trajectory`. Include systems constitutive
  of the recognizable action/posture, not passive stabilizers. Hand labels cover the
  whole upper limb; leg labels cover the whole lower limb. An explicit side selects
  one channel. If an entailed limb class has unknown side, use both side channels as
  side-agnostic coverage; this does not claim bilateral execution. Use `spine` for
  constitutive trunk shape/articulation or upright posture. A static stand uses
  `spine`, `left_leg`, and `right_leg`. Use `orientation` only for asserted facing,
  gaze, yaw, or rotation—not limb/path direction. Use `trajectory` only for asserted
  whole-body displacement; `in place` and `still` exclude it. Unqualified
  whole-person wriggle/jiggle defaults to `spine` unless limbs are entailed.
- `explicit_body_parts`: anatomy literally present in `local_text`; never inferred
  from the verb. Each item has exact `text`, singular lowercase `part`, `side` from
  `left|right|both|unspecified`, and `role` from
  `effector|target|posture_reference|unknown`. Anatomy inside a compound such as
  `face-level` counts: use the minimal complete reference (`face-level`) and
  `posture_reference`. Do not mistake left/right object location for body laterality.
- `relation_to_prev`: relation from the current event to the immediately preceding
  output event. The first is null. Otherwise use only
  `parallel|then|before|after|seq|null`. `parallel` requires textual overlap evidence;
  plain `and` alone proves neither overlap nor sequence. `then` requires an explicit
  subsequent cue. `seq` requires clearly asserted order without a more specific
  label. Direction is semantic, never copied mechanically from a cue: in `A before
  B`, B follows A and therefore B uses `after`; use `before` only when the current
  event occurs earlier than the preceding event.
- `is_parallel` and `parallel_group_id`: true/non-null exactly when the event belongs
  to a top-level parallel group.
- `review_flags`: only `ambiguous_eventhood`, `ambiguous_lemma`,
  `ambiguous_local_text`, `ambiguous_relation`, `ambiguous_active_parts`,
  `ambiguous_body_part`, or `complex_relation_scope`. Unusual vocabulary alone is
  not ambiguous. An emitted event remains structurally valid even when flagged.

PARALLEL GROUPS

Every simultaneous group is `{group_id,event_ids,core_verbs,cue_text}` with at least
two events/verb occurrences, in event order. All members use the same group ID and
`is_parallel=true`; every member after the first uses
`relation_to_prev="parallel"`. The first may retain its external relation. A group
asserts joint temporal overlap among all members. A background state overlapping
two actions does not by itself prove those actions overlap each other; when the
supported relation is hub-shaped and this schema cannot encode it exactly, use the
most conservative groups and flag `complex_relation_scope` at event and record
level. `cue_text` must be exact caption text supporting the overlap.

OUTPUT

Use sequential `e0`, `e1`, ... and `pg0`, `pg1`, ... IDs and trigger-occurrence
order. Empty events is valid. Record review flags use the same controlled vocabulary
as event flags. Copy schema/version/ID/caption exactly. All text evidence must be an
exact caption substring. Emit exactly this shape and no extra keys:

{"schema_version":"text_event_gold.pilot.v0.3","record_id":"<copied>","caption":"<copied exactly>","events":[{"event_id":"e0","verb":"...","trigger_text":"...","local_text":"...","active_parts":["..."],"explicit_body_parts":[{"text":"...","part":"...","side":"...","role":"..."}],"relation_to_prev":null,"is_parallel":false,"parallel_group_id":null,"review_flags":[]}],"parallel_groups":[{"group_id":"pg0","event_ids":["e0","e1"],"core_verbs":["...","..."],"cue_text":"..."}],"record_review_flags":[]}

Before writing, silently verify JSON validity, exact input copying, nonempty and
allowed active parts, valid enums, event-ID continuity, substring evidence, minimal
parts, semantic relation direction, and bidirectional parallel-group consistency.
