# Training-label audit prompt addendum v0.5

Read the v0.5 base prompt and `prompt_addendum_v0_4.md` in full first.  This
file is a compact scale-annotation clarification derived from an independent
20-record calibration adjudication and two 10-record review samples.  It does
not replace any v0.4 rule; where it is more specific, this file controls.

## Review-flag locality

1. Top-level `record_review_flags` are not a summary or union of event flags.
   Keep uncertainty on the affected event whenever it can be localized there.
   Use a record flag only for an omitted candidate, uncertain group/scope, or
   uncertainty that cannot be assigned to one emitted event.
2. A matrix hedge such as `appears to` or `seems to` normally scopes over its
   coordinated predicates and subject-controlled reduced adjuncts until a new
   finite subject or strong clause boundary ends the scope.  Mark every event
   in that scope `ambiguous_eventhood`; do not mark unrelated later clauses.
3. Epistemic `may`, `might`, and `could` do not by themselves assert that an
   action happened.  Omit the action and use record-level
   `ambiguous_eventhood` when the caption remains plausibly action-descriptive.

## Nominal, elliptical, and configuration events

4. Conventional action nominals under an otherwise light carrier supply the
   semantic lemma.  For example, `gives/does a high-five` emits `high_five`
   with the shortest exact action nominal as trigger.  This exception does not
   turn ordinary contentful `give` or `do` clauses into synonyms.
5. A verbless limb configuration introduced by `with` is an observable event
   when it adds physical content not already expressed by a concrete predicate:
   `dancing with the left arm in the air` may emit a flagged inferred `hold`
   alongside `dance`.  Use `ambiguous_lemma` when the caption does not uniquely
   lexicalize the posture, and use `parallel` only when the construction scopes
   the configuration over the host action.
6. For a path-shape action nominal with no overt motion verb, use the general
   semantic lemma `move` and add `ambiguous_lemma` rather than inventing a more
   specific action such as `trace`.  This does not add a second event when a
   gait predicate already owns the path (`walks in a figure-eight`).
7. A gapped conjunct may recover a unique prior predicate.  Its trigger is the
   shortest exact elliptical action-bearing phrase, and uncertain antecedent or
   anatomy recovery receives the corresponding event flag.

## Relations, repetition, and anatomy

8. A supplementary participle is `parallel` when it describes a constitutive
   component performed during the host action, such as jumping while lifting
   the arms.  The participle token itself may be the shortest exact group cue.
   If simultaneous scope is only plausible, keep the relation null and flag it.
9. Plain `and` remains relation-neutral even when succession sounds likely.
   Direction-change descriptions such as `turns around and jogs right` do not
   become `seq` without stronger textual or semantic evidence.
10. Ordinal recurrence phrases such as `a second time` are retained verbatim in
    `repeat_text` but keep `repeat_count=null`; cardinal forms such as `two
    times` use count 2 under the existing rule.
11. Distributive `each` over paired anatomy denotes both sides: `each shoulder`
    uses `side="both"`.  Directional `back` in `leans/moves back` is not an
    anatomy mention; possessive/determiner contexts such as `his back` are.

These clarifications improve annotation consistency; they do not make every
field trainable.  Preserve the prescribed ambiguity flags so downstream code
can mask uncertain eventhood, lemma, span, part, or relation supervision.
