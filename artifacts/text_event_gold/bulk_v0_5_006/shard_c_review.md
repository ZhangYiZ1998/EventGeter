# Shard C adjudication review

- `humanml3d:v1:001391:l000` — Unchanged. The raise/lower predicates, right-hand coreference, and explicit “then” relation are supported directly.
- `humanml3d:v1:000726:l000` — Unchanged. Standing includes the stated hand posture, and the backward step follows via “then.”
- `humanml3d:v1:007341:l001` — Unchanged. “is dizzy” is an internal, non-directly-observable status and is therefore omitted.
- `humanml3d:v1:008446:l002` — Unchanged. Walking and jumping are separate events; plain “and” establishes neither order nor overlap.
- `humanml3d:v1:002552:l002` — Changed `e2` from side-agnostic arm channels to `right_hand`, and changed the explicit arm side from `unspecified` to `right`, because “the arm” unambiguously corefers to the previously introduced right arm. The shake/raised-state overlap remains supported by “with.”
- `humanml3d:v1:M011487:l001` — Unchanged. Retained `ambiguous_eventhood` on stretching because “as to be stretching” is appearance/purpose-like, while the caption still presents a visible stretch configuration.
- `humanml3d:v1:M001808:l000` — Unchanged. The caption asserts a static standing posture.
- `humanml3d:v1:009977:l001` — Unchanged. The explicit right hand is the minimal supported throwing effector.
- `humanml3d:v1:M013851:l001` — Unchanged. Throwing and bringing both arms back are distinct, explicitly ordered events.
- `humanml3d:v1:M003268:l002` — Unchanged. Retained `ambiguous_lemma` because the nominal “fighting stance” clearly asserts a posture but does not uniquely lexicalize it; `stand` remains the conservative semantic lemma. Plain “and” does not prove overlap with movement.

Retained ambiguous record IDs: `humanml3d:v1:M011487:l001`, `humanml3d:v1:M003268:l002`.
