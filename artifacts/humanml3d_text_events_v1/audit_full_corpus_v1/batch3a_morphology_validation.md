# Batch 3a validation: high-frequency guarded morphology

## Accepted changes

- Normalize the evidenced labels `alternat`, `continu`, `driv`, `los`,
  `complet`, `ly`, `ty`, `cal`, `ad`, `expres`, `tel`, and `mis` to
  `alternate`, `continue`, `drive`, `lose`, `complete`, `lie`, `tie`, `call`,
  `add`, `express`, `tell`, and `miss`.
- Use exact irregular mappings for `lying` and `tying`, a bounded silent-e base
  lexicon, and a bounded lexicon for bases that already end in a doubled
  consonant.
- Separate silent-e morphology from the historical bare-form predicate whitelist.
  Adding a word to the morphology lexicon must not by itself make its bare form a
  predicate.

`have` and `prepare` are intentionally excluded: normalizing those labels
immediately invokes existing non-event/carrier behavior. They belong in the later
semantic carrier batch rather than a pure morphology patch.

## Validation

- Parser tests: 87/87 pass.
- Saved gold replay exactly preserves all frozen metrics.
- Relative to Batch 2, 522 full / 261 mirror-deduplicated records change.
- In 260 deduplicated occurrences, the old and new labels map one-for-one with no
  event-count change: 70 alternate, 56 continue, 42 drive, 22 complete, 20 lie,
  15 tie, 15 call, 13 lose, 4 add, and 3 each express/tell/miss.
- One additional valid event is recovered: a caption that explicitly asserts two
  separated `lying` states now contains two `lie` events. This is the only
  deduplicated event-count change.
- Source-span and bounds invariants remain clean; no saved-gold metric changes.

Rejected intermediate variants coupled the silent-e lexicon to bare predicate
promotion and created 12 unrelated events, or normalized `have`/`prepare` and
silently invoked semantic suppression. Both were removed before acceptance.

Candidate artifacts:

- `candidates/batch3a.events.jsonl` SHA-256:
  `05a799ae2d9ff2099c2401390522847ce2f6caaf1af6d30b4c6fda62ad4c4334`
- `candidates/batch3a.manifest.json` SHA-256:
  `699e5fecdf2be2f62910f6dcfd4032a5d08810cd8e5e15fd7fe4744a397de8ab`
- Parser SHA-256 after Batch 3a:
  `86292c2e9b4344e8691560e4db3a3f48aa44d184bc5075032d7f1e3e17f46245`
