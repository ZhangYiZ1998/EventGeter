# Training the Judge

The released Judge (`extraction/J141V3_dir_s0_consolidated.ckpt`, [`CHECKPOINTS.md`](CHECKPOINTS.md)) is the end of a
three-step chain on HumanML3D. The paper text describes the final model; the warm start of step 2 from step 1 is part
of the recipe. The labels come from `judge_train/` of the data root ([`DATA.md`](DATA.md), section 3).

Set `PYTHONHASHSEED=0`: the Judge's negative pools follow the iteration order of string sets, which depends on Python's
per-process hash seed. With a fixed seed two runs are reproducible value by value.

    J=eventgeter.judge.training
    # 1. stage 1 from scratch, legacy action dictionary, mask set g141
    python -m $J.stage1 --run-dir runs/J141F_s0 --batch-size 256 --num-workers 8 --seed 0 \
        --input r141 --mirror data --head fuse --topk time --mask-set g141
    # 2. stage 1 again with action vocabulary v3, initialised by head name from step 1, direction auxiliary loss 0.075
    python -m $J.stage1 --run-dir runs/J141V3_dir_s0 --batch-size 256 --num-workers 8 --seed 0 \
        --input r141 --mirror data --head fuse --topk time --mask-set g141v3 \
        --action-dic $EVENTGETER_DATA_ROOT/judge_train/action_dic_v3_parser6717271.pkl \
        --init-remap runs/J141F_s0/stage1/stage1_consolidated.ckpt --arm-dir-lam 0.075
    # 3. stage 2 (encoder frozen, heads trained verb by verb), 32 shards, then merge
    for k in $(seq 0 31); do
      python -m $J.stage2 --run-dir runs/J141V3_dir_s0 --all-heads --shard $k/32 --seed 0 --num-workers 2 \
          --action-dic $EVENTGETER_DATA_ROOT/judge_train/action_dic_v3_parser6717271.pkl --arm-dir-lam 0.050
    done
    python -m $J.stage2 --run-dir runs/J141V3_dir_s0 --merge     # -> runs/J141V3_dir_s0/stage2/consolidated.ckpt

The merged `stage2/consolidated.ckpt` is the file released as `J141V3_dir_s0_consolidated.ckpt`.

**Another dataset.** The Judge dataset is configurable (`eventgeter/judge/training/dataset.py`, `--dataset-cfg`).
`examples/frankenstein` builds a configuration, a head vocabulary, normalisation statistics and direction frames for
FrankenStein and trains a Judge from scratch with the same two stages.
