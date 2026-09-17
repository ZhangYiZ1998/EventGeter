# Training-label audit prompt addendum v0.4

First read and obey `../text_event_gold/pilot_v0_5/prompt.md` in full. This
addendum narrows event-boundary, lexical, relation, anatomy, and repetition
policies for the training-label audit. If a rule below is more specific than the
base prompt, this addendum controls.

## Event boundaries and lexical lemmas

1. **Coreference is local and unique.** For `it`, `them`, an omitted anatomy noun,
   or `again`, inherit an effector/target only when exactly one compatible recent
   antecedent is textually available. Preserve explicit new side evidence. If two
   antecedents remain plausible, use side-agnostic parts and
   `ambiguous_active_parts`; do not guess from typical motion.
2. **Distinguish modifier phrases from light-carrier assertions.** A motion/style
   phrase is non-eventive when it merely modifies an independently contentful
   physical predicate: `moves arms in a running motion` emits `move`, not `run`;
   `thrusts a foot in a kicking motion` emits `thrust`, not `kick`; and `runs in a
   tilted style` emits `run`, not `tilt`. By contrast, when `do`, `make`, `take`,
   `have`, or a similar semantically light carrier has an action/posture
   complement that supplies essentially all physical content, emit the
   complement's semantic action: `doing a squatting motion` -> `squat`, `making
   a punching motion` -> `punch`, `takes a seated position` -> `sit`, and `had
   hands a part` -> `separate`.
3. **Keep ordinary content verbs lexically anchored.** Outside an explicit base-
   prompt alias, pro-form recovery, spelling correction, or genuinely light
   carrier, use the morphological base of the asserted surface predicate. Do not
   replace it with a result synonym: `put them back down` -> `put`, not `lower`;
   `puts hands above the head` -> `put`, not `raise`; `returns to a fighting
   stance` -> `return`, not `stand`. Placement, path, manner, or transition makes
   a carrier contentful. Direction and result remain in `local_text`.
4. **Avoid umbrella duplication.** `walks with large steps`, `runs with short
   strides`, and similar single-predicate descriptions normally yield one
   locomotion event. Emit a separate step/stride only when the text independently
   predicates it rather than using it as the manner or unit of the same gait.
5. **Obvious spelling noise is still text evidence.** An unmistakable misspelled
   physical predicate may be assigned its intended base semantic lemma while
   `trigger_text` and `local_text` copy the exact misspelled source substring.
   Add `ambiguous_lemma` only when more than one correction is plausible. A badly
   damaged caption may legitimately have no events; never invent an action merely
   to avoid empty output.
6. **A realized result posture may follow cessation.** `runs several steps,
   stopping in a standing position` emits `run`, `stop`, and `stand`: cessation
   and the resulting observable posture are distinct assertions. Mark the result
   posture `ambiguous_eventhood` when it is expressed only through a nominal
   `position/pose` phrase. This does not override the base rule for `stops
   punching`, whose complement names the action being ended rather than a new
   result state.

For a light-carrier construction, `trigger_text` is the shortest exact
action-bearing complement (`squatting`, `punching`, `seated`, `step`, `a part`),
while `local_text` includes the carrier and complement plus necessary arguments.
For an elliptical recurrence such as `and then again with their left hand`,
recover the unique prior semantic action, use the exact pro-form as
`trigger_text`, and set `repeat_text` to that pro-form.

## Relations

7. **A supplementary participle does not automatically prove overlap.** In
   `A, V-ing ...`, use `parallel` only when the construction and meaning entail
   simultaneity. Otherwise use `null`, or retain a plausible analysis with
   `ambiguous_relation`. If one background posture may overlap several actions
   whose mutual overlap is not asserted and one flat group cannot represent that
   scope, add `complex_relation_scope`.
8. **Relation evidence is minimal.** `relation_cue` is the shortest exact text
   that directly establishes the chosen relation: use `then`, not `and then`.
   An infinitival `to` expressing purpose or result may justify `seq` semantically
   but is not itself a temporal cue, so keep `relation_cue=null`. Plain comma or
   `and` still proves neither succession nor overlap.

## Anatomy and repetition

- `effector`: named anatomy that is moving, articulating, or assuming the event's
  configuration (`their back` in `resting their back against an object`).
- `target`: named anatomy used as destination/contact landmark (`his head` in
  `hands above his head`; `chest` in `clasp at chest level`).
- `posture_reference`: anatomy identifying a static relational configuration
  without a uniquely lexicalized mover (`both hands` in `has both hands together`).
- `unknown`: use only when participation is explicit but the role is unresolved.
- An unsided plural anatomy noun such as `arms`, `hands`, `legs`, or `feet` uses
  `side="both"`. An unsided singular uses `side="unspecified"` unless local
  coreference uniquely supplies a side.
- Counted gait units modify the enclosing locomotion event rather than adding a
  duplicate unit event. Use the full exact count/unit phrase as `repeat_text`:
  `four paces` gives count 4; `two steps` gives count 2; `several steps` and `a
  few steps` have null count but retain the full phrase as `repeat_text`.
- `again` fills `repeat_text` only when it asserts another occurrence of the
  predicate. In `arms up and back down again`, it describes return along a path,
  not a second `stretch`; keep both repeat fields null.

The input schema version is `text_event_gold.training_audit.v0.1`. Copy it
exactly in every output object. Otherwise use exactly the v0.5 output structure
and allowed flags. Read only the assigned input JSONL plus the two prompt files.
Do not inspect parser exports, manifests, source datasets, prior annotations,
other shards, or motion data.
