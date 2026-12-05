#!/usr/bin/env python
"""Event extraction from caption--motion pairs (Section 4.2 of the paper).

Judge = J141V3_dir_s0 (action vocabulary v3 of parser 6717271: posture entry/maintenance split heads, added heads,
the light-verb rule for take, negative exclusions; opposite-phase direction supervision in both training stages).
Decoding = D5 (D2 plus a hold group for maintenance heads, tuned on the validation split against kinematic targets);
after relation-constrained selection, windows are completed by the post-processing rules listed under `events`.

Assets (checkpoint, normalisation statistics, legacy action dictionary) are read from
$EVENTGETER_CHECKPOINTS/extraction and verified against configs/ASSETS.json on every run. Motion defaults to
$EVENTGETER_MOTION16 (see docs/DATA.md).

Subcommands
  score    --queries Q.jsonl --out-dir MAPS [--motion-dir DIR] [--shard K/N] [--device cpu]
           Q has one {"sample_id": ..., "verb": ...} per line; verb = a Judge head (the 297 keys of
           judge/configs/verb_gpmask_141_v3.json). Motion = DIR/<sample_id>.npy in motion16 format (shape (T, >=22, >=12),
           30 fps, Y up, Z forward, 0:3 = joint world positions, 6:12 = joint rot6d). Output MAPS/<sample_id>.npz:
           probs__<verb> [T,6] float32, mask__<verb> (**already in the old-mask grouping view**
           configs/verb_gpmask_v3_oldview.json, which D5 groups by) and pooled__<verb>.
  segments --maps MAPS --queries Q.jsonl --out SEG.jsonl
           D5 decoding per (sample, verb): {"sample_id","verb","segments":[[s,e],...] (inclusive frame indices),"pooled","coverage","T"}.
  events   --maps MAPS --lines LINES.jsonl --out EV.jsonl [--merged-out EVM.jsonl] [--motion-dir DIR]
           Joint selection under the caption's order constraints (selection/segjoint.process_line: mode=seq, segment
           score = mass, whole-sequence threshold 0.8); anchor = the selected window (unchanged).
           Every event additionally gets window / window_kind (use these downstream):
             anchor        the selected window;
             repeat_hull   the text gives a count (twice / three times / repeatedly ...) -> hull with the adjacent
                           segments of the same head (post/repeat.py);
             flat_hull     whole-sequence event (decoded coverage of the head > 0.8, excluded from selection) -> hull of
                           its D5 segments intersected with the interval bracketed by its anchored order partners;
                           an empty bracket / intersection -> no window, recorded as flat_conflict;
             None          no window.
             end_state     end-state head (END_STATE_HEADS = stop): not selected, no window, end_state=True; the nearest
                           preceding event with a head gets ends_with = "stop" ("this action ends by stopping").
           Out-and-return verbs (category roundtrip in configs/verb_motion_attrs_v1.json) whose window holds only one
           half, with the missing half within 2 s, are completed (post/roundtrip.py), recorded as roundtrip_ext
           (window before completion) and roundtrip_scope (both / half / none).
           Events whose final windows still violate the caption order (only whole-sequence events ordered relative to
           each other with no anchored partner remain) get order_unresolved=True; the window is still given.
           Annotations (unreliable verbs are flagged, not removed): pooled, low_confidence (pooled < 0.5),
           verb_reliability / verb_error_type (configs/verb_stats.json).
           --merged-out: merged version: events of the same caption with different heads, a shared body group (old-mask
           view), an explicit order relation and overlapping windows (anchor / repeat_hull) form a group; each
           member's window becomes the group hull, with merge_group and window_unmerged recorded.
           LINES has one {record_id, sample_id, caption, events[verb, head, rel, local_text]} per line (v3 convention of
           parser 6717271).
  queries-from-lines --lines LINES.jsonl --out Q.jsonl   scoring queries from the parse (every (sample_id, head) that occurs).
  clean    --events EV.jsonl --lines LINES.jsonl --out CLEAN.jsonl --export EXPORT.jsonl [--motion-dir DIR]
           Annotation cleaning with the whole-body direction rule (clean/clean.py): one row per event with a direction
           slot, key clip_id = record_id#e{event index}, status in out_of_scope / not_evaluable / window_issue /
           verified / dropped / corrected. EV is the unmerged events output.
           EXPORT = the parser export of the same captions (scripts/parse_texts.py; the paper used parser version
           6717271, see docs/DATA.md).
Another dataset (score / segments / events / queries-from-lines; used by examples/frankenstein):
  --dataset-cfg CFG   motion directory from a Judge dataset configuration (eventgeter/judge/training/dataset.py)
  --ckpt CKPT         a Judge trained on that dataset (r141 / fuse / time variant whose masks equal the mask table)
  --mask-file JSON    its mask table (default: the configuration's mask_file); the old-mask view follows the same rule
                      as configs/verb_gpmask_v3_oldview.json
  --decode-params P   decoding parameters (default: D5)
  --verb-stats J|none reliability annotation (default: configs/verb_stats.json for the released Judge, none otherwise)
Exit codes: 0 success / 1 verification or runtime failure / 2 bad arguments / 3 missing required input.
"""
import argparse, hashlib, json, os, sys, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eventgeter import paths

SNAP = Path(__file__).resolve().parent
ASSETS = paths.asset_dir('extraction')
MOTION_DIR = paths.motion16_dir()
CKPT_REL = 'J141V3_dir_s0_consolidated.ckpt'
CKPT = ASSETS / CKPT_REL
CFG = paths.PKG / 'judge/configs/dis.yaml'
PARAMS = SNAP / 'configs/D5_params.json'
OLD = json.load(open(SNAP / 'configs/verb_gpmask_v3_oldview.json'))['gpmask']
NEW = json.load(open(paths.PKG / 'judge/configs/verb_gpmask_141_v3.json'))['gpmask']
FUSE_TOL = 1e-6          # active columns of a fused head are identical per frame; vectorised CPU sigmoid may differ by 1 ulp at the tail (measured 9.3e-10)
SEG_MODE, SCORE_MODE, FLAT_COV = 'seq', 'mass', 0.8
MERGE_KINDS = ('anchor', 'repeat_hull')
EXPORT = None   # parser export of the same captions; pass --export (built locally from your HumanML3D copy)
END_STATE_HEADS = ('stop',)   # end-state heads: excluded from joint selection, no window; the preceding event with a head records ends_with
STATE = {'custom_ckpt': False, 'verb_stats': None}   # set by configure()


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def check_manifest(full=True):
    """The downloaded assets must match the sha256 values in configs/ASSETS.json."""
    m = json.load(open(SNAP / 'configs/ASSETS.json'))
    bad = []
    for rel, h in m['files'].items():
        if (full or not rel.endswith('.ckpt')) and (not (ASSETS / rel).exists() or sha256(ASSETS / rel) != h):
            bad.append(str(ASSETS / rel))
    if bad:
        raise RuntimeError(f'asset verification failed (files changed or missing): {bad}')
    return m


def setup_imports():
    """Import the extraction modules and check that they come from this package."""
    from eventgeter.judge import factory as JF
    from eventgeter.judge import feat141
    from eventgeter.extraction.segmenter import decode_v5 as D5
    from eventgeter.extraction.selection import segjoint as SJ
    from eventgeter.extraction.post import repeat as RP, roundtrip as RX
    for mod in (JF, feat141, D5, D5.D2, SJ, RP, RX):
        if not Path(mod.__file__).resolve().is_relative_to(paths.PKG):
            raise RuntimeError(f'{mod.__name__} was not imported from this package: {mod.__file__} (a module of the same name imported earlier in this process?)')
    return JF, D5, SJ, RP, RX


def old_view_for(mask_file):
    """Old-mask grouping view of another mask table (the rule behind configs/verb_gpmask_v3_oldview.json): heads of the
    frozen table keep their frozen mask; split heads (<family>_up / _down / _still) take the frozen mask of the family
    verb; any other head drops the root that the 141 rule added. Checked: the view with root re-added equals the table."""
    old = json.load(open(paths.PKG / 'judge/configs/verb_gpmask_frozen.json'))['gpmask']
    new = json.load(open(mask_file))['gpmask']
    view = {}
    for v, g in new.items():
        if v in old:
            view[v] = list(old[v]); continue
        base = next((v[:-len(sf)] for sf in ('_up', '_down', '_still') if v.endswith(sf)), None)
        if base in old:
            o = list(old[base])
        else:
            o = list(g)
            if (o[0] or o[3] or o[4]) and o[5]:
                o[5] = 0
        r = [int(x) for x in o]
        if (r[0] or r[3] or r[4]) and not r[5]:
            r[5] = 1
        if r != list(g):
            raise ValueError(f'{v}: the old-mask view {o} with root re-added differs from the mask {g}')
        view[v] = o
    return view


def configure(a):
    """Swap the data-dependent constants (a Judge trained on another dataset, e.g. FrankenStein): motion directory from
    --dataset-cfg, --ckpt, --mask-file (default: the configuration's mask_file) with its old-mask view, --decode-params,
    --verb-stats (none = no reliability annotation; default: the HumanML3D annotation for the released Judge only).
    Without these options nothing changes."""
    global MOTION_DIR, CKPT, PARAMS, NEW, OLD
    c = None
    if a.dataset_cfg:
        from eventgeter.judge.training import dataset as DC
        c = DC.use(a.dataset_cfg)
        MOTION_DIR = Path(c['motion_dir'])
    if a.ckpt:
        CKPT = Path(a.ckpt).resolve()
        STATE['custom_ckpt'] = CKPT != (ASSETS / CKPT_REL).resolve()
    if a.decode_params:
        PARAMS = Path(a.decode_params).resolve()
    mf = a.mask_file or (str(DC.artifact('mask_file', c)) if c else None)
    if mf:
        NEW = json.load(open(mf))['gpmask']; OLD = old_view_for(mf)
    if STATE['custom_ckpt'] and not mf:
        raise ValueError('a custom --ckpt needs its mask table (--mask-file or --dataset-cfg)')
    if a.verb_stats == 'none':
        STATE['verb_stats'] = {}
    elif a.verb_stats:
        STATE['verb_stats'] = json.load(open(a.verb_stats))['verbs']
    else:
        STATE['verb_stats'] = {} if STATE['custom_ckpt'] else json.load(open(SNAP / 'configs/verb_stats.json'))['verbs']


def load_judge(device):
    import torch
    JF = setup_imports()[0]
    from eventgeter.common.datautil import get_config
    paths.set_judge_stats_env(ASSETS)
    dev = torch.device(device)
    net, variant = JF.load_judge_ckpt(str(CKPT), get_config(str(CFG)), device=dev)
    want = {'input': 'r141', 'mirror': 'data', 'topk': 'time', 'head': 'fuse'}
    if not STATE['custom_ckpt']:
        want['mask_set'] = 'g141v3'
    got = {k: variant.get(k) for k in want}
    if got != want:
        raise RuntimeError(f'checkpoint variant is not {want}: {got}')
    if STATE['custom_ckpt'] and list(variant['masks'].items()) != [(k, list(v)) for k, v in NEW.items()]:
        raise RuntimeError('the masks of the checkpoint variant differ from the mask table (head set, order or parts)')
    return JF, net, dev


def forward(JF, net, dev, m16, verb):
    """The same forward pass as the dataset build (B=1, time mask all True)."""
    import torch
    if verb not in net.heads:
        raise KeyError(f'verb {verb!r} has no Judge head')
    h = net.heads[verb]
    if [bool(x) for x in h.gpmask.tolist()] != [bool(x) for x in NEW[verb]]:
        raise RuntimeError(f'the head mask of {verb} differs from the mask table')
    x = JF.prepare_motion(m16, 'r141').float().unsqueeze(0)[:, :, :22, :12].to(dev)
    tm = torch.ones(x.shape[:2], dtype=torch.bool, device=dev)
    with torch.no_grad():
        out = net(x, [verb], tm)
    probs = out['probs_map'].detach().cpu().numpy()[0].astype(np.float32)
    return probs, float(out['pooled_probs'].detach().cpu().reshape(-1)[0])


def old_view(probs, verb):
    """Switch to the old-mask grouping view (mask set g141v3): active columns are identical per frame and the old mask is a subset of the new one."""
    m = np.array(NEW[verb], bool); o = np.array(OLD[verb], bool)
    if np.any(o & ~m):
        raise ValueError(f'{verb}: the old mask is not a subset of the new mask')
    cols = probs[:, m]
    dev = float(np.abs(cols - cols[:, :1]).max())
    if dev > FUSE_TOL:
        raise ValueError(f'{verb}: active columns differ, max|Δ|={dev:.2e}')
    return o


def read_queries(path):
    Q = {}
    for l in open(path):
        if l.strip():
            r = json.loads(l); Q.setdefault(r['sample_id'], [])
            if r['verb'] not in Q[r['sample_id']]:
                Q[r['sample_id']].append(r['verb'])
    return Q


def cmd_score(a):
    check_manifest(full=not STATE['custom_ckpt'])
    import torch
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS', '1')))
    k, n = map(int, a.shard.split('/'))
    mdir = Path(a.motion_dir) if a.motion_dir else MOTION_DIR
    Q = read_queries(a.queries)
    sids = [s for i, s in enumerate(sorted(Q)) if i % n == k]
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    JF, net, dev = load_judge(a.device)
    t0 = time.time()
    for i, s in enumerate(sids):
        f = out / f'{s}.npz'
        payload = dict(np.load(f)) if f.exists() else {}
        miss = [v for v in Q[s] if f'probs__{v}' not in payload]
        if not miss:
            continue
        m16 = np.load(mdir / f'{s}.npy', allow_pickle=True)
        for v in miss:
            probs, pooled = forward(JF, net, dev, m16, v)
            if probs.shape != (m16.shape[0], 6):
                raise ValueError(f'{s}/{v} probability map has shape {probs.shape}')
            payload[f'probs__{v}'] = probs; payload[f'mask__{v}'] = old_view(probs, v); payload[f'pooled__{v}'] = np.float32(pooled)
        tmp = out / f'{s}.tmp.npz'; np.savez(tmp, **payload); tmp.replace(f)
        if (i + 1) % 200 == 0:
            print(f'  {i + 1}/{len(sids)}  {time.time() - t0:.0f}s', file=sys.stderr, flush=True)
    ck_sha = sha256(CKPT) if STATE['custom_ckpt'] else json.load(open(SNAP / 'configs/ASSETS.json'))['files'][CKPT_REL]
    (out / f'run_meta_{k}of{n}.json').write_text(json.dumps({'snapshot': str(SNAP), 'ckpt': str(CKPT), 'ckpt_sha256': ck_sha,
                                                             'queries': str(Path(a.queries).resolve()), 'motion_dir': str(mdir), 'device': a.device,
                                                             'n_samples': len(sids), 'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S')}, ensure_ascii=False, indent=1))
    print(f'[score] {len(sids)} samples -> {out} ({time.time() - t0:.0f}s)', file=sys.stderr)
    return 0


def decoder(maps, params=None):
    _, D5, _, _, _ = setup_imports()
    return D5.map_decoder(maps, params if params is not None else json.load(open(PARAMS)), OLD)


def cmd_segments(a):
    check_manifest(full=False)
    SJ = setup_imports()[2]
    dec = decoder(a.maps)
    with open(a.out, 'w') as fo:
        for s, verbs in sorted(read_queries(a.queries).items()):
            for v in verbs:
                d = dec(s, v)
                fo.write(json.dumps({'sample_id': s, 'verb': v, 'segments': [list(x) for x in d['segs']], 'pooled': d['pooled'],
                                     'coverage': SJ.coverage(d), 'T': d['T']}) + '\n')
    return 0


def merge_groups(win, heads, R, mask, SJ):
    """Same caption, different heads, a shared body group, an explicit order (LT / GT) and overlapping windows -> an
    edge; returns the connected components with >= 2 events."""
    par = {i: i for i in win}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    ks = sorted(win)
    for a in ks:
        for b in ks:
            if b <= a or heads[a] == heads[b] or not (mask[heads[a]] & mask[heads[b]]).any() or R[a][b] not in (SJ.FWD, SJ.REV):
                continue
            if min(win[a][1], win[b][1]) - max(win[a][0], win[b][0]) + 1 > 0:
                par[find(a)] = find(b)
    comp = defaultdict(list)
    for i in ks:
        comp[find(i)].append(i)
    return [sorted(c) for c in comp.values() if len(c) >= 2]


def build_line(l, dec, vs, mask, rx_cache, motion_dir, st, mst, SJ, RP, RX):
    """One caption -> (unmerged result, merged result); the per-caption logic of the dataset build (roundtrip completion, end state stop)."""
    l0 = l
    es = [i for i, e in enumerate(l0['events']) if e.get('head') in END_STATE_HEADS]
    l = dict(l0, events=[dict(e, head=None) if i in es else e for i, e in enumerate(l0['events'])]) if es else l0
    r = SJ.process_line(l, dec, SEG_MODE, flat_cov=FLAT_COV, score_mode=SCORE_MODE)
    if es and r.get('T') is None:          # the only selectable headed events are end-state heads -> selection read no map and T is empty; take T from the end-state head's map
        r['T'] = int(dec(l0['sample_id'], l0['events'][es[0]]['head'])['T']); st['T_from_end_state'] += 1
    rep = RP.repeat_extend(l, r, dec)
    ev = []; fl = {x['event']: x for x in r.get('flat', [])}
    for i, (e, f) in enumerate(zip(r['events'], rep)):
        e = dict(e); h = e.get('head')
        if e['anchor'] is not None:
            e['window'], e['window_kind'] = (list(f['anchor']), 'repeat_hull') if 'repeat_ext' in f else (list(e['anchor']), 'anchor')
        elif e['flat'] and h:
            segs = dec(l['sample_id'], h)['segs']; w = [int(segs[0][0]), int(segs[-1][1])]; fx = fl.get(i, {})
            if fx.get('kind') == 'empty':
                w = None; e['flat_conflict'] = 'empty_bracket'
            elif fx.get('bracket'):
                lo, hi = fx['bracket']; w = [max(w[0], int(lo)), min(w[1], int(hi))]
                if w[0] > w[1]:
                    w = None; e['flat_conflict'] = 'hull_outside_bracket'
                else:
                    e['flat_bracket'] = [int(lo), int(hi)]
            e['window'], e['window_kind'] = (w, 'flat_hull') if w else (None, None)
        else:
            e['window'], e['window_kind'] = None, None
        if h:
            d = dec(l['sample_id'], h); v = vs.get(h, {})
            e['pooled'] = float(d['pooled']); e['low_confidence'] = bool(d['pooled'] < 0.5)
            e['verb_reliability'] = v.get('reliability', 'unknown'); e['verb_error_type'] = v.get('error_type')
            st[e['window_kind']] += 1; st['headed'] += 1; st['low_confidence'] += e['low_confidence']; st['unreliable'] += e['verb_reliability'] == 'unreliable'
        ev.append(e)
    for i in es:
        e = ev[i]; e['head'] = l0['events'][i]['head']; e['end_state'] = True; e['window'], e['window_kind'] = None, 'end_state'
        j = next((k for k in range(i - 1, -1, -1) if ev[k].get('head') and k not in es), None)
        if j is not None:
            ev[j]['ends_with'] = e['head']
        st['end_state'] += 1; st['ends_with_marked'] += j is not None
    st['roundtrip_ext'] += RX.apply(l, ev, rx_cache, motion_dir, SEG_MODE)
    _, R = SJ.relation_matrix([e['rel'] for e in l['events']], SEG_MODE)
    for i in range(len(ev)):
        for j in range(i + 1, len(ev)):
            if R[i][j] in (SJ.FWD, SJ.REV) and ev[i].get('window') and ev[j].get('window') and not SJ.ok(R[i][j], ev[i]['window'], ev[j]['window']):
                ev[i]['order_unresolved'] = ev[j]['order_unresolved'] = True
    st['order_unresolved'] += sum(1 for e in ev if e.get('order_unresolved')); st['flat_conflict'] += sum(1 for e in ev if e.get('flat_conflict'))
    res = dict(r); res['events'] = ev
    heads = [e.get('head') for e in ev]
    win = {i: tuple(e['window']) for i, e in enumerate(ev) if e['window_kind'] in MERGE_KINDS and e.get('head')}
    evm = [dict(e) for e in ev]
    for gi, g in enumerate(merge_groups(win, heads, R, mask, SJ)):
        hull = [min(win[i][0] for i in g), max(win[i][1] for i in g)]
        for i in g:
            evm[i]['window_unmerged'] = evm[i]['window']; evm[i]['window'] = hull; evm[i]['merge_group'] = gi
        mst['groups'] += 1; mst['events'] += len(g)
    resm = dict(r); resm['events'] = evm
    return res, resm


def cmd_events(a):
    check_manifest(full=False)
    _, _, SJ, RP, RX = setup_imports()
    dec = decoder(a.maps)
    vs = STATE['verb_stats']
    mask = {v: np.array(m, bool) for v, m in OLD.items()}
    mdir = Path(a.motion_dir) if a.motion_dir else MOTION_DIR
    st, mst, rx_cache = Counter(), Counter(), {}
    enc = lambda o: o.tolist() if hasattr(o, 'tolist') else float(o)
    fo = open(a.out, 'w'); fm = open(a.merged_out, 'w') if a.merged_out else None
    for x in open(a.lines):
        if not x.strip():
            continue
        l = json.loads(x)
        res, resm = build_line(l, dec, vs, mask, rx_cache, mdir, st, mst, SJ, RP, RX)
        head = {'record_id': l['record_id'], 'sample_id': l['sample_id'], 'caption': l.get('caption')}
        fo.write(json.dumps({**head, 'result': res}, ensure_ascii=False, default=enc) + '\n')
        if fm:
            fm.write(json.dumps({**head, 'result': resm}, ensure_ascii=False, default=enc) + '\n')
    fo.close()
    if fm:
        fm.close()
    print(f'[events] {dict(st)}; merged {dict(mst)} -> {a.out}', file=sys.stderr)
    return 0


def cmd_clean(a):
    check_manifest(full=False)
    # the parser is built first, then feat141 (which only needs the rotation helpers); setup_imports() is not needed here
    from eventgeter.extraction.clean import clean as CL
    rw = CL.Rewriter()
    from eventgeter.judge import feat141 as FJ
    for m in (CL, CL.DR, CL.DS, CL.K):
        if not Path(m.__file__).resolve().is_relative_to(paths.PKG):
            raise RuntimeError(f'{m.__name__} was not imported from this package: {m.__file__}')
    mdir = Path(a.motion_dir) if a.motion_dir else MOTION_DIR
    lines = {json.loads(x)['record_id']: json.loads(x) for x in open(a.lines) if x.strip()}
    X = {}
    if not (a.export or EXPORT):
        raise ValueError('clean needs --export: the parser export of the same captions (see docs/DATA.md)')
    for x in open(a.export or EXPORT):
        r = json.loads(x)
        if r['record_id'] in lines:
            X[r['record_id']] = r
    cache = {}

    def motion(sid):
        if sid not in cache:
            cache.clear(); cache[sid] = np.load(mdir / f'{sid}.npy')
        return cache[sid]
    n = Counter()
    with open(a.out, 'w') as fo:
        for x in open(a.events):
            if not x.strip():
                continue
            o = json.loads(x)
            for row in CL.clean_record(o, lines[o['record_id']], X[o['record_id']], motion, FJ, rw):
                n[row['status']] += 1; fo.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f'[clean] {dict(n)} → {a.out}', file=sys.stderr)
    return 0


def cmd_queries(a):
    heads = set(NEW)
    seen = set()
    with open(a.out, 'w') as fo:
        for l in open(a.lines):
            if l.strip():
                r = json.loads(l)
                for e in r['events']:
                    k = (r['sample_id'], e.get('head'))
                    if e.get('head') in heads and k not in seen:
                        seen.add(k); fo.write(json.dumps({'sample_id': k[0], 'verb': k[1]}) + '\n')
    print(f'{len(seen)} queries -> {a.out}', file=sys.stderr)
    return 0


def main():
    common = argparse.ArgumentParser(add_help=False)
    for k in ('--dataset-cfg', '--ckpt', '--mask-file', '--decode-params', '--verb-stats'):
        common.add_argument(k, default=None)
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('score', parents=[common]); p.add_argument('--queries', required=True); p.add_argument('--out-dir', required=True)
    p.add_argument('--motion-dir', default=None); p.add_argument('--shard', default='0/1'); p.add_argument('--device', default='cpu')
    p = sub.add_parser('segments', parents=[common]); p.add_argument('--maps', required=True); p.add_argument('--queries', required=True); p.add_argument('--out', required=True)
    p = sub.add_parser('events', parents=[common]); p.add_argument('--maps', required=True); p.add_argument('--lines', required=True); p.add_argument('--out', required=True)
    p.add_argument('--merged-out', default=None); p.add_argument('--motion-dir', default=None)
    p = sub.add_parser('queries-from-lines', parents=[common]); p.add_argument('--lines', required=True); p.add_argument('--out', required=True)
    p = sub.add_parser('clean'); p.add_argument('--events', required=True); p.add_argument('--lines', required=True); p.add_argument('--out', required=True)
    p.add_argument('--export', default=None); p.add_argument('--motion-dir', default=None)
    a = ap.parse_args()
    for attr in ('queries', 'lines', 'events'):
        if getattr(a, attr, None) and not Path(getattr(a, attr)).exists():
            print(f'missing {getattr(a, attr)}', file=sys.stderr); return 3
    try:
        if a.cmd != 'clean':
            configure(a)
        return {'score': cmd_score, 'segments': cmd_segments, 'events': cmd_events, 'queries-from-lines': cmd_queries, 'clean': cmd_clean}[a.cmd](a)
    except (RuntimeError, ValueError, KeyError) as e:
        print(f'failed: {e}', file=sys.stderr); return 1


if __name__ == '__main__':
    sys.exit(main())
