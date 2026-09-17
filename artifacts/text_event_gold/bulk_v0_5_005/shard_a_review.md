# Shard A adjudication review

## 1. `humanml3d:v1:002399:l000`

- Changes: none.
- Reason: The three predicate occurrences (`stands up`, `walks`, `sits`) are complete, their compound lemma and evidence spans are exact, and the caption clearly presents a succession.
- Retained ambiguity: none.

## 2. `humanml3d:v1:M000480:l001`

- Changes: none.
- Reason: `turns around` and `runs` are separate realized predicates in a clearly presented succession; orientation and locomotion channels are minimal.
- Retained ambiguity: none.

## 3. `humanml3d:v1:009086:l001`

- Changes: none.
- Reason: The single raising event, left-hand effector, head target, and exact evidence are all supported literally by the caption.
- Retained ambiguity: none.

## 4. `humanml3d:v1:M006418:l002`

- Changes: none.
- Reason: `picked up` is correctly normalized to `pick_up`; pickup and placement are distinct successive events, with unknown hand laterality represented by both hand channels as side-agnostic coverage.
- Retained ambiguity: none.

## 5. `humanml3d:v1:004399:l001`

- Changes: none.
- Reason: The throwing event and right-hand effector are explicit, and all evidence spans are minimal and exact.
- Retained ambiguity: none.

## 6. `humanml3d:v1:012801:l000`

- Changes: changed `e0.trigger_text` from `throws` to `throws punches`; added top-level `ambiguous_eventhood`.
- Reason: `punch` is realized through the action-noun support construction `throws punches`, so the complete construction is the shortest exact predicate evidence for that semantic lemma. `practicing fighting` is under `as if`; it is omitted because it is not independently asserted and the concrete punch event accounts for the visible action, but its embedded eventhood remains genuinely uncertain.
- Retained ambiguity: whether `practicing fighting` should contribute an additional visibly performed event under the `as if` policy (`ambiguous_eventhood`).

## 7. `humanml3d:v1:M000667:l001`

- Changes: none.
- Reason: The step, turn, and walk predicates are complete; `then` exactly supports the step-to-turn relation, and the turn-to-walk wording presents a clear continuation in succession.
- Retained ambiguity: none.

## 8. `humanml3d:v1:001299:l001`

- Changes: none.
- Reason: `doing jumping jacks` is one action-noun construction with the appropriate open-vocabulary compound lemma and all four limb channels.
- Retained ambiguity: none.

## 9. `humanml3d:v1:008701:l000`

- Changes: none.
- Reason: Generic `moving` is correctly omitted because `walking` immediately supplies the concrete action. `while` explicitly makes walking and arm dangling parallel; the later directional phrase remains within the same dangling predicate occurrence.
- Retained ambiguity: none.

## 10. `humanml3d:v1:013257:l000`

- Changes: none.
- Reason: Walking is the sole asserted predicate. The hands are an explicit passive posture reference, not constitutive active channels.
- Retained ambiguity: none.

## Totals

- Changed records: 1.
- Changed fields: 2.
- Retained ambiguities: 1.
