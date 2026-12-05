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

## Setup

    conda env create -f environment.yml && conda activate eventgeter
    export PYTHONPATH=$PWD PYTHONHASHSEED=0

## From a long-sequence dataset to an event dataset

1. **Motion**: build motion16 from your HumanML3D copy ([`docs/DATA.md`](docs/DATA.md), section 1).
2. **Parse** the captions ([`docs/DATA.md`](docs/DATA.md), section 2).
3. **Judge**: download the released Judge ([`docs/CHECKPOINTS.md`](docs/CHECKPOINTS.md)) or train it
   ([`docs/TRAINING.md`](docs/TRAINING.md)).
4. **Extract** the events ([`docs/EXTRACTION.md`](docs/EXTRACTION.md)).

On HumanML3D, the annotations released with EventWeaver are the output of this pipeline. For another dataset,
[`examples/frankenstein`](examples/frankenstein/README.md) runs every step on FrankenStein: Judge configuration,
vocabulary and labels, Judge training, and extraction.

## What is and is not released

- **Released:** the code above; the Judge checkpoint and its statistics; the text-free Judge training labels (in the
  annotation package [`eventweaver_annotations_v1.tar.gz`](https://github.com/ZhangYiZ1998/EventWeaver_new/releases/download/v1.0/eventweaver_annotations_v1.tar.gz) of the EventWeaver release).
- **Not released:** HumanML3D captions or any text derived from them; AMASS and SMPL files; the LLM-annotated reference
  of the held-out parser check.

## License

MIT (`LICENSE`), except `examples/frankenstein/` (FrankenMotion's non-commercial license) and the third-party
components listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
