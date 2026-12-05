# Data

HumanML3D captions and AMASS motions cannot be redistributed, so this repository ships code that rebuilds everything
from your own copies.

| You provide | Where it goes (default; environment variable) |
|---|---|
| HumanML3D (official preprocessing output and `texts/`) | `datasets/HumanML3D/` |
| SMPL neutral body model ([smpl.is.tue.mpg.de](https://smpl.is.tue.mpg.de)) | `datasets/smpl/smpl/SMPL_NEUTRAL.pkl` (`EVENTGETER_SMPL_DIR`, or the file itself via `EVENTGETER_SMPL_MODEL`) |
| For Judge training only: `splits/` and `judge_train/` of the annotation package [`eventweaver_annotations_v1.tar.gz`](https://github.com/ZhangYiZ1998/EventWeaver_new/releases/download/v1.0/eventweaver_annotations_v1.tar.gz) (EventWeaver release `v1.0`) | `datasets/eventgeter/` (`EVENTGETER_DATA_ROOT`) |

| Built here | Default location (environment variable) |
|---|---|
| motion16 arrays | `datasets/HumanML3D/motion16` (`EVENTGETER_MOTION16`) |
| parser output | wherever you write it (`scripts/parse_texts.py --output`) |

All motion is 30 fps, Y up. The 141-D feature of the paper (Eq. 3) is computed from motion16 by `motion16_to_141d`
(`eventgeter/judge/feat141.py`); windows are always **cropped first and converted afterwards**.

## 1. Motion

**HumanML3D to motion18.** Run the official HumanML3D preprocessing to obtain the AMASS-derived SMPL parameters (root
translation and 22-joint rotations). Then convert them with `eventgeter.common.datautil.split_motion` (root translation
`[B, T, 3]` plus 22-joint rot6d `[B, T, 132]` and an SMPL body model) to the per-joint motion18 layout
`[position(3), velocity(3), rot6d(6), rot6d velocity(6)]`, shape `(T, 22, 18)`. Mirrored motions (`M<id>`) follow
HumanML3D's own mirroring.

**No batch driver ships for this step.** It depends on the AMASS download and the SMPL files, which we cannot
redistribute, and we do not publish a script we could not run end to end here. `split_motion` is the conversion the
paper used.

**motion18 to motion16.**

    python scripts/build_motion16.py --src datasets/HumanML3D/motion18 --out datasets/HumanML3D/motion16

motion16 keeps position, velocity and rot6d and adds the root-heading-aligned joint XZ position and its velocity
(`eventgeter/data/motion16.py`). On 3,000 files (1,500 original, 1,500 mirrored) the rebuilt arrays are bitwise equal
to the authors' cache.

## 2. Parse the captions

    python scripts/parse_texts.py --texts-dir datasets/HumanML3D/texts --output parsed/events.jsonl

The parser is loaded through `eventgeter/parser_bridge.py`, which **hides NLTK** while the parser is imported. The
parser switches to NLTK tagging and WordNet lemmatisation whenever `nltk` is importable, and every event set in the
paper was parsed without it. Every parser-derived output records the parser version in use (the commit of this
repository and `CANDIDATE_VERSION.json`).

**Parser versions.** The paper's events come from two earlier internal versions of the parser, referred to in code
comments by their internal commit ids: **6717271** (the event export) and **258b332** (the controlled left/right
rewriting of the direction cleaning). These ids are not commits of this repository.

The current version can split or name a few events differently. With the parser at commit `05acb33` (December 2026),
1,720 of 117,702 events of the HumanML3D training sequences (1.46%) and 459 of 43,985 training event clips (1.04%) do
not align with the annotations released with EventWeaver. EventWeaver's data assembly reports these events explicitly;
none is dropped silently.

## 3. Judge training data

The Judge is trained on the HumanML3D splits with labels derived from the parse: action dictionaries (verb lemmas,
motion ids, frame spans), a per-verb attribute table and direction frames. These files contain no caption text and are
distributed in the annotation package of EventWeaver ([`eventweaver_annotations_v1.tar.gz`](https://github.com/ZhangYiZ1998/EventWeaver_new/releases/download/v1.0/eventweaver_annotations_v1.tar.gz)). Unpack it and copy two of its directories into the
data root:

    tar -xzf eventweaver_annotations_v1.tar.gz    # -> annotations_v1/
    mkdir -p datasets/eventgeter
    cp -r annotations_v1/splits annotations_v1/judge_train datasets/eventgeter/

`eventgeter/judge/training/dataset.py` describes the dataset configuration. The HumanML3D configuration is built in
(`--dataset-cfg` omitted); `examples/frankenstein` writes a configuration for another dataset.
