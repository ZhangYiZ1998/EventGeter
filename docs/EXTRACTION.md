# Event extraction

`eventgeter.extraction.cli` runs the extraction of the paper on caption-motion pairs (Section 4.2). The module
docstring documents every subcommand and file format; this page gives the order in which they run.

    X="python -m eventgeter.extraction.cli"
    $X queries-from-lines --lines LINES.jsonl --out queries.jsonl          # every (sample, Judge head) of the parse
    $X score    --queries queries.jsonl --out-dir maps                      # Judge maps (probabilities per frame and body group)
    $X segments --maps maps --queries queries.jsonl --out segments.jsonl    # D5 decoding (optional, for inspection)
    $X events   --maps maps --lines LINES.jsonl --out events.jsonl --merged-out events_merged.jsonl
    $X clean    --events events.jsonl --lines LINES.jsonl --export parsed/events.jsonl --out clean.jsonl

- `events` selects one window per event under the caption's order constraints and then completes the windows
  (repetitions, whole-sequence events, out-and-return verbs, end states). Use the fields `window` / `window_kind`
  downstream. `--merged-out` additionally merges overlapping events of the same caption that share a body group.
- `clean` applies the whole-body direction rule to events with a direction slot. It needs the parser export of the same
  captions (`scripts/parse_texts.py`).
- The released Judge assets are read from `$EVENTGETER_CHECKPOINTS/extraction` and checked against
  `eventgeter/extraction/configs/ASSETS.json` on every run; motion is read from `$EVENTGETER_MOTION16`.

**Input `LINES.jsonl`.** One line per caption: `{record_id, sample_id, caption, events: [{verb, head, rel, local_text}]}`,
where `head` is the Judge head an event maps to (v3 convention of parser 6717271). A standalone builder of the
HumanML3D `LINES.jsonl` is not part of this release. `examples/frankenstein/judge_lines.py` implements the same
per-event rules for a configured dataset.

**Another dataset.** `score`, `segments`, `events` and `queries-from-lines` take `--dataset-cfg` (motion directory),
`--ckpt` (a Judge trained on that dataset), `--mask-file`, `--decode-params` and `--verb-stats`. See
`examples/frankenstein`.

## Self-test

`tests/extraction_selftest/run_selftest.py` runs the extraction on a fixed set of HumanML3D captions (51 captions with
117 Judge queries, 12 mirrored captions) and compares every output exactly with the output of the extraction that
produced the paper's annotations: Judge maps, segments, events, merged events, direction cleaning. No caption text is
shipped; the test restores the inputs from your parser export and checks each restored line against a hash of the
original. It needs the Judge assets, motion16 and the parser export of all HumanML3D captions:

    python scripts/parse_texts.py --texts-dir datasets/HumanML3D/texts --output parsed/events.jsonl
    python tests/extraction_selftest/run_selftest.py --export parsed/events.jsonl

It prints 18 results (9 checks, each with a control that must differ) and exits with 0 when all pass. CPU, a few
minutes.

## How this code was checked

The extraction was compared with the frozen extraction release that produced the paper's annotations, on the same
inputs: 16 checks covering scoring, decoding, selection, the merged output, the post-processing rules and the direction
cleaning, each with a control that must differ. The NLTK hiding of the parser bridge is checked with a fake `nltk`
package (the parse changes when the parser binds it, and is unchanged when loaded through the bridge).
