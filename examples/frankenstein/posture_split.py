#!/usr/bin/env python
"""Entry / maintenance split of bare posture events (the posture heads of Judge vocabulary v3). Only generic posture
events of the parser export (verb in stand / sit / squat / crouch / kneel / lie) are handled; the parser output itself is
not changed. Each event looks only at the trigger word form, a few words around it and the core verbs of neighbouring
events; the first matching rule applies:
  ST-src / ST-res / ST-res2 -> 'state' (the start / end state of another action, not a posture event of its own; treated
                               as unknown for both the entry and the maintenance head)
  STAT-ing / STAT-with / STAT-leg / START -> 'stat' (-> X_still)
  DYN-fin (finite forms of sit / squat / crouch / kneel / lie) -> 'dyn' (-> stand_up / X_down)
  anything else (including DYN-loc / DYN-to / DYN-rise / STAT-pos / END) -> None (unknown)
Excluded: a repetition / count / duration word within 6 words after the trigger (repeatedly, twice, N times, again,
for N seconds ...) -> None. The family is decided by the event verb, not by the word prefix (stood belongs to stand).
usage: python -m examples.frankenstein.posture_split <events.jsonl> <out.jsonl>; one output line per
bare posture event."""
import json, re, sys
from collections import Counter

FAM = ('stand', 'sit', 'squat', 'crouch', 'kneel', 'lie')
TW = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*|[,;.]")
AUX = {'is', 'are', 'was', 'were', 'be', 'being', 'been', "he's", "she's", "they're", "it's"}
PERSON = {'person', 'man', 'woman', 'figure', 'someone', 'who', 'that', 'guy', 'character', 'individual', 'sim', 'he', 'she', 'they'}
REPEAT = re.compile(r"\b(repeatedly|twice|thrice|again|times|several|multiple|seconds?|minutes?|once more|over and over|up and down|reps?)\b")
DYN_LABEL = {'stand': 'stand_up', 'sit': 'sit_down', 'squat': 'squat_down', 'crouch': 'crouch_down', 'kneel': 'kneel_down', 'lie': 'lie_down'}


def rule(wt, i, fam, j, evs):
    """wt = lower-case tokens with punctuation; i = position of the trigger in wt; j = event index. Returns (rule, label)."""
    w = wt[i]; p = [x for x in wt[max(0, i - 6):i] if x not in ',;.'][-4:]; ps = ' '.join(p)
    n = [x for x in wt[i + 1:i + 7]]; ns = ' '.join(n)
    ing = w.endswith('ing') or w == 'seated'
    if re.search(r'\bfrom( a| an| the)?( \w+)?$', ps) or p[-1:] == ['from']:
        return 'ST-src', 'state'
    if re.search(r'\b(lands?|landing|stops?|stopping|ends?|ending|finish\w*|returns?|returning|comes? back|goes back|back)( up)?( in| into| to)( a| an| the)?( \w+)?$', ps):
        return 'ST-res', 'state'
    if ing and re.search(r'\b(into|to)( a| an| the)( \w+)?$', ps):
        return 'ST-res2', 'state'
    if REPEAT.search(ns):
        return 'EXCL-repeat', None
    if p[-1:] == ['to'] and not ing:
        return 'DYN-to', None
    finite = not ing and fam != 'stand'
    if finite and n[:1] and n[0] in ('on', 'in', 'onto', 'into', 'at', 'back', 'to'):
        return 'DYN-loc', None
    if finite:
        return 'DYN-fin', 'dyn'
    if ing and ((p[-1:] and (p[-1] in AUX or p[-1] in ('while', 'whilst', 'when', 'still'))) or i == 0 or (p[-1:] and p[-1] in PERSON)):
        return 'STAT-ing', 'stat'
    if fam == 'stand' and not ing and n[:1] == ['with']:
        return 'STAT-with', 'stat'
    if fam == 'stand' and not ing and re.match(r'(on|upon)( one| his| her| their| the| a)?( left| right)? (leg|foot|feet|toes)\b', ns):
        return 'STAT-leg', 'stat'
    if fam == 'stand' and not ing and j == 0 and len(evs) > 1:
        return 'START', 'stat'
    return 'other', None


def split_record(r):
    wt = TW.findall(r['caption'].lower()); pos = [k for k, w in enumerate(wt) if w not in ',;.']
    if len(pos) != len(r['lemma_tokens']):
        return None                     # tokenisation does not match: the record is not split (counted in the report)
    out = []
    for j, e in enumerate(r['events']):
        if e['verb'] in FAM:
            name, lab = rule(wt, pos[e['trigger_idx']], e['verb'], j, r['events'])
            new = {'dyn': DYN_LABEL[e['verb']], 'stat': e['verb'] + '_still'}.get(lab)
            out.append({'record_id': r['record_id'], 'motion_id': r['motion_id'], 'event_idx': j, 'trigger_idx': e['trigger_idx'],
                        'verb': e['verb'], 'word': wt[pos[e['trigger_idx']]], 'rule': name, 'label': lab, 'new_verb': new})
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    c = Counter(); nrec = skipped = 0; rows = []
    for r in map(json.loads, open(src)):
        o = split_record(r)
        if o is None:
            skipped += sum(e['verb'] in FAM for e in r['events']); continue
        nrec += 1; rows += o
        for x in o: c[(x['verb'], x['rule'], x['label'])] += 1
    with open(dst, 'w') as f:
        for x in rows: f.write(json.dumps(x, ensure_ascii=False) + '\n')
    print('bare posture events', len(rows), ' not split (tokenisation mismatch)', skipped)
    for lab in ('dyn', 'stat', 'state', None):
        print(f'{str(lab):6s}', sum(v for k, v in c.items() if k[2] == lab))
    for k, v in sorted(c.items(), key=lambda x: -x[1]): print('  ', k, v)


if __name__ == '__main__':
    main()
