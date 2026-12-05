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
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
from typing import Any, Iterable, Sequence


SNAPSHOT_ROOT = Path(__file__).resolve().parents[1]
DATASETS_IMPORT_ROOT = SNAPSHOT_ROOT / "modified_tree" / "datasets"
COMMON_IMPORT_ROOT = SNAPSHOT_ROOT / "modified_tree" / "common" / "data_utils"
for import_root in (DATASETS_IMPORT_ROOT, COMMON_IMPORT_ROOT):
    import_path = str(import_root)
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

from newproj.data import motion_event_parser as parser_module  # noqa: E402
from newproj.data.motion_event_parser import parse_motion_text_events  # noqa: E402


SCHEMA_VERSION = "humanml3d.text_events.v1"
LEAN_SCHEMA_VERSION = "humanml3d.text_events.slot_lean.v1"
LEAN_V2_SCHEMA_VERSION = "humanml3d.text_events.slot_lean.v2"
DEFAULT_DATASET_VERSION = "v1"
SOURCE_TEXT_SCHEMA = "motion.event_source_text.v1"
SOURCE_TEXT_EXPORT_VERSION = "SOURCE-TEXT-EXPORT-01.v1"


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


def _attach_source_text(record: Any, events: Sequence[dict[str, Any]], *,
                        use_caption_nlp: bool) -> dict[str, str]:
    """Attach the traced raw-window view without running extraction twice.

    Reuse the tracer's alignment check. An aligned token window is not a full
    sentence, independent semantic scope, or permission to edit its slots.
    """
    from newproj.data.slot_provenance import _alignment

    fields = record.raw_line.split('#')
    caption_nlp = bool(record.caption and
                       (use_caption_nlp or len(fields) < 2 or not fields[1].strip()))
    tokens, alignment = _alignment(record, caption_nlp)
    for event in events:
        span = None
        if alignment == 'aligned':
            start, end = event['local_start'], event['local_end']
            if not 0 <= start <= end < len(tokens):
                raise ValueError('source_text_invalid_event_window')
            span = [tokens[start]['caption_span'][0], tokens[end]['caption_span'][1]]
        event['raw_local_text'] = record.caption[span[0]:span[1]] if span else None
        event['raw_local_caption_span'] = span
    return {'status': alignment, 'reason_code': ('caption_token_alignment_verified'
            if alignment == 'aligned' else 'caption_token_alignment_failed')}


def _source_text_targets(texts_dir: Path, output: Path, manifest: Path,
                         output_tmp: Path, manifest_tmp: Path) -> None:
    """Opt-in exports never overwrite inputs, outputs or someone else's temps."""
    targets = (output, manifest, output_tmp, manifest_tmp)
    if len({p.resolve() for p in targets}) != len(targets):
        raise ValueError('source_text_output_paths_overlap')
    for path in targets:
        if path.resolve().is_relative_to(texts_dir):
            raise ValueError('source_text_output_inside_input_directory')
        if path.exists() or path.is_symlink():
            raise FileExistsError(f'source_text_requires_new_paths: {path}')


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
    open_vocab: bool,
    use_caption_nlp: bool,
    dataset_version: str,
    limit: int | None,
    force: bool,
    event_profile: str = "legacy_v1",
    generic_body_motion: str | None = None,
    include_source_text: bool = False,
) -> dict[str, Any]:
    """Parse a HumanML3D text directory and atomically write JSONL plus metadata.

    Args:
        texts_dir: HumanML3D ``texts`` directory.
        output_path: Destination JSONL path.
        manifest_path: Destination metadata JSON path.
        open_vocab: Whether to enable open-vocabulary predicate discovery.
        use_caption_nlp: Whether to ignore supplied HumanML3D lemma/POS tags and
            reprocess caption text locally.
        dataset_version: Version token embedded in stable record IDs.
        limit: Optional maximum number of nonblank records for smoke tests.
        force: Whether existing output and manifest files may be replaced.
        include_source_text: Attach opt-in original-caption windows; requires new
            output paths even for legacy profiles, and never changes local_text.

    Returns:
        The manifest mapping written alongside the JSONL output.

    Raises:
        FileExistsError: If an output exists and ``force`` is false.
        ValueError: If ``limit`` is nonpositive.
    """

    texts_dir = texts_dir.resolve()
    output_path = output_path.resolve()
    manifest_path = manifest_path.resolve()
    from newproj.data.action_concepts import validate_profile
    validate_profile(event_profile,open_vocab=open_vocab,allowed_verbs=None,use_caption_nlp=use_caption_nlp)
    from newproj.data.extraction_roles import validate_generic_body_motion
    generic_body_motion=validate_generic_body_motion(generic_body_motion,event_profile)
    if include_source_text and force:
        raise ValueError('source_text_requires_new_paths')
    if event_profile!='legacy_v1' and force:
        raise ValueError('new_profile_export_requires_new_paths')
    base_schema={'slot_lean_v1':LEAN_SCHEMA_VERSION,'slot_lean_v2':LEAN_V2_SCHEMA_VERSION}.get(event_profile,SCHEMA_VERSION)
    schema_version=base_schema+'.source_text.v1' if include_source_text else base_schema
    if limit is not None and int(limit) <= 0:
        raise ValueError("--limit must be positive")
    for path in (output_path, manifest_path):
        if path.exists() and not force:
            raise FileExistsError(f"Output already exists; pass --force to replace it: {path}")

    files = _source_files(texts_dir)
    output_tmp = output_path.with_name(f".{output_path.name}.tmp")
    manifest_tmp = manifest_path.with_name(f".{manifest_path.name}.tmp")
    if include_source_text:
        _source_text_targets(texts_dir, output_path, manifest_path, output_tmp, manifest_tmp)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    record_ids: set[str] = set()
    verb_counts: Counter[str] = Counter()
    relation_counts: Counter[str] = Counter()
    event_count_distribution: Counter[int] = Counter()
    corpus_digest = hashlib.sha256()
    alignment_counts: Counter[str] = Counter()
    source_event_counts: Counter[str] = Counter()
    output_created = manifest_created = False
    counters = Counter(
        source_files=0,
        source_lines=0,
        records=0,
        blank_lines_skipped=0,
        events=0,
        parallel_groups=0,
        no_event_records=0,
    )

    try:
        with output_tmp.open("x" if include_source_text else "w", encoding="utf-8") as output_handle:
            output_created = True
            reached_limit = False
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
                        **({'event_profile':event_profile} if event_profile!='legacy_v1' else {}),
                        **({'generic_body_motion':generic_body_motion} if generic_body_motion is not None else {}),
                    )
                    events, parallel_groups = _serialize_events(raw_events)
                    review_flags = [] if events else ["no_event_extracted"]
                    payload = {
                        "schema_version": schema_version,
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
                    if include_source_text:
                        alignment = _attach_source_text(parsed_record, events, use_caption_nlp=use_caption_nlp)
                        payload['source_text_alignment'] = alignment
                        alignment_counts[alignment['status']] += 1
                        for event in events:
                            source_event_counts['located' if event['raw_local_caption_span'] is not None
                                                else 'unlocated'] += 1
                    output_handle.write(
                        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
                    )

                    counters["records"] += 1
                    counters["events"] += len(events)
                    counters["parallel_groups"] += len(parallel_groups)
                    counters["no_event_records"] += int(not events)
                    event_count_distribution[len(events)] += 1
                    for event in events:
                        verb_counts[str(event["verb"])] += 1
                        relation = event.get("relation_to_prev")
                        relation_counts["null" if relation is None else str(relation)] += 1

                    if counters["records"] % 10000 == 0:
                        print(
                            f"parsed {counters['records']} records / {counters['events']} events",
                            flush=True,
                        )

        if not include_source_text:
            os.replace(output_tmp, output_path)
        hash_path = output_tmp if include_source_text else output_path

        parser_path = SNAPSHOT_ROOT / "modified_tree/common/event_processing/data/motion_event_parser.py"
        parts_path = SNAPSHOT_ROOT / "modified_tree/common/data_utils/common/part_assign.py"
        manifest: dict[str, Any] = {
            "schema_version": schema_version,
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
                "predicate_structure.py": _sha256_file(parser_path.with_name("predicate_structure.py")),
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
                "sha256": _sha256_file(hash_path),
                "bytes": hash_path.stat().st_size,
            },
        }
        if event_profile!='legacy_v1':
            manifest['parser_settings']['event_profile']=event_profile
        if generic_body_motion is not None:
            manifest['parser_settings']['generic_body_motion']=generic_body_motion
            from newproj.data.slot_provenance import runtime_fingerprint
            manifest['parser_runtime']=runtime_fingerprint()
        if include_source_text:
            from newproj.data.slot_provenance import runtime_fingerprint
            manifest['parser_runtime'] = runtime_fingerprint()
            manifest['parser_settings']['include_source_text'] = True
            manifest['source_hashes']['slot_provenance.py'] = _sha256_file(parser_path.with_name('slot_provenance.py'))
            manifest['source_text'] = {
                'schema': SOURCE_TEXT_SCHEMA, 'exporter_version': SOURCE_TEXT_EXPORT_VERSION,
                'base_schema_version': base_schema, 'offset_base': 'caption',
                'offset_unit': 'unicode_code_point', 'span_convention': 'half_open',
                'normalized_view': 'events[].local_text', 'source_view': 'events[].raw_local_text',
                'source_span': 'events[].raw_local_caption_span',
                'unaligned_behavior': 'null_raw_text_and_span_without_normalized_fallback',
                'alignment_is_not_semantic_isolation_or_edit_permission': True,
                'window_edges_exclude_non_token_punctuation': True,
                'record_alignment_counts': dict(sorted(alignment_counts.items())),
                'event_source_counts': dict(sorted(source_event_counts.items())),
            }
        with manifest_tmp.open("x" if include_source_text else "w", encoding="utf-8") as manifest_handle:
            manifest_created = True
            json.dump(manifest, manifest_handle, ensure_ascii=False, indent=2, sort_keys=True)
            manifest_handle.write("\n")
        if include_source_text:
            # Same-directory hard links publish without replacing a destination
            # created after the preflight. The pair is not crash-atomic; readers
            # must require the completed manifest and verify its output hash.
            os.link(output_tmp, output_path)
            os.link(manifest_tmp, manifest_path)
            output_tmp.unlink()
            manifest_tmp.unlink()
        else:
            os.replace(manifest_tmp, manifest_path)
        return manifest
    except Exception:
        if output_created or not include_source_text:
            output_tmp.unlink(missing_ok=True)
        if manifest_created or not include_source_text:
            manifest_tmp.unlink(missing_ok=True)
        raise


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
    parser.add_argument('--event-profile',default='legacy_v1',
                        choices=['legacy_v1','macro_core_v1','role_bound_v1','slot_lean_v1','slot_lean_v2'])
    parser.add_argument('--generic-body-motion',default=None,choices=['modifier','separate_event'])
    parser.add_argument('--include-source-text', action='store_true',
                        help='Attach raw caption windows/spans in a new schema; requires new paths and forbids --force.')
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
    manifest = export_dataset(
        texts_dir=args.texts_dir,
        output_path=output_path,
        manifest_path=manifest_path,
        open_vocab=not args.closed_vocab,
        use_caption_nlp=not args.trust_humanml_tags,
        dataset_version=str(args.dataset_version),
        limit=args.limit,
        force=bool(args.force),
        event_profile=args.event_profile,
        generic_body_motion=args.generic_body_motion,
        include_source_text=args.include_source_text,
    )
    counts = manifest["counts"]
    print(
        f"wrote {counts['records']} records / {counts['events']} events to "
        f"{output_path.resolve()}"
    )
    print(f"sha256 {manifest['output']['sha256']}")
    print(f"manifest {manifest_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
