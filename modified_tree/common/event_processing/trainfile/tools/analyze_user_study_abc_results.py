#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from newproj.trainfile.infer.infer_chain_stage2_root import _load_judge_for_guidance
from newproj.trainfile.tools.build_judge_user_study_blockBC_candidate_scores import (
    DEFAULT_CFG,
    DEFAULT_CKPT,
    _ensure_human3d_stats_env,
    _judge_part6_result,
    _part6_checks,
    _refresh_judge_head_masks,
    _score_event,
)


DEFAULT_RESULT_DIR = Path("datasets/thesis/user_study/userresult")
DEFAULT_A_MANIFEST = Path("datasets/thesis/user_study/user_study_bundle_AB_static_final/A/manifest.json")
DEFAULT_BC_CANDIDATE_SCORES = Path("datasets/thesis/judge_user_study_blockBC_candidate_scores_consolidated_v1.json")
DEFAULT_OUTPUT_JSON = Path("datasets/thesis/user_study/userresult_abc_summary_consolidated_v1.json")
DEFAULT_OUTPUT_MD = Path("datasets/thesis/user_study/userresult_abc_summary_consolidated_v1.md")


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _norm_cid(cid: Any) -> str:
    s = str(cid or "")
    return s.replace("test_rotroot135_rootsmooth_w9_p1_20x/", "mb_s1/")


def _truth_from_sample_id(sample_id: str) -> Optional[bool]:
    if "__positive_" in sample_id:
        return True
    if "__negative_" in sample_id:
        return False
    return None


def _answer_bool(answer: Any, *, yes_token: str = "yes", no_token: str = "no") -> Optional[bool]:
    s = str(answer or "").strip().lower()
    if s == yes_token:
        return True
    if s == no_token:
        return False
    return None


def _conf_new() -> Dict[str, int]:
    return {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "support": 0, "pos": 0, "neg": 0, "pred_pos": 0, "pred_neg": 0}


def _conf_add(conf: Dict[str, int], *, truth: bool, pred: bool) -> None:
    conf["support"] += 1
    conf["pos" if truth else "neg"] += 1
    conf["pred_pos" if pred else "pred_neg"] += 1
    if truth and pred:
        conf["tp"] += 1
    elif (not truth) and (not pred):
        conf["tn"] += 1
    elif (not truth) and pred:
        conf["fp"] += 1
    else:
        conf["fn"] += 1


def _conf_finalize(conf: Dict[str, int]) -> Dict[str, Any]:
    tp, tn, fp, fn = (int(conf[k]) for k in ("tp", "tn", "fp", "fn"))
    n = tp + tn + fp + fn

    def div(a: int, b: int) -> float:
        return float(a) / float(b) if b else 0.0

    prec = div(tp, tp + fp)
    rec = div(tp, tp + fn)
    return {
        **{k: int(v) for k, v in conf.items()},
        "accuracy": div(tp + tn, n),
        "precision": prec,
        "recall": rec,
        "specificity": div(tn, tn + fp),
        "f1": (2.0 * prec * rec / (prec + rec)) if (prec + rec) else 0.0,
    }


def _load_bc_manifests(root: Path) -> List[Dict[str, Any]]:
    manifests = []
    for path in sorted(root.rglob("manifest.json")):
        if "BC" not in str(path) and "blockBC" not in str(path):
            continue
        try:
            payload = _load_json(path)
        except Exception:
            continue
        if "trials" not in payload:
            continue
        by_id = {str(t.get("trial_id")): t for t in payload.get("trials", [])}
        manifests.append({"path": str(path), "payload": payload, "by_id": by_id})
    return manifests


def _manifest_match_score(result: Dict[str, Any], manifest: Dict[str, Any]) -> Tuple[int, int, int, int]:
    hits = 0
    total = 0
    trial_hits = 0
    trial_total = 0
    by_id = manifest["by_id"]
    for trial_id, resp in (result.get("responses") or {}).items():
        if "__trial_" not in str(trial_id):
            continue
        trial_total += 1
        trial = by_id.get(str(trial_id))
        if not trial:
            continue
        trial_hits += 1
        cand_ids = {_norm_cid(c.get("candidate_id")) for c in trial.get("candidates", [])}
        ids = []
        if resp.get("preferred_candidate_id"):
            ids.append(resp.get("preferred_candidate_id"))
        part = resp.get("part_match") or {}
        if isinstance(part, dict):
            for v in part.values():
                if isinstance(v, dict) and v.get("candidate_id"):
                    ids.append(v.get("candidate_id"))
        for cid in ids:
            total += 1
            if _norm_cid(cid) in cand_ids:
                hits += 1
    return trial_hits, trial_total, hits, total


def _select_manifest(result: Dict[str, Any], manifests: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    scored = []
    for m in manifests:
        trial_hits, trial_total, cid_hits, cid_total = _manifest_match_score(result, m)
        trial_rate = trial_hits / trial_total if trial_total else 0.0
        cid_rate = cid_hits / cid_total if cid_total else 0.0
        scored.append((trial_hits, trial_rate, cid_rate, cid_hits, cid_total, m))
    scored.sort(key=lambda x: (x[0], x[1], x[2], x[3]), reverse=True)
    return scored[0][5] if scored and scored[0][0] > 0 else None


def _candidate_score_maps(candidate_scores_path: Path) -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], Dict[Tuple[str, str], Dict[str, Any]]]:
    payload = _load_json(candidate_scores_path)
    exact: Dict[Tuple[str, str], Dict[str, Any]] = {}
    by_verb_cid: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for verb, info in (payload.get("verbs") or {}).items():
        for ev in info.get("events", []):
            for c in ev.get("candidates", []):
                cid = _norm_cid(c.get("candidate_id"))
                event_key = str(c.get("event_key") or ev.get("key") or "")
                exact[(event_key, cid)] = c
                by_verb_cid[(str(verb), cid)] = c
    return exact, by_verb_cid


def _part_standard_from_candidate(cand: Dict[str, Any], target_key: str) -> Optional[bool]:
    body = cand.get("judge_part6") or {}
    checks = cand.get("judge_part6_checks") or {}
    target_key = str(target_key or checks.get("target_part6") or "")
    if target_key in {"lhand", "rhand"}:
        return bool(checks.get("part6_match_by_mean"))
    if target_key == "both_hands":
        peak = body.get("part6_peak_prob") or {}
        pair_min = min(float(peak.get("lhand", 0.0)), float(peak.get("rhand", 0.0)))
        other_max = max(float(peak.get(k, 0.0)) for k in ["spine", "lleg", "rleg", "root"])
        return bool(pair_min >= 0.30 and pair_min > other_max)
    if target_key in {"lleg", "rleg"}:
        peak = body.get("part6_peak_prob") or {}
        target_peak = float(peak.get(target_key, 0.0))
        opp = "rleg" if target_key == "lleg" else "lleg"
        opp_peak = float(peak.get(opp, 0.0))
        non_leg = max(float(peak.get(k, 0.0)) for k in ["spine", "lhand", "rhand", "root"])
        presence = max(0.0, min(1.0, ((target_peak - non_leg) + 1.0) / 2.0))
        side = max(0.0, min(1.0, ((target_peak - opp_peak) + 1.0) / 2.0))
        return bool(0.7 * presence + 0.3 * side >= 0.45)
    return None


def _score_a_manifest_with_new_judge(a_manifest: Path) -> Dict[str, Dict[str, Any]]:
    manifest = _load_json(a_manifest)
    _ensure_human3d_stats_env()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    datasets_root = Path(__file__).resolve().parents[4] / "datasets"
    judge_cfg = Path(DEFAULT_CFG).resolve()
    judge_ckpt = Path(DEFAULT_CKPT).resolve()
    prev = Path.cwd()
    os.chdir(datasets_root)
    try:
        judge = _load_judge_for_guidance(device=device, judge_cfg_path=str(judge_cfg), judge_ckpt_path=str(judge_ckpt))
    finally:
        os.chdir(prev)
    _refresh_judge_head_masks(judge)
    base = a_manifest.parent
    out: Dict[str, Dict[str, Any]] = {}
    print(f"[abc] scoring A samples with new judge: {len(manifest.get('samples', []))}", flush=True)
    for i, s in enumerate(manifest.get("samples", []), start=1):
        if i % 25 == 0:
            print(f"  [A] {i}/{len(manifest.get('samples', []))}", flush=True)
        npz_path = base / s["media"]["npz_relpath"]
        with np.load(npz_path, allow_pickle=False) as z:
            motion12 = np.asarray(z["motion12"], dtype=np.float32)
        scores = _score_event(judge, str(s["verb"]), motion12, device=device)
        out[str(s["sample_id"])] = scores
    return out


def analyze(
    *,
    result_dir: Path,
    output_json: Path,
    output_md: Path,
    a_manifest: Path,
    bc_candidate_scores: Path,
    score_a_with_judge: bool,
) -> None:
    result_files = sorted(Path(result_dir).glob("*.json"))
    bc_manifests = _load_bc_manifests(Path("datasets/thesis/user_study"))
    bc_exact, bc_by_verb_cid = _candidate_score_maps(bc_candidate_scores)
    a_samples = {s["sample_id"]: s for s in _load_json(a_manifest).get("samples", [])}
    a_new_scores = _score_a_manifest_with_new_judge(a_manifest) if score_a_with_judge else {}

    file_infos = []
    a_conf = _conf_new()
    a_by_file: Dict[str, Dict[str, Any]] = {}
    a_judge_conf = _conf_new()
    b_total = Counter()
    c_conf = _conf_new()
    c_by_group = defaultdict(_conf_new)
    b_by_file: Dict[str, Counter] = {}
    c_by_file: Dict[str, Counter] = {}
    details = {"A": [], "BC": []}

    for path in result_files:
        data = _load_json(path)
        study = str(data.get("study_version") or "")
        responses = data.get("responses") or {}
        kind = "A" if any("contains_target_verb" in r for r in responses.values() if isinstance(r, dict)) else "BC"
        info = {
            "file": str(path),
            "participant_id": data.get("participant_id"),
            "study_version": study,
            "kind": kind,
            "num_order": len(data.get("order") or []),
            "num_responses": len(responses),
        }
        if kind == "A":
            fconf = _conf_new()
            fjconf = _conf_new()
            for sample_id, resp in responses.items():
                truth = _truth_from_sample_id(str(sample_id))
                ans = _answer_bool(resp.get("contains_target_verb"))
                if truth is None or ans is None:
                    continue
                _conf_add(a_conf, truth=truth, pred=ans)
                _conf_add(fconf, truth=truth, pred=ans)
                judge_score = None
                judge_pred = None
                if sample_id in a_new_scores:
                    judge_score = float(a_new_scores[sample_id]["topk_010_prob"])
                    judge_pred = bool(judge_score >= 0.5)
                    _conf_add(a_judge_conf, truth=truth, pred=judge_pred)
                    _conf_add(fjconf, truth=truth, pred=judge_pred)
                details["A"].append(
                    {
                        "file": str(path),
                        "participant_id": data.get("participant_id"),
                        "sample_id": sample_id,
                        "verb": str(a_samples.get(sample_id, {}).get("verb", "") or str(sample_id).split("__")[0]),
                        "truth_positive": truth,
                        "user_answer": resp.get("contains_target_verb"),
                        "user_binary": ans,
                        "user_correct": bool(ans == truth),
                        "new_judge_topk010": judge_score,
                        "new_judge_binary_0p5": judge_pred,
                        "new_judge_correct_0p5": (bool(judge_pred == truth) if judge_pred is not None else None),
                    }
                )
            a_by_file[str(path)] = {"user_vs_design": _conf_finalize(fconf), "new_judge_vs_design": _conf_finalize(fjconf)}
        else:
            manifest = _select_manifest(data, bc_manifests)
            info["matched_manifest"] = manifest["path"] if manifest else None
            fcnt = Counter()
            fccnt = Counter()
            for trial_id, resp in responses.items():
                if "__trial_" not in str(trial_id):
                    continue
                trial = (manifest or {}).get("by_id", {}).get(str(trial_id)) if manifest else None
                if not trial:
                    fcnt["missing_trial_manifest"] += 1
                    continue
                slot_by_ab = {"A": trial.get("candidates", [None, None])[0], "B": trial.get("candidates", [None, None])[1]}
                cand_rows = {}
                for ab, cand_m in slot_by_ab.items():
                    if not cand_m:
                        continue
                    cid = _norm_cid(cand_m.get("candidate_id"))
                    evkey = str(cand_m.get("event_key") or "")
                    verb = str(trial.get("verb") or "")
                    row = bc_exact.get((evkey, cid)) or bc_by_verb_cid.get((verb, cid))
                    cand_rows[ab] = row
                score_a = float((cand_rows.get("A") or {}).get("scores", {}).get("topk_010_prob", "nan"))
                score_b = float((cand_rows.get("B") or {}).get("scores", {}).get("topk_010_prob", "nan"))
                judge_pref = None
                if np.isfinite(score_a) and np.isfinite(score_b):
                    judge_pref = "A" if score_a > score_b else "B" if score_b > score_a else "tie"
                user_pref = str(resp.get("preferred_candidate") or "")
                fcnt["b_total"] += 1
                b_total["b_total"] += 1
                if user_pref == "unsure":
                    fcnt["b_unsure"] += 1
                    b_total["b_unsure"] += 1
                elif judge_pref in {"A", "B"} and user_pref in {"A", "B"}:
                    fcnt["b_answered"] += 1
                    b_total["b_answered"] += 1
                    if user_pref == judge_pref:
                        fcnt["b_agree_new_judge"] += 1
                        b_total["b_agree_new_judge"] += 1
                    else:
                        fcnt["b_disagree_new_judge"] += 1
                        b_total["b_disagree_new_judge"] += 1
                else:
                    fcnt["b_unscored_or_invalid"] += 1
                    b_total["b_unscored_or_invalid"] += 1

                c_enabled = bool(resp.get("c_enabled"))
                c_prompt = trial.get("c_prompt") or {}
                target_key = str(c_prompt.get("target_part6") or "")
                group = "single_hand" if target_key in {"lhand", "rhand"} else "single_leg" if target_key in {"lleg", "rleg"} else "both_hands" if target_key == "both_hands" else "other"
                c_parts = resp.get("part_match") or {}
                c_details = {}
                if c_enabled and isinstance(c_parts, dict):
                    for ab, ans_rec in c_parts.items():
                        if ab not in cand_rows:
                            continue
                        ans = _answer_bool((ans_rec or {}).get("answer"))
                        if ans is None:
                            fccnt[f"c_{str((ans_rec or {}).get('answer') or 'missing')}"] += 1
                            continue
                        pred = _part_standard_from_candidate(cand_rows[ab] or {}, target_key)
                        if pred is None:
                            fccnt["c_unscored"] += 1
                            continue
                        _conf_add(c_conf, truth=ans, pred=pred)
                        _conf_add(c_by_group[group], truth=ans, pred=pred)
                        fccnt["c_answered"] += 1
                        fccnt["c_agree_new_judge" if ans == pred else "c_disagree_new_judge"] += 1
                        c_details[ab] = {
                            "user_answer": (ans_rec or {}).get("answer"),
                            "user_binary": ans,
                            "new_judge_partmatch": pred,
                            "agree": bool(ans == pred),
                            "candidate_id": _norm_cid((ans_rec or {}).get("candidate_id") or (slot_by_ab.get(ab) or {}).get("candidate_id")),
                        }
                details["BC"].append(
                    {
                        "file": str(path),
                        "participant_id": data.get("participant_id"),
                        "trial_id": trial_id,
                        "verb": str(trial.get("verb") if trial else ""),
                        "matched_manifest": info.get("matched_manifest"),
                        "user_pref": user_pref,
                        "judge_pref_new": judge_pref,
                        "user_agree_new_judge": (user_pref == judge_pref if user_pref in {"A", "B"} and judge_pref in {"A", "B"} else None),
                        "score_A_new": score_a if np.isfinite(score_a) else None,
                        "score_B_new": score_b if np.isfinite(score_b) else None,
                        "score_gap_abs_new": abs(score_a - score_b) if np.isfinite(score_a) and np.isfinite(score_b) else None,
                        "c_enabled": c_enabled,
                        "c_target_key": target_key,
                        "c_group": group,
                        "c_details": c_details,
                    }
                )
            b_by_file[str(path)] = fcnt
            c_by_file[str(path)] = fccnt
        file_infos.append(info)

    def _rate(num: int, den: int) -> float:
        return float(num) / float(den) if den else 0.0

    b_summary = dict(b_total)
    b_summary["b_agree_rate_answered"] = _rate(b_total["b_agree_new_judge"], b_total["b_answered"])
    b_summary["b_unsure_rate"] = _rate(b_total["b_unsure"], b_total["b_total"])

    c_summary = _conf_finalize(c_conf)
    out = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "result_dir": str(result_dir),
            "a_manifest": str(a_manifest),
            "bc_candidate_scores": str(bc_candidate_scores),
            "score_a_with_judge": bool(score_a_with_judge),
            "num_files": len(result_files),
        },
        "files": file_infos,
        "A": {
            "user_vs_design": _conf_finalize(a_conf),
            "new_judge_vs_design": _conf_finalize(a_judge_conf),
            "by_file": a_by_file,
        },
        "B": {
            "user_vs_new_judge": b_summary,
            "by_file": {k: dict(v, b_agree_rate_answered=_rate(v["b_agree_new_judge"], v["b_answered"]), b_unsure_rate=_rate(v["b_unsure"], v["b_total"])) for k, v in b_by_file.items()},
        },
        "C": {
            "user_vs_new_judge": c_summary,
            "by_group": {k: _conf_finalize(v) for k, v in sorted(c_by_group.items())},
            "by_file": {k: dict(v, c_agree_rate=_rate(v["c_agree_new_judge"], v["c_answered"])) for k, v in c_by_file.items()},
        },
        "details": details,
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        "# ABC User Study Summary With Consolidated Judge",
        "",
        f"- Result dir: `{result_dir}`",
        f"- Files: {len(result_files)}",
        f"- BC judge scores: `{bc_candidate_scores}`",
        "",
        "## File Classification",
    ]
    for f in file_infos:
        md.append(f"- `{Path(f['file']).name}`: {f['kind']}, participant={f.get('participant_id')}, study={f.get('study_version')}, responses={f.get('num_responses')}, manifest={f.get('matched_manifest')}")
    a = out["A"]["user_vs_design"]
    aj = out["A"]["new_judge_vs_design"]
    md.extend([
        "",
        "## A Block",
        f"- User vs design: n={a['support']}, acc={a['accuracy']:.4f}, yes-positive F1={a['f1']:.4f}, TP={a['tp']}, TN={a['tn']}, FP={a['fp']}, FN={a['fn']}",
        f"- New judge vs design @0.5: n={aj['support']}, acc={aj['accuracy']:.4f}, F1={aj['f1']:.4f}, TP={aj['tp']}, TN={aj['tn']}, FP={aj['fp']}, FN={aj['fn']}",
        "",
        "## B Block",
        f"- Total trials: {b_summary.get('b_total', 0)}",
        f"- Answered A/B: {b_summary.get('b_answered', 0)}",
        f"- Unsure: {b_summary.get('b_unsure', 0)} ({b_summary.get('b_unsure_rate', 0.0):.4f})",
        f"- User agrees with new judge among answered: {b_summary.get('b_agree_new_judge', 0)}/{b_summary.get('b_answered', 0)} = {b_summary.get('b_agree_rate_answered', 0.0):.4f}",
        "",
        "## C Block",
        f"- User yes/no vs new judge part-match: n={c_summary['support']}, acc={c_summary['accuracy']:.4f}, F1={c_summary['f1']:.4f}, TP={c_summary['tp']}, TN={c_summary['tn']}, FP={c_summary['fp']}, FN={c_summary['fn']}",
    ])
    for group, m in out["C"]["by_group"].items():
        md.append(f"- `{group}`: n={m['support']}, acc={m['accuracy']:.4f}, F1={m['f1']:.4f}, TP={m['tp']}, TN={m['tn']}, FP={m['fp']}, FN={m['fn']}")
    output_md.write_text("\n".join(md), encoding="utf-8")
    print(f"[abc] wrote: {output_json}")
    print(f"[abc] wrote: {output_md}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze mixed A/BC user study result JSON files and compare with consolidated judge.")
    p.add_argument("--result_dir", type=Path, default=DEFAULT_RESULT_DIR)
    p.add_argument("--a_manifest", type=Path, default=DEFAULT_A_MANIFEST)
    p.add_argument("--bc_candidate_scores", type=Path, default=DEFAULT_BC_CANDIDATE_SCORES)
    p.add_argument("--output_json", type=Path, default=DEFAULT_OUTPUT_JSON)
    p.add_argument("--output_md", type=Path, default=DEFAULT_OUTPUT_MD)
    p.add_argument("--no_score_a_with_judge", action="store_true")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    analyze(
        result_dir=args.result_dir,
        output_json=args.output_json,
        output_md=args.output_md,
        a_manifest=args.a_manifest,
        bc_candidate_scores=args.bc_candidate_scores,
        score_a_with_judge=not bool(args.no_score_a_with_judge),
    )


if __name__ == "__main__":
    main()
