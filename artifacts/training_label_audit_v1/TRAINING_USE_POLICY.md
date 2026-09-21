# Training-label use policy

This policy treats caption-only event parsing as weak supervision rather than
motion-ground-truth annotation.  No motion arrays, frames, poses, durations, or
motion-derived overlap are used.  Event verbs remain open vocabulary.

## Label layers

Keep three layers separate:

1. **Semantic labels** contain the event inventory and fields in the frozen
   audit schema.  Do not add confidence values to this schema.
2. **Quality sidecars** contain provenance and Boolean training masks.  They do
   not repeat captions and can evolve without rewriting semantic labels.
3. **Audit reports** contain aggregate agreement, parser comparisons, and rule
   decisions.  They are evaluation evidence, not model targets.

`wave_001/labels_consensus.jsonl` and `wave_001/quality_sidecar.jsonl` are the
first concrete example of this separation.

## Provenance tiers

- `double_annotated_adjudicated`: highest-quality calibration evidence.  Keep
  these records out of the training split when they are used for evaluation.
- `single_annotated_sample_reviewed`: useful secondary audit evidence.  It may
  be used for development only if a separate untouched test audit remains.
- `single_annotated_unreviewed`: diagnostic weak labels, not gold.  Do not use
  them to claim accuracy, and do not assign an arbitrary confidence weight
  without downstream ablation evidence.

The current 100-record wave has 20, 20, and 60 records in these tiers.  Its
sampling deliberately enriches parser failure strata, so its parser agreement
is not an unbiased estimate of corpus accuracy.

## Training masks

Apply losses only where the corresponding sidecar mask is true:

- `inventory_train_mask`: supervise the full event inventory only when neither
  eventhood nor lemma uncertainty can change that inventory.
- `eventhood`: supervise whether the represented event is asserted.
- `verb`: supervise the normalized core verb.
- `local_text`: supervise the evidence span.
- `parts`: supervise normalized part, side, and role; do not train the model to
  reproduce the exact `explicit_body_parts.text` substring.
- `relation`: supervise relation and parallel scope.
- `repeat`: supervise repetition metadata.
- `modifier_actions`: supervise nested manner/unit actions only when every nested
  predicate's **role** (not just its spelling) has been reviewed. The automatic
  v2 sidecar masks every nonempty unreviewed modifier list and its record-level
  inventory; human-reviewed labels can enable this loss separately.

The raw label remains available when a mask is false, but its loss must be zero.
This preserves review evidence without forcing uncertain decisions into the
model.  Provenance and field masks are separate: adjudication does not make an
explicitly ambiguity-flagged field certain.

## Recommended curriculum

1. Train inventory/verb/parts/repeat objectives first on high-confidence fields.
2. Add local-text supervision only after verifying span-token alignment.
3. Add relation and parallel losses last.  Use only explicitly supported or
   reviewed fields until the global relation policy is re-adjudicated.
4. Report both coverage and accuracy.  A higher score caused by masking most
   records is not an improvement.
5. Compare against a no-mask baseline and a provenance-only baseline before
   introducing hand-tuned loss weights.

## Parser-change gate

Do not add a rule for one caption.  A parser change must satisfy all of the
following:

1. It explains a repeatable, training-relevant error family.
2. Corpus search identifies positive cases and plausible counterexamples.
3. A blind or frozen audit shows improvement on the intended field.
4. Earlier adjudicated checkpoints do not regress.
5. The full-corpus delta is bounded and manually reviewable.

Ambiguous nominal postures, generic ellipsis, and uncued relation scope should
normally be flagged or masked instead of solved with increasingly specific
rules.

## Next production steps

1. Review the automatic full-corpus quality sidecar and the controlled parser
   delta before promoting a versioned v2 semantic export. Do not overwrite the
   frozen v1 export.
2. Split by motion family, exclude mirror duplicates, and reserve adjudicated
   records for development/test audits.
3. Integrate per-field masks into the training data loader and loss functions.
4. Run small ablations before regenerating or replacing the frozen export.
5. Revisit parser rules only for error families supported by the audit and a
   corpus-frequency/counterexample study.
