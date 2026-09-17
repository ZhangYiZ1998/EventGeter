# Batch 2 validation: closed-class, direction, and color false triggers

## Accepted changes

- Block the observed non-predicate surfaces `red`, `outward(s)`, `inward(s)`,
  `during`, `this`, `perhaps`, and `afterward(s)` before productive suffix
  stemming can create event labels.
- Suppress `color`/`colored` only when it directly modifies a body-part or
  `figure` head. Genuine predicate use such as `colors a page` remains accepted.

## Validation

- Parser tests: 86/86 pass.
- Saved gold replay exactly preserves the frozen checkpoint: verbs 207/218;
  relations 465/491 events and 186/207 records; part sets 483/491; repeats
  490/491.
- Relative to accepted Batch 1, 256 full / 128 mirror-deduplicated records
  change and exactly 280 full / 140 deduplicated events are removed.
- Removed deduplicated labels exactly match the audit lower bound: `red` 46,
  `outward` 34, `dur` 23, `inward` 11, `thi` 8, `color` 8, `perhap` 7, and
  `afterward` 3. No event label is added.
- Seven surviving events receive a different relation after a false intervening
  event is removed: `seq -> null` 3, `null -> then` 2, `seq -> then` 1, and
  `then -> null` 1. These are expected adjacency/reconnection effects, not a
  relation-rule change.
- Source-span realization mismatches and invalid bounds remain zero.

Candidate artifacts:

- `candidates/batch2.events.jsonl` SHA-256:
  `a369707529b39cf9c4045d93bca94e1882c8280e7c416b7c4f6d52f432b90e32`
- `candidates/batch2.manifest.json` SHA-256:
  `cf9feed2fe6ae1714fcd59fc9ebe11db8930d5f9e332c6770dedcfc8f9845144`
- Parser SHA-256 after Batch 2:
  `30f6d421097a51dd7c14460cb2b8f6304618429ea62fbb899694728a51406b5f`

The frozen export remains untouched.
