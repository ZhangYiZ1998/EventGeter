# Semantic event parser snapshot

This is a standalone snapshot of the caption-only semantic event parser developed in
`paper_code_release`. It turns an English motion description into an ordered list of textual
events: canonical verbs, event-local text spans, temporal/parallel relations, repetition cues,
semantic slots, and coarse active-body-part hints.

The parser is deterministic and rule based. It does **not** use an LLM, inspect motion arrays, or
infer frame ranges, durations, or ground-truth movement from pose data. The snapshot was extracted
from repository commit `35260b6` at the final Wave-10 checkpoint on 2026-09-14.

## Five-minute start

Run all commands from this directory.

### 1. Check the preserved import layout

The package retains its original import name, `newproj`. That name is provided by the preserved
relative symlink:

```text
modified_tree/datasets/newproj -> ../common/event_processing
```

Git and `tar` preserve this symlink. If it is lost while copying files, recreate it with:

```bash
ln -s ../common/event_processing modified_tree/datasets/newproj
```

### 2. Parse a caption

The core parser uses only the Python standard library. Python 3.10 or newer is required.

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python - <<'PY'
import json

from newproj.data.motion_event_parser import parse_motion_text_events

record, events = parse_motion_text_events(
    "a person raises the right hand, then walks forward",
    open_vocab=True,
    use_caption_nlp=True,
)

print("tokens:", record.lemma_tokens)
print(json.dumps([event.to_dict() for event in events], indent=2))
PY
```

This produces two events in textual order. The first is `raise`, with a right-hand part hint; the
second is `walk`, with `relation_to_prev="then"` and a lower-body hint. Token and span indices are
zero based.

For general caption analysis, the recommended starting settings are:

```python
open_vocab=True
use_caption_nlp=True
```

`open_vocab=True` allows predicates outside the built-in `verb2parts` dictionary. This project is
not restricted to the historical 74 generator verbs. `use_caption_nlp=True` is particularly useful
for HumanML3D records because it ignores their supplied lemma/POS sequence and reparses the caption
locally; the supplied tags are often noisy and should be treated only as optional evidence.

## Installation and optional dependencies

Core event parsing has no required third-party package. A minimal isolated environment is:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

The following features have extra dependencies:

- Active-part mask helpers and the complete regression suite require PyTorch.
- Local POS tagging and WordNet lemmatization can optionally use NLTK. The parser
  defaults to deterministic local token and morphology rules even when NLTK is
  installed; pass `use_optional_nltk=True` to opt into it.

Install them only if those features are needed:

```bash
python -m pip install torch
python -m pip install nltk
python -m nltk.downloader averaged_perceptron_tagger_eng wordnet
```

The snapshot was verified with Python 3.13.5 and PyTorch 2.13.0+cu130, without NLTK installed.
Opting into NLTK can change token lemmas or POS evidence, so pin the Python/NLTK versions and NLTK
resources when exact reproducibility matters. Simply installing NLTK no longer changes default
parser output.

## Main Python API

```python
from newproj.data.motion_event_parser import parse_motion_text_events

record, events = parse_motion_text_events(
    raw_line,
    file_id=None,
    line_idx=None,
    allowed_verbs=None,
    open_vocab=False,
    use_caption_nlp=False,
    use_optional_nltk=False,
)
```

Arguments:

- `raw_line`: either a plain caption or one complete HumanML3D text record.
- `file_id`, `line_idx`: optional source provenance stored on the returned record.
- `allowed_verbs`: optional canonical-verb allow-list. `None` uses the full `verb2parts` mapping;
  an empty iterable permits no verbs. An explicit allow-list takes precedence over `open_vocab`.
- `open_vocab`: enables conservative POS/morphology-supported discovery of verbs outside
  `verb2parts`.
- `use_caption_nlp`: ignores any supplied HumanML3D lemma/POS field and processes the caption with
  deterministic local rules by default.
- `use_optional_nltk`: opts into installed NLTK POS/WordNet evidence during caption processing;
  leave false for environment-independent default output.

The return value is `(ParsedTextLine, list[MotionEvent])`. Events are ordered by textual trigger
position, not reconstructed chronological order.

For multiple lines, `iter_text_lines(...)` exposes the same options and lazily yields one
`(record, events)` pair for each nonblank line. Its `line_idx` retains the original zero-based line
number, including skipped blank lines.

## Accepted input forms

Plain caption:

```text
a person raises the right hand, then walks forward
```

HumanML3D-style record:

```text
caption#lemma/POS lemma/POS ...#from_tag#to_tag
```

For a tagged record, `use_caption_nlp=False` preserves the provided lemma/POS evidence.
`use_caption_nlp=True` retains the raw record and optional time tags but recomputes text tokens from
the caption. The optional `from_tag` and `to_tag` values are stored as seconds; they are not turned
into frame indices and do not affect event extraction.

## Output schema

`ParsedTextLine` contains:

- `raw_line`: original input string.
- `caption`: caption before the first `#`.
- `lemma_tokens`, `pos_tags`, `tagged_tokens`: position-aligned textual evidence.
- `f_tag`, `to_tag`: optional HumanML3D subclip times, or `None`.
- `file_id`, `line_idx`: optional caller-supplied provenance.

Each `MotionEvent.to_dict()` contains:

- `verb`: normalized/canonical core predicate. Open-vocabulary verbs are allowed.
- `trigger_lemma`: normalized token that triggered the event.
- `trigger_idx`: trigger position in the caption's normalized token sequence.
- `local_text`: text assigned to this event.
- `modifier_text`: event-local modifiers separated from the trigger where possible.
- `parts_hint`: zero or more names from `spine`, `lhand`, `rhand`, and `lower`.
- `relation_to_prev`: relation of this event to the previous textual event: `parallel`, `before`,
  `after`, `then`, `seq`, or `null`.
- `local_start`, `local_end`: inclusive global token span for `local_text`.
- `trigger_local_start`, `trigger_local_end`: inclusive trigger offsets inside `local_text`.
- `slots`: structured evidence when present, such as `side`, `manner`, `direction`, `body_parts`,
  `effector`, `target_relation`, `target`, `repeat_count`, `aspect`, `modality`, `simulation`,
  `evidential`, `modifier_actions`, `complement_action`, or phrase-alias metadata.

An attached action that describes how the core event is performed is retained in
`slots.modifier_actions` instead of being emitted as a second event. For example,
“moves the arms in a punching motion” keeps `move` as the core event and stores `punch` as:

```json
{
  "verb": "punch",
  "trigger_text": "punching",
  "trigger_start": 8,
  "trigger_end": 8,
  "phrase_start": 6,
  "phrase_end": 9,
  "construction": "in_motion"
}
```

The same field preserves counted gait units such as `stride` in “walks taking two strides”, using
`construction="counted_gait_unit"`. A modifier action is not an independent event: it has no
duration, relation, parallel membership, or body-part label of its own.

An explicit attached posture can use the same slot: “walks forward while squatting” produces
one `walk` event whose `local_text` includes `while squat`, and a `squat` modifier action with
`construction="while_posture"`. This guarded interpretation requires a non-finite subordinate
posture (`squatting`/`crouching`/`crouched`), a locomotion owner, an explicit `while/whilst` cue,
and overlapping lower-body parts. Merely sharing a body region does not merge independently
asserted actions: “walk while kicking” and “walk while they squat” remain separate events.

### Non-finite complement and carrier policy

English catenative/open-complement constructions can contain two verb forms without denoting two
independently timed motion events. The parser therefore uses a closed, corpus-audited carrier
policy rather than assuming either that the first verb is always the head or that every `to V` /
`V-ing` pair should merge:

| Construction family | Event head | Retained evidence |
|---|---|---|
| `begin/start/continue/keep/resume + V` | concrete `V` | `slots.aspect` |
| `attempt/intend/try + V` | concrete `V` | `slots.modality` |
| `pretend/simulate/mimic/practice + V` | concrete `V` | `slots.simulation` |
| `appear/seem + V` | concrete `V` | `slots.evidential` |
| `use <body part> to V` | concrete `V` | effector and side slots |
| `move/lift/raise/lower/bring/extend <body part> to V` | concrete `V` | carrier in `slots.modifier_actions` |
| `stop/finish/cease/quit V-ing` | termination verb | affected action in `slots.complement_action` |

Nested carriers remain one event. The nearest carrier stays in the scalar slot,
while repeated carriers of the same class are preserved outside-in in a chain;
for example, “continues to start jumping” yields core `jump`,
`aspect="start"`, and `aspect_chain=["continue", "start"]`.

For example, “moves the legs to kick” produces one `kick` event. Its `move` setup is stored with
`construction="body_part_purpose_carrier"`, and its lower-body evidence is inherited by `kick`.
The anatomy requirement prevents an unrelated purpose clause from collapsing: “moves forward to
kick” remains `move` followed by `kick`.

Termination has the opposite head direction. “Stops punching” produces one `stop` event with
`complement_action.verb="punch"`; the complement also supplies the hand-part hint. In contrast,
“stops to wave” means stopping in order to wave and remains two sequential events. Explicit
punctuation, a new subject, or temporal markers likewise prevent attachment. These policies cover
the frequent HumanML3D families; they are not intended as an exhaustive English verb-pattern list.

Parser evidence provenance is available separately through `event.provenance_dict()` or
`event.to_dict(include_provenance=True)`. Default `to_dict()` output remains semantic-only.

Independent parallel actions are represented as separate events connected by
`relation_to_prev="parallel"`; the attached-posture case above is a deliberate
modifier-slot exception.
Repetition counts describe textual instructions (for example, “three times”), not observed cycles
in a motion sequence.

## Resolving active body parts

To convert an event dictionary to the generator's four-channel body-part mask, install PyTorch and
use:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python - <<'PY'
from newproj.active_parts import event_to_active_parts_mask4
from newproj.data.motion_event_parser import parse_motion_text_events

_, events = parse_motion_text_events(
    "a person raises the right hand",
    open_vocab=True,
    use_caption_nlp=True,
)

print(event_to_active_parts_mask4(events[0].to_dict()))
PY
```

The fixed mask order is:

```text
[spine, left_hand, right_hand, lower]
```

`event_to_active_parts_mask4(event, fallback_to_verb=True)` first uses event-local body-part
semantics, then optionally falls back to the verb mapping. For inference code that must always
receive a nonempty mask, `resolve_event_active_parts_mask4_for_infer(event)` uses all four parts as
the final conservative fallback.

The underlying dictionaries live in
`modified_tree/common/data_utils/common/part_assign.py`:

- `phrase2part` values use `[spine, lhand, rhand, lleg, rleg, orient, traj]`.
- `verb2parts` values use `[spine, hands, legs, orient, traj]`.

Do not confuse either representation with the four-channel generator mask.

## Batch processing to JSONL

The following command reads one caption or HumanML3D record per line and writes one JSON object per
nonblank input line:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python - captions.txt events.jsonl <<'PY'
import json
import sys
from pathlib import Path

from newproj.data.motion_event_parser import parse_motion_text_events

source_path = Path(sys.argv[1])
output_path = Path(sys.argv[2])
rows = []

for line_idx, raw_line in enumerate(source_path.read_text(encoding="utf-8").splitlines()):
    if not raw_line.strip():
        continue
    record, events = parse_motion_text_events(
        raw_line,
        file_id=source_path.stem,
        line_idx=line_idx,
        open_vocab=True,
        use_caption_nlp=True,
    )
    rows.append({
        "file_id": record.file_id,
        "line_idx": record.line_idx,
        "caption": record.caption,
        "lemma_tokens": record.lemma_tokens,
        "pos_tags": record.pos_tags,
        "events": [event.to_dict() for event in events],
    })

with output_path.open("w", encoding="utf-8") as handle:
    for row in rows:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
PY
```

## Full HumanML3D text-only export

Use the dedicated exporter when processing every text file rather than an ad hoc caption list:

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir ../paper_code_release/datasets/HumanML3D/texts \
  --output events.jsonl \
  --quality-output quality.jsonl
```

The default full-corpus policy is `open_vocab=True` plus local caption processing. HumanML3D's
supplied lemma/POS sequence is retained only in the source dataset and is not trusted as the
primary parse. Pass `--trust-humanml-tags` only for a deliberate comparison run.

The exporter keeps every nonblank input line, stable source provenance, token evidence, parser
events, and explicit parallel groups. Every event is augmented with:

```json
{
  "event_id": "e0",
  "duration": null,
  "is_parallel": false,
  "parallel_group_id": null
}
```

`duration` is intentionally unfilled and has no assumed unit at this stage. Motion segmentation
can populate it later and must define the unit in the adjacent manifest. Records for which no event
is extracted are preserved with an empty `events` list and the review flag `no_event_extracted`;
they are never silently discarded.

The output is written atomically. Existing files are protected unless `--force` is supplied. The
generated manifest records corpus/output fingerprints, parser source hashes, NLP backend details,
settings, counts, and verb/relation distributions. When `--quality-output` is supplied, a second
caption-free JSONL and manifest are generated automatically. Validate the paired files with:

```bash
python tools/validate_text_event_quality_sidecar.py \
  --events events.jsonl \
  --quality quality.jsonl \
  --quality-manifest quality.manifest.json
```

The automatic sidecar contains categorical field sources, evidence levels, Boolean training masks,
review flags, and hashes binding every row/event to the semantic file. It deliberately contains no
numeric confidence: rule provenance has not been calibrated as a probability of correctness. See
`artifacts/humanml3d_text_events_v1/README.md` for the frozen export in this snapshot.

The audited controlled-policy candidate and its automatic sidecar are in
`artifacts/humanml3d_text_events_v2/`. Its schema remains compatible with v1, but the label policy
is versioned separately; see its README and `audit_v2.md` before using it for weak supervision.
The saved v2 export is frozen: later parser fixes to polyfunctional `back`/`step` contexts
and guarded nominal uses of `place`, `row`, `circle`, `drink`, and `rail` are covered by
regression tests but are **not** reflected in that JSONL or its paired quality sidecar.
Run a new versioned export before using those later fixes as corpus-wide training labels; do not
overwrite the audited v2 files or reuse their hashes.

A bounded review against the frozen non-mirrored captions found noun-frame false events
in `in one place`/`from one place`, `in circles`, `in a row`, `a drink` as an object,
and `a railing` as a support. The guarded rules remove these extra events while keeping
predicates such as `places a hand`, `rows a boat`, `circles a chair`, and `takes a
drink`. The `having` inflection is also normalized to `have`, preventing a spurious
`hav` event. Ambiguous action nouns such as `the sign of the cross` are not globally
suppressed: in some captions they denote the described hand gesture.

The frozen `events.jsonl` is tracked with Git LFS because it is larger than
GitHub's normal per-file limit. Install Git LFS before cloning or pulling this
repository if the complete export is required. Reproducible
`candidates/*.events.jsonl` intermediate files are intentionally ignored; their
manifests and audit reports remain versioned.

## Training-label quality audit

`artifacts/training_label_audit_v1/` contains the caption-only label audit used
to decide how parser output can serve as weak training supervision. Wave 001
contains 100 records with three provenance tiers: 20 double-annotated and
adjudicated, 20 independently reviewed, and 60 single-annotated unreviewed.

Semantic labels and quality metadata are deliberately separate:

- `wave_001/labels_consensus.jsonl` stores event labels.
- `wave_001/quality_sidecar.jsonl` stores record provenance and field-level
  masks for eventhood, verb, local text, parts, relation, and repetition.
- `TRAINING_USE_POLICY.md` defines how those masks should gate training losses.

The audit masks are derived automatically from adjudicated review flags. The exporter can now
derive a separate automatic sidecar for the complete parser output from deterministic text-rule
provenance. These two sidecars are not interchangeable: human-review provenance is stronger than
an automatic rule-source label.

In the v2 candidate, all nonempty automatically inferred `modifier_actions` lists have a false
strict modifier mask and a false record-inventory mask until their semantic role is reviewed.

## Comparing against the saved annotation set

`artifacts/text_event_gold/` contains the pilot and ten blind/adjudicated development waves, their
prompts, parser snapshots, validators, and review notes. These annotations use a research gold
schema designed for comparison and are **not** identical to `MotionEvent.to_dict()`.

To recreate the four parser baselines associated with annotation input records:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python artifacts/text_event_gold/extract_parser_baselines.py \
  INPUT.jsonl \
  --texts-dir /path/to/HumanML3D/texts \
  --output baselines.jsonl
```

`INPUT.jsonl` must contain `record_id` and `caption`. A record ID has the form
`humanml3d:v1:MOTION_ID:lLINE_INDEX`. The script deliberately verifies that the supplied caption
exactly matches the referenced local HumanML3D text line. The snapshot does not bundle the complete
HumanML3D `texts/` directory; provide a locally obtained copy whose redistribution terms you obey.

The adjudicated files are development/evaluation evidence for refining this rule set, not a claim
of general benchmark accuracy. At the final checkpoint, aggregate agreement over Waves 1–10 was:

- Exact verb sequence: 207/218 records.
- Relation label: 465/491 aligned events (186/207 records fully exact).
- Active-part set: 483/491 aligned events.
- Repetition interpretation: 490/491 aligned events.

See `context/SUBAGENT_HANDOFF.md` for wave-by-wave results, adjudication policies, known residuals,
and recorded artifact hashes.

## Verification

Install PyTorch, then run the 108-test parser regression suite and 5 sidecar tests from this
directory:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python modified_tree/common/event_processing/tests/test_motion_event_parser.py
python tools/tests/test_text_event_quality.py
```

The expected results are `Ran 108 tests ... OK` and `Ran 5 tests ... OK`.

To verify that attached carriers and complements are not also emitted as duplicate top-level
events, run the caption-only full-corpus integrity audit against a local HumanML3D checkout:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python tools/audit_catenative_event_integrity.py \
  --texts-root /path/to/HumanML3D/texts
```

The 2026-10-01 audit examined all 87,386 nonempty text lines, selected 23,436 carrier-relevant
lines, and found no leaked carrier events, leaked complement events, residual foldable event pairs,
invalid spans, or non-JSON event fields. Its compact result is preserved in
`artifacts/catenative_integrity_audit_v1.json`.

Replay the saved 218-record text-event checkpoint with:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python tools/evaluate_saved_text_event_gold.py --expect-final-checkpoint
```

The `--expect-final-checkpoint` gate applies to the frozen pre-modifier policy. The current
controlled candidate intentionally re-adjudicates one record: `move ... in a jabbing motion` is now
represented as core `move` plus modifier `jab`, whereas the old gold promoted `jab` to the core
event. Consequently the current replay is 206/218 rather than 207/218; this is a documented policy
version difference, not an unnoticed regression. The caption-free v2 policy overlay restores the
equivalent replay gate without editing the original adjudicated shard:

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python tools/evaluate_saved_text_event_gold.py --policy-v2 --expect-final-checkpoint
```

See `artifacts/humanml3d_text_events_v2/audit_v2.md` for the full delta and known residuals.

Validated source hashes at extraction time:

- `motion_event_parser.py`: `a2da2eef9dfd2b3daccd32e050d92dabf485bb3f4d4286f557d391734bdf2298`
- `active_parts.py`: `574461c9292a876a073fb43a99f643feb2f718049d06e6b8e4a41df36fedfacb`
- `part_assign.py`: `c9124f1391e0cf986aca7cbf07dbc351bd8068c4d5f1c80619f9c9fb4e4bc678`

## Known limitations

- This is a rule-based English caption parser. Unusual grammar, misspellings, implicit actions,
  long-distance coreference, and ellipsis can still produce missed or extra events.
- Open-vocabulary discovery is conservative and remains dependent on POS/morphological evidence; it
  does not make arbitrary unseen predicates reliable.
- Temporal relations are intentionally conservative. Uncued adjacent actions may remain `seq` or
  unresolved rather than receiving a stronger chronological label.
- Body-part output is semantic text evidence, not a measurement of joints that moved. The four-part
  generator mask is necessarily coarse.
- Event order follows trigger occurrence in the sentence. It is not a full temporal-logic graph.
- The parser does not read motion arrays and does not output motion frames, durations, phase
  boundaries, or physically verified overlaps.

Review the deliberate residual-policy decisions in `context/SUBAGENT_HANDOFF.md` before extending
rules from a small number of examples. The safest workflow is to add adjudicated examples, encode a
generalizable rule, and add a focused regression test.

## Snapshot contents

- `modified_tree/common/event_processing/`: complete final event-processing package, including the
  parser, active-part resolver, training/inference integration code, and regression tests.
- `modified_tree/common/data_utils/common/`: shared body-part dictionaries and utilities.
- `modified_tree/datasets/newproj`: compatibility symlink for the original package imports.
- `artifacts/text_event_gold/`: pilot data, ten blind/adjudicated waves, prompts, validators, parser
  snapshots, and review notes.
- `semantic_tracked_changes.patch`: Git patch for the three tracked source files changed by this
  work. Tests and annotation artifacts are preserved as files rather than embedded in the patch.
- `head_originals/`: unmodified versions of the corresponding files from commit `35260b6`.
- `context/`: repository navigation, the complete checkpoint/handoff record, and the pre-restore
  `.gitignore`.

## Data and publication notice

Files under `artifacts/text_event_gold/` contain verbatim HumanML3D captions. Do not publish those
artifacts until the applicable dataset redistribution terms permit it. The full HumanML3D text
dataset is intentionally absent from this snapshot.

This snapshot does not itself grant a new license for the source code, model assets, HumanML3D
captions, or upstream dependencies. Before redistribution, consult the parent repository's
path-specific license/provenance documentation and the licenses of all external data and code.

## Restoring the work into the parent repository

Either copy files from `modified_tree/` back to their corresponding `paper_code_release` paths, or
apply `semantic_tracked_changes.patch` to repository commit `35260b6` and separately restore the
tests and annotation artifacts. Inspect the patch first, preserve unrelated working-tree changes,
and rerun the regression suite after restoration.
