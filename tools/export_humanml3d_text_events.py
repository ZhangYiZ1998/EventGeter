#!/usr/bin/env python3
"""Export deterministic text-only events for every HumanML3D caption.

The exporter calls the snapshot's final semantic parser without reading motion
arrays. Each serialized event receives a ``duration`` field whose value is
``null`` until a later motion-segmentation stage fills it. Output order is stable:
text files are sorted by filename and records retain their zero-based source-line
indices.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
from typing import Any, Iterable, Sequence


SNAPSHOT_ROOT = Path(__file__).resolve().parents[1]
TOOLS_IMPORT_ROOT = Path(__file__).resolve().parent
DATASETS_IMPORT_ROOT = SNAPSHOT_ROOT / "modified_tree" / "datasets"
COMMON_IMPORT_ROOT = SNAPSHOT_ROOT / "modified_tree" / "common" / "data_utils"
for import_root in (TOOLS_IMPORT_ROOT, DATASETS_IMPORT_ROOT, COMMON_IMPORT_ROOT):
    import_path = str(import_root)
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

from newproj.data import motion_event_parser as parser_module  # noqa: E402
from newproj.data.motion_event_parser import parse_motion_text_events  # noqa: E402
from text_event_quality_policy import (  # noqa: E402
    SCHEMA_VERSION as QUALITY_SCHEMA_VERSION,
    build_quality_record,
)


SCHEMA_VERSION = "humanml3d.text_events.v1"
QUALITY_MANIFEST_SCHEMA_VERSION = "humanml3d.text_event_quality_manifest.v1"
LABEL_POLICY_VERSION = "controlled_modifier_v2_candidate"
DEFAULT_DATASET_VERSION = "v1"


def _sha256_file(path: Path) -> str:
    """Return the hexadecimal SHA-256 digest of one file.

    Args:
        path: File whose bytes should be hashed.

    Returns:
        Lowercase hexadecimal SHA-256 digest.
    """

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _package_version(name: str) -> str | None:
    """Return an installed package version without making it a dependency.

    Args:
        name: Distribution name understood by ``importlib.metadata``.

    Returns:
        Installed version string, or ``None`` when the package is unavailable.
    """

    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _nlp_backend_details() -> dict[str, Any]:
    """Describe the local NLP resources that can affect caption preprocessing.

    Returns:
        JSON-compatible availability and version metadata for NLTK POS tagging
        and WordNet lemmatization. Failed probes indicate heuristic fallback.
    """

    nltk_module = parser_module.nltk
    details: dict[str, Any] = {
        "backend": "local_heuristics",
        "nltk_version": _package_version("nltk"),
        "nltk_pos_tagger_available": False,
        "nltk_wordnet_available": False,
    }
    if nltk_module is None:
        return details

    try:
        nltk_module.pos_tag(["walk"])
        details["nltk_pos_tagger_available"] = True
    except Exception:
        pass

    lemmatizer_class = parser_module.WordNetLemmatizer
    if lemmatizer_class is not None:
        try:
            lemmatizer_class().lemmatize("walking", "v")
            details["nltk_wordnet_available"] = True
        except Exception:
            pass

    has_pos = bool(details["nltk_pos_tagger_available"])
    has_wordnet = bool(details["nltk_wordnet_available"])
    if has_pos and has_wordnet:
        details["backend"] = "nltk_pos_wordnet_with_local_fallback"
    elif has_pos or has_wordnet:
        details["backend"] = "partial_nltk_with_local_fallback"
    return details


def _build_parallel_groups(events: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group adjacent events connected by ``parallel`` relations.

    Args:
        events: Ordered serialized events with ``event_id``, ``verb``, and
            ``relation_to_prev`` fields.

    Returns:
        Parallel-group mappings containing stable group IDs, member event IDs,
        and core verbs. Event mappings are updated in place with group metadata.
    """

    groups: list[list[int]] = []
    for event_index in range(1, len(events)):
        if events[event_index].get("relation_to_prev") != "parallel":
            continue
        if groups and groups[-1][-1] == event_index - 1:
            groups[-1].append(event_index)
        else:
            groups.append([event_index - 1, event_index])

    payloads: list[dict[str, Any]] = []
    for group_index, member_indices in enumerate(groups):
        group_id = f"pg{group_index}"
        member_ids = [str(events[index]["event_id"]) for index in member_indices]
        for index in member_indices:
            events[index]["is_parallel"] = True
            events[index]["parallel_group_id"] = group_id
        payloads.append(
            {
                "group_id": group_id,
                "event_ids": member_ids,
                "core_verbs": [str(events[index]["verb"]) for index in member_indices],
            }
        )
    return payloads


def _serialize_events(raw_events: Iterable[Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Serialize parsed events and attach text-only placeholder fields.

    Args:
        raw_events: Ordered ``MotionEvent`` objects returned by the parser.

    Returns:
        ``(events, parallel_groups)``. Every event has a stable string ID,
        ``duration=null``, and explicit parallel-membership fields.
    """

    events: list[dict[str, Any]] = []
    for event_index, raw_event in enumerate(raw_events):
        event = raw_event.to_dict()
        event["event_id"] = f"e{event_index}"
        event["duration"] = None
        event["is_parallel"] = False
        event["parallel_group_id"] = None
        events.append(event)
    return events, _build_parallel_groups(events)


def _source_files(texts_dir: Path) -> list[Path]:
    """Resolve and validate the sorted HumanML3D text-file inventory.

    Args:
        texts_dir: Directory expected to contain ``*.txt`` caption files.

    Returns:
        Lexicographically sorted file paths.

    Raises:
        FileNotFoundError: If ``texts_dir`` is not a directory.
        RuntimeError: If it contains no text files.
    """

    if not texts_dir.is_dir():
        raise FileNotFoundError(f"HumanML3D texts directory not found: {texts_dir}")
    paths = sorted(texts_dir.glob("*.txt"), key=lambda item: item.name)
    if not paths:
        raise RuntimeError(f"No .txt files found under: {texts_dir}")
    return paths


def export_dataset(
    *,
    texts_dir: Path,
    output_path: Path,
    manifest_path: Path,
    quality_output_path: Path | None = None,
    quality_manifest_path: Path | None = None,
    open_vocab: bool,
    use_caption_nlp: bool,
    dataset_version: str,
    limit: int | None,
    force: bool,
) -> dict[str, Any]:
    """Parse a HumanML3D text directory and atomically write JSONL plus metadata.

    Args:
        texts_dir: HumanML3D ``texts`` directory.
        output_path: Destination JSONL path.
        manifest_path: Destination metadata JSON path.
        quality_output_path: Optional caption-free quality-sidecar JSONL path.
        quality_manifest_path: Metadata path paired with ``quality_output_path``.
        open_vocab: Whether to enable open-vocabulary predicate discovery.
        use_caption_nlp: Whether to ignore supplied HumanML3D lemma/POS tags and
            reprocess caption text locally.
        dataset_version: Version token embedded in stable record IDs.
        limit: Optional maximum number of nonblank records for smoke tests.
        force: Whether existing output and manifest files may be replaced.

    Returns:
        The manifest mapping written alongside the JSONL output.

    Raises:
        FileExistsError: If an output exists and ``force`` is false.
        ValueError: If ``limit`` is nonpositive.
    """

    texts_dir = texts_dir.resolve()
    output_path = output_path.resolve()
    manifest_path = manifest_path.resolve()
    if (quality_output_path is None) != (quality_manifest_path is None):
        raise ValueError("quality output and quality manifest must be provided together")
    if quality_output_path is not None:
        quality_output_path = quality_output_path.resolve()
        quality_manifest_path = quality_manifest_path.resolve()
    if limit is not None and int(limit) <= 0:
        raise ValueError("--limit must be positive")
    destination_paths = [output_path, manifest_path]
    if quality_output_path is not None and quality_manifest_path is not None:
        destination_paths.extend([quality_output_path, quality_manifest_path])
    if len(set(destination_paths)) != len(destination_paths):
        raise ValueError("output and manifest paths must be distinct")
    for path in destination_paths:
        if path.exists() and not force:
            raise FileExistsError(f"Output already exists; pass --force to replace it: {path}")

    files = _source_files(texts_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    if quality_output_path is not None and quality_manifest_path is not None:
        quality_output_path.parent.mkdir(parents=True, exist_ok=True)
        quality_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    output_tmp = output_path.with_name(f".{output_path.name}.tmp")
    manifest_tmp = manifest_path.with_name(f".{manifest_path.name}.tmp")
    quality_output_tmp = (
        quality_output_path.with_name(f".{quality_output_path.name}.tmp")
        if quality_output_path is not None
        else None
    )
    quality_manifest_tmp = (
        quality_manifest_path.with_name(f".{quality_manifest_path.name}.tmp")
        if quality_manifest_path is not None
        else None
    )

    record_ids: set[str] = set()
    verb_counts: Counter[str] = Counter()
    relation_counts: Counter[str] = Counter()
    event_count_distribution: Counter[int] = Counter()
    quality_tier_counts: Counter[str] = Counter()
    quality_flag_counts: Counter[str] = Counter()
    train_mask_true_counts: Counter[str] = Counter()
    corpus_digest = hashlib.sha256()
    counters = Counter(
        source_files=0,
        source_lines=0,
        records=0,
        blank_lines_skipped=0,
        events=0,
        parallel_groups=0,
        no_event_records=0,
    )

    # The named temporary files and final manifests form one paired export.
    # Refuse a second writer in the same destination directory rather than
    # allowing two runs to interleave their replacements.
    lock_fd = os.open(output_path.parent, os.O_RDONLY)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        os.close(lock_fd)
        raise RuntimeError(
            f"Another export is writing in: {output_path.parent}"
        ) from exc

    try:
        quality_handle = (
            quality_output_tmp.open("w", encoding="utf-8")
            if quality_output_tmp is not None
            else None
        )
        with output_tmp.open("w", encoding="utf-8") as output_handle:
            reached_limit = False
            try:
                for source_path in files:
                    if reached_limit:
                        break
                    counters["source_files"] += 1
                    motion_id = source_path.stem
                    raw_lines = source_path.read_text(encoding="utf-8").splitlines()
                    for line_index, raw_line in enumerate(raw_lines):
                        if limit is not None and counters["records"] >= int(limit):
                            reached_limit = True
                            break
                        counters["source_lines"] += 1
                        corpus_digest.update(source_path.name.encode("utf-8"))
                        corpus_digest.update(b"\0")
                        corpus_digest.update(str(line_index).encode("ascii"))
                        corpus_digest.update(b"\0")
                        corpus_digest.update(raw_line.encode("utf-8"))
                        corpus_digest.update(b"\n")
                        if not raw_line.strip():
                            counters["blank_lines_skipped"] += 1
                            continue

                        record_id = f"humanml3d:{dataset_version}:{motion_id}:l{line_index:03d}"
                        if record_id in record_ids:
                            raise RuntimeError(f"Duplicate record ID: {record_id}")
                        record_ids.add(record_id)

                        parsed_record, raw_events = parse_motion_text_events(
                            raw_line,
                            file_id=motion_id,
                            line_idx=line_index,
                            open_vocab=open_vocab,
                            use_caption_nlp=use_caption_nlp,
                        )
                        events, parallel_groups = _serialize_events(raw_events)
                        review_flags = [] if events else ["no_event_extracted"]
                        payload = {
                        "schema_version": SCHEMA_VERSION,
                        "record_id": record_id,
                        "motion_id": motion_id,
                        "source_file": source_path.name,
                        "source_line_idx": line_index,
                        "source_line_sha256": hashlib.sha256(raw_line.encode("utf-8")).hexdigest(),
                        "caption": parsed_record.caption,
                        "lemma_tokens": parsed_record.lemma_tokens,
                        "pos_tags": parsed_record.pos_tags,
                        "events": events,
                        "parallel_groups": parallel_groups,
                        "record_review_flags": review_flags,
                        }
                        output_handle.write(
                            json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
                            + "\n"
                        )
                        if quality_handle is not None:
                            quality_row = build_quality_record(payload, raw_events)
                            quality_handle.write(
                                json.dumps(
                                    quality_row,
                                    ensure_ascii=False,
                                    separators=(",", ":"),
                                )
                                + "\n"
                            )
                            for quality_event in quality_row["events"]:
                                quality_tier_counts[quality_event["quality_tier"]] += 1
                                for flag in quality_event["quality_flags"]:
                                    quality_flag_counts[flag] += 1
                                for field_name, eligible in quality_event[
                                    "train_mask"
                                ].items():
                                    train_mask_true_counts[field_name] += int(eligible)

                        counters["records"] += 1
                        counters["events"] += len(events)
                        counters["parallel_groups"] += len(parallel_groups)
                        counters["no_event_records"] += int(not events)
                        event_count_distribution[len(events)] += 1
                        for event in events:
                            verb_counts[str(event["verb"])] += 1
                            relation = event.get("relation_to_prev")
                            relation_counts[
                                "null" if relation is None else str(relation)
                            ] += 1

                        if counters["records"] % 10000 == 0:
                            print(
                                f"parsed {counters['records']} records / "
                                f"{counters['events']} events",
                                flush=True,
                            )
            finally:
                if quality_handle is not None:
                    quality_handle.close()

        parser_path = SNAPSHOT_ROOT / "modified_tree/common/event_processing/data/motion_event_parser.py"
        parts_path = SNAPSHOT_ROOT / "modified_tree/common/data_utils/common/part_assign.py"
        manifest: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "label_policy_version": LABEL_POLICY_VERSION,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "scope": "caption_text_only",
            "complete_corpus_export": limit is None,
            "source_layout": "HumanML3D/texts/*.txt",
            "source_corpus_sha256": corpus_digest.hexdigest(),
            "dataset_version": dataset_version,
            "parser_settings": {
                "open_vocab": open_vocab,
                "use_caption_nlp": use_caption_nlp,
                "trust_humanml3d_lemma_pos": not use_caption_nlp,
            },
            "nlp_environment": {
                "python_version": platform.python_version(),
                **_nlp_backend_details(),
            },
            "duration_contract": {
                "field": "events[].duration",
                "current_value": None,
                "unit": None,
                "status": "placeholder_for_later_motion_segmentation",
            },
            "source_hashes": {
                "export_humanml3d_text_events.py": _sha256_file(Path(__file__).resolve()),
                "motion_event_parser.py": _sha256_file(parser_path),
                "part_assign.py": _sha256_file(parts_path),
            },
            "counts": dict(counters),
            "event_count_distribution": {
                str(key): event_count_distribution[key]
                for key in sorted(event_count_distribution)
            },
            "relation_counts": dict(sorted(relation_counts.items())),
            "verb_counts": dict(sorted(verb_counts.items())),
            "output": {
                "filename": output_path.name,
                "sha256": _sha256_file(output_tmp),
                "bytes": output_tmp.stat().st_size,
            },
        }
        with manifest_tmp.open("w", encoding="utf-8") as manifest_handle:
            json.dump(manifest, manifest_handle, ensure_ascii=False, indent=2, sort_keys=True)
            manifest_handle.write("\n")
        if (
            quality_output_path is not None
            and quality_manifest_path is not None
            and quality_output_tmp is not None
            and quality_manifest_tmp is not None
        ):
            quality_manifest = {
                "schema_version": QUALITY_MANIFEST_SCHEMA_VERSION,
                "quality_schema_version": QUALITY_SCHEMA_VERSION,
                "label_policy_version": LABEL_POLICY_VERSION,
                "created_utc": manifest["created_utc"],
                "scope": "caption_text_only",
                "provenance": "deterministic_parser_unreviewed",
                "numeric_confidence_status": "not_calibrated",
                "semantic_binding": {
                    "schema_version": SCHEMA_VERSION,
                    "filename": output_path.name,
                    "sha256": manifest["output"]["sha256"],
                    "records": counters["records"],
                    "events": counters["events"],
                },
                "source_hashes": {
                    "text_event_quality_policy.py": _sha256_file(
                        SNAPSHOT_ROOT / "tools" / "text_event_quality_policy.py"
                    ),
                    "motion_event_parser.py": manifest["source_hashes"][
                        "motion_event_parser.py"
                    ],
                },
                "quality_tier_counts": dict(sorted(quality_tier_counts.items())),
                "quality_flag_counts": dict(sorted(quality_flag_counts.items())),
                "train_mask_true_counts": dict(sorted(train_mask_true_counts.items())),
                "output": {
                    "filename": quality_output_path.name,
                    "sha256": _sha256_file(quality_output_tmp),
                    "bytes": quality_output_tmp.stat().st_size,
                },
            }
            with quality_manifest_tmp.open("w", encoding="utf-8") as handle:
                json.dump(
                    quality_manifest,
                    handle,
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
                handle.write("\n")

        os.replace(output_tmp, output_path)
        if quality_output_tmp is not None and quality_output_path is not None:
            os.replace(quality_output_tmp, quality_output_path)
        os.replace(manifest_tmp, manifest_path)
        if quality_manifest_tmp is not None and quality_manifest_path is not None:
            os.replace(quality_manifest_tmp, quality_manifest_path)
        return manifest
    except Exception:
        output_tmp.unlink(missing_ok=True)
        manifest_tmp.unlink(missing_ok=True)
        if quality_output_tmp is not None:
            quality_output_tmp.unlink(missing_ok=True)
        if quality_manifest_tmp is not None:
            quality_manifest_tmp.unlink(missing_ok=True)
        raise
    finally:
        os.close(lock_fd)


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the dataset exporter.

    Args:
        argv: Optional argument sequence. ``None`` reads from ``sys.argv``.

    Returns:
        Parsed command-line namespace.
    """

    parser = argparse.ArgumentParser(
        description="Export final text-only semantic events for HumanML3D captions."
    )
    parser.add_argument("--texts-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Metadata JSON path; defaults to <output_stem>.manifest.json.",
    )
    parser.add_argument(
        "--quality-output",
        type=Path,
        default=None,
        help="Optional caption-free automatic quality-sidecar JSONL path.",
    )
    parser.add_argument(
        "--quality-manifest",
        type=Path,
        default=None,
        help="Quality metadata path; defaults beside --quality-output.",
    )
    parser.add_argument("--dataset-version", default=DEFAULT_DATASET_VERSION)
    parser.add_argument(
        "--closed-vocab",
        action="store_true",
        help="Restrict predicates to the built-in verb mapping.",
    )
    parser.add_argument(
        "--trust-humanml-tags",
        action="store_true",
        help="Use supplied HumanML3D lemma/POS tags instead of local caption processing.",
    )
    parser.add_argument("--limit", type=int, default=None, help="Smoke-test record limit.")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI exporter and print its final count and hash summary.

    Args:
        argv: Optional CLI arguments for tests or embedded use.

    Returns:
        Process exit status, with zero indicating a completed export.
    """

    args = _parse_args(argv)
    output_path = args.output
    manifest_path = args.manifest
    if manifest_path is None:
        manifest_path = output_path.with_name(f"{output_path.stem}.manifest.json")
    quality_output_path = args.quality_output
    quality_manifest_path = args.quality_manifest
    if quality_manifest_path is not None and quality_output_path is None:
        raise ValueError("--quality-manifest requires --quality-output")
    if quality_output_path is not None and quality_manifest_path is None:
        quality_manifest_path = quality_output_path.with_name(
            f"{quality_output_path.stem}.manifest.json"
        )
    manifest = export_dataset(
        texts_dir=args.texts_dir,
        output_path=output_path,
        manifest_path=manifest_path,
        quality_output_path=quality_output_path,
        quality_manifest_path=quality_manifest_path,
        open_vocab=not args.closed_vocab,
        use_caption_nlp=not args.trust_humanml_tags,
        dataset_version=str(args.dataset_version),
        limit=args.limit,
        force=bool(args.force),
    )
    counts = manifest["counts"]
    print(
        f"wrote {counts['records']} records / {counts['events']} events to "
        f"{output_path.resolve()}"
    )
    print(f"sha256 {manifest['output']['sha256']}")
    print(f"manifest {manifest_path.resolve()}")
    if quality_output_path is not None and quality_manifest_path is not None:
        print(f"quality {quality_output_path.resolve()}")
        print(f"quality manifest {quality_manifest_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
