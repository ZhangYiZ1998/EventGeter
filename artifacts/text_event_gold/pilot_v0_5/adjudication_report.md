# Pilot v0.5 adjudication report

- `humanml3d:v1:007639:l001`: Normalized “holding onto” to `hold`, as the prompt explicitly requires. Kept the two `while`-licensed walk/hold parallel groups and flagged only the appearance-framed first walk.
- `humanml3d:v1:007639:l002`: Treated the stated arm-at-sides configuration as constitutive of the standing posture, while retaining the prompt-mandated spine and both legs for static standing. Counted “four steps” once on `climb`. Interpreted `before stopping` semantically as stop-after-climb; the following turn is a likely sequence but remains relation-ambiguous. Plain `and` did not license a relation for the later walk, whose overlap with holding is explicit.
- `humanml3d:v1:003530:l000`: Included actions described as visibly performed under “like”/“looks like” and flagged their eventhood. Used minimal local text for the chest gesture. Recovered `put` and `pump` from the two later pro-forms and retained each complete pro-form as trigger evidence. Omitted the merely prospective drinking action.
- `humanml3d:v1:004735:l001`: Did not infer succession or whole-body trajectory from plain `and` or from limb-specific stepping alone. Resolved “previous” to the immediately preceding left-leg step and represented “one more step” as one repeated action.
- `humanml3d:v1:006286:l001`: Kept kneeling as a posture and the appearance-framed unravelling as a visibly described action with `ambiguous_eventhood`; plain `and` supplied no overlap or ordering relation.
- `humanml3d:v1:005102:l001`: Grouped walking and bouncing via explicit `whilst`, then linked spinning with `then`. Used orientation for spinning and flagged whether “in a circle” also entails trajectory as ambiguous.

## Remaining prompt ambiguities

- Whether a cessation such as `stop` should activate `trajectory`, the body systems becoming still, or both.
- Whether posture modifiers such as “arms by his sides” make the limb channels constitutive active parts of the posture event.
- How broadly “exact pro-form” should be construed for trigger spans containing repetition language.
- When “in a circle” denotes rotation in place versus circular whole-body displacement.
