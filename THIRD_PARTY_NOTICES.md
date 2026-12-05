# Third-party notices

The code of this repository is under the MIT license (`LICENSE`), except for the parts listed here, which keep their
own terms.

## Included in this repository

| Directory | Origin | License |
|---|---|---|
| `examples/frankenstein/` | Wraps FrankenMotion, [github.com/Coral79/FrankenMotion-Code](https://github.com/Coral79/FrankenMotion-Code) @ `6ea7d9d` | **FrankenMotion license: non-commercial research, education and artistic use only** (`LICENSE` in that directory) |

## Fetched, not redistributed

| Dependency | How it is obtained | Notes |
|---|---|---|
| FrankenMotion @ `6ea7d9d` | `scripts/fetch_frankenmotion.sh` | Non-commercial license, see above. Only `examples/frankenstein` uses it. |
| Open English WordNet 2025 | downloaded by you; `experiments/parser_heldout/build_lexicon.py` builds the noun lexicon from it | CC-BY-4.0, [github.com/globalwordnet/english-wordnet](https://github.com/globalwordnet/english-wordnet) |

## Data and body models (not redistributed)

HumanML3D, AMASS, FrankenStein and the SMPL / SMPL+H body models are used under their own licenses and must be obtained
from their providers (`docs/DATA.md`). The released Judge training labels contain no HumanML3D caption text.
