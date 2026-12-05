"""Hull of repeated actions.
When the text gives a count n >= 2 (repeatedly / several etc. count as unbounded), the event has an anchor and its head
decodes into several D2 segments, the anchor segment and the adjacent segments of the same head are joined in time
order into a hull of at most n segments; it never crosses an anchored partner with an explicit order relation
(LT / GT), never overlaps the anchors of other events of the same head in the caption, and only joins adjacent
segments (nearer side first).
Returns a new events list (only anchor changes, plus 'repeat_ext': the original anchor); the caller
(extraction.cli.build_line) puts it into window."""
import re

from eventgeter.extraction.selection import segjoint as SJ

PAT = [(r'\btwice\b|\btwo times\b', 2), (r'\bthree times\b|\bthrice\b', 3), (r'\bfour times\b', 4),
       (r'\brepeatedly\b|\bseveral times\b|\bmultiple times\b|\ba few times\b|\bmany times\b', 2)]
UNLIMITED = 99


def count_of(txt):
    t = (txt or '').lower()
    for p, n in PAT:
        if re.search(p, t):
            return UNLIMITED if n == 2 and not re.search(r'\btwice\b|\btwo times\b', t) else n
    return 1


def repeat_extend(line, result, dec, mode='seq'):
    ev = [dict(e) for e in result['events']]
    _, R = SJ.relation_matrix([e['rel'] for e in line['events']], mode)
    sid = line['sample_id']
    for i, (e0, e) in enumerate(zip(line['events'], ev)):
        n = count_of(e0.get('local_text'))
        h = e.get('head')
        if n < 2 or not h or e['anchor'] is None:
            continue
        segs = [tuple(map(int, s)) for s in dec(sid, h)['segs']]
        if len(segs) < 2:
            continue
        s0, t0 = result['events'][i]['anchor']
        k = next(j for j, (a, b) in enumerate(segs) if a <= s0 and t0 <= b)
        lo, hi = 0, 10 ** 9
        for j, f in enumerate(result['events']):
            if j == i or f['anchor'] is None:
                continue
            r = R[i][j]
            if r == SJ.FWD:
                hi = min(hi, f['anchor'][0] - 1)
            elif r == SJ.REV:
                lo = max(lo, f['anchor'][1] + 1)
        same = [f['anchor'] for j, f in enumerate(result['events']) if j != i and f.get('head') == h and f['anchor'] is not None]
        okseg = lambda s: lo <= s[0] and s[1] <= hi and not any(s[0] <= b and a <= s[1] for a, b in same)
        L = R_ = k; used = 1
        while used < n:
            cl = L - 1 if L - 1 >= 0 and okseg(segs[L - 1]) else None
            cr = R_ + 1 if R_ + 1 < len(segs) and okseg(segs[R_ + 1]) else None
            if cl is None and cr is None:
                break
            if cr is None or (cl is not None and segs[L][0] - segs[cl][1] <= segs[cr][0] - segs[R_][1]):
                L = cl
            else:
                R_ = cr
            used += 1
        if used > 1:
            e['repeat_ext'] = list(result['events'][i]['anchor'])
            e['anchor'] = [min(s0, segs[L][0]), max(t0, segs[R_][1])]
    return ev
