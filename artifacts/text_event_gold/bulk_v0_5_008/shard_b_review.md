# Shard B adjudication review

Reviewed all 6 records independently from the captions under `text_event_gold.pilot.v0.5`.

## Record decisions

- `humanml3d:v1:012059:l002`: Added the realized initial `kneel` posture expressed by “kneeling position.” Because IDs follow trigger order, it is `e1`, related as `before` the preceding `stand_up` via “from”; the later “kneels” becomes `e2` and retains the explicit “then” relation.
- `humanml3d:v1:M003861:l001`: Retained the two events. “puts ... down” is represented by semantic lemma `put`; the right-arm antecedent supports `right_hand` as the active limb channel.
- `humanml3d:v1:002549:l002`: Retained one counted `step` event with count 1 and whole-body trajectory.
- `humanml3d:v1:005904:l001`: Retained `jumping_jack` and `run`; “then” establishes succession, and jumping jacks remain in-place rather than trajectory-bearing.
- `humanml3d:v1:014099:l001`: Changed the literal singular unsided body mention “hand” from side `both` to `unspecified`; bilateral hand channels remain the required side-agnostic/action coverage. Flagged `ambiguous_body_part` because “hand togethers” is malformed and plausibly intends plural hands. Plain “and” between walking and sitting is not sufficient to assert a relation.
- `humanml3d:v1:002388:l002`: Retained four events and the explicit counts. Kept the terminal `return` as `seq` based on “final,” but flagged `ambiguous_relation` because “to final return” is grammatically malformed. No parallel relation is asserted by plain “and” or the purpose infinitives.

## Changes and ambiguity

- Changed versus supplied annotation: `humanml3d:v1:012059:l002`, `humanml3d:v1:014099:l001`, `humanml3d:v1:002388:l002`.
- Flagged ambiguous: `humanml3d:v1:014099:l001` (`ambiguous_body_part`), `humanml3d:v1:002388:l002` (`ambiguous_relation`).
- Parallel groups: none.
