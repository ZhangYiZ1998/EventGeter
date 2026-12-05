# Checkpoints and statistics

The Judge and its statistics are attached to the `v1.0` release of this repository as one archive with the directory
`extraction/`. Unpack it into `$EVENTGETER_CHECKPOINTS` (default: `checkpoints/` in the repository root):

| Archive | Bytes | sha256 | Contents |
|---|---:|---|---|
| [`eventgeter_extraction_v1.tar`](https://github.com/ZhangYiZ1998/EventGeter/releases/download/v1.0/eventgeter_extraction_v1.tar) | 644,720,640 | `d48bc3ae015b6fbf77b19002735bd54857632140eeff315d819303c4ced1afaf` | `extraction/` |

    mkdir -p checkpoints && tar -xf eventgeter_extraction_v1.tar -C checkpoints

Files:

| File | Bytes | sha256 | Used by |
|---|---:|---|---|
| `extraction/J141V3_dir_s0_consolidated.ckpt` | 644,079,994 | `bf4364efb4f089aa65e1d808d7ff32363757090dd0d72bae216f8e74590dec4f` | Judge scoring (`eventgeter.extraction.cli score`) |
| `extraction/feat141_judge_norm.npz` | 2,758 | `6a3ce0bfd12b199752616f471ea119ce1f684afbf81de2e9d2aa35ef34c101eb` | Judge 141-D normalisation |
| `extraction/action_dic.pkl` | 622,797 | `3a4dc6f6281c5b558f2e1ba32e12eb12c02b39363e4513700bf967e29dbd0afe` | legacy action dictionary (verb lemmas, motion ids, frame spans; no caption text) |
| `extraction/mean_new.npy` | 3,456 | `4e6f9665cfba6a7f1b07f420b9458a27bb214e6e323091cf9594654e7bd51a39` | legacy Judge statistics |
| `extraction/std_new.npy` | 3,456 | `95c68f0bb609e6120c6a8e1fe663f6dbcee27c6081b2d9b69704606e71b557a6` | legacy Judge statistics |

Every extraction run checks these files against `eventgeter/extraction/configs/ASSETS.json`. To check a download by
hand:

```bash
cd checkpoints && sha256sum extraction/J141V3_dir_s0_consolidated.ckpt    # compare with the table
```

`J141V3_dir_s0_consolidated.ckpt` is the result of the three-step training chain in [`TRAINING.md`](TRAINING.md).
SMPL-derived files and the SMPL body model are not distributed ([`DATA.md`](DATA.md)).
