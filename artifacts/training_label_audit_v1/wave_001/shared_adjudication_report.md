# Wave 001 shared adjudication report

Verdict: **conditionally ready with field masking**. Caption-level event inventory is mostly stable, but singly annotated bulk labels should mask fields marked by review flags, plus uncued supplementary-participle relation/group fields and inferred lemmas/triggers from verbless nominal postures. Those fields still require dual annotation or adjudication.

## Material disputes

| Record | Resolution | Cause | Reusable clarification |
|---|---|---|---|
| `013574` | `jump up` uses trajectory and semantic `seq`; the light-carrier recurrence triggers on `that jump`, has no cardinal `repeat_count`, and is `after` via `before`. | Prompt ambiguity | State explicitly whether ordinal phrases such as `a second time` populate `repeat_count`; v0.4 currently defines cardinal counts but not ordinals. |
| `000856` | `liftng` is corrected to `lift`; it overlaps the jump because the supplementary limb lift is constitutive of the described jump. | Prompt ambiguity | Add a positive example of a supplementary participle whose semantics entail overlap, including allowed use of the participle itself as `parallel_groups.cue_text`. |
| `000177` | Treat `gives ... a high-five` as a light-carrier idiom: lemma `high_five`, trigger `a high-five`. | Prompt ambiguity | Name conventional `give + action nominal` idioms as light carriers and specify underscore normalization for action nominals. |
| `005136` | `each shoulder` denotes both shoulders; `with ... arms ... outstretched` overlaps shoulder movement. | Annotator error | Clarify that distributive `each` over paired anatomy maps to `side="both"` despite a singular surface noun. |
| `002784` | Keep contradictory `moves ... no movement` with event-level `ambiguous_eventhood`; do not duplicate the same uncertainty at record level. | Annotator error | Reserve record flags for omitted candidates or group-wide uncertainty, not duplication of an already localized event flag. |
| `001922` | Group `walk` and constitutive `place`; keep `arms out` outside the flat group with `ambiguous_lemma`; retain record flags for omitted `keep balance` eventhood and hub-shaped scope. | Prompt ambiguity | Provide a canonical hub-scope example showing how a background posture is represented when it overlaps a gait but not provably every gait subevent. |
| `002674` | The verbless middle conjunct recovers `raise` with the full elliptical phrase as trigger; its unsided target hand remains ambiguous. | Prompt ambiguity | Define trigger boundaries for gapped predicates and whether same-clause anatomy counts as a coreference antecedent. |
| `011468` | Keep `walk`, `lead`, and light-carrier `scratch`; do not assert `lead`/`scratch` overlap, and flag the damaged local text and relation. | Prompt ambiguity | Add an example distinguishing `V-ing ... making an X motion` as an independent light-carrier assertion from an `in an X motion` modifier. |
| `007031` | In `leans back`, `back` is directional, not an explicit anatomy mention. | Annotator error | Explicitly distinguish directional `back` from anatomical possessive/determiner contexts. |
| `011840` | Initial `stand` and `arms out` overlap; the listed stair actions are sequential; `stop` ends locomotion; `hands at sides` is a separate ambiguous inferred posture. Include literal `sides` as targets. | Prompt ambiguity | Specify treatment of `stop with NP at location`, active parts for cessation of locomotion, and whether body-region nouns such as `side(s)` belong in anatomy. |
| `001622` | Light-carrier `makes a figure 8 motion` yields general lemma `move`, with `ambiguous_lemma`; `trace` is not uniquely licensed. | Prompt ambiguity | Supply a fallback lemma rule for path-shape action nominals lacking an overt motion verb. |
| `012754` | Include `away from the camera` in the step event's local text because it further specifies trajectory. | Annotator error | Reiterate that contiguous directional modifiers belong in `local_text` even when an earlier substring already identifies the event. |
| `009975` | Nominal `stance` maps to flagged `stand`; `keeping` overlaps `turn`, with no separate relation cue; literal `sides` are targets. | Prompt ambiguity | Standardize triggers/flags for verbless posture nominals and whether a supplementary predicate token doubles as relation evidence. |

## Readiness rationale

The two annotations agree strongly on overt predicates, repetitions, explicit temporal cues, and most active parts. Remaining instability is concentrated in relation/parallel scope without explicit cues, nominal or elliptical trigger/lemma recovery, and marginal anatomy/coreference. Bulk single annotation is therefore suitable only if those uncertain fields are masked from training (or routed to adjudication); unmasked full-schema labels are not yet reliable enough.
