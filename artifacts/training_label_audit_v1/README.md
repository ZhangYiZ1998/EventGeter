# Training-label semantic audit v1

This audit evaluates whether caption-only events are reliable enough to serve as
training labels. It does not use motion, frame, pose, or duration evidence. The
current full export is a frozen comparison baseline; new rules must first pass a
parser-blind gold sample and a bounded full-corpus delta review.

The first `pilot_001/` batch contains 24 prior-unseen, non-mirror captions for
prompt tuning. Annotators receive only record IDs and verbatim captions. The
pilot deliberately mixes known diagnostic families with fresh random records;
it is not an unbiased accuracy estimate. A larger held-out stratified sample
will be built only after the prompt passes this pilot.

Prompt v0.1 exposed one policy collision: its modifier rule caused light
`do/make/take` carriers to be labeled instead of the asserted semantic action.
An independent review localized the problem. Addendum v0.2 distinguishes a
modifier (`arms in a running motion`) from an assertion (`doing a squatting
motion`) and clarifies that a supplementary participle alone does not force a
parallel relation. A fresh annotator must replay the same pilot before scaling.

The v0.2 replay fixed the light-carrier collision but exposed inconsistent
paraphrase normalization of ordinary content verbs and recurring relation-cue
and anatomy-role disagreements. Independent adjudication therefore rejected
scaling v0.2. Addendum v0.3 anchors ordinary verbs to their surface lemma,
defines minimal relation cues and anatomy roles, and is tested on a new 20-record
double-annotation pilot rather than repeatedly fitting Pilot 001.

Pilot 002 reached 19/20 exact core-verb sequences between two independent
annotators; all systematic ordinary-verb paraphrase disagreements disappeared.
Its adjudication found four remaining production clarifications rather than new
parser semantics: cessation result postures, counted gait-unit repetition,
unsided plural anatomy, and path-return `again`. These are incorporated in
addendum v0.4, which is the first prompt eligible for scaled annotation.

Wave 001 scales this workflow to 100 prior-unseen records.  Two stateless
annotators each labeled 60 records: the first 20 were shared calibration cases,
and the remaining 40+40 were disjoint.  Shared agreement was 17/20 exact verb
sequences.  Independent adjudication concluded that v0.4 was usable only with
field masking.  Two additional 10-record reviews found 19/20 exact verb
sequences against the original single annotations; most corrections were flag
locality rather than event inventory.

The first v0.5 replay was rejected because an inferred-posture clarification
overgeneralized and reduced shared verb agreement to 16/20 against adjudication.
The narrow v0.6 correction restores 20/20 verb sequences, 50/51 active-part
sets, 49/51 normalized body-part role lists, and 50/51 repeat fields.  Relation
agreement remains 43/51 because uncued sequence and overlap scope are not stable
enough for unmasked supervision.  Addenda v0.4, v0.5, and v0.6 therefore form
the current scale-annotation prompt, with v0.6 as the newest authority.

`wave_001/labels_consensus.jsonl` merges the shared adjudication, 20 reviewed
unique records, and 60 unreviewed single annotations.  Its caption-free
`quality_sidecar.jsonl` records provenance and field-level training masks.  See
`TRAINING_USE_POLICY.md` before using these labels in a model.

Stable principle: do not add parser complexity for isolated abnormalities. A
rule must address a repeatable, training-relevant error family, admit a local
explanation and counterexamples, and produce a reviewable corpus delta.
