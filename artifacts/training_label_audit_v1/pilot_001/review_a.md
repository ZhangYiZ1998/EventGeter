# Review of annotation A (24 records)

## Definite corrections

- `humanml3d:v1:012079:l001`: the asserted event is `squat`, not the light carrier `do`. Change e0 `verb` to `squat` and `trigger_text` to `squatting`; keep `local_text` as `doing a squatting motion`.
- `humanml3d:v1:004985:l000`: `takes a seated position` asserts sitting rather than a physical action `take`. Change e1 `verb` to `sit` and `trigger_text` to `seated`; keep the full phrase as `local_text`. Also change the corresponding `parallel_groups[0].core_verbs` entry from `take` to `sit`.
- `humanml3d:v1:004841:l001`: `making a punching motion with right hand` asserts a punch. Change e2 `verb` to `punch` and `trigger_text` to `punching`, and change the corresponding group core verb from `make` to `punch`. The elliptical e3 (`again with their left hand`) uniquely recovers the same action, so change e3 `verb` from `make` to `punch`; its `trigger_text` and `repeat_text` should remain `again`.

The contrasting modifier cases are consistent: `tilted style` does not add `tilt` (`012186`), `kicking motion` does not add `kick` beside independently asserted `thrust` (`002614`), and `arms in running motion` does not add `run` beside `move` (`003326`). The single-event treatment of `walking with large steps` (`013517`) also follows the umbrella-duplication rule. No other definite event-boundary or lemma correction is required.

## Genuine ambiguities

- `humanml3d:v1:009728:l002`: `leand` most plausibly represents *leaned*, but the transitive wording is damaged enough that movement/placement of the hand is also plausible. `lean` is defensible, but e0 should carry `ambiguous_lemma` (and arguably record-level `ambiguous_eventhood` if the audit treats the damaged predicate as potentially uninterpretable).
- `humanml3d:v1:002747:l001`: the supplementary `moving arms left and right` may overlap the descent into the squat or describe action performed after reaching the squat. The current parallel analysis is plausible, not forced; add `ambiguous_relation` if retained.
- `humanml3d:v1:002614:l000`: the supplementary `pivoting ... and thrusting ...` has open attachment/scope. Both actions may elaborate the step, or the thrust may follow the pivot. Grouping only step/pivot is defensible but should carry `ambiguous_relation` or record-level `complex_relation_scope`.
- The existing `complex_relation_scope` flags on `004396`, `014605`, and `004841` are justified: each has a background posture whose overlap may extend across more than one following action.

## Exact prompt wording changes

Replace addendum rule 2 with:

> **Distinguish modifier phrases from light-carrier assertions.** A motion/style phrase is non-eventive when it merely modifies an independently contentful physical predicate: `moves arms in a running motion` emits `move`, not `run`; `thrusts a foot in a kicking motion` emits `thrust`, not `kick`; and `runs in a tilted style` emits `run`, not `tilt`. By contrast, when `do`, `make`, `take`, or a similar semantically light carrier has an action/posture complement that supplies the predicate's physical content, emit the complement's semantic action and do not use the carrier as the lemma: `doing a squatting motion` -> `squat`, `making a punching motion` -> `punch`, and `takes a seated position` -> `sit`. The ordinary umbrella-duplication rule still applies when following concrete predicates unpack the carrier phrase.

Add under **VERB AND EVIDENCE**:

> For a light-carrier construction, `trigger_text` is the shortest exact action-bearing word in the complement (`squatting`, `punching`, `seated`, `step`), while `local_text` includes the carrier and the complement plus necessary arguments. For an elliptical recurrence such as `and then again with their left hand`, recover the unique prior semantic action, use the exact pro-form as `trigger_text`, and set `repeat_text` to that pro-form.

Add under **RELATIONS AND PARALLELISM**:

> A supplementary participle in `A, V-ing ...` does not by itself force overlap. Use `parallel` only when the construction and meaning entail simultaneity; otherwise use `null`, or retain the plausible analysis with `ambiguous_relation`. If one background posture may overlap several actions whose mutual overlap is not asserted and the single-group representation cannot express that scope, add `complex_relation_scope`.
