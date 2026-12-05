# EventGeter: from caption-motion sequences to events

EventGeter turns a dataset of long caption-motion sequences into an event dataset. For every caption it recovers *what*
happens (the events of the caption, each with its verb, body parts, slots and order relations to the other events)
and *when* it happens (the frame window of each event in the motion).

Three components work together:

1. a **semantic event parser** splits a caption into events;
2. a per-verb **Judge** scores, frame by frame, whether each verb is being performed in the motion;
3. the **extraction** decodes the Judge maps into segments and selects one window per event under the caption's order
   constraints, then completes and cleans the windows.

This is the event-extraction part of *EventWeaver: Automatic Event Supervision for Controllable Motion Generation*.
The generators and evaluations that consume the events are in
[EventWeaver_new](https://github.com/ZhangYiZ1998/EventWeaver_new).

| Part | Code |
|---|---|
| Semantic event parser (caption to events) | `modified_tree/` (import name `newproj`), `tools/export_humanml3d_text_events.py`, `scripts/parse_texts.py`, `eventgeter/parser_bridge.py` |
| Motion preparation (motion16, 141-D Judge input) | `eventgeter/data/motion16.py`, `scripts/build_motion16.py`, `eventgeter/judge/feat141.py`, `eventgeter/motion` |
| Judge model and its three-step training | `eventgeter/judge` |
| Extraction: Judge maps, decoding, relation-constrained window selection, post-processing, direction cleaning | `eventgeter/extraction` |
| Held-out parser check | `experiments/parser_heldout` |
| A second dataset: FrankenStein (Judge trained from scratch, then extraction) | `examples/frankenstein` |

The parser keeps being improved. Events rebuilt with the current version can differ slightly from the events of the
paper; [`docs/DATA.md`](docs/DATA.md) gives the numbers.

## Usage

Every command runs from the repository root.

**1. Setup and the released Judge** (trained on HumanML3D; sizes and sha256 in [`docs/CHECKPOINTS.md`](docs/CHECKPOINTS.md))

    conda env create -f environment.yml && conda activate eventgeter
    export PYTHONPATH=$PWD PYTHONHASHSEED=0
    curl -LO https://github.com/ZhangYiZ1998/EventGeter/releases/download/v1.0/eventgeter_extraction_v1.tar
    mkdir -p checkpoints && tar -xf eventgeter_extraction_v1.tar -C checkpoints    # -> checkpoints/extraction/

**2. Motion and captions** of HumanML3D ([`docs/DATA.md`](docs/DATA.md)); motion18 comes from the official HumanML3D
preprocessing (section 1 of that document):

    python scripts/build_motion16.py --src datasets/HumanML3D/motion18 --out datasets/HumanML3D/motion16
    python scripts/parse_texts.py --texts-dir datasets/HumanML3D/texts --output parsed/events.jsonl

**3. Check the installation.** The self-test runs the extraction on 63 HumanML3D captions and compares every output with
the extraction that produced the paper's annotations (18 results, all must pass):

    python tests/extraction_selftest/run_selftest.py --export parsed/events.jsonl

**4. Extract events.** The input is one line per caption with its parsed events and the Judge head of each event
(`LINES.jsonl`, format in [`docs/EXTRACTION.md`](docs/EXTRACTION.md)):

    X="python -m eventgeter.extraction.cli"
    $X queries-from-lines --lines LINES.jsonl --out queries.jsonl
    $X score  --queries queries.jsonl --out-dir maps
    $X events --maps maps --lines LINES.jsonl --out events.jsonl --merged-out events_merged.jsonl
    $X clean  --events events.jsonl --lines LINES.jsonl --export parsed/events.jsonl --out clean.jsonl

`events.jsonl` holds one window per event (`window`, `window_kind`); `clean.jsonl` adds the direction check of events
with a direction slot. On HumanML3D, the annotations released with EventWeaver are the output of this pipeline.

**Another dataset.** [`examples/frankenstein`](examples/frankenstein/README.md) runs every step on FrankenStein:
dataset configuration, parsing, posture split, Judge vocabulary and labels, Judge training from scratch
([`docs/TRAINING.md`](docs/TRAINING.md)), the `LINES.jsonl` of the dataset (`judge_lines.py`) and extraction with
`--dataset-cfg` / `--ckpt`.

## What is and is not released

- **Released:** the code above; the Judge checkpoint and its statistics; the text-free Judge training labels (in the
  annotation package [`eventweaver_annotations_v1.tar.gz`](https://github.com/ZhangYiZ1998/EventWeaver_new/releases/download/v1.0/eventweaver_annotations_v1.tar.gz) of the EventWeaver release).
- **Not released:** HumanML3D captions or any text derived from them; AMASS and SMPL files; the LLM-annotated reference
  of the held-out parser check.

## License

MIT (`LICENSE`), except `examples/frankenstein/` (FrankenMotion's non-commercial license) and the third-party
components listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
