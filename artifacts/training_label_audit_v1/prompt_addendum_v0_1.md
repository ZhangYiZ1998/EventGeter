# Training-label audit prompt addendum v0.1

First read and obey `../text_event_gold/pilot_v0_5/prompt.md` in full. This
addendum narrows four event-boundary policies for the training-label audit. If a
rule below is more specific than the base prompt, this addendum controls.

1. **Coreference is local and unique.** For `it`, `them`, an omitted anatomy noun,
   or `again`, inherit an effector/target only when exactly one compatible recent
   antecedent is textually available. Preserve explicit new side evidence. If two
   antecedents remain plausible, use side-agnostic parts and
   `ambiguous_active_parts`; do not guess from typical motion.
2. **A motion/style noun normally makes its modifier non-eventive.** In `arms in
   a running motion`, `a tilted style`, or `a walking pose`, do not emit `run`,
   `tilt`, or `walk` unless the caption independently asserts that predicate with
   its own subject, complement, temporal cue, or coordinated clause. Keep the
   phrase inside the governing event's `local_text` when it expresses manner.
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

The input schema version is `text_event_gold.training_audit.v0.1`. Copy that
schema version exactly in every output object. Otherwise use exactly the v0.5
output structure and allowed flags. Read only the assigned input JSONL plus the
two prompt files. Do not inspect parser exports, manifests, source datasets,
prior annotations, other shards, or motion data.
