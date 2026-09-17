# Training-label audit Wave 001

## Scope and isolation

- 100 prior-unseen, non-mirror caption records; no overlap with Pilots 001/002.
- Strata: 30 uniform, 15 coreference, 15 parallel, 10 modifier scope,
  10 umbrella overlap, 10 parser no-event, 5 light carrier, and
  5 supplementary participle.
- Two stateless annotators received the same prompt.  Each saw 20 shared records
  followed by 40 disjoint records.  Neither saw parser output, prior labels,
  manifests, motion data, or the other shard.
- All annotation, adjudication, and replay files pass the structural validator.

This is a diagnostic, parser-enriched audit.  Its parser agreement must not be
reported as an unbiased full-corpus accuracy estimate.

## Annotation calibration

The two v0.4 annotations agreed on:

- event counts for 19/20 shared records;
- verb sequences for 17/20 shared records;
- 39/41 active-part sets and 38/41 normalized body-part role lists among
  verb-aligned events;
- 37/41 relations and 40/41 repeat fields.

Independent shared adjudication found that disagreement concentrated in
nominal/elliptical lemmas, uncued relation scope, inferred postures, and flag
placement.  It classified v0.4 as conditionally ready with field masking.

Two fresh reviewers then checked 20 disjoint unique records: six flagged and
four unflagged records per shard.  Core verb sequences remained unchanged in
19/20 records.  Among verb-aligned records, relations matched in 43/44 events.
Most shard-A corrections removed duplicated record-level flags whose uncertainty
was already localized on an event.

## Prompt replay decision

Prompt v0.5 encoded reusable adjudication clarifications but overgeneralized
inferred posture lemmas.  Its blind shared replay matched only 16/20 verb
sequences and was rejected for scale annotation.

Prompt v0.6 narrowed those boundaries.  Its fresh replay reached:

- 20/20 exact verb sequences and event counts;
- 50/51 active-part sets;
- 49/51 normalized body-part role lists;
- 50/51 repeat fields;
- 43/51 relation labels.

The remaining relation variance concerns semantic succession without an
explicit cue, background-configuration scope, and supplementary-participle
overlap.  These fields remain masked or require secondary review.  No further
prompt expansion is justified at this checkpoint.

## Consensus labels and masks

`labels_consensus.jsonl` contains 100 records and 243 events.  Its overlays are:

- 20 double-annotated and adjudicated records;
- 20 independently reviewed single annotations;
- 60 unreviewed single annotations.

`quality_sidecar.jsonl` contains no captions.  Current eligibility counts are:

| Field | Eligible |
|---|---:|
| Strict event inventory | 75/100 records |
| Eventhood | 221/243 events |
| Verb | 211/243 events |
| Local text | 237/243 events |
| Parts | 238/243 events |
| Relation | 214/243 events |
| Repeat | 215/243 events |

These counts express annotation certainty, not parser correctness.

## Frozen parser comparison

Against the 100-record consensus audit, the current parser has 55/100 exact raw
verb sequences.  After excluding ambiguity-masked inventories, it has 50/75.
Within mask-eligible, verb-aligned records it matches 109/118 part sets,
96/109 relation labels, and 118/119 repeat fields.

The sample intentionally enriches parser failures.  In particular, ten records
were selected because the parser emitted no events; six have mask-eligible
inventories and five of those contain an adjudicated action.  This is evidence
for a false-negative family, not an estimate that the corpus-wide no-event rate
is wrong by the same proportion.

## Candidate error families

The audit and corpus search identify the following families for later bounded
candidate review:

1. **Malformed morphology and spelling:** parser lemmas such as `outstretche`,
   `preform`, `excersis`, `scrath`, and direction-like `forwsrd`.  Corpus counts
   show that `outstretch*` and misspelled `preform*` are not isolated.
2. **Light-carrier action nominals:** warm-up, splits, catwalk, high-five, and
   kick compounds.  Rules must distinguish realized actions from purpose/path
   modifiers and ordinary contentful carriers.
3. **Modifier/umbrella duplicates:** gait plus step/stride and a concrete limb
   action plus `punching motion`.  Counterexamples with independently asserted
   steps or punches must be retained.
4. **Inferred static configurations:** useful to human annotation but often
   lemma-ambiguous.  Prefer flags/masks over broad parser invention.
5. **Uncued relation scope:** keep deferred until one global policy is chosen
   and conflicting earlier gold is re-adjudicated together.

No parser implementation rule was changed in this wave.  The next parser batch,
if started, should first build corpus-positive and counterexample candidate sets
for families 1--3 and accept only changes with bounded deltas and old-gold replay.
