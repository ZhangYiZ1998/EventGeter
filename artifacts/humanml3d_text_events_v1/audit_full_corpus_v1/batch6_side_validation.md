# Batch 6 validation: explicit hand-side consistency

## Accepted change

After same-verb, `stop`, and anaphoric part inheritance, reconcile an explicit
`slots.side=left/right` with `parts_hint` only when the hint contains exactly one
hand and that hand is the opposite side. Replace only that hand component.
Bilateral hints and lower-body side or direction evidence remain untouched.

This final reconciliation also gives later anaphoric events the corrected hand
context. For example, after an explicitly right-handed second `pick_up`, a
following `pour it` inherits `rhand` and `slots.side=right` rather than the stale
left-hand context.

## Validation

- Parser tests: 90/90 pass, including explicit left/right switches, same-side
  ellipsis, bilateral preservation, and corrected downstream inheritance.
- Saved gold replay exactly preserves every frozen metric: verb sequence 207/218
  records, relation 465/491 aligned events and 186/207 records, part sets 483/491,
  and repeats 490/491.
- Relative to Batch 5, exactly 20 full / 10 mirror-deduplicated records change.
- Event counts, verbs, relations, source spans, and parallel metadata do not
  change. Every directly repaired event replaces one sole opposite hand.
- One deduplicated long caption has two additional downstream `slots.side`
  changes because `pour` and `shake` correctly inherit the repaired right-hand
  context. These are covered by a regression fixture.
- Explicit-side/sole-opposite-hand contradictions fall from 20 to zero in the
  full corpus (10 to zero after mirror deduplication).
- Bilateral-hand hints remain exactly unchanged at 56,982 full-corpus events
  (28,492 after mirror deduplication).

Candidate artifacts:

- `candidates/batch6.events.jsonl` SHA-256:
  `030461c25e47ee55a2978058059e4014a4ae4a6aa7924b59b879ae366caad425`
- `candidates/batch6.manifest.json` SHA-256:
  `120c9341acfcd2ebc6f6a08a6ac33d73ac10adafbabcfc36331b42c564f614ed`
- Parser SHA-256 after Batch 6:
  `164534ffb9b0ca174d28248ae22fe62ec8cd072a554f1e5d481bcf3452539b68`
