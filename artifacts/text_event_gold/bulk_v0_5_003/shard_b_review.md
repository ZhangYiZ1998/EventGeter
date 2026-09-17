# Shard B adjudication review

## Changes

- `humanml3d:v1:009286:l002` / `e2`: `review_flags: ["ambiguous_relation"]` → `review_flags: []`. The plain coordination in “raising … and bending …” does not itself assert order or overlap, so the required immediate relation is determinately `null`; an event-level ambiguity flag would overstate this.

Total changes: 1.

## Retained ambiguity

- `humanml3d:v1:009286:l002`: retained `record_review_flags: ["complex_relation_scope"]`. “before” relates `reach` to the coordinated later material, including a non-adjacent event that cannot be fully represented by `relation_to_prev`.

Total retained ambiguities: 1.
