#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple


DEFAULT_MANIFEST = Path("datasets/thesis/user_study/user_study_bundle_A_static_final/A/manifest.json")


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _norm_answer(value: str) -> str:
    raw = str(value or "").strip().lower()
    return {
        "yes": "Yes",
        "no": "No",
        "unsure": "Unsure",
        "unknown": "Unsure",
        "": "",
    }.get(raw, raw)


def _manifest_lookup(manifest: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for sample in manifest.get("samples", []) or []:
        out[str(sample["sample_id"])] = sample
    return out


def _iter_result_rows(payload: Any) -> Iterable[Tuple[str, Dict[str, Any]]]:
    if isinstance(payload, dict):
        responses = payload.get("responses")
        if isinstance(responses, dict):
            for sample_id, ans in responses.items():
                if isinstance(ans, dict):
                    yield str(sample_id), ans
                else:
                    yield str(sample_id), {"contains_target_verb": ans}
            return
        if isinstance(responses, list):
            for row in responses:
                if not isinstance(row, dict):
                    continue
                sample_id = row.get("sample_id") or row.get("id") or row.get("sample")
                if sample_id is not None:
                    yield str(sample_id), row
            return
        results = payload.get("results")
        if isinstance(results, list):
            for row in results:
                if not isinstance(row, dict):
                    continue
                sample_id = row.get("sample_id") or row.get("id") or row.get("sample")
                if sample_id is not None:
                    yield str(sample_id), row
            return
    if isinstance(payload, list):
        for row in payload:
            if not isinstance(row, dict):
                continue
            sample_id = row.get("sample_id") or row.get("id") or row.get("sample")
            if sample_id is not None:
                yield str(sample_id), row


def _extract_answer(row: Dict[str, Any]) -> str:
    for key in ("contains_target_verb", "answer", "label", "response", "choice"):
        if key in row:
            return _norm_answer(str(row.get(key, "")))
    return ""


def analyze(result_path: Path, manifest_path: Path, *, max_examples: int = 20) -> Dict[str, Any]:
    manifest = _load_json(manifest_path)
    lookup = _manifest_lookup(manifest)
    payload = _load_json(result_path)

    participant_id = payload.get("participant_id") if isinstance(payload, dict) else None
    created_at = payload.get("created_at") if isinstance(payload, dict) else None
    study_version = payload.get("study_version") if isinstance(payload, dict) else None

    overall = Counter()
    by_role: Dict[str, Counter] = defaultdict(Counter)
    by_slot: Dict[Tuple[str, int], Counter] = defaultdict(Counter)
    by_negative_source: Dict[str, Counter] = defaultdict(Counter)

    total = 0
    agreement = 0
    missing_manifest_ids: List[str] = []
    empty_answer_ids: List[str] = []
    false_positive_negatives: List[Dict[str, Any]] = []
    false_negative_positives: List[Dict[str, Any]] = []

    for sample_id, row in _iter_result_rows(payload):
        sample = lookup.get(sample_id)
        if sample is None:
            missing_manifest_ids.append(sample_id)
            continue
        answer = _extract_answer(row)
        if not answer:
            empty_answer_ids.append(sample_id)
            continue

        role = str(sample.get("role", ""))
        variant = int(sample.get("variant", 0) or 0)
        verb = str(sample.get("verb", ""))
        text = str(((sample.get("display") or {}).get("event_text")) or "")
        source_type = str(((sample.get("provenance") or {}).get("source_type")) or "")

        overall[answer] += 1
        by_role[role][answer] += 1
        by_slot[(role, variant)][answer] += 1
        if role == "negative":
            by_negative_source[source_type][answer] += 1
        total += 1

        if role == "positive" and answer == "Yes":
            agreement += 1
        elif role == "negative" and answer == "No":
            agreement += 1
        elif role == "positive" and answer == "No":
            false_negative_positives.append(
                {
                    "verb": verb,
                    "sample_id": sample_id,
                    "variant": variant,
                    "text": text,
                }
            )
        elif role == "negative" and answer == "Yes":
            false_positive_negatives.append(
                {
                    "verb": verb,
                    "sample_id": sample_id,
                    "variant": variant,
                    "source_type": source_type,
                    "text": text,
                }
            )

    summary = {
        "result_path": str(result_path),
        "manifest_path": str(manifest_path),
        "participant_id": participant_id,
        "created_at": created_at,
        "study_version": study_version,
        "total_answered": total,
        "overall": dict(overall),
        "agreement_count": agreement,
        "agreement_rate": (agreement / total) if total else None,
        "by_role": {k: dict(v) for k, v in by_role.items()},
        "by_slot": {f"{role}_{variant}": dict(v) for (role, variant), v in sorted(by_slot.items())},
        "by_negative_source": {k: dict(v) for k, v in by_negative_source.items()},
        "false_positive_negatives": false_positive_negatives[:max_examples],
        "false_negative_positives": false_negative_positives[:max_examples],
        "missing_manifest_ids": missing_manifest_ids,
        "empty_answer_ids": empty_answer_ids,
    }
    return summary


def _fmt_pct(num: int, den: int) -> str:
    return "n/a" if den == 0 else f"{num/den*100:.1f}%"


def print_summary(summary: Dict[str, Any]) -> None:
    total = int(summary["total_answered"])
    agreement = int(summary["agreement_count"])
    overall = summary["overall"]
    by_role = summary["by_role"]
    by_slot = summary["by_slot"]
    by_negative_source = summary["by_negative_source"]

    print(f"Result file: {summary['result_path']}")
    print(f"Manifest:    {summary['manifest_path']}")
    if summary.get("participant_id") is not None:
        print(f"Participant: {summary['participant_id']}")
    if summary.get("created_at"):
        print(f"Created at:  {summary['created_at']}")
    if summary.get("study_version"):
        print(f"Study ver.:  {summary['study_version']}")
    print()
    print(f"Total answered: {total}")
    print(f"Overall: {overall}")
    print(f"Agreement: {agreement}/{total} = {_fmt_pct(agreement, total)}")
    print()

    pos = by_role.get("positive", {})
    neg = by_role.get("negative", {})
    pos_total = sum(pos.values())
    neg_total = sum(neg.values())
    print("Positive")
    print(f"  total: {pos_total}")
    print(f"  counts: {pos}")
    print(f"  Yes rate: {_fmt_pct(int(pos.get('Yes', 0)), pos_total)}")
    print()
    print("Negative")
    print(f"  total: {neg_total}")
    print(f"  counts: {neg}")
    print(f"  No rate: {_fmt_pct(int(neg.get('No', 0)), neg_total)}")
    print()

    print("By slot")
    for key in sorted(by_slot):
        counts = by_slot[key]
        total_slot = sum(counts.values())
        print(f"  {key}: total={total_slot} {counts}")
    print()

    if by_negative_source:
        print("Negative by source_type")
        for source_type in sorted(by_negative_source):
            counts = by_negative_source[source_type]
            total_slot = sum(counts.values())
            no_count = int(counts.get("No", 0))
            print(f"  {source_type}: total={total_slot} {counts} No_rate={_fmt_pct(no_count, total_slot)}")
        print()

    if summary["false_negative_positives"]:
        print("Positive answered No (examples)")
        for row in summary["false_negative_positives"]:
            print(f"  {row['verb']} | {row['sample_id']} | v{row['variant']} | {row['text']}")
        print()

    if summary["false_positive_negatives"]:
        print("Negative answered Yes (examples)")
        for row in summary["false_positive_negatives"]:
            print(f"  {row['verb']} | {row['sample_id']} | v{row['variant']} | {row['source_type']} | {row['text']}")
        print()

    if summary["missing_manifest_ids"]:
        print(f"Warning: {len(summary['missing_manifest_ids'])} sample ids were not found in manifest.")
    if summary["empty_answer_ids"]:
        print(f"Warning: {len(summary['empty_answer_ids'])} sample ids had empty answers.")


def main() -> None:
    parser = argparse.ArgumentParser("Analyze Block-A user-study result JSON against the current manifest.")
    parser.add_argument("result", type=Path, help="Path to a participant result JSON file.")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help=f"Path to Block-A manifest JSON (default: {DEFAULT_MANIFEST})",
    )
    parser.add_argument("--max_examples", type=int, default=20, help="How many mistake examples to print per bucket.")
    parser.add_argument("--json_out", type=Path, default=None, help="Optional path to save the computed summary as JSON.")
    args = parser.parse_args()

    summary = analyze(args.result, args.manifest, max_examples=args.max_examples)
    print_summary(summary)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        with args.json_out.open("w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        print()
        print(f"Saved summary JSON: {args.json_out}")


if __name__ == "__main__":
    main()
