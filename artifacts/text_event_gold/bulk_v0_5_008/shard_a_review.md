# Shard A adjudication review

- Records adjudicated: 6 of 6, in input order.
- Changed record: `humanml3d:v1:012191:l002`.
  - `e4` (`stop`): changed `relation_to_prev` from `seq` to `null`. The only local connective is plain `and`, which does not establish succession under the v0.5 specification.
  - `e4` (`stop`): removed `spine` from `active_parts`; the cessation of the preceding whole-body locomotion minimally uses both leg channels and trajectory, without an asserted trunk articulation or posture.
- Ambiguous/complex-scope record: `humanml3d:v1:004117:l002`. The first `with` modifier can attach within the nested hop/spread description, so the conservative `spread`–`sweep` parallel group and `complex_relation_scope` flags are retained.
- All other records were independently checked and retained.
- Validation: passed (`validated 6 records`).
