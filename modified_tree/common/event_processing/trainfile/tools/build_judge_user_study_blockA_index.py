#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np


VERB_POOL_41: List[str] = [
    "walk",
    "lift",
    "jump",
    "bend",
    "run",
    "throw",
    "wave",
    "sit",
    "lean",
    "kick",
    "push",
    "jog",
    "stumble",
    "shake",
    "sway",
    "hop",
    "squat",
    "pace",
    "crouch",
    "twist",
    "fall",
    "pull",
    "wipe",
    "clap",
    "climb",
    "hit",
    "rub",
    "crawl",
    "punch",
    "spin",
    "wash",
    "spread",
    "scratch",
    "shuffle",
    "bounce",
    "slide",
    "bow",
    "dodge",
    "flap",
    "swim",
    "point",
]

EVENT_CONTEXT_PAD_FRAMES = 20

CONFUSING_VERB_GROUPS: List[set[str]] = [
    {"run", "jog", "walk", "pace"},
    {"jump", "hop", "bounce"},
    {"squat", "crouch"},
    {"crawl", "climb"},
    {"push", "pull"},
    {"bend", "lean", "bow"},
]


def _is_mirror_item(item: Dict[str, Any]) -> bool:
    if bool(item.get("mirror_augmented", False)):
        return True
    if item.get("mirror_base_name"):
        return True
    name = str(item.get("name", "") or "")
    return name.startswith("M")


def _normalized_text_template(text: str) -> str:
    t = str(text or "").lower().strip()
    t = re.sub(r"\b(left|right)\b", "<side>", t)
    t = re.sub(r"\b(his|her|their|its)\b", "<poss>", t)
    t = re.sub(r"\s+", " ", t)
    return t


def _confusing_verbs_for(base_verb: str) -> set[str]:
    out = {str(base_verb)}
    for group in CONFUSING_VERB_GROUPS:
        if base_verb in group:
            out.update(group)
    return out

def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _load_merged_items(cache_paths: Sequence[Path]) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    merged: Dict[str, Dict[str, Any]] = {}
    used: List[str] = []
    mirror_filtered = 0
    for path in cache_paths:
        payload = _load_json(path)
        items = dict(payload.get("items", {}) or {})
        for key, item in items.items():
            if _is_mirror_item(item):
                mirror_filtered += 1
                continue
            if key in merged:
                # Keep the first occurrence if a key is duplicated across splits.
                continue
            rec = dict(item)
            rec["_source_cache"] = str(path)
            merged[key] = rec
        used.append(str(path))
    merged["__mirror_filtered_count__"] = {"count": mirror_filtered}  # sentinel for metadata
    return merged, used


def _seg_len(seg: Sequence[int]) -> int:
    return max(int(seg[1]) - int(seg[0]), 0)


def _merge_segments(segs: Iterable[Tuple[int, int]]) -> List[Tuple[int, int]]:
    ordered = sorted((int(s), int(e)) for s, e in segs if int(e) > int(s))
    if not ordered:
        return []
    out = [ordered[0]]
    for s, e in ordered[1:]:
        ps, pe = out[-1]
        if s <= pe:
            out[-1] = (ps, max(pe, e))
        else:
            out.append((s, e))
    return out


def _complement_intervals(occupied: Sequence[Tuple[int, int]], full_len: int) -> List[Tuple[int, int]]:
    gaps: List[Tuple[int, int]] = []
    cur = 0
    for s, e in occupied:
        if s > cur:
            gaps.append((cur, s))
        cur = max(cur, e)
    if cur < full_len:
        gaps.append((cur, full_len))
    return gaps


def _expand_interval(seg: Sequence[int], *, pad: int, full_len: Optional[int] = None) -> Tuple[int, int]:
    s, e = int(seg[0]), int(seg[1])
    s -= int(pad)
    e += int(pad)
    if full_len is not None:
        s = max(0, s)
        e = min(int(full_len), e)
    return (s, e)


def _jaccard_bits(a: Sequence[int], b: Sequence[int]) -> float:
    sa = {i for i, x in enumerate(a) if int(x) != 0}
    sb = {i for i, x in enumerate(b) if int(x) != 0}
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / float(len(sa | sb))


def _pick_positive(items: Sequence[Dict[str, Any]], *, high: bool, target_len: int = 90, exclude_key: Optional[str] = None) -> Dict[str, Any]:
    raise RuntimeError("_pick_positive should not be called without an RNG in the current random-selection policy.")


def _ordered_positive_candidates(
    items: Sequence[Dict[str, Any]],
    *,
    high: bool,
    target_len: int = 90,
    exclude_key: Optional[str] = None,
    rng: random.Random,
) -> List[Dict[str, Any]]:
    if not items:
        raise ValueError("No items available for positive selection.")

    ordered = list(items)
    if exclude_key is not None:
        ordered = [cand for cand in ordered if str(cand.get("key")) != str(exclude_key)]
    rng.shuffle(ordered)
    return ordered


def _event_text_from_item(item: Dict[str, Any]) -> str:
    ev = item.get("event", {}) or {}
    local = str(ev.get("local_text", "") or "").strip()
    if local:
        return local
    return str(item.get("caption", "") or "").strip()


def _item_richness(item: Dict[str, Any]) -> Tuple[int, int, int, int]:
    ev = item.get("event", {}) or {}
    cap = str(item.get("caption", ""))
    loc = str(ev.get("local_text", ""))
    cap_words = len([x for x in re.split(r"\s+", cap.strip()) if x])
    loc_words = len([x for x in re.split(r"\s+", loc.strip()) if x])
    slots = len((ev.get("slots", {}) or {}).keys())
    rich_flag = 1 if (cap_words >= 10 or loc_words >= 5) else 0
    return (rich_flag, cap_words, loc_words, slots)


def _text_preference(item: Dict[str, Any]) -> Tuple[int, int, int, int]:
    rich_flag, cap_words, loc_words, slots = _item_richness(item)
    return (
        rich_flag,
        min(loc_words, 8),
        min(cap_words, 16),
        min(slots, 4),
    )


def _text_quality_ok_for_sampling(item: Dict[str, Any]) -> bool:
    text = _event_text_from_item(item)
    words = [x for x in re.split(r"\s+", text.strip()) if x]
    if len(words) < 4:
        return False
    verb = str(item.get("act", "") or "").strip().lower()
    if _normalized_text_template(text) == _normalized_text_template(verb):
        return False
    dangling = {
        "to",
        "and",
        "with",
        "in",
        "on",
        "of",
        "at",
        "the",
        "a",
        "an",
        "their",
        "his",
        "her",
        "its",
        "left",
        "right",
    }
    if words[-1].lower() in dangling:
        return False
    return True


def _segments_overlap(seg_a: Sequence[int], seg_b: Sequence[int]) -> bool:
    a0, a1 = int(seg_a[0]), int(seg_a[1])
    b0, b1 = int(seg_b[0]), int(seg_b[1])
    return min(a1, b1) > max(a0, b0)


def _event_overlaps_any(item: Dict[str, Any], others: Sequence[Dict[str, Any]]) -> bool:
    name = str(item.get("name", ""))
    seg = item.get("seg", [0, 0])
    for other in others:
        if str(other.get("name", "")) != name:
            continue
        if _segments_overlap(seg, other.get("seg", [0, 0])):
            return True
    return False


def _pick_source_event(
    items: Sequence[Dict[str, Any]],
    *,
    exclude_keys: Sequence[str],
    avoid_texts: Sequence[str],
    avoid_events: Sequence[Dict[str, Any]],
    target_len: int = 90,
    rng: random.Random,
) -> Optional[Dict[str, Any]]:
    banned_keys = {str(x) for x in exclude_keys}
    banned_texts = {str(x).strip() for x in avoid_texts if str(x).strip()}
    banned_templates = {_normalized_text_template(t) for t in banned_texts}
    pool = []
    for it in items:
        if str(it.get("key", "")) in banned_keys:
            continue
        txt = _event_text_from_item(it)
        if not txt or txt in banned_texts:
            continue
        if _normalized_text_template(txt) in banned_templates:
            continue
        if _event_overlaps_any(it, avoid_events):
            continue
        pool.append(it)
    if not pool:
        return None

    rng.shuffle(pool)
    return pool[0]


def _ordered_source_event_candidates(
    items: Sequence[Dict[str, Any]],
    *,
    exclude_keys: Sequence[str],
    avoid_texts: Sequence[str],
    avoid_events: Sequence[Dict[str, Any]],
    target_len: int = 90,
    rng: random.Random,
) -> List[Dict[str, Any]]:
    banned_keys = {str(x) for x in exclude_keys}
    banned_texts = {str(x).strip() for x in avoid_texts if str(x).strip()}
    banned_templates = {_normalized_text_template(t) for t in banned_texts}
    pool = []
    for it in items:
        if str(it.get("key", "")) in banned_keys:
            continue
        txt = _event_text_from_item(it)
        if not txt or txt in banned_texts:
            continue
        if _normalized_text_template(txt) in banned_templates:
            continue
        if _event_overlaps_any(it, avoid_events):
            continue
        pool.append(it)
    if not pool:
        return []

    rng.shuffle(pool)
    return pool


def _item_brief(item: Dict[str, Any]) -> Dict[str, Any]:
    ev = item.get("event", {}) or {}
    cap = str(item.get("caption", ""))
    loc = str(ev.get("local_text", ""))
    cap_words = len([x for x in re.split(r"\s+", cap.strip()) if x])
    loc_words = len([x for x in re.split(r"\s+", loc.strip()) if x])
    return {
        "key": str(item.get("key", "")),
        "verb": str(item.get("act", ev.get("verb", ""))),
        "name": str(item.get("name", "")),
        "split": str(item.get("split", "") or ""),
        "seg": [int(item["seg"][0]), int(item["seg"][1])],
        "core_seg": [int(item["core_seg"][0]), int(item["core_seg"][1])] if "core_seg" in item and item.get("core_seg") else None,
        "length": _seg_len(item.get("seg", [0, 0])),
        "score": float(item.get("score", 0.0)),
        "caption": cap,
        "local_text": loc,
        "caption_word_count": cap_words,
        "local_text_word_count": loc_words,
        "text_rich": bool(cap_words >= 10 or loc_words >= 5),
        "parts_hint": list(ev.get("parts_hint", []) or []),
        "gp": [int(x) for x in item.get("gp", [])],
    }


def _text_donor_brief(item: Dict[str, Any]) -> Dict[str, Any]:
    brief = _item_brief(item)
    return {
        "key": brief["key"],
        "name": brief["name"],
        "seg": brief["seg"],
        "score": brief["score"],
        "caption": brief["caption"],
        "local_text": brief["local_text"],
        "caption_word_count": brief["caption_word_count"],
        "local_text_word_count": brief["local_text_word_count"],
        "text_rich": brief["text_rich"],
        "prompt_text": _event_text_from_item(item),
    }


def _load_motion_length(name: str, motion_dirs: Sequence[Path], cache: Dict[str, int]) -> int:
    if name in cache:
        return cache[name]
    for d in motion_dirs:
        p = d / f"{name}.npy"
        if p.exists():
            arr = np.load(p, mmap_mode="r")
            cache[name] = int(arr.shape[0])
            return cache[name]
    raise FileNotFoundError(f"Could not resolve motion length for {name!r} in {motion_dirs}")


def _select_same_sequence_gap(
    base_item: Dict[str, Any],
    *,
    all_items_by_name: Dict[str, List[Dict[str, Any]]],
    motion_dirs: Sequence[Path],
    motion_len_cache: Dict[str, int],
    safe_core_gaps_by_name: Dict[str, List[Tuple[int, int]]],
    min_gap_len: int = 30,
    min_gap_separation: int = 20,
) -> Optional[Dict[str, Any]]:
    name = str(base_item["name"])
    full_len = _load_motion_length(name, motion_dirs, motion_len_cache)
    gaps = safe_core_gaps_by_name.get(name)
    if gaps is None:
        occupied_true = _merge_segments(
            _expand_interval(tuple(it["seg"]), pad=EVENT_CONTEXT_PAD_FRAMES, full_len=full_len)
            for it in all_items_by_name.get(name, [])
        )
        true_gaps = _complement_intervals(occupied_true, full_len)
        gaps = []
        for gs, ge in true_gaps:
            core_start = gs + EVENT_CONTEXT_PAD_FRAMES
            core_end = ge - EVENT_CONTEXT_PAD_FRAMES
            if core_end > core_start:
                gaps.append((core_start, core_end))
        safe_core_gaps_by_name[name] = gaps
    if not gaps:
        return None

    base_seg = base_item["seg"]
    base_len = _seg_len(base_seg)
    base_center = (int(base_seg[0]) + int(base_seg[1])) / 2.0
    base_true = _expand_interval(base_seg, pad=EVENT_CONTEXT_PAD_FRAMES, full_len=full_len)

    best: Optional[Tuple[Tuple[float, float, float], Dict[str, Any]]] = None
    for gs, ge in gaps:
        gap_len = ge - gs
        if gap_len < min_gap_len:
            continue
        clip_len = min(base_len, gap_len)
        if clip_len < min_gap_len:
            continue
        start = int(round(base_center - clip_len / 2.0))
        start = max(gs, min(start, ge - clip_len))
        end = start + clip_len
        cand_true = _expand_interval([start, end], pad=EVENT_CONTEXT_PAD_FRAMES, full_len=full_len)
        separation = max(int(base_true[0]) - cand_true[1], cand_true[0] - int(base_true[1]), 0)
        if separation < int(min_gap_separation):
            continue
        center = (start + end) / 2.0
        score = (-abs(center - base_center), -abs(clip_len - base_len), float(clip_len))
        rec = {
            "id": f"{name}|gap|{start}|{end}",
            "source_type": "same_sequence_gap",
            "name": name,
            "seg": [start, end],
            "length": int(clip_len),
            "separation_from_source_event": int(separation),
            "separation_range_type": "display_window",
            "reference_positive_key": str(base_item.get("key", "")),
            "reference_positive_name": name,
        }
        if best is None or score > best[0]:
            best = (score, rec)
    return None if best is None else best[1]


def _text_source_brief(item: Dict[str, Any]) -> Dict[str, Any]:
    brief = _item_brief(item)
    brief["prompt_text"] = _event_text_from_item(item)
    return brief


def _select_semantic_hard_negative(
    source_event: Dict[str, Any],
    *,
    verb_items: Sequence[Dict[str, Any]],
    all_items_by_verb: Dict[str, List[Dict[str, Any]]],
    all_items_by_name: Dict[str, List[Dict[str, Any]]],
    items_by_verb_and_name: Dict[Tuple[str, str], List[Dict[str, Any]]],
    motion_dirs: Sequence[Path],
    motion_len_cache: Dict[str, int],
    safe_core_gaps_by_name: Dict[str, List[Tuple[int, int]]],
    blocked_motion_names: Sequence[str],
    rng: random.Random,
    min_gap_separation: int,
    max_alt_motion_candidates: int = 32,
    allow_cross_verb_fallback: bool = True,
) -> Optional[Dict[str, Any]]:
    base_verb = str(source_event.get("act", ""))
    base_name = str(source_event.get("name", ""))
    blocked_names = {str(x) for x in blocked_motion_names}
    base_len = _seg_len(source_event.get("seg", [0, 0]))
    alt_events = []
    for it in verb_items:
        if str(it.get("key", "")) == str(source_event.get("key", "")):
            continue
        name = str(it.get("name", ""))
        if name == base_name or name in blocked_names:
            continue
        alt_events.append(it)
    rng.shuffle(alt_events)
    if max_alt_motion_candidates > 0:
        alt_events = alt_events[: int(max_alt_motion_candidates)]
    for alt in alt_events:
        gap = _select_same_sequence_gap(
            alt,
            all_items_by_name=all_items_by_name,
            motion_dirs=motion_dirs,
            motion_len_cache=motion_len_cache,
            safe_core_gaps_by_name=safe_core_gaps_by_name,
            min_gap_separation=min_gap_separation,
        )
        if gap is None:
            continue
        gap["source_type"] = "same_verb_other_id_gap"
        gap["prompt_source_event"] = _text_source_brief(source_event)
        gap["motion_source_event_key"] = str(alt.get("key", ""))
        gap["motion_source_event_name"] = str(alt.get("name", ""))
        gap["reference_positive_key"] = str(source_event.get("key", ""))
        gap["reference_positive_name"] = str(source_event.get("name", ""))
        return gap

    # Final fallback for infeasible verbs: use another verb's extracted event directly
    # as the negative motion, while keeping the prompt text from the same-verb donor.
    if not allow_cross_verb_fallback:
        return None
    confusing_verbs = _confusing_verbs_for(base_verb)
    cross_verb_events: List[Dict[str, Any]] = []
    for other_verb, items in all_items_by_verb.items():
        if other_verb in confusing_verbs:
            continue
        for it in items:
            name = str(it.get("name", ""))
            if name == base_name or name in blocked_names:
                continue
            cross_verb_events.append(it)
    rng.shuffle(cross_verb_events)
    if max_alt_motion_candidates > 0:
        cross_verb_events = cross_verb_events[: int(max_alt_motion_candidates)]
    for alt in cross_verb_events:
        rec = {
            "id": str(alt.get("key", "")),
            "source_type": "cross_verb_event",
            "name": str(alt.get("name", "")),
            "seg": [int(alt["seg"][0]), int(alt["seg"][1])],
            "length": _seg_len(alt.get("seg", [0, 0])),
            "separation_from_source_event": None,
            "separation_range_type": "n/a",
            "prompt_source_event": _text_source_brief(source_event),
            "motion_source_event_key": str(alt.get("key", "")),
            "motion_source_event_name": str(alt.get("name", "")),
            "reference_positive_key": str(source_event.get("key", "")),
            "reference_positive_name": str(source_event.get("name", "")),
        }
        return rec
    return None


def _negative_candidate_quality(candidate: Dict[str, Any], *, target_len: int = 90) -> Tuple[int, int, int, int, float, int, int]:
    pe = dict(candidate.get("prompt_source_event", {}) or {})
    rich = 1 if bool(pe.get("text_rich", False)) else 0
    cap_words = min(int(pe.get("caption_word_count", 0)), 16)
    loc_words = min(int(pe.get("local_text_word_count", 0)), 8)
    prompt_words = max(loc_words, cap_words)
    source_score = float(pe.get("score", 0.0))
    source_type = str(candidate.get("source_type", ""))
    source_rank = 2 if source_type == "same_verb_other_id_gap" else (1 if source_type == "cross_verb_event" else 0)
    clip_len = int(candidate.get("length", 0))
    len_closeness = -abs(clip_len - int(target_len))
    return (rich, prompt_words, loc_words, cap_words, source_score, source_rank, len_closeness)


def _negative_candidates_conflict(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    a_text = str((a.get("prompt_source_event", {}) or {}).get("prompt_text", "")).strip()
    b_text = str((b.get("prompt_source_event", {}) or {}).get("prompt_text", "")).strip()
    if a_text and b_text and a_text == b_text:
        return True
    if a_text and b_text and _normalized_text_template(a_text) == _normalized_text_template(b_text):
        return True
    a_name = str(a.get("name", ""))
    b_name = str(b.get("name", ""))
    if a_name and b_name and a_name == b_name and _segments_overlap(a.get("seg", [0, 0]), b.get("seg", [0, 0])):
        return True
    a_motion_name = str(a.get("motion_source_event_name", "") or "")
    b_motion_name = str(b.get("motion_source_event_name", "") or "")
    if a_motion_name and b_motion_name and a_motion_name == b_motion_name and _segments_overlap(a.get("seg", [0, 0]), b.get("seg", [0, 0])):
        return True
    return False


def _negative_pair_quality(
    a: Dict[str, Any],
    b: Dict[str, Any],
    *,
    target_len: int = 90,
) -> Tuple[int, int, int, int, float, int, int, int, int, int, float, int, str, str]:
    qa = _negative_candidate_quality(a, target_len=target_len)
    qb = _negative_candidate_quality(b, target_len=target_len)
    motion_name_distinct = 1 if str(a.get("motion_source_event_name", "")) != str(b.get("motion_source_event_name", "")) else 0
    prompt_a = str((a.get("prompt_source_event", {}) or {}).get("prompt_text", ""))
    prompt_b = str((b.get("prompt_source_event", {}) or {}).get("prompt_text", ""))
    clip_name_distinct = 1 if str(a.get("name", "")) != str(b.get("name", "")) else 0
    return (
        min(qa[0], qb[0]),
        min(qa[1], qb[1]),
        min(qa[2], qb[2]),
        min(qa[3], qb[3]),
        min(qa[4], qb[4]),
        qa[5] + qb[5],
        min(qa[6], qb[6]),
        motion_name_distinct,
        clip_name_distinct,
        qa[1] + qb[1],
        qa[4] + qb[4],
        qa[5] + qb[5],
        prompt_a,
        prompt_b,
    )


def _select_two_negative_candidates(
    *,
    source_items: Sequence[Dict[str, Any]],
    verb_items: Sequence[Dict[str, Any]],
    all_items_by_verb: Dict[str, List[Dict[str, Any]]],
    all_items_by_name: Dict[str, List[Dict[str, Any]]],
    items_by_verb_and_name: Dict[Tuple[str, str], List[Dict[str, Any]]],
    motion_dirs: Sequence[Path],
    motion_len_cache: Dict[str, int],
    safe_core_gaps_by_name: Dict[str, List[Tuple[int, int]]],
    positive_items: Sequence[Dict[str, Any]],
    target_len: int = 90,
    max_source_candidates: int = 8,
    max_alt_motion_candidates: int = 32,
    rng: random.Random,
    min_gap_separation: int,
    allow_cross_verb_fallback: bool = True,
) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
    exclude_keys = [str(it.get("key", "")) for it in positive_items]
    avoid_texts = [_event_text_from_item(it) for it in positive_items]
    ordered_sources = _ordered_source_event_candidates(
        source_items,
        exclude_keys=exclude_keys,
        avoid_texts=avoid_texts,
        avoid_events=positive_items,
        target_len=target_len,
        rng=rng,
    )
    if max_source_candidates > 0:
        ordered_sources = ordered_sources[: int(max_source_candidates)]
    if len(ordered_sources) < 2:
        return None

    base_blocked_names = [str(it.get("name", "")) for it in positive_items]
    feasible_sources: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    for src in ordered_sources:
        cand = _select_semantic_hard_negative(
            src,
            verb_items=verb_items,
            all_items_by_verb=all_items_by_verb,
            all_items_by_name=all_items_by_name,
            items_by_verb_and_name=items_by_verb_and_name,
            motion_dirs=motion_dirs,
            motion_len_cache=motion_len_cache,
            safe_core_gaps_by_name=safe_core_gaps_by_name,
            blocked_motion_names=base_blocked_names,
            rng=rng,
            min_gap_separation=min_gap_separation,
            max_alt_motion_candidates=max_alt_motion_candidates,
            allow_cross_verb_fallback=allow_cross_verb_fallback,
        )
        if cand is None:
            continue
        feasible_sources.append((src, cand))
    if len(feasible_sources) < 2:
        return None

    rng.shuffle(feasible_sources)

    for src_a, cand_a in feasible_sources:
        blocked_for_b = list(base_blocked_names) + [str(cand_a.get("motion_source_event_name", ""))]
        banned_texts = [_event_text_from_item(it) for it in positive_items]
        text_a = str((cand_a.get("prompt_source_event", {}) or {}).get("prompt_text", "")).strip()
        if text_a:
            banned_texts.append(text_a)
        remaining_sources = _ordered_source_event_candidates(
            source_items,
            exclude_keys=exclude_keys + [str(src_a.get("key", ""))],
            avoid_texts=banned_texts,
            avoid_events=positive_items + [src_a],
            target_len=target_len,
            rng=rng,
        )
        if max_source_candidates > 0:
            remaining_sources = remaining_sources[: int(max_source_candidates)]
        for src_b in remaining_sources:
            cand_b = _select_semantic_hard_negative(
                src_b,
                verb_items=verb_items,
                all_items_by_verb=all_items_by_verb,
                all_items_by_name=all_items_by_name,
                items_by_verb_and_name=items_by_verb_and_name,
                motion_dirs=motion_dirs,
                motion_len_cache=motion_len_cache,
                safe_core_gaps_by_name=safe_core_gaps_by_name,
                blocked_motion_names=blocked_for_b,
                rng=rng,
                min_gap_separation=min_gap_separation,
                max_alt_motion_candidates=max_alt_motion_candidates,
                allow_cross_verb_fallback=allow_cross_verb_fallback,
            )
            if cand_b is None:
                continue
            if _negative_candidates_conflict(cand_a, cand_b):
                continue
            return (cand_a, cand_b)
    return None


def _select_one_negative_candidate(
    *,
    source_items: Sequence[Dict[str, Any]],
    verb_items: Sequence[Dict[str, Any]],
    all_items_by_verb: Dict[str, List[Dict[str, Any]]],
    all_items_by_name: Dict[str, List[Dict[str, Any]]],
    items_by_verb_and_name: Dict[Tuple[str, str], List[Dict[str, Any]]],
    motion_dirs: Sequence[Path],
    motion_len_cache: Dict[str, int],
    safe_core_gaps_by_name: Dict[str, List[Tuple[int, int]]],
    positive_items: Sequence[Dict[str, Any]],
    target_len: int = 90,
    max_source_candidates: int = 8,
    max_alt_motion_candidates: int = 32,
    rng: random.Random,
    min_gap_separation: int,
    allow_cross_verb_fallback: bool = True,
) -> Optional[Dict[str, Any]]:
    exclude_keys = [str(it.get("key", "")) for it in positive_items]
    avoid_texts = [_event_text_from_item(it) for it in positive_items]
    ordered_sources = _ordered_source_event_candidates(
        source_items,
        exclude_keys=exclude_keys,
        avoid_texts=avoid_texts,
        avoid_events=positive_items,
        target_len=target_len,
        rng=rng,
    )
    if max_source_candidates > 0:
        ordered_sources = ordered_sources[: int(max_source_candidates)]
    if not ordered_sources:
        return None

    base_blocked_names = [str(it.get("name", "")) for it in positive_items]
    feasible: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    for src in ordered_sources:
        cand = _select_semantic_hard_negative(
            src,
            verb_items=verb_items,
            all_items_by_verb=all_items_by_verb,
            all_items_by_name=all_items_by_name,
            items_by_verb_and_name=items_by_verb_and_name,
            motion_dirs=motion_dirs,
            motion_len_cache=motion_len_cache,
            safe_core_gaps_by_name=safe_core_gaps_by_name,
            blocked_motion_names=base_blocked_names,
            rng=rng,
            min_gap_separation=min_gap_separation,
            max_alt_motion_candidates=max_alt_motion_candidates,
            allow_cross_verb_fallback=allow_cross_verb_fallback,
        )
        if cand is None:
            continue
        feasible.append((src, cand))
    if not feasible:
        return None

    feasible.sort(
        key=lambda x: _negative_candidate_quality(x[1], target_len=target_len),
        reverse=True,
    )
    return feasible[0][1]


def build_index(cache_paths: Sequence[Path], output_path: Path, *, motion_dirs: Sequence[Path], seed: int = 20260526) -> Dict[str, Any]:
    merged_items, used_cache_paths = _load_merged_items(cache_paths)
    mirror_filtered_count = int((merged_items.pop("__mirror_filtered_count__", {}) or {}).get("count", 0))
    all_items = list(merged_items.values())
    all_items_by_name: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    items_by_verb: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    items_by_verb_and_name: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
    for it in all_items:
        name = str(it["name"])
        act = str(it["act"])
        all_items_by_name[name].append(it)
        items_by_verb[act].append(it)
        items_by_verb_and_name[(act, name)].append(it)

    motion_len_cache: Dict[str, int] = {}
    safe_core_gaps_by_name: Dict[str, List[Tuple[int, int]]] = {}
    out_verbs: Dict[str, Any] = {}
    negative_source_counts: Dict[str, int] = defaultdict(int)
    text_filter_relaxed_verbs: List[str] = []
    negative_gap_separation_relaxed_verbs: List[str] = []
    verbs_with_single_negative: List[str] = []
    verbs_with_cross_verb_fallback: List[str] = []
    gap_separation_candidates = [20, 10, 0]
    preferred_gap_separation = gap_separation_candidates[0]
    soft_fallback_gap_separation = gap_separation_candidates[1]
    hard_fallback_gap_separation = gap_separation_candidates[2]
    search_configs = [
        {"name": "bounded", "max_positive_candidates": 24, "max_source_candidates": 8, "max_alt_motion_candidates": 32},
        {"name": "exhaustive", "max_positive_candidates": 0, "max_source_candidates": 0, "max_alt_motion_candidates": 0},
    ]

    for verb in VERB_POOL_41:
        verb_items = items_by_verb.get(verb, [])
        if not verb_items:
            raise ValueError(f"No items available for verb={verb} in merged train/val/test pool")
        verb_rng = random.Random(f"{seed}:{verb}")
        print(f"[blockA-index] selecting verb={verb} candidates={len(verb_items)}", flush=True)

        built = None
        preferred_items = [it for it in verb_items if _text_quality_ok_for_sampling(it)]
        candidate_pools: List[Tuple[str, Sequence[Dict[str, Any]]]] = []
        if preferred_items:
            candidate_pools.append(("filtered", preferred_items))
        candidate_pools.append(("relaxed", verb_items))

        used_pool_name: Optional[str] = None
        used_gap_separation: Optional[int] = None
        used_search_mode: Optional[str] = None
        built_negative_count = 0
        fallback_ladder = [
            {"desired_negative_count": 2, "allow_cross_verb_fallback": False},
            {"desired_negative_count": 1, "allow_cross_verb_fallback": False},
            {"desired_negative_count": 1, "allow_cross_verb_fallback": True},
        ]
        used_cross_verb_fallback = False
        for fallback_cfg in fallback_ladder:
            desired_negative_count = int(fallback_cfg["desired_negative_count"])
            allow_cross_verb_fallback = bool(fallback_cfg["allow_cross_verb_fallback"])
            for pool_name, source_items in candidate_pools:
                for search_cfg in search_configs:
                    for gap_separation in gap_separation_candidates:
                        ordered_high = _ordered_positive_candidates(source_items, high=True, target_len=90, rng=verb_rng)
                        max_positive_candidates = int(search_cfg["max_positive_candidates"])
                        if max_positive_candidates > 0:
                            ordered_high = ordered_high[: max_positive_candidates]
                        for pos_high in ordered_high:
                            pos_high_text = _event_text_from_item(pos_high)
                            pos_near = _pick_source_event(
                                source_items,
                                exclude_keys=[str(pos_high.get("key", ""))],
                                avoid_texts=[pos_high_text],
                                avoid_events=[pos_high],
                                target_len=90,
                                rng=verb_rng,
                            )
                            if pos_near is None:
                                continue

                            neg_sem = None
                            neg_boundary = None
                            if desired_negative_count >= 2:
                                neg_pair = _select_two_negative_candidates(
                                    source_items=source_items,
                                    verb_items=verb_items,
                                    all_items_by_verb=items_by_verb,
                                    all_items_by_name=all_items_by_name,
                                    items_by_verb_and_name=items_by_verb_and_name,
                                    motion_dirs=motion_dirs,
                                    motion_len_cache=motion_len_cache,
                                    safe_core_gaps_by_name=safe_core_gaps_by_name,
                                    positive_items=[pos_high, pos_near],
                                    target_len=90,
                                    max_source_candidates=int(search_cfg["max_source_candidates"]),
                                    max_alt_motion_candidates=int(search_cfg["max_alt_motion_candidates"]),
                                    rng=verb_rng,
                                    min_gap_separation=gap_separation,
                                    allow_cross_verb_fallback=allow_cross_verb_fallback,
                                )
                                if neg_pair is None:
                                    continue
                                neg_sem, neg_boundary = neg_pair
                            else:
                                neg_sem = _select_one_negative_candidate(
                                    source_items=source_items,
                                    verb_items=verb_items,
                                    all_items_by_verb=items_by_verb,
                                    all_items_by_name=all_items_by_name,
                                    items_by_verb_and_name=items_by_verb_and_name,
                                    motion_dirs=motion_dirs,
                                    motion_len_cache=motion_len_cache,
                                    safe_core_gaps_by_name=safe_core_gaps_by_name,
                                    positive_items=[pos_high, pos_near],
                                    target_len=90,
                                    max_source_candidates=int(search_cfg["max_source_candidates"]),
                                    max_alt_motion_candidates=int(search_cfg["max_alt_motion_candidates"]),
                                    rng=verb_rng,
                                    min_gap_separation=gap_separation,
                                    allow_cross_verb_fallback=allow_cross_verb_fallback,
                                )
                                if neg_sem is None:
                                    continue

                            built = {
                                "positive_high": _item_brief(pos_high),
                                "positive_near": _item_brief(pos_near),
                                "negative_semantic_hard": neg_sem,
                            }
                            if neg_boundary is not None:
                                built["negative_boundary_failure"] = neg_boundary
                            negative_source_counts[f"negative_semantic_hard::{neg_sem['source_type']}"] += 1
                            if neg_boundary is not None:
                                negative_source_counts[f"negative_boundary_failure::{neg_boundary['source_type']}"] += 1
                            used_pool_name = pool_name
                            used_gap_separation = gap_separation
                            used_search_mode = str(search_cfg["name"])
                            built_negative_count = desired_negative_count
                            used_cross_verb_fallback = allow_cross_verb_fallback and (
                                str(neg_sem.get("source_type", "")) == "cross_verb_event"
                                or (neg_boundary is not None and str(neg_boundary.get("source_type", "")) == "cross_verb_event")
                            )
                            break
                        if built is not None:
                            break
                    if built is not None:
                        break
                if built is not None:
                    break
            if built is not None:
                break

        if built is None:
            raise ValueError(f"No feasible Block-A sample set for verb={verb} in merged train/val/test pool")
        if built_negative_count < 2:
            verbs_with_single_negative.append(verb)
        if used_cross_verb_fallback:
            verbs_with_cross_verb_fallback.append(verb)
        if used_pool_name == "relaxed":
            text_filter_relaxed_verbs.append(verb)
        if used_gap_separation is not None and used_gap_separation < preferred_gap_separation:
            negative_gap_separation_relaxed_verbs.append(verb)
        if used_search_mode == "exhaustive":
            negative_gap_separation_relaxed_verbs.append(f"{verb}::exhaustive_search")
        out_verbs[verb] = built
        print(
            f"[blockA-index] done verb={verb} pool={used_pool_name} gap_sep={used_gap_separation} search={used_search_mode}",
            flush=True,
        )

    result = {
        "metadata": {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "event_cache_paths": list(used_cache_paths),
            "cache_priority_policy": "Merge train, val, and test event caches into one unified selection pool for Block-A sample construction.",
            "mirror_filter_policy": "Exclude mirror-augmented events globally; only original events are eligible.",
            "mirror_filtered_count": mirror_filtered_count,
            "text_filter_policy": "Prefer source events whose prompt text has at least 4 words, is not a bare-verb template, and does not end with a dangling stopword; relax per verb only if needed for feasibility.",
            "text_filter_relaxed_verbs": list(text_filter_relaxed_verbs),
            "motion_dirs_for_length": [str(p) for p in motion_dirs],
            "selection_seed": int(seed),
            "event_context_pad_frames": EVENT_CONTEXT_PAD_FRAMES,
            "negative_gap_min_separation_frames_preferred": preferred_gap_separation,
            "negative_gap_min_separation_frames_soft_fallback": soft_fallback_gap_separation,
            "negative_gap_min_separation_frames_hard_fallback": hard_fallback_gap_separation,
            "negative_gap_separation_relaxed_verbs": list(negative_gap_separation_relaxed_verbs),
            "verbs_with_single_negative": list(verbs_with_single_negative),
            "verbs_with_cross_verb_fallback": list(verbs_with_cross_verb_fallback),
            "verb_pool_size": len(VERB_POOL_41),
            "verb_pool": list(VERB_POOL_41),
            "selection_policy": {
                "positive_high": "randomly sample a feasible positive event from the merged pool after mirror filtering; try a bounded random candidate subset first, then fall back to exhaustive search only if needed",
                "positive_near": "randomly sample a second feasible positive event with a distinct text/template from the merged pool",
                "negative_semantic_hard": "sample a same-verb semantic negative donor; motion should come from a non-overlapping safe gap in another id of the same verb whose DISPLAY window (seg±20) stays outside every extracted event DISPLAY window in that sequence, with preferred minimum DISPLAY-window separation 20, then 10, and finally 0 only when stricter thresholds make the verb infeasible. If no such same-verb other-id safe gap exists, fall back to a different-verb extracted event (excluding high-confusion verb groups) as the negative motion. Bounded search is tried first, then exhaustive search as a fallback.",
                "negative_boundary_failure": "same as semantic hard negative; this slot no longer uses boundary shift and is now an optional second semantic negative donor with distinct text/template, using the same fallback ladder. If no feasible second negative exists for a verb, this slot is omitted.",
            },
            "negative_source_counts": dict(sorted(negative_source_counts.items())),
        },
        "verbs": out_verbs,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def main() -> None:
    parser = argparse.ArgumentParser("Build Block-A user-study event index JSON")
    parser.add_argument(
        "--event_caches",
        type=Path,
        nargs="*",
        default=[
            Path("datasets/animation/newproj/motion_event_cache_raw30_v3_partassign6_20260513_oldmotionsplit/motion_event_cache_test.json"),
            Path("datasets/animation/newproj/motion_event_cache_raw30_v3_partassign6_20260513_oldmotionsplit/motion_event_cache_val.json"),
            Path("datasets/animation/newproj/motion_event_cache_raw30_v3_partassign6_20260513_oldmotionsplit/motion_event_cache_train.json"),
        ],
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("datasets/thesis/judge_user_study_blockA_index_v1.json"),
    )
    parser.add_argument(
        "--motion_dirs",
        nargs="*",
        default=[
            "datasets/HumanML3D/single_motionnew",
            "datasets/HumanML3D/single_motion",
        ],
    )
    parser.add_argument("--seed", type=int, default=20260526)
    args = parser.parse_args()
    motion_dirs = [Path(x) for x in args.motion_dirs]
    result = build_index(args.event_caches, args.output, motion_dirs=motion_dirs, seed=args.seed)
    print(f"[blockA-index] saved: {args.output}")
    print(f"[blockA-index] verbs: {len(result['verbs'])}")
    print(f"[blockA-index] negative sources: {result['metadata']['negative_source_counts']}")


if __name__ == "__main__":
    main()
