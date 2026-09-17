# Training-label audit prompt addendum v0.2

First read and obey `../text_event_gold/pilot_v0_5/prompt.md` in full. This
addendum narrows event-boundary policies for the training-label audit. If a rule
below is more specific than the base prompt, this addendum controls.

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
   or a similar semantically light carrier has an action/posture complement that
   supplies the predicate's physical content, emit the complement's semantic
   action and do not use the carrier as the lemma: `doing a squatting motion` ->
   `squat`, `making a punching motion` -> `punch`, and `takes a seated position`
   -> `sit`. The ordinary umbrella-duplication rule still applies when following
   concrete predicates unpack the carrier phrase.
3. **Avoid umbrella duplication.** `walks with large steps`, `runs with short
   strides`, and similar single-predicate descriptions normally yield one
   locomotion event. Emit a separate step/stride only when the text independently
   predicates it rather than using it as the manner or unit of the same gait.
4. **Obvious spelling noise is still text evidence.** An unmistakable misspelled
   physical predicate may be assigned its intended base semantic lemma while
   `trigger_text` and `local_text` copy the exact misspelled source substring.
   Add `ambiguous_lemma` only when more than one correction is plausible. A badly
   damaged caption may legitimately have no events and should carry the closest
   existing ambiguity flags; never invent an action merely to avoid empty output.
5. **A supplementary participle does not automatically prove overlap.** In
   `A, V-ing ...`, use `parallel` only when the construction and meaning entail
   simultaneity. Otherwise use `null`, or retain a plausible analysis with
   `ambiguous_relation`. If one background posture may overlap several actions
   whose mutual overlap is not asserted and one flat group cannot represent that
   scope, add `complex_relation_scope`.

For a light-carrier construction, `trigger_text` is the shortest exact
action-bearing word in the complement (`squatting`, `punching`, `seated`,
`step`), while `local_text` includes the carrier and complement plus necessary
arguments. For an elliptical recurrence such as `and then again with their left
hand`, recover the unique prior semantic action, use the exact pro-form as
`trigger_text`, and set `repeat_text` to that pro-form.

The input schema version is `text_event_gold.training_audit.v0.1`. Copy that
schema version exactly in every output object. Otherwise use exactly the v0.5
output structure and allowed flags. Read only the assigned input JSONL plus the
two prompt files. Do not inspect parser exports, manifests, source datasets,
prior annotations, other shards, or motion data.
