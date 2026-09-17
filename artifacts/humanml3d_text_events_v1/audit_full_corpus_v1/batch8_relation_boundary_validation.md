# Batch 8 validation: explicit `then` relation boundaries

## Accepted change

Preserve an explicit edge-scoped `then` when a later participial, static-state,
or body-subject heuristic would otherwise overwrite it with `parallel`.
Directional continuations such as `then back/to the left with ...`, hard
sentence crossings, and an explicit parallel phrase after `then` are excluded.
The six separately audited `then -> after` cases are untouched.

When a new `then` stage contains coordinated body-part states, their internal
parallel relation is retained: `then ... legs splayed and arms outstretched`
becomes a temporal transition into a two-event parallel subgroup.

## Validation

- Parser tests: 92/92 pass, including an event-boundary positive and direction,
  sentence-scope, and `then simultaneously` counterexamples.
- Saved gold replay exactly preserves every frozen metric.
- Relative to Batch 7, exactly 24 full / 12 mirror-deduplicated records change.
- All 12 deduplicated audited edges change only from `parallel` to `then`; no
  verb, part, slot, repeat, duration, or source-span field changes.
- The seven direction-continuation edges, one cross-sentence noise edge, and six
  `then -> after` edges remain unchanged.
- Parallel groups decrease by 14 in the full corpus and parallel-member events
  decrease by 38, exactly matching the reviewed group reconstruction.
- Event count remains 186,691.

Candidate artifacts:

- `candidates/batch8.events.jsonl` SHA-256:
  `cd16e1e03671c3a891a99e1b2f7bd4102bc98df823d7ce81f7b76b23515bafaf`
- `candidates/batch8.manifest.json` SHA-256:
  `a50184695525bc01115ce9301521f9b3748b22d799b609796ceb503fae2a41cc`
- Parser SHA-256 after Batch 8:
  `6155bc909d447cf06d617a03a460bbcc3aba2fe120261acde10fb2ca860cbf18`
