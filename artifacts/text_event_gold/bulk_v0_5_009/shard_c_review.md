# Shard C adjudication review

- Reviewed 5 records in input order using caption text as the sole semantic authority.
- `humanml3d:v1:012298:l001`: changed `sit`'s relation from `seq`/`and` to null; plain coordination does not itself establish sequence.
- `humanml3d:v1:M003600:l002`: changed the second `run` relation from `seq`/`and` to null and removed the unsupported record-level `ambiguous_eventhood` flag. The phrase `making a half circle` is retained inside the first run's local text as a path modifier, not emitted as a separate generic `make` event. The fused spelling `circlethen` still contains the exact cue `then` for the turn.
- The walking/holding record retains a participle-supported parallel group. Its hand channel remains side-agnostic and flagged `ambiguous_active_parts` because the caption does not specify how the object is held on the head.
- No unresolved ambiguity beyond that active-part uncertainty.
- Validation: `pilot_v0_1/validate.py` passed with `validated 5 records` against `shard_c_input.jsonl`.
