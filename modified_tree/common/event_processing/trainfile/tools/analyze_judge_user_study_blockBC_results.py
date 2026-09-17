#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple


DEFAULT_MANIFEST = Path("datasets/thesis/user_study/blockBC_v1/manifest.json")


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _iter_result_files(path: Path) -> Iterable[Path]:
    if path.is_file():
        yield path
        return
    for cand in sorted(path.glob("*.json")):
        if cand.is_file():
            yield cand


def _index_manifest(manifest: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {str(t["trial_id"]): t for t in manifest.get("trials", [])}


def _trial_candidate_index(trial: Dict[str, Any]) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    by_slot = {}
    by_candidate_id = {}
    for cand in trial.get("candidates", []):
        by_slot[str(cand["slot_id"])] = cand
        by_candidate_id[str(cand["candidate_id"])] = cand
    return by_slot, by_candidate_id


def _bool_match_label(value: Any) -> str:
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return "unknown"


def analyze_results(result_paths: List[Path], manifest_path: Path) -> Dict[str, Any]:
    manifest = _load_json(manifest_path)
    trial_by_id = _index_manifest(manifest)

    totals = {
        "participants": 0,
        "answered_trials": 0,
        "b_answered": 0,
        "b_choose_high": 0,
        "b_choose_low": 0,
        "b_choose_unsure": 0,
        "c_answered_trials": 0,
        "c_candidate_answers": 0,
        "c_reject": 0,
        "c_yes": 0,
        "c_no": 0,
        "c_agree_mean": 0,
        "c_agree_peak": 0,
    }
    files_seen = []
    participant_rows = []

    for result_path in result_paths:
        payload = _load_json(result_path)
        responses = dict(payload.get("responses", {}) or {})
        files_seen.append(str(result_path))
        totals["participants"] += 1
        row = {
            "participant_id": payload.get("participant_id"),
            "answered_trials": len(responses),
            "b_answered": 0,
            "b_choose_high": 0,
            "b_choose_low": 0,
            "b_choose_unsure": 0,
            "c_answered_trials": 0,
            "c_candidate_answers": 0,
            "c_reject": 0,
            "c_agree_mean": 0,
            "c_agree_peak": 0,
        }

        for trial_id, resp in responses.items():
            trial = trial_by_id.get(str(trial_id))
            if not trial:
                continue
            totals["answered_trials"] += 1
            row["b_answered"] += 1
            totals["b_answered"] += 1

            chosen_id = str(resp.get("preferred_candidate_id") or "")
            chosen_slot = str(resp.get("preferred_candidate") or "").strip().lower()
            _, by_candidate_id = _trial_candidate_index(trial)
            chosen_cand = by_candidate_id.get(chosen_id)
            if chosen_cand:
                if str(chosen_cand.get("quality_role")) == "high":
                    totals["b_choose_high"] += 1
                    row["b_choose_high"] += 1
                elif str(chosen_cand.get("quality_role")) == "low":
                    totals["b_choose_low"] += 1
                    row["b_choose_low"] += 1
            elif chosen_slot == "unsure":
                totals["b_choose_unsure"] += 1
                row["b_choose_unsure"] += 1

            if not bool(resp.get("c_enabled")):
                continue

            part_match = dict(resp.get("part_match") or {})
            if not part_match:
                continue
            totals["c_answered_trials"] += 1
            row["c_answered_trials"] += 1

            slot_map = {
                "A": next((c for c in trial.get("candidates", []) if str(c.get("candidate_id")) == str((part_match.get("A") or {}).get("candidate_id"))), None),
                "B": next((c for c in trial.get("candidates", []) if str(c.get("candidate_id")) == str((part_match.get("B") or {}).get("candidate_id"))), None),
            }

            for slot in ["A", "B"]:
                answer = str((part_match.get(slot) or {}).get("answer") or "").strip().lower()
                if answer == "reject":
                    totals["c_reject"] += 1
                    row["c_reject"] += 1
                    continue
                if answer not in {"yes", "no"}:
                    continue
                cand = slot_map.get(slot)
                if not cand:
                    continue
                totals["c_candidate_answers"] += 1
                row["c_candidate_answers"] += 1
                if answer == "yes":
                    totals["c_yes"] += 1
                else:
                    totals["c_no"] += 1

                checks = dict(cand.get("judge_part6_checks") or {})
                mean_label = _bool_match_label(checks.get("part6_match_by_mean"))
                peak_label = _bool_match_label(checks.get("part6_match_by_peak"))
                if answer == mean_label:
                    totals["c_agree_mean"] += 1
                    row["c_agree_mean"] += 1
                if answer == peak_label:
                    totals["c_agree_peak"] += 1
                    row["c_agree_peak"] += 1

        participant_rows.append(row)

    b_accuracy = (totals["b_choose_high"] / totals["b_answered"]) if totals["b_answered"] else 0.0
    b_unsure_rate = (totals["b_choose_unsure"] / totals["b_answered"]) if totals["b_answered"] else 0.0
    c_reject_rate = (
        totals["c_reject"] / (totals["c_candidate_answers"] + totals["c_reject"])
        if (totals["c_candidate_answers"] + totals["c_reject"]) else 0.0
    )
    c_mean_agreement = (totals["c_agree_mean"] / totals["c_candidate_answers"]) if totals["c_candidate_answers"] else 0.0
    c_peak_agreement = (totals["c_agree_peak"] / totals["c_candidate_answers"]) if totals["c_candidate_answers"] else 0.0

    return {
        "metadata": {
            "manifest_path": str(manifest_path.resolve()),
            "result_files": files_seen,
            "num_result_files": len(files_seen),
        },
        "totals": totals,
        "summary": {
            "b_choose_high_rate": b_accuracy,
            "b_choose_unsure_rate": b_unsure_rate,
            "c_reject_rate": c_reject_rate,
            "c_mean_agreement_rate": c_mean_agreement,
            "c_peak_agreement_rate": c_peak_agreement,
        },
        "participants": participant_rows,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser("Analyze Block-BC user study results.")
    parser.add_argument("results_path", type=Path, help="One result JSON or a directory of result JSONs.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--json_out", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result_files = list(_iter_result_files(args.results_path))
    analysis = analyze_results(result_files, args.manifest)
    print(json.dumps(analysis, ensure_ascii=True, indent=2))
    if args.json_out:
        args.json_out.write_text(json.dumps(analysis, ensure_ascii=True, indent=2), encoding="utf-8")
        print(f"[blockBC-analyze] wrote json: {args.json_out}")


if __name__ == "__main__":
    main()
