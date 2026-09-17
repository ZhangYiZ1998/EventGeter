#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import html
import json
import os
import sys
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from models.action_judge import _compute_topk_k, mil_topk_pool_2d_masked
from common.part_assign import verb2parts
from newproj.trainfile.infer.infer_chain_stage2_root import _load_judge_for_guidance
from newproj.trainfile.tools.export_judge_user_study_blockA_media import (
    _ensure_dir,
    _load_motion12,
    _render_gif,
    _resolve_motion_dirs,
    _to_local_joints,
)
from models.smpl_joint import SMPLJoint
from newproj.data.traindis_utils import seg_to_crop_bounds


DEFAULT_EVENTS = Path("datasets/thesis/judge_user_study_blockC_event_candidates_v1.json")
DEFAULT_BUNDLE = Path("datasets/thesis/judge_user_study_blockBC_score_review_v1")
DEFAULT_CFG = Path("datasets/configs/dis.yaml")
DEFAULT_CKPT = Path("datasets/checkpoints/actdis/stage2_joint/stage2_joint.ckpt")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>BC/C Judge Review</title>
  <style>
    :root {{
      --bg: #f6f1e8;
      --panel: rgba(255,255,255,.88);
      --line: rgba(43,54,56,.12);
      --ink: #1f2a2d;
      --muted: #6f7b7e;
      --accent: #0f766e;
      --accent2: #2563eb;
      --good-bg: rgba(22,163,74,.10);
      --good-line: rgba(22,163,74,.28);
      --good-ink: #166534;
      --bad-bg: rgba(220,38,38,.10);
      --bad-line: rgba(220,38,38,.24);
      --bad-ink: #991b1b;
      --neutral-bg: rgba(148,163,184,.12);
      --neutral-line: rgba(148,163,184,.24);
      --neutral-ink: #475569;
      --shadow: 0 18px 44px rgba(29,41,43,.08);
      --radius: 22px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: linear-gradient(180deg, #fbf7ef 0%, #efe8db 100%);
      color: var(--ink);
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    }}
    .app {{
      min-height: 100vh;
      display: grid;
      grid-template-columns: 300px 1fr;
      gap: 18px;
      padding: 18px;
    }}
    .sidebar, .main {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 28px;
      box-shadow: var(--shadow);
      min-height: 0;
      overflow: hidden;
    }}
    .sidebar {{
      display: grid;
      grid-template-rows: auto auto 1fr;
    }}
    .brand {{
      padding: 22px 22px 14px;
      border-bottom: 1px solid var(--line);
    }}
    .brand h1 {{
      margin: 0;
      font-size: 30px;
      line-height: .95;
      letter-spacing: -.04em;
      font-family: Georgia, "Times New Roman", serif;
    }}
    .brand p {{
      margin: 10px 0 0;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }}
    .meta {{
      padding: 12px 18px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      font-size: 12px;
      color: var(--muted);
      border-bottom: 1px solid var(--line);
    }}
    .verbList {{
      overflow: auto;
      padding: 10px;
      display: grid;
      gap: 8px;
    }}
    .verbBtn {{
      border: 1px solid var(--line);
      border-radius: 18px;
      background: rgba(255,255,255,.72);
      padding: 10px 12px;
      text-align: left;
      cursor: pointer;
      color: var(--ink);
    }}
    .verbBtn.active {{
      border-color: rgba(15,118,110,.35);
      background: rgba(222,245,241,.9);
      box-shadow: inset 0 0 0 1px rgba(15,118,110,.25);
    }}
    .verbBtn .top {{
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: baseline;
    }}
    .verbBtn .verb {{
      font-weight: 800;
      color: var(--accent);
      letter-spacing: .02em;
    }}
    .verbBtn .count {{
      color: var(--muted);
      font-size: 12px;
    }}
    .main {{
      display: grid;
      grid-template-rows: auto 1fr;
    }}
    .header {{
      padding: 20px 22px 12px;
      border-bottom: 1px solid var(--line);
    }}
    .header h2 {{
      margin: 0;
      font-size: 28px;
      letter-spacing: -.03em;
    }}
    .header p {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }}
    .cards {{
      overflow: auto;
      padding: 16px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
      gap: 16px;
      align-content: start;
    }}
    .card {{
      background: rgba(255,255,255,.84);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 10px 24px rgba(29,41,43,.06);
      overflow: hidden;
      display: grid;
      grid-template-rows: auto auto auto 1fr;
    }}
    .cardTop {{
      padding: 16px 18px 10px;
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
    }}
    .eventText {{
      font-size: 16px;
      font-weight: 700;
      line-height: 1.35;
    }}
    .tags {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }}
    .tag {{
      border-radius: 999px;
      padding: 4px 8px;
      font-size: 11px;
      background: rgba(37,99,235,.08);
      border: 1px solid rgba(37,99,235,.15);
      color: #214ba2;
    }}
    .gifWrap {{
      padding: 0 18px 14px;
    }}
    .gifWrap img {{
      width: 100%;
      border-radius: 18px;
      border: 1px solid var(--line);
      background: white;
      display: block;
    }}
    .scores {{
      padding: 0 18px 14px;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
    }}
    .scoreBox {{
      border: 1px solid var(--line);
      border-radius: 16px;
      background: rgba(247,248,250,.92);
      padding: 10px 12px;
    }}
    .scoreBox .label {{
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .08em;
    }}
    .scoreBox .value {{
      margin-top: 6px;
      font-size: 24px;
      font-weight: 800;
      color: var(--accent);
      font-family: "Courier New", monospace;
    }}
    .scoreBox .sub {{
      margin-top: 3px;
      color: var(--muted);
      font-size: 11px;
      font-family: "Courier New", monospace;
    }}
    .details {{
      border-top: 1px solid var(--line);
      padding: 14px 18px 18px;
      display: grid;
      gap: 8px;
    }}
    .mono {{
      font-family: "Courier New", monospace;
      font-size: 12px;
      color: var(--muted);
      overflow-wrap: anywhere;
    }}
    .detailRow {{
      display: grid;
      gap: 4px;
    }}
    .detailLabel {{
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .08em;
    }}
    .judgeGrid {
      padding: 0 18px 14px;
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }
    .judgeBox {
      border: 1px solid var(--line);
      border-radius: 16px;
      background: rgba(250,250,251,.95);
      padding: 12px;
      display: grid;
      gap: 8px;
    }
    .judgeBox.full {
      grid-column: 1 / -1;
    }
    .judgeTitle {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: .08em;
      color: var(--muted);
    }
    .judgeRow {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      font-size: 13px;
    }
    .judgeRow .lhs {
      color: var(--muted);
    }
    .judgeRow .rhs {
      font-weight: 700;
      text-align: right;
    }
    .chips {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
    .chip {
      border-radius: 999px;
      padding: 4px 8px;
      font-size: 11px;
      border: 1px solid var(--neutral-line);
      background: var(--neutral-bg);
      color: var(--neutral-ink);
    }
    .chip.good {
      border-color: var(--good-line);
      background: var(--good-bg);
      color: var(--good-ink);
    }
    .chip.bad {
      border-color: var(--bad-line);
      background: var(--bad-bg);
      color: var(--bad-ink);
    }
    .chip.note {
      border-color: rgba(217,119,6,.22);
      background: rgba(217,119,6,.10);
      color: #92400e;
    }

  </style>
</head>
<body>
  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <h1>BC/C Judge Review</h1>
        <p>Visual comparison of event-level scores plus judge body-part predictions on the current C-eligible source-event pool.</p>
      </div>
      <div class="meta">
        <span id="metaSummary"></span>
        <span id="metaVersion"></span>
      </div>
      <div class="verbList" id="verbList"></div>
    </aside>
    <main class="main">
      <div class="header">
        <h2 id="verbTitle">Verb</h2>
        <p id="verbDesc"></p>
      </div>
      <div class="cards" id="cards"></div>
    </main>
  </div>
  <script>
    let MANIFEST = null;

    function fmt(x) {{
      return Number(x).toFixed(4);
    }}

    function renderVerbList(selectedVerb) {{
      const root = document.getElementById('verbList');
      root.innerHTML = '';
      MANIFEST.verbs.forEach(v => {{
        const btn = document.createElement('button');
        btn.className = 'verbBtn' + (v.verb === selectedVerb ? ' active' : '');
        btn.onclick = () => render(v.verb);
        btn.innerHTML = `
          <div class="top">
            <span class="verb">${{v.verb}}</span>
            <span class="count">${{v.events.length}} events</span>
          </div>
          <div class="mono">${{v.c_prompt_summary}}</div>
        `;
        root.appendChild(btn);
      }});
    }}

    function renderCards(entry) {{
      const cards = document.getElementById('cards');
      cards.innerHTML = '';
      entry.events.forEach(ev => {{
        const wrap = document.createElement('article');
        wrap.className = 'card';
        const tags = [
          ev.split,
          ev.c_prompt_level,
          ...(ev.side_tokens || []),
        ].map(x => `<span class="tag">${{x}}</span>`).join('');
        wrap.innerHTML = `
          <div class="cardTop">
            <div class="eventText">${{escapeHtml(ev.local_text)}}</div>
            <div class="tags">${{tags}}</div>
          </div>
          <div class="gifWrap">
            <img src="${{ev.media.gif_relpath}}" alt="${{escapeHtml(ev.local_text)}}" />
          </div>
          <div class="scores">
            <div class="scoreBox">
              <div class="label">Top-k 0.10</div>
              <div class="value">${{fmt(ev.scores.topk_010_prob)}}</div>
              <div class="sub">k=${{ev.scores.topk_010_k}} | T=${{ev.scores.T}} | K=${{ev.scores.active_parts}}</div>
            </div>
            <div class="scoreBox">
              <div class="label">Top-k 0.05</div>
              <div class="value">${{fmt(ev.scores.topk_005_prob)}}</div>
              <div class="sub">k=${{ev.scores.topk_005_k}} | T=${{ev.scores.T}} | K=${{ev.scores.active_parts}}</div>
            </div>
            <div class="scoreBox">
              <div class="label">Focused Mean</div>
              <div class="value">${{fmt(ev.scores.focused_mean_prob)}}</div>
              <div class="sub">valid focused mean</div>
            </div>
          </div>
          <div class="judgeGrid">
            ${{renderJudgeBoxes(ev)}}
          </div>
          <div class="details">
            <div class="detailRow">
              <div class="detailLabel">Key</div>
              <div class="mono">${{escapeHtml(ev.key)}}</div>
            </div>
            <div class="detailRow">
              <div class="detailLabel">Caption</div>
              <div>${{escapeHtml(ev.caption || '')}}</div>
            </div>
            <div class="detailRow">
              <div class="detailLabel">Display Seg</div>
              <div class="mono">${{JSON.stringify(ev.display_seg || ev.seg)}}</div>
            </div>
            <div class="detailRow">
              <div class="detailLabel">Body-part parse</div>
              <div class="mono">parts_hint=${{JSON.stringify(ev.parts_hint)}} | body_tokens=${{JSON.stringify(ev.body_tokens)}} | side_tokens=${{JSON.stringify(ev.side_tokens)}} | gp=${{JSON.stringify(ev.gp)}}</div>
            </div>
          </div>
        `;
        cards.appendChild(wrap);
      }});
    }}

    function escapeHtml(s) {{
      return String(s)
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#039;');
    }}



    function chip(label, cls) {
      return `<span class="chip ${cls||''}">${escapeHtml(label)}</span>`;
    }

    function boolChip(label, ok) {
      return chip(label, ok ? 'good' : 'bad');
    }

    function fmtMaybe(x) {
      if (x === null || x === undefined || Number.isNaN(Number(x))) return 'n/a';
      return fmt(x);
    }

    function renderJudgeBoxes(ev) {
      const target = ev.c_target || {};
      const body = ev.judge_bodypart_scores || {};
      const checks = ev.judge_target_checks || {};
      const flags = [];
      if (ev.c_selection_tier) flags.push(chip(`tier:${ev.c_selection_tier}`));
      if (ev.c_clean_target === true) flags.push(chip('clean-target','good'));
      if (ev.c_manual_review_recommended) flags.push(chip('manual-review','note'));
      const partMatch = checks.part6_match_by_peak;

      return `
        <div class="judgeBox">
          <div class="judgeTitle">Target Parse (part6 only)</div>
          <div class="chips">${flags.join('')}</div>
          <div class="judgeRow"><span class="lhs">part6</span><span class="rhs">${escapeHtml(target.part6 || 'n/a')}</span></div>
          <div class="judgeRow"><span class="lhs">phrase match</span><span class="rhs">${escapeHtml(target.phrase_match || 'n/a')}</span></div>
        </div>
        <div class="judgeBox">
          <div class="judgeTitle">Judge Part6 Result</div>
          <div class="chips">
            ${boolChip(`part peak ${partMatch ? 'match' : 'mismatch'}`, !!partMatch)}
          </div>
          <div class="judgeRow"><span class="lhs">pred part (peak / mean)</span><span class="rhs">${escapeHtml(body.pred_part6_by_peak || 'n/a')} / ${escapeHtml(body.pred_part6_by_mean || 'n/a')}</span></div>
          <div class="judgeRow"><span class="lhs">side margin (peak / mean)</span><span class="rhs">${fmtMaybe(checks.side_margin_peak)} / ${fmtMaybe(checks.side_margin_mean)}</span></div>
        </div>
        <div class="judgeBox full">
          <div class="judgeTitle">Target vs Judge Checks</div>
          <div class="chips">
            ${boolChip(`part mean ${checks.part6_match_by_mean ? 'match' : 'mismatch'}`, !!checks.part6_match_by_mean)}
          </div>
          <div class="judgeRow"><span class="lhs">target side tokens</span><span class="rhs">${escapeHtml((target.side_tokens || []).join(', ') || 'n/a')}</span></div>
          <div class="judgeRow"><span class="lhs">all matched phrases</span><span class="rhs">${escapeHtml((target.phrase_matches_all || []).join(' | ') || 'n/a')}</span></div>
        </div>`;
    }

    function render(verb) {{
      const entry = MANIFEST.verbs.find(v => v.verb === verb) || MANIFEST.verbs[0];
      document.getElementById('verbTitle').textContent = entry.verb;
      document.getElementById('verbDesc').textContent =
        `Showing ${entry.events.length} GT event clips. Each card shows event-level scores and judge body-part predictions vs parsed target.`;
      renderVerbList(entry.verb);
      renderCards(entry);
    }}

    async function init() {{
      try {{
        const resp = await fetch('./review_manifest.json', {{ cache: 'no-store' }});
        if (!resp.ok) {{
          throw new Error(`Failed to load review_manifest.json (${resp.status})`);
        }}
        MANIFEST = await resp.json();
        document.getElementById('metaSummary').textContent =
          `${{MANIFEST.metadata.num_verbs}} verbs / ${{MANIFEST.metadata.num_events}} events`;
        document.getElementById('metaVersion').textContent = MANIFEST.metadata.study_version;
        render(MANIFEST.verbs[0].verb);
      }} catch (err) {{
        const cards = document.getElementById('cards');
        cards.innerHTML = `
          <article class="card">
            <div class="cardTop">
              <div class="eventText">Failed to load review data</div>
            </div>
            <div class="details">
              <div class="detailRow">
                <div class="detailLabel">Error</div>
                <div class="mono">${{escapeHtml(err && err.message ? err.message : String(err))}}</div>
              </div>
              <div class="detailRow">
                <div class="detailLabel">Hint</div>
                <div>Open this page through the local review app or a local HTTP server, not via bare <span class="mono">file://</span>.</div>
              </div>
            </div>
          </article>
        `;
      }}
    }}

    init();
  </script>
</body>
</html>
"""


def _resolve_smpl_path() -> Path:
    candidates = [
        Path("datasets/models/SMPLX_NEUTRAL.npz"),
        Path("models/SMPLX_NEUTRAL.npz"),
    ]
    for cand in candidates:
        if cand.exists():
            return cand.resolve()
    raise FileNotFoundError("Could not resolve SMPLX_NEUTRAL.npz")


@contextmanager
def _pushd(path: Path):
    prev = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(prev)


def _ensure_human3d_stats_env() -> None:
    """Judge loading still relies on HumanML3D stats paths via env overrides.

    Make this script self-contained by pointing the env vars at the repo-local
    single_motionnew stats when the caller has not set them already.
    """
    base = Path("datasets/HumanML3D").resolve()
    defaults = {
        "NEWPROJ_HUMAN3D_MOTION12D_PATH": str((base / "single_motionnew").resolve()),
        "NEWPROJ_HUMAN3D_MEAN_PATH": str((base / "mean_new.npy").resolve()),
        "NEWPROJ_HUMAN3D_STD_PATH": str((base / "std_new.npy").resolve()),
    }
    for key, value in defaults.items():
        if not str(os.environ.get(key, "") or "").strip():
            os.environ[key] = value


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text())


def _focused_mean_prob(out: Dict[str, torch.Tensor], head_mask: torch.Tensor, time_mask: torch.Tensor) -> float:
    probs_map = out["probs_map"]
    valid = time_mask.to(device=probs_map.device, dtype=probs_map.dtype).unsqueeze(-1)
    part_mask = head_mask.view(1, 1, -1).to(device=probs_map.device, dtype=probs_map.dtype)
    denom = (valid * part_mask).sum(dim=(1, 2)).clamp_min(1.0)
    score_b = (probs_map * valid * part_mask).sum(dim=(1, 2)) / denom
    return float(score_b[0].detach().cpu().item())


def _refresh_judge_head_masks(judge) -> None:
    """Checkpoint buffers can contain stale gpmask values from older verb2parts.

    Recompute all lightweight mask metadata from current `common.part_assign.verb2parts`
    so scoring reflects the active repo mapping instead of whatever was serialized.
    """
    part_type_full = [0, 1, 1, 2, 2, 3]
    for verb, head in judge.heads.items():
        mask4 = verb2parts[verb][:4] if verb in verb2parts else [True, True, True, True]
        gpmask = [0] * 6
        gpmask[0] = 1 if mask4[0] else 0
        gpmask[1:3] = [1, 1] if mask4[1] else [0, 0]
        gpmask[3:5] = [1, 1] if mask4[2] else [0, 0]
        gpmask[5] = 1 if mask4[3] else 0
        new_mask = torch.tensor(gpmask, dtype=torch.bool, device=head.gpmask.device)
        head.gpmask.data = new_mask
        head.K = int(new_mask.sum().item())
        head.selected_part_ids = torch.where(new_mask)[0].tolist()
        head.selected_types = [part_type_full[p] for p in head.selected_part_ids]


def _score_event(
    judge,
    verb: str,
    motion12: np.ndarray,
    *,
    device: torch.device,
) -> Dict[str, Any]:
    motion = torch.from_numpy(motion12[:, :22, :12]).unsqueeze(0).to(device=device, dtype=torch.float32)
    T = int(motion.shape[1])
    time_mask = torch.ones((1, T), dtype=torch.bool, device=device)
    with torch.no_grad():
        out = judge(motion, act=[verb], time_mask=time_mask)
        logits_map = out["logits_map"]
        head = judge.heads[str(verb)]
        cfg010 = judge.cfg
        k010 = int(_compute_topk_k(T * int(judge.cfg.num_parts), cfg010))
        prob010 = float(out["pooled_probs"][0].detach().cpu().item())
        logit010 = float(out["pooled_logits"][0].detach().cpu().item())

        cfg005 = copy.deepcopy(judge.cfg)
        cfg005.topk_ratio = 0.05
        k005 = int(_compute_topk_k(T * int(judge.cfg.num_parts), cfg005))
        pooled_logit005 = mil_topk_pool_2d_masked(logits_map, time_mask=time_mask, cfg=cfg005)
        prob005 = float(torch.sigmoid(pooled_logit005)[0].detach().cpu().item())
        logit005 = float(pooled_logit005[0].detach().cpu().item())

        mean_prob = _focused_mean_prob(out, head.gpmask, time_mask)

    return {
        "T": T,
        "active_parts": int(head.gpmask.sum().item()),
        "topk_010_k": k010,
        "topk_010_prob": prob010,
        "topk_010_logit": logit010,
        "topk_005_k": k005,
        "topk_005_prob": prob005,
        "topk_005_logit": logit005,
        "focused_mean_prob": mean_prob,
    }


def build_bundle(
    *,
    events_json: Path,
    bundle_root: Path,
    judge_cfg: Path,
    judge_ckpt: Path,
    fps: int,
) -> None:
    bundle_root = bundle_root.resolve()
    judge_cfg = judge_cfg.resolve()
    judge_ckpt = judge_ckpt.resolve()
    media_root = bundle_root / "media"
    _ensure_dir(bundle_root)
    _ensure_dir(media_root)
    _ensure_human3d_stats_env()

    payload = _load_json(events_json)
    motion_dirs = _resolve_motion_dirs()
    smpl_model = SMPLJoint(str(_resolve_smpl_path()))

    sample0 = next(iter(payload["verbs"].values()))["events"][0]
    use_precomputed = ("judge_event_scores" in sample0 and "judge_bodypart_scores" in sample0 and "judge_target_checks" in sample0)

    judge = None
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if not use_precomputed:
        datasets_root = Path(__file__).resolve().parents[4] / "datasets"
        with _pushd(datasets_root):
            judge = _load_judge_for_guidance(
                device=device,
                judge_cfg_path=str(judge_cfg),
                judge_ckpt_path=str(judge_ckpt),
            )
        _refresh_judge_head_masks(judge)

    verb_entries: List[Dict[str, Any]] = []
    total_events = 0
    verb_pool = payload["metadata"].get("c_verb_pool") or payload["metadata"].get("verb_pool") or list(payload["verbs"].keys())
    verbs_dict = payload["verbs"]
    if isinstance(verbs_dict, list):
        verbs_dict = {v["verb"]: v for v in verbs_dict}
    verb_pool = [verb for verb in verb_pool if verb in verbs_dict]
    for verb_idx, verb in enumerate(verb_pool, start=1):
        info = verbs_dict[verb]
        print(f"[bc-review] verb {verb_idx}/{len(verb_pool)}: {verb} ({len(info['events'])} events)", flush=True)
        events_out: List[Dict[str, Any]] = []
        c_levels = defaultdict(int)
        for idx, ev in enumerate(info["events"], start=1):
            name = str(ev["name"])
            display_seg = list(ev.get("display_seg") or ev.get("seg"))
            motion12_all, motion_path = _load_motion12(name, motion_dirs)
            start, end = int(display_seg[0]), int(display_seg[1])
            motion12 = motion12_all[start:end].copy()
            ev["display_seg"] = [int(start), int(end)]
            joints = _to_local_joints(motion12, smpl_model)
            gif_rel = Path("media") / verb / f"{verb}__event_{idx}.gif"
            gif_path = bundle_root / gif_rel
            _ensure_dir(gif_path.parent)
            _render_gif(joints, gif_path, title=" ", fps=fps)
            ev_out = dict(ev)
            if use_precomputed:
                scores = dict(ev["judge_event_scores"])
            else:
                scores = _score_event(judge, verb, motion12, device=device)
            ev_out["scores"] = scores
            ev_out["motion_source_path"] = motion_path
            ev_out["media"] = {"gif_relpath": str(gif_rel).replace(os.sep, "/")}
            events_out.append(ev_out)
            c_levels[str(ev.get("c_prompt_level", "unknown"))] += 1
            total_events += 1
            print(f"  [event] {verb} #{idx}: {ev['key']} -> scores ready", flush=True)

        summary = ", ".join(f"{k}:{v}" for k, v in sorted(c_levels.items()))
        verb_entries.append({"verb": verb, "events": events_out, "c_prompt_summary": summary})

    manifest = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "study_version": "blockBC_score_review_v1",
            "events_source": str(events_json),
            "judge_cfg": str(judge_cfg),
            "judge_ckpt": str(judge_ckpt),
            "scoring_methods": [
                "topk_prob_ratio_0.10",
                "topk_prob_ratio_0.05",
                "focused_mean_prob",
            ],
            "num_verbs": len(verb_entries),
            "num_events": total_events,
        },
        "verbs": verb_entries,
    }

    (bundle_root / "review_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False)
    )
    html_text = HTML_TEMPLATE
    html_text = html_text.replace("{{", "{").replace("}}", "}")
    (bundle_root / "Run_review.html").write_text(html_text, encoding="utf-8")
    print(f"[blockBC-score-review] wrote bundle to {bundle_root}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser("Build BC judge score review bundle with three event-level scoring methods.")
    parser.add_argument("--events_json", type=Path, default=DEFAULT_EVENTS)
    parser.add_argument("--bundle_root", type=Path, default=DEFAULT_BUNDLE)
    parser.add_argument("--judge_cfg", type=Path, default=DEFAULT_CFG)
    parser.add_argument("--judge_ckpt", type=Path, default=DEFAULT_CKPT)
    parser.add_argument("--fps", type=int, default=20)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_bundle(
        events_json=args.events_json,
        bundle_root=args.bundle_root,
        judge_cfg=args.judge_cfg,
        judge_ckpt=args.judge_ckpt,
        fps=int(args.fps),
    )


if __name__ == "__main__":
    main()
