"""Rebuild the motion16 cache from HumanML3D per-joint motion18 arrays.

This is the one data-preparation stage that produces the motion representation
this paper actually trains and evaluates on, so it ships even though the rest of
the HumanML3D preparation chain does not (see "Motion" in ``docs/DATA.md`` for
what has to happen before this step).

Input arrays are the legacy per-joint motion18 layout
``[pos(3), vel(3), rot6d(6), rot6d_vel(6)]`` shaped ``(T, J, >=18)``; outputs are
the motion16 layout ``[pos(3), vel(3), rot6d(6), aligned_rel_xz(2),
aligned_rel_xz_vel(2)]`` shaped ``(T, J, 16)`` and stored as float32. The two
trailing channel pairs are the root-heading-aligned joint XZ position and its
one-frame velocity; they are recomputed here rather than copied.

The conversion itself is not reimplemented -- it calls ``motion18_to_motion16``
from :mod:`eventgeter.data.motion16`, the paper's conversion, so the cache cannot
drift from the evaluators' notion of motion16.

Writes are atomic (write to ``<name>.npy.tmp``, then rename), so an interrupted
run leaves no truncated files and can simply be rerun; existing outputs are
skipped unless ``--overwrite`` is given.

Example:
    python scripts/build_motion16.py \\
        --src datasets/HumanML3D/motion18 \\
        --out datasets/HumanML3D/motion16
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import torch

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from eventgeter.data.motion16 import motion18_to_motion16  # noqa: E402


def _convert_one(src_path: Path, out_path: Path) -> None:
    """Convert one motion18 ``.npy`` into motion16 and write it atomically.

    Args:
        src_path: Existing ``(T, J, >=18)`` motion18 array on disk.
        out_path: Destination for the ``(T, J, 16)`` float32 motion16 array.

    Raises:
        ValueError: If the source array is not rank 3 or has fewer than 18
            channels, i.e. lacks the rot6d columns the conversion reads.
    """
    arr = np.load(src_path)
    if arr.ndim != 3 or arr.shape[-1] < 18:
        raise ValueError(f"{src_path.name}: expected (T,J,>=18), got {arr.shape}")
    motion16 = motion18_to_motion16(torch.from_numpy(arr).float())
    out = motion16.cpu().numpy().astype(np.float32)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    with open(tmp_path, "wb") as handle:
        np.save(handle, out)
    os.replace(tmp_path, out_path)


def main() -> int:
    """Convert every ``.npy`` under ``--src`` into ``--out``.

    Returns:
        ``0`` when every requested file converted, ``1`` if any file failed.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", required=True,
                        help="directory of motion18 .npy arrays")
    parser.add_argument("--out", required=True,
                        help="destination directory for motion16 arrays (default location: $EVENTGETER_MOTION16)")
    parser.add_argument("--overwrite", action="store_true",
                        help="reconvert files that already exist in --out")
    parser.add_argument("--limit", type=int, default=0,
                        help="convert at most this many files (0 = no limit); for spot checks")
    args = parser.parse_args()

    src_dir = Path(args.src)
    out_dir = Path(args.out)
    if not src_dir.is_dir():
        raise SystemExit(f"--src is not a directory: {src_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    names = sorted(p.name for p in src_dir.glob("*.npy"))
    if args.limit:
        names = names[: args.limit]
    print(f"[build_motion16] {len(names)} source files in {src_dir}")

    converted = skipped = failed = 0
    for index, name in enumerate(names, start=1):
        out_path = out_dir / name
        if out_path.exists() and not args.overwrite:
            skipped += 1
            continue
        try:
            _convert_one(src_dir / name, out_path)
            converted += 1
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the batch
            failed += 1
            print(f"  FAILED {name}: {exc}", file=sys.stderr)
        if index % 2000 == 0:
            print(f"  ... {index}/{len(names)} (converted={converted} skipped={skipped} failed={failed})")

    print(f"[build_motion16] converted={converted} skipped={skipped} failed={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
