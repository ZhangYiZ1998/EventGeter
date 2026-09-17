# Batch 4 validation: attached aspect and modality carriers

## Accepted change

Collapse `continue`, `resume`, `attempt`, or `try` only when the next detected
predicate is directly attached by an empty token gap or the single token `to`,
and the raw gap contains no clause punctuation. Preserve the carrier meaning on
the concrete event as `slots.aspect` or `slots.modality`.

The rule does not apply to `help`, nominal complements, intervening subjects,
punctuated clauses, or a carrier with no concrete complement.

## Validation

- Parser tests: 88/88 pass.
- Saved gold replay exactly preserves all frozen metrics.
- Relative to Batch 3b, 412 full / 206 mirror-deduplicated records change.
- Exactly 416 full / 208 deduplicated carrier events are removed: `continue`
  156, `attempt` 26, `resume` 23, and `try` 3. Two deduplicated records contain
  two carrier/complement pairs, explaining the difference between record and
  event counts.
- Every retained complement receives the matching slot: 179 aspect slots and 29
  modality slots. No event label is newly added.
- Relation changes are expected reconnections after the intervening carrier is
  removed. Representative explicit `then`, `before`, and `while` cases were
  inspected; no relation rule itself changed.
- Source-span realization and bounds invariants remain clean.

Candidate artifacts:

- `candidates/batch4.events.jsonl` SHA-256:
  `2ded96e9428a57d349ca40f43cbd1eab6f2b224bb71a4433811b45dad9b20d04`
- `candidates/batch4.manifest.json` SHA-256:
  `5d4ef2e270087ca7d84e06a84175c5bf125299740b37035b81aed8f3783f00cb`
- Parser SHA-256 after Batch 4:
  `5a1854b15455207e5afcae7226774dfe6a4cb756698fe58320861385ede08cd7`
