# HumanML3D text-event export v1

This directory stores a deterministic, caption-only export produced by
`tools/export_humanml3d_text_events.py`. It does not inspect motion arrays or assign motion-frame
boundaries.

Each nonblank HumanML3D text line becomes one JSONL record. Records are stably ordered by source
filename and zero-based source-line index. Every event contains:

```json
{
  "event_id": "e0",
  "verb": "walk",
  "local_text": "walk forward",
  "duration": null
}
```

The actual records also retain parser token spans, modifiers, body-part hints, relation metadata,
semantic slots, and explicit parallel-group membership. `duration` must remain `null` during this
text-only stage. Its numeric value and unit will be defined and filled only after motion
segmentation.

Generate the full local export from the snapshot root with:

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir ../paper_code_release/datasets/HumanML3D/texts \
  --output artifacts/humanml3d_text_events_v1/events.jsonl
```

The adjacent `events.manifest.json` records parser settings, environment details, source hashes,
counts, verb/relation distributions, the corpus fingerprint, and the JSONL SHA-256 digest. Existing
outputs are protected unless `--force` is passed.

## Current validated export

The 2026-09-16 full run contains:

- 29,232 source text files and 87,387 physical lines.
- 87,386 nonblank JSONL records; one blank source line was skipped.
- 186,691 parsed events, all with `duration: null`.
- 16,442 explicit parallel groups.
- 1,012 records with no extracted event. These records are retained and marked
  `no_event_extracted` for review; they include invalid/no-action captions as well as spelling,
  nominal-action, and unsupported-expression cases.

The JSONL SHA-256 digest is
`cd16e1e03671c3a891a99e1b2f7bd4102bc98df823d7ce81f7b76b23515bafaf`.

All 218 saved adjudicated records were found in the export. Exact core-verb sequence agreement is
207/218, matching the final ten-wave checkpoint. Enabling NLTK 3.9.1 instead of the frozen local
heuristic backend reduced this agreement to 181/218, so NLTK was not used for this export.

The post-export full-corpus audit and eight accepted optimization batches are
recorded under `audit_full_corpus_v1/`. They preserve the 218-record checkpoint
while correcting source spans, bounded false triggers and morphology, attached
carriers, four atomic action nouns, explicit hand side, guarded light-`take`
action nouns, and a narrow explicit-`then` relation boundary.

These files contain verbatim HumanML3D captions. Do not publish them unless the dataset's
redistribution terms permit it.
