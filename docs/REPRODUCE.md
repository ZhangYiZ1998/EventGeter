# Reproducing the event extraction of the paper

The paper is *EventWeaver: Automatic Event Supervision for Controllable Motion Generation*; its generators and
evaluations are in [EventWeaver_new](https://github.com/ZhangYiZ1998/EventWeaver_new). Every command below runs from the
repository root with `PYTHONPATH=$PWD PYTHONHASHSEED=0`.

| Paper | What to run | Details |
|---|---|---|
| Event extraction and the HumanML3D event set (Sections 4.1-4.3, Appendix A): parsing, Judge, extraction | `scripts/parse_texts.py`; `eventgeter.judge.training` or the released Judge; `eventgeter.extraction.cli`. The annotations released with EventWeaver are the output | [`DATA.md`](DATA.md), [`TRAINING.md`](TRAINING.md), [`CHECKPOINTS.md`](CHECKPOINTS.md), [`EXTRACTION.md`](EXTRACTION.md) |
| Held-out parser check (appendix) | `experiments/parser_heldout` (the reference annotation is not distributed) | its [`README.md`](../experiments/parser_heldout/README.md) |
| Events of the FrankenMotion annotation substitution (Section 5b, Appendix I) | `examples/frankenstein` | its [`README.md`](../examples/frankenstein/README.md) |

## How this code was checked

Each component was taken from the code that produced the paper's annotations and compared with it on the same inputs,
with a control that must differ:

- **Extraction:** 16 checks against the frozen extraction release (scoring, decoding, selection, merged output,
  post-processing, direction cleaning).
- **Parser:** parsing all HumanML3D captions with this repository gives a byte-identical output, and the same recorded
  source hashes, as the parser at commit `05acb33`. Loading through `eventgeter/parser_bridge.py` hides NLTK (checked
  with a fake `nltk` package).
- **Judge training:** the three-step chain (stage 1, stage 1 warm start, stage 2) on short runs, value by value.
- **FrankenStein:** see [`examples/frankenstein/README.md`](../examples/frankenstein/README.md).
- **motion16:** 3,000 rebuilt files bitwise equal to the authors' cache.
- **Not re-run:** full Judge trainings (the comparisons above cover the code paths, not the compute).
