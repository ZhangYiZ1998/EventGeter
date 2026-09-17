# Batch 1 validation: source spans and anaphoric-repeat ownership

## Accepted changes

- When span trimming produces an empty local span, restore the protected source
  trigger span instead of serializing the canonical verb as caption text.
- When one explicit `same ... again` phrase creates both a cue-based repeat and a
  `do the same` repeat, retain one candidate. The change is scoped to overlapping
  candidates created by the two repeat-recovery passes; ordinary lexical repeats
  and unrelated candidates remain unchanged.

## Validation

- Parser tests: 85/85 pass (83 existing plus 2 focused tests).
- Saved gold replay: verbs 207/218; relations 465/491 events and 186/207 records;
  part sets 483/491; repeats 490/491. These exactly preserve the frozen baseline.
- Candidate export: 87,386 records and 187,587 events, six fewer events than the
  frozen export.
- Changed records: 30 full / 15 after mirror-ID deduplication.
- Verb-sequence changes: 6 full / 3 deduplicated records. All three remove one of
  two events generated from the same explicit repeat phrase.
- Source-span realization mismatches: 12 -> 0 after mirror deduplication.
- Invalid local or trigger-local bounds: 0.
- Adjacent local-span overlaps: 180 -> 177 after mirror deduplication; the three
  removed overlaps are the deduplicated repeat pairs.

The accepted candidate remains separate from the frozen export:

- `candidates/batch1.events.jsonl` SHA-256:
  `297ec123867cf1e5df94b0d3a9c4141153794f0eb8e74bd8746b333113988a53`
- `candidates/batch1.manifest.json` SHA-256:
  `126918ae9946b83fac6793d20c3a39585d87b7579eea189d995298c64e36992d`
- Parser SHA-256 after Batch 1:
  `10568653f77d34af12e6b15ce13a7e449dd5c859a01fe3901bff0c998177bc8a`

## Rejected broader variant

An intermediate variant marked every cue-based `again`/`once more` recovery as
anaphoric and changed 293 mirror-deduplicated records. It was rejected. Another
intermediate overlap check compared against every trigger and incorrectly removed
a real event in a `same kind of side step` construction. The final implementation
compares only candidates added by the two repeat-recovery passes.
