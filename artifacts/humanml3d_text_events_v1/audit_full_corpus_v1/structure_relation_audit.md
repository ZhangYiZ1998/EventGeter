# Structure and relation audit (caption-only)

## Scope and counting

This audit covers `events.jsonl` only. It does not inspect motion, frames, tags as
durations, or pose data. Counts retain the non-`M` motion ID and omit its mirrored
`M` counterpart (the mirror can have left/right-edited text, so this is motion-ID
deduplication, not caption-string deduplication). The resulting audit population is
43,694 records, 93,795 events, and 8,331 parallel groups.

The counts below are reproducible predicates, not estimates. “Review” predicates
are deliberately separated from confirmed or high-confidence faults.

## Findings

| Priority | Family and predicate | Count after mirror dedup | Interpretation |
|---|---|---:|---|
| P0 | `local_text != " ".join(lemma_tokens[local_start:local_end+1])` | 12 events / 12 records | Hard output invariant violation. Eight are synthetic anaphoric-repeat events; four are ordinary morphology/fallback cases. |
| P1 | Any pair of inclusive local spans overlaps | 180 pairs / 177 records | No duplicate `trigger_idx` and no identical spans were found, but 169 overlaps in 166 records are `take` plus an action noun whose span already starts at `take`. The other 11 include synthetic-repeat collisions. |
| P1 | Carrier event immediately followed by its complement, with an empty gap or only `to` | 178 pairs / 177 records | `continue` 123, `attempt` 26, `resume` 23, `try` 3, `help` 3. The first four (175 pairs / 174 records) are safe candidates for carrier collapse; `help` needs subject/coreference review. |
| P1 | `_relation_from_gap(gap)` sees an explicit cue, but later logic changes the final label | 26 edges / 26 records | All start as `then`; 20 become `parallel` and 6 become `after`. This is a narrow relation-boundary defect, not evidence for a broad relation rewrite. |
| P1 | Explicit `slots.side=left/right` contradicts the sole hand in `parts_hint` | 10 events / 10 records | Observable role inconsistency: left is paired only with `rhand`, or vice versa. |
| P2 | Trigger surface is a known closed-class/modifier/color false positive | 140 events / 128 records | Lower bound: `red` 46, `outwards` 34, `during` 23, `inwards` 11, `this` 8, `color` 8, `perhaps` 7, `afterwards` 3. Of these, 48 have one-token `local_text`. |
| Review only | One-token local span | 12,329 events / 10,121 records | 13.1% of events. Most are legitimate (`stop`, `stand`, `walk`, etc.); do not suppress on span length alone. |
| Review only | At least 5 events and `event_count/token_count >= 0.25` | 808 records (1.85%) | Useful bounded queue for oversplitting review, not an error definition. There are 53 records with at least 10 events. |

### Representative failures

- `humanml3d:v1:001566:l000`, “a person takes a drink with one hand and then
  smokes with the other hand”: emits `take[2,2]="take"` and
  `drink[2,7]="take a drink with one hand"`. The first event is a carrier wholly
  contained in the realized `drink` event.
- `humanml3d:v1:010048:l000`, 15 tokens: emits eight events
  `[run, take, stride, stop, resume, run, take, stride]`. The two `take` events
  duplicate the stride phrases and `resume` duplicates its running complement.
  This is a confirmed example inside the 808-record density queue; dense lists
  such as `[walk, turn, walk, stop, ...]` can otherwise be valid.
- `humanml3d:v1:000161:l001`, “…then he backs up and does the same thing over
  again”: the synthetic repeat has `verb=back`, `trigger_lemma=does`,
  `local_text="back"`, and span `[19,19]`, whose source token is `does`. A second
  repeat event overlaps it on `[19,24]`.
- `humanml3d:v1:004600:l001`, “this is repeated twice …”: emits
  `verb=thi`, `trigger_lemma=this`, `local_text="thi"`, span `[10,10]`; both the
  predicate decision and source-span realization are wrong.
- `humanml3d:v1:000446:l001`, “swings arms back **whilst** bending … **and
  then** leaps forward …”: emits `swing -> bend(parallel) -> leap(parallel)` and
  one three-event group. `leap` should be `then`; the parallel group should stop
  after `bend`.
- `humanml3d:v1:013675:l000`, “waves with their right hand, then waves with
  their left”: the second event has `slots.side=left` but
  `parts_hint=[rhand]`, inherited from the previous same-verb event.
- `humanml3d:v1:003140:l002`, “a person dancing including a motion to imitate
  flying and or soaring”: 12 tokens become five events
  `[dance, includ, imitate, fly, soar]`; `includ` demonstrates that open-vocabulary
  suffix stripping can turn a framing word into a predicate.

## Parallel-group boundary review

Group-size distribution is 7,657 size-2, 609 size-3, 57 size-4, and 8 size-5.
Large groups are not intrinsically wrong: only 65 groups have size 4 or 5, and
many describe genuine concurrent body configurations.

The more useful boundary signal is temporal punctuation inside a group's trigger
envelope. There are 119 groups whose envelope contains `then`, `before`, or
`after`; 26 of these contain at least three events, and 6 contain at least four.
For example, `humanml3d:v1:002754:l002` groups
`[dance, wave, splay, outstretche]` across “while waving ..., then poses ...”.
This is caused upstream by a sequential edge being overwritten as parallel;
`_build_parallel_groups` merely forms the adjacent-edge chain. Do not globally
split groups on the presence of a cue: the cue can occur in a subordinate phrase
or coexist with a valid `while` scope. Instead, add a review flag and fix only a
demonstrably mislabelled bridge edge.

## Narrow implementation rules

1. **Make source-span realization an invariant.** After bounds are finalized,
   always construct `local_text` from the inclusive source slice. If trimming
   empties a span, restore `trigger_span_start:trigger_span_end` from the source;
   never substitute `canonical_verb` as source text. Keep synthetic semantics in
   `verb` and `slots`. Assert trigger and trigger-local offsets are in bounds.

2. **Use candidate-span subsumption for light `take`.** If a later action
   candidate's protected trigger span begins at an earlier `take` and crosses no
   explicit boundary, suppress the separate `take` candidate. This generalizes
   the existing `take a step/seat` handling to `take a drink/turn/swing/stride`
   without suppressing object manipulation such as “take the ball and throw it.”

3. **Collapse only syntactically attached aspect/modality carriers.** For
   `continue`, `resume`, `attempt`, and `try`, suppress the carrier only when the
   next candidate is the direct gerund or `to`-infinitive complement with no
   punctuation, subject, or relation boundary. Preserve the information as an
   `aspect` or `modality` slot on the complement. Leave `help` unchanged until
   subject/coreference is available.

4. **Block explainable non-predicates before heuristic stemming.** Treat
   `during`, `afterwards`, `perhaps`, and demonstrative `this` as non-event
   surfaces; treat `inward(s)`/`outward(s)` as direction modifiers; and treat
   `red`/`color(ed)` as modifiers only in the corpus's color-plus-body/figure
   contexts. Do not add a generic rare-word or short-stem filter. Add `including`
   as a framing non-event only when it introduces `a/the motion/action` or a
   complement predicate.

5. **Reconcile explicit side after inheritance.** When an event has explicit
   left/right plus hand/arm effector evidence, recompute the hand portion of
   `parts_hint` after same-verb, stop, and anaphoric inheritance. A sole opposite
   hand must never survive. Do not apply this to lower-body side/direction slots.

6. **Protect explicit relation results; otherwise report, do not rewrite.** A
   later implicit/static/participial heuristic should not overwrite a non-null
   `_relation_from_gap` result unless a named, tested construction requires it.
   Initially guard only `then -> parallel`; audit the six `then -> after` cases
   individually because `followed by` can legitimately refine sequence wording.
   Emit a review flag when a parallel-group envelope crosses a temporal cue.

7. **Deduplicate synthetic repeat candidates.** A `do + the same
   (thing/action) + again` candidate should own the whole phrase (and repetition
   cue) and suppress a second `again`-triggered candidate. Apply this only when
   the spans are in the same clause and refer to the same prior canonical verb.

## Regression tests

- Corpus invariant: for every event, `local_text` equals its lemma-token slice;
  both global and trigger-local inclusive bounds are valid. This test currently
  fails on exactly 12 deduplicated events.
- Non-overlap invariant for non-parallel aliases: “a person takes a drink with
  one hand” yields one `drink` event with source text “take a drink with one
  hand”; “take the ball and throw it” still yields independent `take, throw`.
- Carrier fixtures: “continues to walk”, “resumes walking”, “attempts to push”,
  and “tries waving” each yield only the complement event plus an aspect/modality
  slot. A new subject or comma prevents collapse.
- Repeat fixture: “swings their right hand, then does the same thing again”
  yields exactly two `swing` events; the second local text is the source phrase,
  with no overlap or standalone `again` event.
- Closed-class fixtures: “raises both arms outwards”, “the red arm moves”, and
  “paces during the conversation” yield only `raise`, `move`, and `pace`
  respectively; direction/color/context remains in slots or modifier text.
- Relation fixture from `000446:l001`: relations are `[null, parallel, then]` and
  the exported group contains only the first two events. Add a negative fixture
  with genuine “then simultaneously” before changing precedence broadly.
- Side fixture from `013675:l000`: the second wave has `slots.side=left` and
  `parts_hint=[lhand]`; also test “waves right, then waves again” to preserve
  legitimate same-side inheritance under ellipsis.

## Recommended order

Land the source-span invariant first, then `take` subsumption and attached-carrier
collapse, then the closed-class and side-consistency guards. Treat relation/group
changes as a small separately reviewed patch. Re-run the full export after each
stage and require no regression in zero duplicate trigger indices, zero identical
local spans, and the 12-event source-span mismatch count dropping to zero.
