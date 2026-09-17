# Shard A adjudication review

- `humanml3d:v1:001469:l001` — No change. Retained facing, turning, and purpose/result looking as three observable predicates.
- `humanml3d:v1:M001893:l000` — No change. Retained the two counted step events around the explicitly cued pivot.
- `humanml3d:v1:M012382:l002` — No change. The standing/arm-extension pair is explicitly parallel via “with”; plain “and” between lifting and pointing does not justify a relation label, while “before” makes the final drop `after` the point.
- `humanml3d:v1:M003070:l001` — Changed `e0.local_text` to include the explicitly stated left-hand effector and added the corresponding `explicit_body_parts` entry. Retained record-level `ambiguous_eventhood`: “appears to be boxing” may be a visually performed box event, but here it is also a generic, uncertain characterization of the already concrete punch, so it remains omitted.
- `humanml3d:v1:004364:l000` — No change. “whole body” supports all limb channels plus spine, but not displacement or a specific facing change.
- `humanml3d:v1:008836:l002` — Changed rowing’s `relation_to_prev` from `seq` to `null`; comma coordination supplies no explicit or otherwise clear succession between raising and rowing. Retained the explicit `then` relation for rotation.
- `humanml3d:v1:003607:l000` — No change. Marching forward entails both legs and whole-body trajectory.
- `humanml3d:v1:M010570:l002` — No change. Retained `ambiguous_eventhood` for the nominal compound “kick spin”; the caption supports kick and spin as performed with the jump, but whether the compound should be decomposed is not fully certain.
- `humanml3d:v1:M002613:l001` — No change. “back” modifies the fast spin without independently asserting displacement.
- `humanml3d:v1:M013319:l001` — No change. Stopping is an independently asserted cessation event, explicitly subsequent via “then.”

Changed records: 2 of 10.

Validation: passed (`validated 10 records`).

Retained ambiguous IDs:

- `humanml3d:v1:M003070:l001` — `ambiguous_eventhood`
- `humanml3d:v1:M010570:l002` — `ambiguous_eventhood`
