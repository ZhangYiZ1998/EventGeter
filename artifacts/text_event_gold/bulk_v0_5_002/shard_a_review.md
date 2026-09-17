# Shard A adjudication review

- Reviewed 10/10 records independently against the v0.5 caption-only instructions.
- Corrections: none. The submitted annotations were retained verbatim in the adjudicated JSONL.
- Identity, captions, schema keys/version, sequential event IDs, evidence substrings, repeat fields, canonical part order, allowed flags, and empty parallel-group consistency all pass review.
- `005782:l002` remains substantially garbled: `band`→`bend` and `wake`→`walk` are plausible but uncertain recoveries, and the initial `moving front` has uncertain active parts. Existing lemma/local-text/eventhood/part flags appropriately preserve this ambiguity.
- `M004327:l000` does not state the effector used to move the object; the bilateral side-agnostic hand coverage remains flagged `ambiguous_active_parts`.
- `M009116:l000` presents `flexing` and `lifting weights` under `as if` and as alternatives. Both visible-action candidates are retained with `ambiguous_eventhood`; the flex effector choice also remains flagged.
- Plain `and` was not treated as succession or overlap. No caption provides sufficient overlap evidence for a parallel group.
