# Batch 5 validation: guarded atomic action nouns

## Accepted change

Recover only `handstand`, `cartwheel`, `push_up`, and `sit_up` under a bounded
`do`/`perform` asserting construction. Articles, counts, and short modifiers may
occur between the carrier and action noun. The event owns the carrier-to-noun
source span and receives an `asserted_action_noun` slot.

The rule rejects explicit negation, `attempt`/`fail` frames, a nearby stated
failure, and `like doing ...` comparisons. `trying to do` remains accepted under
the previously chosen first-batch policy. Broad activities and arbitrary action
nouns remain deferred.

## Validation

- Parser tests: 89/89 pass.
- Saved gold replay exactly preserves every frozen metric.
- Relative to Batch 4, 100 full / 50 mirror-deduplicated records change.
- Exactly the predicted 21 deduplicated no-event records are recovered.
- Across all changed deduplicated records, the named events are `handstand` 22,
  `cartwheel` 13, `push_up` 12, and `sit_up` 3. One pre-existing generic
  `perform` event is replaced by `handstand`, giving a net gain of 49 events.
- The additional 29 eventful captions explicitly name the same bounded actions;
  explicit attempt/failure/comparison counterexamples remain unchanged.
- Source-span realization and bounds invariants remain clean.

Candidate artifacts:

- `candidates/batch5.events.jsonl` SHA-256:
  `e703ca3de00f19de648baa31a131b8bc3ed6171f1531095b16297e918e4c5165`
- `candidates/batch5.manifest.json` SHA-256:
  `d2eba333dedc8a71dee532ef4a1a91e1f85b2ba25e4dfb36c1bc4194b32a9a86`
- Parser SHA-256 after Batch 5:
  `3ea92c9002688822c280407aab7bc43584b9994d4a744dc49beff537cb6a6fcf`
