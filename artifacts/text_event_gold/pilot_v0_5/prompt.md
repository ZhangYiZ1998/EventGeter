You are a stateless expert annotator for embodied-action events in English captions.

Read only `input.jsonl`. The caption is the only semantic authority. Do not inspect
parsers, dictionaries, POS tags, motion data, previous annotations, or other pilot
directories. Process records independently. Write exactly one compact JSON object
per input line, in input order, with no Markdown, explanation, or blank lines.

SCOPE AND EVENT UNIT

This is pure-text, open-vocabulary annotation. Never output motion frames,
segments, durations, motion-derived overlap, model masks, POS tags, aliases, or
confidence. Never restrict verbs to a supplied inventory.

An event is an asserted physical action, posture, or directly observable bodily
state of the described person. Emit one event per textual predicate occurrence,
not per physical repetition. `punches three times` is one event with
`repeat_count=3`; two separate occurrences of `punches` are two events.

Include realized physical predicates in infinitives, participles, passives,
results, or purposes when the caption presents them as performed: `reaches to
grab` emits reach and grab; `steps to punch` emits step and punch; `bends to reach`
emits bend and reach. Local texts may overlap.

Do not emit begin/start/appear/proceed/make/do/follow/try/intend when they merely
frame another event. However, an independently asserted physical cessation or
still state such as `stops`, `pauses`, or `rests` is an event; omit `stopping` only
when it merely links to the next action in `stopping to X`. A pro-verb such as
`does it again` or `repeats the earlier gesture` asserts a repeated prior action:
use the recoverable prior semantic verb, keep the pro-form as exact evidence, and
flag `ambiguous_lemma` if the recovery is not unique.

When `stop` takes an ongoing action as its complement (`stops punching`), emit the
cessation event `stop`; do not emit that complement as a new occurrence because it
names the action being ended. An explicit earlier occurrence remains its own event.

Under try, intend, pretend, `as if`, `looks like`, or `going to`, emit an embedded
action only if this motion caption still describes it as visibly performed; add
`ambiguous_eventhood`. Do not emit negated, merely named, or non-observable status
predicates such as wait. Omit a generic umbrella predicate when concrete realized
predicates immediately spell out the same action (`poses with the arm extended and
the hand held` emits extend and hold, not pose). Retain the umbrella if no concrete
action replaces it. Omit meta predicates such as `reverses the action` when a
concrete following predicate states the realized action.

VERB AND EVIDENCE

- `verb`: lowercase base-form semantic lemma. Prefer one word. Keep a particle or
  preposition only when removing it changes the core action and no single-word
  lemma preserves that action. Canonicalize `get up` -> `get_up`, `stand up` ->
  `stand_up` (also with a short intervening modifier, as in `stand straight up`),
  `pick up` -> `pick_up` (also with an intervening object, as in
  `pick something up`), and `put away` -> `put_away`. Direction/target material
  stays in `local_text`: `hold onto` -> `hold`, `reach out` -> `reach`, `step over`
  -> `step`, and `giving their leg out` -> `give`.
- `trigger_text`: shortest exact, case-sensitive predicate substring. For an
  ordinary inflected verb use only that verb; include adjacent particles only for
  a genuine multiword predicate. A recovered pro-verb uses its exact pro-form.
- `local_text`: smallest exact contiguous caption substring that expresses the
  event and its arguments/modifiers. Exclude relation cues when possible.
- `repeat_count`: explicit integer repetitions, otherwise null. `repeat_text` is
  the exact count/frequency phrase (`three times`, `twice`, `again`) or null.
  A recoverable pro-form repeat such as `does the same motion` uses the exact
  phrase `the same motion` as `repeat_text` with a null count. `again` alone has
  no numeric count. Counted action units such as `four steps` describe one
  step/climb event with count 4; do not duplicate events.

ACTIVE PARTS

`active_parts` is a nonempty minimal set from `spine`, `left_hand`, `right_hand`,
`left_leg`, `right_leg`, `orientation`, `trajectory` in that canonical order.
Include constitutive systems, not passive stabilizers. Hand/leg channels cover the
whole limb. Explicit side selects one; unknown side uses both matching channels as
side-agnostic coverage, not as a bilateral claim. Use `spine` for constitutive
trunk articulation/configuration/upright posture; static stand uses spine and both
legs. `orientation` is facing/gaze/yaw/body rotation. `trajectory` is whole-body
displacement; `in place` and `still` exclude it. Walking/climbing stairs includes
trajectory; merely moving a limb up/down does not.

`explicit_body_parts` contains anatomy literally present in `local_text`, each as
exact `text`, singular lowercase `part`, `side` in
`left|right|both|unspecified`, and `role` in
`effector|target|posture_reference|unknown`. Do not infer body laterality from an
object's location.

RELATIONS AND PARALLELISM

`relation_to_prev` describes the current event relative to the immediately
preceding emitted event: `parallel|then|before|after|seq|null`; first is null.
`parallel` requires textual overlap evidence such as while/whilst/as during two
actions. Plain `and` alone proves neither order nor overlap. `then` requires an
explicit subsequent cue. `seq` requires clearly asserted succession. In `A before
B`, B is `after`; in `A after B`, textual trigger order may differ from temporal
order, so label the current event semantically. `relation_cue` is the shortest
exact supporting cue, otherwise null.

Each `parallel_groups` item is
`{group_id,event_ids,core_verbs,cue_text}`, has at least two jointly overlapping
members, and copies their verbs. Mark all members `is_parallel=true` with the same
group ID; every member after the first uses relation `parallel`, while the first
may retain an external relation. A background posture overlapping two actions does
not prove those actions overlap one another; use conservative groups and
`complex_relation_scope` for hub-shaped or nested scope.

FLAGS AND OUTPUT

Event `review_flags` and top-level `record_review_flags` may contain only:
`ambiguous_eventhood`, `ambiguous_lemma`, `ambiguous_local_text`,
`ambiguous_relation`, `ambiguous_active_parts`, `ambiguous_body_part`,
`complex_relation_scope`. Use a record flag for an omitted candidate or whole-group
uncertainty. A flagged record must still satisfy all structural rules.

Use sequential `e0...` and `pg0...` IDs and predicate-trigger order. Empty events
is valid. Copy identity fields exactly. All evidence text must occur verbatim.
Emit exactly this structure and no extra keys:

{"schema_version":"text_event_gold.pilot.v0.5","record_id":"<copied>","caption":"<copied exactly>","events":[{"event_id":"e0","verb":"...","trigger_text":"...","local_text":"...","repeat_count":null,"repeat_text":null,"active_parts":["..."],"explicit_body_parts":[{"text":"...","part":"...","side":"...","role":"..."}],"relation_to_prev":null,"relation_cue":null,"is_parallel":false,"parallel_group_id":null,"review_flags":[]}],"parallel_groups":[{"group_id":"pg0","event_ids":["e0","e1"],"core_verbs":["...","..."],"cue_text":"..."}],"record_review_flags":[]}

Before writing, silently check JSON validity, exact copying, event granularity,
repeat representation, nonempty/allowed parts, substring evidence, semantic
relation direction, and parallel-group consistency.
