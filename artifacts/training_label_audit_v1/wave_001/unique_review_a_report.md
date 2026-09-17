# Unique review A — adjudication report

Reviewed source lines, in ascending order: 21, 27, 42, 47, 48, 50, 52, 54, 55, 57.

## Disposition by record

| Source line | Record ID | Disposition | Accepted or corrected fields | Issue class |
|---:|---|---|---|---|
| 21 | `humanml3d:v1:013070:l002` | Materially corrected | `record_review_flags`: `["ambiguous_eventhood"]` → `[]`. `waiting` is explicitly non-eventive under the protocol, and the fragment `like in small circles` supplies no asserted physical predicate. | Prompt ambiguity: the malformed trailing phrase makes it unclear when an omitted non-event should still receive a record-level flag. The adjudication applies the explicit `wait` rule and the instruction not to invent an action from damaged text. |
| 27 | `humanml3d:v1:000481:l001` | Materially corrected | Added `ambiguous_eventhood` to `e1.review_flags` and `e2.review_flags`. The matrix hedge `appears to` scopes the coordinated sequence `walk … then step … and again`; it is not limited to `e0`. All other fields accepted. | Annotator error: incomplete propagation of a syntactically shared hedge. |
| 42 | `humanml3d:v1:004163:l000` | Accepted | All fields accepted. `it` has one compatible recent antecedent (`his arm`), and `then` supports the second event's relation. | None. |
| 47 | `humanml3d:v1:012665:l002` | Materially corrected | `record_review_flags`: `["ambiguous_active_parts"]` → `[]`. The uncertainty is already and correctly localized on `e0`; it is neither an omitted candidate nor a whole-group uncertainty. Event content accepted. | Annotator error: event-local uncertainty was duplicated as a record-level summary flag. |
| 48 | `humanml3d:v1:013075:l001` | Materially corrected | `record_review_flags`: `["ambiguous_eventhood","ambiguous_relation","ambiguous_active_parts"]` → `["ambiguous_relation"]`. Eventhood uncertainty stays on `e1`, and active-part uncertainty stays on `e3`. Record-level `ambiguous_relation` is retained because the malformed `rolls his arms are boxing` span leaves a possible unrepresentable roll/box grouping. All event fields accepted. | Mixed: event-local flag duplication is annotator error; whether the damaged roll/box span warrants a record-level whole-group relation flag is prompt ambiguity. |
| 50 | `humanml3d:v1:003286:l000` | Materially corrected | `e2.relation_to_prev`: `"seq"` → `null`. In `turns around and jogs`, plain `and` does not establish succession, and turning can occur during a direction change. All other fields accepted. | Annotator error under the explicit plain-`and` relation rule. |
| 52 | `humanml3d:v1:013061:l000` | Materially corrected | `record_review_flags`: `["ambiguous_local_text"]` → `[]`. The malformed `left and and` boundary remains correctly flagged on `e0`; it is event-local. All other fields accepted. | Annotator error: event-local uncertainty was duplicated as a record-level summary flag. |
| 54 | `humanml3d:v1:001299:l002` | Accepted | All fields accepted. The concrete leg and arm predicates replace the `jumping jack` umbrella; `as well as` supports the parallel group; final `again` describes path return rather than repetition. | None. |
| 55 | `humanml3d:v1:005610:l000` | Accepted | All fields accepted. `performing an a like pattern` modifies the run path rather than introducing a second physical predicate. | None. |
| 57 | `humanml3d:v1:008430:l001` | Materially corrected | Added `ambiguous_eventhood` to `e2.review_flags`; the hand-use `while` adjunct remains within the plausible scope of `seems to be`. Existing `ambiguous_lemma` is retained. All group and relation fields accepted. | Prompt ambiguity: the protocol does not explicitly state whether a matrix appearance hedge propagates into an attached subject-controlled `while` adjunct. The conservative adjudication flags it. |

## Reusable clarification candidates

1. State whether hedge predicates such as `appears to` and `seems to` propagate across coordinated VPs and attached reduced clauses (`then V`, `and V`, `while V-ing`) unless a new finite clause clearly ends their scope.
2. State explicitly that top-level review flags are not a summary or union of event flags. Reserve them for omitted candidates and uncertainties that cannot be localized to one event, relation, or represented group.
3. Clarify whether an uncertain possible parallel group should carry both an event-level `ambiguous_relation` and a record-level `ambiguous_relation`, or only the record-level flag.
4. Reinforce that semantic plausibility of order in `A and B` is insufficient for `seq` when simultaneous execution remains possible; give a direction-change example such as `turns around and jogs right`.
5. Clarify flagging for badly damaged, eventless captions: if every surface candidate is explicitly excluded (for example `wait`) and the remaining fragment has no predicate, specify whether `record_review_flags` should be empty or should preserve `ambiguous_eventhood` for possible transcription loss.
