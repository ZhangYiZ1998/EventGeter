# Example: events for FrankenStein

This example runs the whole pipeline on a second dataset, FrankenStein (the dataset of FrankenMotion). It trains a
Judge from scratch on the FrankenStein train split and extracts events for all three splits. These are the events of
the annotation-substitution experiment of the paper (Section 5b, Appendix I). The rest of that experiment (projecting
the events onto FrankenMotion's part-level channels, training and evaluating the generators) is in
[EventWeaver_new](https://github.com/ZhangYiZ1998/EventWeaver_new) under `experiments/frankenmotion_substitution`.

## License

This directory wraps FrankenMotion and is distributed under **FrankenMotion's license: non-commercial research,
education and artistic use only** (`LICENSE` in this directory). The rest of the repository is MIT-licensed. If you use
it, please cite FrankenMotion (Li et al., *FrankenMotion: Part-level Human Motion Generation and Composition*,
arXiv:2601.10909).

## Requirements

- FrankenMotion at commit `6ea7d9d5b9b1b76eb0cda74fa78450d5d531d63b` (`bash scripts/fetch_frankenmotion.sh`), for its
  resampling code.
- The FrankenStein dataset (annotations and splits) from the FrankenMotion release, AMASS (SMPL+H G), and the SMPL body
  model described in `docs/DATA.md`.
- Environment variables (defaults under `third_party_src/` and `datasets/`): `EVENTGETER_FRANKENMOTION_ROOT`,
  `EVENTGETER_FRANKENSTEIN`, `EVENTGETER_AMASS`, and `EVENTGETER_FM_WORK` (all outputs). When you also run the
  EventWeaver_new part of the experiment, point `EVENTGETER_FM_WORK` and its `EVENTWEAVER_FM_WORK` at the same
  directory.
- The FrankenStein split after FrankenMotion's official 1-20 s filter, as written by EventWeaver_new's
  `label_adapter --labels frankenmotion` (`<FM_WORK>/adapters/frankenmotion/annotations/splits`, the default of
  `judge_config --splits-dir`).

## Steps

    M=examples.frankenstein
    W=$EVENTGETER_FM_WORK
    # 1. FrankenStein -> 141-D at 30 fps; these crops define every later step (no sample is removed)
    python -m $M.build_141d
    # 2. Judge inputs: motion16 per sample, cropped as in step 1, and one caption text per sample; parse the captions
    python -m $M.judge_inputs
    python scripts/parse_texts.py --texts-dir $W/judge_inputs/texts --output $W/judge_inputs/parser_export.jsonl
    python -m $M.posture_split $W/judge_inputs/parser_export.jsonl $W/judge_inputs/posture_split.jsonl
    # 3. Judge dataset configuration (feature mirroring, splits), head vocabulary, normalisation, direction frames
    python -m $M.judge_config                               # -> $W/judge/frankenstein.json
    CFG=$W/judge/frankenstein.json
    python -m $M.judge_vocab --dataset-cfg $CFG             # data-driven head set
    python -m $M.judge_norm --dataset-cfg $CFG
    python -m $M.judge_dir_frames --dataset-cfg $CFG
    # 4. Judge training from scratch (docs/TRAINING.md) with this configuration: stage 1, stage 2 in 32 shards, merge
    J=eventgeter.judge.training
    python -m $J.stage1 --run-dir runs/fs_judge --dataset-cfg $CFG --batch-size 256 --num-workers 8 --seed 0 \
        --input r141 --mirror data --head fuse --topk time --arm-dir-lam 0.075
    for k in $(seq 0 31); do
      python -m $J.stage2 --run-dir runs/fs_judge --dataset-cfg $CFG --all-heads --shard $k/32 --seed 0 \
          --num-workers 2 --arm-dir-lam 0.050
    done
    python -m $J.stage2 --run-dir runs/fs_judge --dataset-cfg $CFG --all-heads --merge
    # 5. Extraction (docs/EXTRACTION.md) per split, with the D5 decoding and no reliability table
    X="python -m eventgeter.extraction.cli"
    CK=runs/fs_judge/stage2/consolidated.ckpt
    for s in train val test; do
      python -m $M.judge_lines --dataset-cfg $CFG --splits $s --out lines_$s.jsonl
      $X queries-from-lines --dataset-cfg $CFG --lines lines_$s.jsonl --out queries_$s.jsonl
      $X score  --dataset-cfg $CFG --ckpt $CK --queries queries_$s.jsonl --out-dir maps_$s
      $X events --dataset-cfg $CFG --ckpt $CK --maps maps_$s --lines lines_$s.jsonl --out ev_$s.jsonl \
          --decode-params eventgeter/extraction/configs/D5_params.json --verb-stats none
    done

`ev_{train,val,test}.jsonl` together with `parser_export.jsonl` are the input of EventWeaver_new's
`experiments.frankenmotion_substitution.labels`.

## Provenance

Each step was checked against the research code that produced the paper's numbers (CPU; seeded steps on short runs):
motion features, Judge inputs, posture split, configuration, vocabulary, normalisation, direction frames, lines and
queries are equal bitwise. Two-stage Judge training (short runs, including the merge) is equal value by value. Scoring
with the paper's FrankenStein Judge reproduces the stored maps within 7.7e-7, and event extraction on the paper's maps
reproduces the stored events. Every check has a control that must differ. The commands of step 4 are those of the
paper's run (stage 1 on one GPU; the 32 stage-2 shards ran in parallel).
