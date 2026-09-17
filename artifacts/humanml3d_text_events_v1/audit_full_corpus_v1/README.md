# Full-corpus audit checkpoint

Status: three-axis audit and Batches 1--8 complete. This checkpoint is caption-only: no motion,
frame, pose, or duration evidence was inspected. HumanML3D POS/lemma annotations
and optional local NLP remain fallible diagnostic evidence rather than ground truth.
Verbs remain open vocabulary.

## Pre-audit frozen baseline

- Full export: 87,386 nonblank caption records and 187,593 events.
- Mirror-deduplicated audit view: 43,694 records and 93,795 events.
- Saved adjudicated development set: 218 records; exact verb sequence 207/218.
- Existing parser regression suite: 83 tests passing before this audit.
- This section records the original comparison baseline. The validated Batch 8
  candidate has since been promoted to the main `events.jsonl`; the original
  digest and all intermediate candidates remain documented in this directory.

## Completed evidence

The detailed reports are:

- `structure_relation_audit.md`: spans, overlaps, carriers, role consistency,
  and relation/parallel boundaries.
- `oov_false_positive_audit.md`: open-vocabulary composition, morphology,
  false triggers, and framing predicates.
- `no_event_audit.md`: empty-output records, named action nouns, spelling noise,
  damaged captions, and risky broad activity labels.

The structural audit's strongest
findings are 12 source-span realization violations, 169 `take`/action-noun span
overlaps, 175 narrowly attached carrier/complement pairs, 10 explicit-side versus
hand-hint contradictions, and a lower bound of 140 closed-class/modifier false
triggers. Event density and large parallel groups are review queues, not automatic
errors.

- No-event audit: 1,054 full records reduce to 528 records after mirror-ID
  deduplication. The set mixes invalid/garbled captions with real misses. Confirmed
  recoverable families include atomic action nouns such as handstand, cartwheel,
  push-up, and sit-up; broad activity labels such as yoga, warm-up, and parkour
  remain deferred. HumanML POS alone recovered only 117/528 and must not be used as
  an unconditional fallback.
- OOV/false-trigger audit: 8,840 of 93,795 mirror-deduplicated events are outside
  `verb2parts` (9.42%), spanning 1,151 types and 7,838 records. This pool contains
  both legitimate open-vocabulary actions and malformed/false stems. At least 711
  events fell in 60 manually checked bad or unstable stem types. `repeat` remains
  part of the existing semantic contract and is not a deletion target in this
  round.

## Decision register

| Priority | Decision | Scope |
|---|---|---|
| P0 | Accept | Enforce source-span realization and deduplicate the two candidates created by one explicit anaphoric-repeat phrase. |
| P0 | Accept | Block the eight evidenced closed-class/direction/color false-trigger families with surface/context guards. |
| P0 | Accept | Repair only the 40 evidenced morphology mappings, protected by counterexamples. |
| P1 | Accept | Collapse attached `continue`/`resume`/`attempt`/`try` complements; keep `help` deferred. |
| P1 | Accept | Recover the first four guarded atomic action nouns: handstand, cartwheel, push-up, sit-up. |
| P1 | Accept | Reconcile explicit hand side after event-part inheritance. |
| P2 | Separate review | Protect explicit `then` from implicit parallel overwrite; inspect all affected edges before changing relation policy. |
| Deferred | Do not implement now | Broad activity labels, generic motion/movement, unrestricted typo correction, mixed state participles, `help` complements, and long-tail OOV families. |
| Rejected | Do not use | Blind POS fallback, `verb2parts` as a closed vocabulary, rare/short-stem deletion, event-density pruning, or lower no-event/OOV count as the optimization objective. |

Batch 1 (source spans and anaphoric-repeat ownership) is accepted and documented
in `batch1_span_repeat_validation.md`. It preserves every saved-gold metric and
reduces source-span mismatches from 12 to zero. The frozen full export has not yet
been replaced; its accepted candidate is under `candidates/`.

Batch 2 (closed-class, direction, and guarded color false triggers) is accepted
and documented in `batch2_false_trigger_validation.md`. It removes exactly the
140 mirror-deduplicated false events predicted by the audit, without gold
regression or out-of-family event changes.

Batch 3 is split into `batch3a_morphology_validation.md` and
`batch3b_morphology_validation.md`. Together they repair 37 evidenced morphology
families while separating word-form normalization from bare-predicate promotion.
`describe`, `have`, and `prepare` are deferred to the semantic carrier/framing
batch because normalization alone would invoke event deletion.

Batch 4 is accepted and documented in `batch4_carrier_validation.md`. It
collapses exactly 208 mirror-deduplicated attached carriers while retaining every
concrete complement and recording aspect/modality semantics.

Batch 5 is accepted and documented in `batch5_atomic_action_validation.md`. It
recovers exactly the 21 predicted mirror-deduplicated no-event records for the
four bounded atomic action families, with explicit non-realization guards.

Batch 6 is accepted and documented in `batch6_side_validation.md`. It removes
all 10 mirror-deduplicated explicit-side/sole-opposite-hand contradictions while
preserving event structure, bilateral hints, and every saved-gold metric.

Batch 7 is accepted and documented in `batch7_take_subsumption_validation.md`.
It removes exactly 150 mirror-deduplicated light-`take` events under a closed
action-noun rule and leaves all 19 complex or genuine-object overlaps deferred.

Batch 8 is accepted and documented in `batch8_relation_boundary_validation.md`.
It restores exactly the 12 audited mirror-deduplicated event-boundary `then`
relations while preserving all reviewed direction, sentence, and `after` cases.

## Decision policy for the next work session

Accept a rule only when it is local, explainable, and protected by positive and
negative tests. Do not optimize raw OOV count, event density, or no-event count.
Those metrics mix correct and incorrect behavior.

Planned implementation batches, each independently validated:

1. Output invariants: repair source-span realization and synthetic-repeat span
   ownership; add corpus invariant tests.
2. High-confidence false positives and morphology: block closed-class/directional
   surfaces before stemming and correct only well-supported inflections. Avoid a
   generic short-stem or rare-word filter.
3. Narrow composition rules: subsume light `take` only when a protected action-noun
   span proves carrier use; collapse `continue`/`resume`/`attempt`/`try` only for an
   attached gerund or infinitive complement. Preserve genuine object manipulation
   and independent clauses.
4. High-confidence miss recovery: add guarded light-verb mappings for atomic action
   nouns and conservative known-verb predicate contexts. Keep broad activities,
   unrestricted typo repair, and blind HumanML-POS fallback deferred.
5. Role consistency: reconcile an explicit left/right effector after inheritance.
6. Relation boundaries last: protect explicit `then` from an implicit parallel
   overwrite only after reviewing the 26 identified edges. Do not broadly rewrite
   relation or ellipsis policy.

## Validation gate for every batch

1. Add focused positive and counterexample regressions.
2. Run the complete parser test suite.
3. Replay all 218 adjudicated records; exact verb sequence must not regress, and
   relation/part/repeat metrics must be reported.
4. Export to a candidate JSONL rather than replacing the frozen file.
5. Compare changed records after mirror deduplication, inspect representative gains
   and losses, and reject rules whose collateral changes are not explainable.
6. Replace the full export, update hashes/docs, and rebuild the snapshot archive
   only after all accepted batches pass review.

## Exact resume point

All eight accepted batches are complete and Batch 8 has been promoted to the
main export. Final invariants, parser tests, and the 218-record replay pass, and
the top-level snapshot archive has been rebuilt. No further rule-mining batch is
scheduled. Treat
`have`, `prepare`, and `describe` as deferred framing decisions; do not fold them
into nominal-action recovery.
Use `tools/evaluate_saved_text_event_gold.py --expect-final-checkpoint` as the fixed
218-record gate, in addition to the complete parser tests. Start another batch
only after revising a deferred semantic policy and defining fresh gold evidence.
