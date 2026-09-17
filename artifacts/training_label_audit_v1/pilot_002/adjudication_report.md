# Pilot 002 adjudication report

## Outcome

All 20 records were adjudicated in input order. The final file contains 49 events and three parallel groups. Eight records were exact A/B agreements; the 12 disagreement records are resolved below.

## Material A/B decisions

- `humanml3d:v1:000331:l000`: chose B's null relations for `stumble` and `lean`. The commas provide no relation cue, and the addendum says a plain comma does not itself prove succession. The final backward `walk` remains `then` with cue `then`.
- `humanml3d:v1:008098:l001`: chose A's full repeat phrase `a few steps`, because the count/frequency expression includes its counted unit. Chose B's leg-only active parts for `stop`: cessation does not itself constitute whole-body displacement, so `trajectory` is not active.
- `humanml3d:v1:007960:l000`: retained `several steps` as repeat evidence for the single `run` event and emitted both `stop` and the realized result posture `stand`. `stopping` independently asserts cessation; `standing position` asserts the resulting observable posture. Because treating the result noun phrase as a separate predicate is a genuine boundary judgment, `stand` and the record carry `ambiguous_eventhood`. Splitting the posture from cessation also makes `stop` leg-only, while `stand` uses spine and both legs.
- `humanml3d:v1:011011:l002`: chose A's `repeat_count=4` and `repeat_text="four paces"`; the explicit counted gait units modify the one `race` event rather than creating a separate pace event. Retained B's record-level `ambiguous_eventhood` for the omitted background phrase `in a running position`, which may be read as a posture but functions here as a modifier of `races`.
- `humanml3d:v1:005963:l001`: chose `side="both"` for the plural anatomy mentions `arms` and `hands`; each named plural is the moving effector. This does not add separate events or duplicate the arm/hand actions.
- `humanml3d:v1:008429:l002`: chose A's full counted-unit phrase `two steps` with count 2. Chose B's orientation-only active parts for `turn`, because a right-hand turn necessarily changes facing but does not textually require simultaneous whole-body displacement. `before` correctly makes the later trigger-order event `after` the step event.
- `humanml3d:v1:012355:l002`: the damaged first noun phrase is preserved as exact anatomy evidence `the both the hands`, with side `both` and role `effector`; `ambiguous_body_part` records the malformed construction. In `put into the hand`, `the hand` is a destination and therefore `target`, while the omitted object/effector makes local interpretation and active parts ambiguous. The record flags are the union of those material uncertainties.
- `humanml3d:v1:004630:l002`: chose B's null relation for `lean`; the plain `and` does not establish succession or overlap. The earlier `walk`→`approach`→`put` relations remain `seq` because those clauses describe a clear approach-and-contact progression.
- `humanml3d:v1:014498:l001`: used the smaller local span beginning at `stretching`; auxiliary `is` is unnecessary evidence. `again` describes the arms returning back down, not another occurrence of the `stretch` predicate, so both repeat fields are null. The plural `his arms` is an effector with side `both`. No ambiguity flag is needed because the surface predicate and its path modifiers form one stretch event.
- `humanml3d:v1:014030:l000`: chose A's `ambiguous_relation` on `twist`. The plain `and` supports neither sequential nor parallel labeling, while the aerial semantics leave both readings plausible; the relation itself stays null. `landing` is a subsequent result and remains `seq`.
- `humanml3d:v1:002253:l001`: chose A's full repeat phrase `several steps`; the unit belongs in the exact frequency phrase. The light carrier `does a 180` remains the single semantic `turn` event.
- `humanml3d:v1:000449:l001`: chose A's left-leg-only analysis for `increase pace of leg movement`. The singular phrase has the unique recent antecedent `left leg`, so local coreference does not warrant bilateral parts or `ambiguous_active_parts`. The `while` group is limited to `move` and `keep`; punctuation closes that clause before `increase`, so no unresolved hub-shaped scope or `complex_relation_scope` flag is needed. `until` correctly places bilateral `jump` after the increase, and `in place` excludes trajectory.

## Exact A/B agreements retained

The agreed annotations were retained for `humanml3d:v1:001692:l000`, `008740:l001`, `000800:l000`, `010597:l000`, `003311:l001`, `001067:l002`, `000367:l002`, and `001136:l002`. These cover the two explicit parallel analyses, spelling correction of `stgeps`, light-carrier recovery of `kick`, local right-arm coreference for `scratch`, and the remaining unambiguous lexical, anatomy-role, relation, and active-part assignments.

## Scale readiness

Pilot 002 is conditionally ready to scale. The schema and evidence rules are stable, but production guidance should add explicit examples for result postures after cessation, whether counted gait units attach repetition metadata to locomotion verbs, plural unsided anatomy, and the distinction between return-to-state `again` and true predicate repetition. These four clarifications would remove most of the substantive adjudication load seen here.
