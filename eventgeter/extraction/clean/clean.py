"""Annotation cleaning with the whole-body direction rule (per-record logic of the dataset build, without its
build-time-only external references).
Conventions:
  rule: clean/direction_rule.py, scope: clean/direction_scope.py (frozen version v2.3-frozen-20261015);
  pre-rule filters: direction_eval_allowed, is_masked_p9, mixed direction words, the value word must appear
  literally and its opposite must not (constants in clean/a1_consts.py); case P8 is left to evaluate();
  motion input = the event clip (clean/a1_consts.fit(window, T, trim=True)), cropped before conversion
  (judge/feat141.py);
  direction slot = slots.direction of the parser export (by event index; the verb must agree across the three
  sources); text = local_text of the lines.
Status: out_of_scope / not_evaluable / window_issue / verified / dropped / corrected (see docs).
Rewriting uses the parser snapshot 258b332 (DIRECTION-LR-01.v1): forward / backward with legacy_v1 +
semantic_atomic_v1 (identical to 6717271); left / right with slot_lean_v2 + semantic_direction_lr_v1, which must
align with the 6717271 export event by event. up/down and clockwise/counterclockwise labels are removed, not rewritten."""
import re
import sys
from pathlib import Path

import numpy as np

from eventgeter.extraction.clean import a1_consts as K
from eventgeter.extraction.clean import direction_rule as DR
from eventgeter.extraction.clean import direction_scope as DS

SNAP = Path(__file__).resolve().parent.parent
LR_OPTS = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None, event_profile='slot_lean_v2', generic_body_motion='modifier')
RULE_VERSION = 'v2.3-frozen-20261015'
TOK = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*|\S")
DIRWORD = re.compile(r'^(forwards?|backwards?)$', re.I)
LRWORD = re.compile(r'^(left|right)$', re.I)


def one_word_diff(a, b):
    """If a and b differ in exactly one token and it is forward(s) <-> backward(s) or left <-> right, return (old, new); else None."""
    ta, tb = TOK.findall(a), TOK.findall(b)
    if len(ta) != len(tb):
        return None
    d = [(x, y) for x, y in zip(ta, tb) if x != y]
    if len(d) != 1:
        return None
    x, y = d[0]
    if not ((DIRWORD.match(x) and DIRWORD.match(y)) or (LRWORD.match(x) and LRWORD.match(y) and x.lower() != y.lower())):
        return None
    return d[0]


class Rewriter:
    def __init__(self):
        from eventgeter import parser_bridge
        MEP, parse_motion_text_events_traced, plan_semantic_edit, execute_semantic_edit = parser_bridge.load_rewriter_api()
        self.parse, self.plan, self.execute = parse_motion_text_events_traced, plan_semantic_edit, execute_semantic_edit
        self.version = parser_bridge.parser_version()   # recorded in every row this parser rewrote
        self.cache = {}; self.cache_v2 = {}

    def lr(self, caption, xevents, idx, value, new_value):
        """Left/right (slot_lean_v2 + semantic_direction_lr_v1); must align with the 6717271 export event by event
        (event count, verb sequence, target direction equal to the original value)."""
        if caption not in self.cache_v2:
            self.cache_v2[caption] = self.parse(caption, **LR_OPTS)
        ctx = self.cache_v2[caption]; ne = [g.event for g in ctx.grounded_events]
        if not (len(ne) == len(xevents) and all(a.get('verb') == b.get('verb') for a, b in zip(ne, xevents))
                and (ne[idx].get('slots') or {}).get('direction') == value):
            return 'cross_version_mismatch', None
        plan = self.plan(ctx, ctx.grounded_events[idx].event_ref, '/slots/direction', new_value, policy='semantic_direction_lr_v1')
        if plan.status != 'ready':
            return f'plan_{plan.status}:{getattr(plan, "reason_code", "")}', None
        res = self.execute(ctx, plan)
        if res.status != 'success':
            return f'exec_{res.status}', None
        return 'success', res.rewritten_caption

    def __call__(self, caption, verb, value, new_value):
        if caption not in self.cache:
            self.cache[caption] = self.parse(caption, open_vocab=True, use_caption_nlp=True, allowed_verbs=None)
        ctx = self.cache[caption]
        hits = [ge for ge in ctx.grounded_events if ge.event.get('verb') == verb and (ge.event.get('slots') or {}).get('direction') == value]
        if len(hits) != 1:
            return f'match_{len(hits)}', None
        plan = self.plan(ctx, hits[0].event_ref, '/slots/direction', new_value)
        if plan.status != 'ready':
            return f'plan_{plan.status}:{getattr(plan, "reason_code", "")}', None
        res = self.execute(ctx, plan)
        if res.status != 'success':
            return f'exec_{res.status}', None
        return 'success', res.rewritten_caption


def clean_record(o, line, xrec, motion, FJ, rw):
    """One dataset record -> cleaning rows for its events with a direction slot. motion(sample_id) -> motion16 array."""
    rid = o['record_id']; res = o['result']; E = res['events']; LE = line['events']; XE = xrec['events']
    if not (len(E) == len(LE) == len(XE)) or any(not (e['verb'] == le['verb'] == xe['verb']) for e, le, xe in zip(E, LE, XE)):
        raise ValueError(f'{rid}: events of the dataset record, the lines and the export cannot be aligned one by one')
    rows = []
    for i, (e, le, xe) in enumerate(zip(E, LE, XE)):
        v = (xe.get('slots') or {}).get('direction')
        if v is None:
            continue
        verb, txt = e['verb'], le.get('local_text') or ''
        row = {'clip_id': f'{rid}#e{i}', 'record_id': rid, 'event_idx': i, 'sample_id': o['sample_id'], 'verb': verb, 'value': v,
               'window_kind': e.get('window_kind'), 'rule_version': RULE_VERSION, 'status': None, 'reason': None, 'verdict': None,
               'branch': None, 'flags': None, 'evidence': None, 'clip': None,
               'corrected_value': None, 'corrected_local_text': None, 'corrected_caption': None, 'rewrite_status': None, 'rewrite_parser': None}
        if v not in DR.SUPPORTED or not DS.direction_eval_allowed(verb, v):
            row['status'], row['reason'] = 'out_of_scope', ('unsupported_value' if v not in DR.SUPPORTED else DS.route(verb, v, txt)[1])
        elif not e.get('window'):
            row['status'], row['reason'] = 'not_evaluable', ('end_state' if e.get('end_state') else 'no_window')
        elif e.get('window_kind') == 'flat_hull':
            row['status'], row['reason'] = 'not_evaluable', 'flat_hull'
        elif DS.is_masked_p9(verb, v, txt):
            row['status'], row['reason'] = 'not_evaluable', 'p9_masked'
        elif K.MIX.search(txt):
            row['status'], row['reason'] = 'not_evaluable', 'mixed_direction_words'
        elif not re.search(K.WORDS[v], txt, re.I):
            row['status'], row['reason'] = 'not_evaluable', 'value_not_literal'
        elif re.search(K.WORDS[K.OPP[v]], txt, re.I):
            row['status'], row['reason'] = 'not_evaluable', 'opposite_literal'
        else:
            w = e['window']; T = int(res['T'])
            f = K.fit(int(w[0]), int(w[1]), T, trim=True)
            if f is None:
                row['status'], row['reason'] = 'not_evaluable', 'clip_too_long'
            else:
                feat = FJ.motion16_to_141d(motion(o['sample_id'])[f[0]:f[1] + 1])
                row['clip'] = [int(f[0]), int(f[1])]
                r = DR.evaluate(feat, v, text=txt)
                ev = r['evidence']
                row.update(verdict=r['verdict'], branch=r['branch'], reason=r['reason'], flags=r['flags'],
                           evidence={k: ev[k] for k in ('norm_m', 'angle_deg', 'net_turn_deg', 'vert_dz_m', 'heading_swing_deg', 'n_frames')})
                if r['flags'].get('reciprocating') and r['verdict'] != 'agree':
                    row['status'] = 'window_issue'
                elif r['verdict'] == 'agree':
                    row['status'] = 'verified'
                elif r['verdict'] == 'indeterminate':
                    row['status'] = 'dropped'
                elif v not in ('forward', 'backward', 'left', 'right'):
                    row['status'], row['rewrite_status'] = 'dropped', 'no_controlled_rewrite_for_value'
                else:
                    nv = K.OPP[v]; row['rewrite_parser'] = rw.version
                    s_, cap2 = rw(o['caption'], verb, v, nv) if v in ('forward', 'backward') else rw.lr(o['caption'], XE, i, v, nv)
                    row['rewrite_status'] = s_
                    d = one_word_diff(o['caption'], cap2) if cap2 else None
                    loc2 = None
                    if d:
                        toks = TOK.findall(txt); k = [j for j, t in enumerate(toks) if t == d[0]]
                        if len(k) == 1:
                            loc2 = re.sub(r'(?<![A-Za-z])' + re.escape(d[0]) + r'(?![A-Za-z])', d[1], txt, count=1)
                    if s_ == 'success' and d and loc2 and one_word_diff(txt, loc2):
                        row.update(status='corrected', corrected_value=nv, corrected_local_text=loc2, corrected_caption=cap2)
                    else:
                        row['status'] = 'dropped'
                        if s_ == 'success':
                            row['rewrite_status'] = 'success_but_not_single_word'
        rows.append(row)
    return rows
