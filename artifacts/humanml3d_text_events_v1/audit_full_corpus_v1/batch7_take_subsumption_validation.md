# Batch 7 validation: guarded light-`take` subsumption

## Accepted change

Remove a preceding `take` candidate only when the next, adjacent candidate owns
the same protected source span and names one of the corpus-audited action-noun
families. The rule requires a simple noun surface or one of three named
constructions (`sitting/crouching` posture, `take hold`, or the two observed
balance phrases), rejects possessive `take their turn`, and rejects relation,
new-subject, and hard sentence boundaries.

This is a closed subsumption rule, not a declaration that `take` is generally a
light verb. Real object manipulation and unresolved malformed overlaps remain.

## Validation

- Parser tests: 91/91 pass, with positive action-noun and negative possession,
  gerund, punctuation, and true-object fixtures.
- Saved gold replay exactly preserves every frozen metric.
- Relative to Batch 6, 294 full / 147 mirror-deduplicated records change.
- Exactly 300 full / 150 deduplicated redundant `take` events are removed. The
  deduplicated following-action distribution is: `drink` 56, `turn` 27,
  `swing` 12, `stride` 10, `sit`/`jog`/`walk`/`sidestep` 6 each, `look` 4,
  `pace` 3, `balance`/`kick` 2 each, and 10 singleton audited families.
- The remaining 19 deduplicated overlaps are intentionally deferred. They cover
  genuine take-object readings, gerund/cross-clause backtracking, damaged text,
  and ambiguous targets; none is hidden by the new rule.
- No non-`take` event is added or deleted. Three deduplicated captions have
  additional beneficial context changes: two `drink` events inherit an explicit
  preceding hand side, and one `grab` span expands to include its previously
  masked explicit hand phrase.
- Relation and parallel metadata reconnect naturally after removing an adjacent
  redundant node. Full-corpus invariants remain clean; the candidate contains
  87,386 records, 186,691 events, and 16,456 parallel groups.

Candidate artifacts:

- `candidates/batch7.events.jsonl` SHA-256:
  `199a947a790587d5bfd7f1d965b7bfb79f81d8c0dc2067f72fe61e592c597823`
- `candidates/batch7.manifest.json` SHA-256:
  `7aaeef8c5b82e93d2c177360fb8aeb14735834a95905641484ee11b9abc8d8a9`
- Parser SHA-256 after Batch 7:
  `93cd2945c0308e297b074dad4f5113a6ce06bc186f2277c1e451ec9b4321f500`
