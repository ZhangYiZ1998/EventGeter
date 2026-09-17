# Caption-only no-event audit

## Scope and evidence boundary

This report audits the frozen `events.jsonl` records for which `events == []`. It is
caption-only: no motion array, frame, pose, or duration evidence was inspected. The
stored HumanML3D lemma/POS fields and local NLP behavior are diagnostic evidence, not
ground truth. The action vocabulary remains open; neither absence from `verb2parts`
nor rarity is a rejection criterion.

The audited export has SHA-256
`be2e3d54a6c4a8ea71f4c42211f7f3d2b9a714f21a4a7945b26b3fc8553b1ea3`.
The parser and part map were inspected read-only. This audit does not change the
parser, tests, or export.

## Population and deduplication

The frozen export contains 1,054 no-event records. For corpus statistics, records
whose `motion_id` begins with `M` were removed as mirrored copies; the 528 retained
records all have distinct `record_id` and `(motion_id, source_line_idx)` keys.

| view | no-event records |
|---|---:|
| full frozen export | 1,054 |
| non-`M` audit view | 528 |
| removed `M` mirrors | 526 |

The two-record difference from perfect pairing is a property of the frozen export,
not an inferred correction. Counts below use the 528-record non-`M` view unless
explicitly labeled full-export.

## Closed primary review buckets

Each record was assigned once, in this precedence order: clear no-action/damaged
caption; high-confidence contextual spelling queue; concrete named-action queue;
broad/generic/context-sensitive queue; residual other. This is a review partition,
not a claim that every record in a bucket should receive the same parser rule.

| primary bucket | count | share | interpretation |
|---|---:|---:|---|
| no action or unusably damaged | 66 | 12.50% | source-code/meta text, non-action descriptions, or text too incomplete/garbled to support a caption-only event |
| high-confidence spelling noise | 48 | 9.09% | a specific repair is supported by local grammatical and motion context; no unrestricted edit-distance rule is implied |
| safe systematic named-action miss | 65 | 12.31% | a concrete conventional action name is present after conservative case/punctuation/spacing normalization |
| broad, generic, or context-sensitive | 166 | 31.44% | broad activities, generic `motion` language, hypothetical/attempt/pose contexts, or labels whose event decomposition is not determined by the caption alone |
| other | 183 | 34.66% | heterogeneous residual requiring a separate rule family or record-level adjudication |
| **total** | **528** | **100.00%** | closed and mutually exclusive |

Representative records are sufficient to show the distinctions:

- No action/damaged: `humanml3d:v1:000002:l004`,
  `humanml3d:v1:000193:l001`, `humanml3d:v1:000661:l000`.
- Spelling noise: `humanml3d:v1:000826:l001`,
  `humanml3d:v1:001300:l002`, `humanml3d:v1:001597:l002`.
- Concrete named action: `humanml3d:v1:000024:l001`,
  `humanml3d:v1:000673:l001`, `humanml3d:v1:002294:l001`.
- Broad/context-sensitive: `humanml3d:v1:000172:l000`,
  `humanml3d:v1:005554:l001`, `humanml3d:v1:012910:l002`.
- Other: `humanml3d:v1:000119:l000`,
  `humanml3d:v1:000358:l001`, `humanml3d:v1:005922:l002`.

The 48-record spelling queue was manually restricted to context-supported repairs,
including fused tokens (`balancingon`, `personsteps`, `pacinganxiously`), obvious
transpositions/omissions (`walkng`, `swingnig`, `decends`, `grabebd`, `walkign`,
`walkinf`), and homophone-like substitutions only inside a protected construction
(`backward role` to `backward roll`, `through something` to `threw something`, and
`lefts both arms ... up` to `lifts ...`). Ambiguous strings such as `flrx`, generic
`workin`, and `wake` were not admitted to this queue.

The 65-record named-action diagnostic uses conventional, bounded names: handstand,
cartwheel, push-up, sit-up, crunch, jumping jack/star jump, high five, split, curtsy,
moonwalk, sidekick/airkick, pirouette, burpee, box step, windmill, backstroke,
breaststroke, Charleston, cha-cha, Macarena, handshake, hook shot/left or right hook,
and skipping rope. Singular/plural and whitespace/hyphen variants are normalized.
Substring collisions such as `half moon walk` and `valet poses` are excluded.

The broad-label diagnostic uses yoga, warm-up, parkour, boxing, golf, ballet, Zumba,
gymnastics, tennis, salsa, conga, meditation, stretching, and basketball drills.
These labels may describe real motion, but they do not uniquely determine one event
or a decomposition.

## Overlapping diagnostic labels

These labels deliberately overlap and must not be summed. The counts reproduce the
saved audit checkpoint.

| diagnostic label | records |
|---|---:|
| contains `do`/`does`/`doing`/`did` as a whole word | 187 |
| contains `motion(s)` or `movement(s)` as a whole word | 62 |
| high-confidence contextual spelling candidate | 48 |
| concrete named-action lexicon match | 65 |
| broad activity lexicon match | 55 |

Pairwise intersections further demonstrate why these are not buckets:

| labels | intersection |
|---|---:|
| do-class and motion/movement | 22 |
| do-class and spelling | 3 |
| do-class and concrete named action | 60 |
| do-class and broad activity | 45 |
| motion/movement and spelling | 1 |
| motion/movement and broad activity | 4 |
| spelling and broad activity | 1 |

Other listed pairwise intersections are zero. Higher-order intersections are already
contained in the pairwise figures and should not be added separately.

The stored export has 155 no-event records with at least one nonblank heuristic POS
tag (199 tagged positions). Replaying a POS-supported candidate fallback after the
existing noun-like/context exclusions recovers only 117/528 records. More
importantly, tags visibly confuse nouns and predicates: for example, plural `hands`
is repeatedly stored as `hand/VB_HEUR`. Therefore 117 is a coverage diagnostic, not
an acceptance set, and POS must remain supporting evidence only.

## Decision rules

### Accepted for a guarded implementation batch

1. **Atomic action noun under an asserting carrier.** Map a bounded surface name
   only when an asserting construction is present, such as `do/does/did/doing`,
   `perform`, or `try to do`. The first low-risk sub-batch is handstand,
   cartwheel, push-up, and sit-up, canonicalized consistently (for example,
   `handstand`, `cartwheel`, `push_up`, `sit_up`). These four families cover 21
   non-`M` no-event records and 42 full-export records.
2. **Exact contextual typo repair.** Admit a misspelling only as an enumerated
   surface-to-lemma mapping with a narrow syntactic/context guard. The reviewed
   queue is an upper bound of 48 non-`M` records (96 records including their exact
   `M` counterparts), not permission to add all 48 in one rule.
3. **Normal predicate context remains open vocabulary.** A known or new action word
   may be accepted when the caption itself asserts it as a finite/progressive
   predicate and existing noun/negation/complement guards pass. Membership in
   `verb2parts` is not required; missing part priors may remain empty.

Every accepted rule still requires positive and counterexample regressions, full
parser tests, replay of the 218 adjudicated records, and a candidate export diff.

### Deferred

- The remaining concrete-name queue beyond the four-family first batch. Many entries
  are promising, but canonical naming and composition must be decided per family.
- All 55 broad activity matches, including yoga, warm-up, and parkour. A label may
  denote a sequence, style, pose, or setting rather than one atomic event.
- Generic `motion`/`movement` phrases. The body part and trajectory often describe
  an observable action, but mapping every instance to `move`, `circle`, or another
  verb would invent semantics.
- Attempts, hypotheticals, impressions, pose/stance descriptions, future/intention
  frames, and negative clauses until their eventhood policy is tested explicitly.
- Blind use of HumanML3D POS/lemma or any optional local NLP output.

### Rejected

- Unconditional `do -> event`, `motion -> move`, or POS-tag -> event fallbacks.
- Corpus-wide nearest-neighbor/edit-distance spelling correction.
- Treating every activity name as one event or expanding it into a guessed sequence.
- Using `verb2parts` membership, OOV rate, event density, or lower no-event count as
  an optimization target.
- Recovering an event from source-code/meta text, an explicitly absent action, or a
  caption too damaged to identify an action from text alone.

## Required focused regressions

The examples below specify behavior, not a parser change made by this audit.

| case | input sketch | expected result |
|---|---|---|
| positive atomic noun | `a person does a handstand` | one `handstand` event; carrier is not a separate `do` event |
| positive spacing variant | `person did a cart wheel` | one `cartwheel` event spanning the carrier and name |
| positive hyphen/plural | `the person does multiple push-ups` | one `push_up` event, with multiplicity retained as a modifier/slot if supported |
| positive nominal action | `person is doing situps` | one `sit_up` event |
| positive guarded typo | `person is walkng down slowly` | one `walk` event with downward/slow modifiers |
| positive guarded typo | `a person is doing squads` | one `squat` event only under the protected activity construction |
| negative broad label | `the man is doing yoga` | remain deferred/no event for this batch |
| negative broad label | `person is doing an upper body warm up` | remain deferred/no event for this batch |
| negative broad label | `the man is doing parkour` | remain deferred/no event for this batch |
| negative substring | `half moon walk in an anticlockwise direction` | must not become `moonwalk` by whitespace collapse |
| negative substring | `the person was doing valet poses` | must not become a `t-pose` match |
| negative preposition | `walk through the doorway` | `through` must not be typo-corrected to `throw` |
| negative noun | `a person has both hands in the air` | POS fallback must not emit `hand` |
| negative absence | `the figure did not move at all` | no positive `move` event |
| negative meta text | `from allennlp.predictors import Predictor` | no event |

Span assertions should accompany the positive tests: the recovered event must own
the action noun and its asserting carrier where applicable, while its canonical verb
must be realized by that span. Counterexamples must assert an empty event list or the
pre-existing unrelated event sequence exactly, not merely absence of one target verb.

## Expected impact and validation gate

The only numerically bounded first implementation is the four-family atomic noun
batch: at most 21 of 528 mirror-deduplicated no-event records, or 42 of 1,054 full
records, should leave the no-event pool. A larger change indicates collateral rule
reach and must be explained record by record. The typo queue has a 48/96 candidate
ceiling, but should be split into small guarded sub-batches; its ceiling is not an
expected one-shot gain. The broader 65- and 55-record diagnostics are review queues,
not promised reductions.

For each implementation batch:

1. add the positive and negative regressions above for the touched family;
2. run the complete parser test suite;
3. replay all 218 adjudicated records and require no exact verb-sequence regression;
4. export to a candidate JSONL without replacing the frozen file;
5. compare changed records after removing `M` mirrors, including spans, relations,
   parts, and repeat behavior; and
6. reject the rule if changes exceed the stated family or cannot be explained from
   caption text alone.

## Mechanical checks

- `1,054 - 526 = 528` after removing `M` motion IDs.
- Primary buckets close: `66 + 48 + 65 + 166 + 183 = 528`.
- Primary shares sum to 100.00% after rounding as shown.
- The 187/62/48/65/55 diagnostics were recomputed independently and intentionally
  remain overlapping.
- No motion/frame/pose/duration source was accessed, and the frozen JSONL, parser,
  part assignment, and tests were not modified.
