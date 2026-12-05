"""Held-out parser check: caption-level agreement between parser output and a reference annotation.
Main scope: records whose whole (normalized) action sequence matches exactly, events aligned in order; secondary scope:
ordered LCS over all records. Attributes: relation, part set, repetition, side, direction, manner, target, local-text
IoU; bootstrap over records (2000 resamples, seed 0; ratios = sum of numerators / sum of denominators). The reference of
the paper is built from two blind LLM annotations with LLM adjudication; it is not human ground truth and is not
distributed (it contains captions). Reference fields missing from a reference set count as unannotated, not negative.
Target nouns are lemmatized with a lexicon derived from Open English WordNet 2025 (build_lexicon.py).
usage: python -m experiments.parser_heldout.compare --reference ref.jsonl --parser parser.jsonl --lexicon lexicon.json
       --out result.json [--normalization verb_normalization.json] [--parser-is-reference] [--details details.jsonl]
"""
from functools import lru_cache
import json
from pathlib import Path
import re
import numpy as np


LEXICON_PATH=None  # set with set_lexicon(); built by experiments/parser_heldout/build_lexicon.py


def set_lexicon(path):
    global LEXICON_PATH
    LEXICON_PATH=Path(path);noun_data.cache_clear()


WORD=re.compile(r"[A-Za-z0-9\-']+")


GOLD_PART={'spine':'spine','left_hand':'left_hand','right_hand':'right_hand',
           'left_leg':'lower','right_leg':'lower','orientation':'lower','trajectory':'lower'}


PRED_PART={'spine':'spine','lhand':'left_hand','rhand':'right_hand','lower':'lower'}


DROP={'a','an','the','their','his','her'}


NOUN_IRREGULAR={'men':'man','women':'woman','children':'child','people':'person','feet':'foot',
                'teeth':'tooth','mice':'mouse','geese':'goose','oxen':'ox','lice':'louse'}


NOUN_RULES=(('s',''),('ses','s'),('ves','f'),('ves','fe'),('xes','x'),('zes','z'),
            ('ches','ch'),('shes','sh'),('men','man'),('ies','y'))


def rows(path):
    out=[]
    for line in Path(path).read_text().splitlines():
        if not line.strip():raise ValueError('Blank JSONL line: '+str(path))
        r=json.loads(line)
        if not isinstance(r,dict):raise ValueError('Record is not an object')
        out.append(r)
    if len({r['record_id'] for r in out})!=len(out):raise ValueError('Duplicate record ID')
    return out


@lru_cache(maxsize=1)
def noun_data():
    if LEXICON_PATH is None:raise RuntimeError('call set_lexicon(<target_lemma_lexicon.json>) first')
    d=json.loads(LEXICON_PATH.read_text())
    return set(d['nouns']),d['forms']


def noun_lemma(word):
    if word in NOUN_IRREGULAR:return NOUN_IRREGULAR[word]
    nouns,forms=noun_data()
    if word in forms:return min(forms[word],key=lambda x:(len(x),x))
    candidates=([word] if word in nouns else [])
    candidates += [word[:-len(old)]+new for old,new in NOUN_RULES
                   if word.endswith(old) and len(word)>len(old)
                   and word[:-len(old)]+new in nouns]
    return min(candidates,key=lambda x:(len(x),x)) if candidates else word


def target_text(text):
    tokens=[m.group().lower() for m in WORD.finditer(str(text))]
    tokens=[w for w in tokens if w not in DROP]
    if tokens:tokens[-1]=noun_lemma(tokens[-1])
    return tuple(tokens)


def target(event,reference):
    if reference:
        t=event.get('target')
        return None if t is None else (t['relation'],target_text(t['text']))
    s=event.get('slots',{});text=s.get('target')
    return None if text is None or text=='' else (s.get('target_relation'),target_text(text))


def side(event,reference):
    out=set()
    if reference:
        for body in event.get('explicit_body_parts',[]):
            if body.get('role')!='effector':continue
            value=body.get('side')
            if value in {'left','right'}:out.add(value)
            elif value=='both':out.update(('left','right'))
    else:
        parts=event.get('slots',{}).get('body_parts',[])
        if isinstance(parts,str):parts=[parts]
        for part in parts:
            if part.startswith('left_'):out.add('left')
            if part.startswith('right_'):out.add('right')
    return frozenset(out)


def manner(event,reference):
    value=event.get('manner',[]) if reference else event.get('slots',{}).get('manner',[])
    if value is None:return frozenset()
    if isinstance(value,str):value=[value]
    if not isinstance(value,list) or not all(isinstance(x,str) for x in value):raise ValueError('Invalid manner')
    return frozenset(x.lower() for x in value)


def repeat(event,reference):
    value=event.get('repeat_count') if reference else event.get('slots',{}).get('repeat_count')
    if value is None:return None
    if isinstance(value,bool):raise ValueError('Boolean repetition')
    if isinstance(value,int):return value
    if isinstance(value,str) and value.isdigit():return int(value)
    raise ValueError('Invalid repeat_count: '+repr(value))


def part4(event,reference):
    mapping=GOLD_PART if reference else PRED_PART
    return frozenset(mapping[x] for x in event.get('active_parts' if reference else 'parts_hint',[]) if x in mapping)


def occurrences(caption,text):
    if not isinstance(text,str) or not text:raise ValueError('Empty literal evidence')
    out=[];start=0
    while True:
        i=caption.find(text,start)
        if i<0:break
        out.append((i,i+len(text)));start=i+1
    if not out:raise ValueError('Reference evidence is not an exact caption substring: '+repr(text))
    return out


def reference_spans(record):
    """Repeated literal strings: next trigger occurrence, then enclosing local occurrence."""
    caption=record['caption'];matches=list(WORD.finditer(caption));previous=-1;out=[]
    for event in record['events']:
        triggers=[span for span in occurrences(caption,event['trigger_text']) if span[0]>previous]
        if not triggers:raise ValueError('No monotonic trigger occurrence: '+record['record_id'])
        trigger=triggers[0];previous=trigger[0]
        local=[span for span in occurrences(caption,event['local_text']) if span[0]<=trigger[0] and trigger[1]<=span[1]]
        if not local:raise ValueError('No local occurrence encloses its trigger')
        span=min(local,key=lambda x:(x[1]-x[0],x[0]))
        indices=frozenset(i for i,m in enumerate(matches) if span[0]<m.end() and m.start()<span[1])
        if not indices:raise ValueError('Empty reference token span')
        out.append(indices)
    return out


def predicted_span(record,event):
    n=len(record['lemma_tokens']);surface_count=len(list(WORD.finditer(record['caption'])))
    if n!=surface_count:raise ValueError('Parser/caption token alignment differs: '+record['record_id'])
    lo,hi=event.get('local_start'),event.get('local_end')
    if not (isinstance(lo,int) and isinstance(hi,int) and 0<=lo<=hi<n):raise ValueError('Invalid inclusive local indices')
    return frozenset(range(lo,hi+1))


def lcs_pairs(gold,pred):
    n,m=len(gold),len(pred);dp=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n-1,-1,-1):
        for j in range(m-1,-1,-1):dp[i][j]=1+dp[i+1][j+1] if gold[i]==pred[j] else max(dp[i+1][j],dp[i][j+1])
    out=[];i=j=0
    while i<n and j<m:
        if gold[i]==pred[j]:out.append((i,j));i+=1;j+=1
        elif dp[i][j+1]>=dp[i+1][j]:j+=1  # Stable tie: earliest reference event.
        else:i+=1
    return out


def empty_stats():return {}


def add(stats,key,numerator,denominator=1):
    old=stats.setdefault(key,[0.,0.]);old[0]+=float(numerator);old[1]+=denominator


def attributes(stats,detail,gold,pred,g_spans,p_record,pairs,available):
    relations=[]
    for gi,pi in pairs:
        g,p=gold[gi],pred[pi];s=p.get('slots',{});item=dict(gold_event_id=g.get('event_id'),parser_index=pi,checks={})
        fixed={'relation':(g.get('relation_to_prev'),p.get('relation_to_prev')),
               'part4':(part4(g,True),part4(p,False)),'repeat':(repeat(g,True),repeat(p,False))}
        conditional={'side':(side(g,True),side(p,False))}
        if available['direction']:conditional['direction']=(g.get('direction'),s.get('direction'))
        if available['manner']:conditional['manner']=(manner(g,True),manner(p,False))
        if available['target']:conditional['target']=(target(g,True),target(p,False))
        for key,(a,b) in fixed.items():
            ok=a==b;add(stats,key,ok);item['checks'][key]=ok
            if key=='relation':relations.append(ok)
        for key,(a,b) in conditional.items():
            eligible=bool(a) or bool(b)
            if eligible:add(stats,key,a==b)
            item['checks'][key]=(a==b) if eligible else None
        a=g_spans[gi];b=predicted_span(p_record,p)
        iou=len(a&b)/len(a|b);add(stats,'local_text_iou_mean',iou);add(stats,'local_text_iou_ge_0_5',iou>=.5)
        item['local_text_iou']=iou;detail.append(item)
    return relations


def summaries(records,keys,draws,unavailable=()):
    out={}
    for key in keys:
        values=np.asarray([r.get(key,(0.,0.)) for r in records],dtype=float);num,den=values.sum(axis=0)
        base=dict(value=None,numerator=float(num),denominator=int(den),ci95=None,bootstrap_valid_replicates=0)
        if key in unavailable:base['not_applicable_reason']='reference_field_not_annotated'
        elif den:
            boot=values[draws].sum(axis=1);valid=boot[:,1]>0;ratios=boot[valid,0]/boot[valid,1]
            base.update(value=float(num/den),ci95=[float(x) for x in np.quantile(ratios,[.025,.975])],
                        bootstrap_valid_replicates=int(valid.sum()))
        out[key]=base
    return out


def compare(gold,pred,normalization=None,bootstrap=2000,seed=0):
    if len(gold)!=len(pred) or not gold:raise ValueError('Nonempty equal record counts required')
    for a,b in zip(gold,pred):
        if (a['record_id'],a['caption'])!=(b['record_id'],b['caption']):raise ValueError('Record identity/order mismatch')
    available={k:all(k in e for r in gold for e in r['events']) for k in ('direction','manner','target')}
    gold_spans=[reference_spans(r) for r in gold]
    draws=np.random.default_rng(seed).integers(0,len(gold),size=(bootstrap,len(gold)))
    result={};details=[]
    attribute_keys=['relation','part4','repeat','side','direction','manner','target','local_text_iou_mean','local_text_iou_ge_0_5']
    for reading,mapping in [('raw',{}),('normalized',normalization or {})]:
        record_stats=[];main_stats=[];secondary_stats=[];aligned=0;relation_records=0
        for index,(g,p) in enumerate(zip(gold,pred)):
            gs=[mapping.get(e['verb'],e['verb']) for e in g['events']];ps=[mapping.get(e['verb'],e['verb']) for e in p['events']]
            exact=gs==ps;rs={};ms={};ss={};detail=dict(reading=reading,record_id=g['record_id'],verb_seq_exact=exact,
                gold_verbs=gs,parser_verbs=ps,main=[],secondary=[])
            add(rs,'verb_seq_exact',exact);add(rs,'event_count_exact',len(gs)==len(ps))
            if exact:
                pairs=list(zip(range(len(gs)),range(len(ps))))
                flags=attributes(ms,detail['main'],g['events'],p['events'],gold_spans[index],p,pairs,available)
                aligned+=len(pairs);ok=all(flags);relation_records+=ok;add(ms,'relation_record_exact',ok)
            pairs=lcs_pairs(gs,ps)
            add(ss,'verb_precision',len(pairs),len(ps));add(ss,'verb_recall',len(pairs),len(gs))
            attributes(ss,detail['secondary'],g['events'],p['events'],gold_spans[index],p,pairs,available)
            record_stats.append(rs);main_stats.append(ms);secondary_stats.append(ss);details.append(detail)
        unavailable=[k for k,v in available.items() if not v]
        main=summaries(main_stats,[*attribute_keys,'relation_record_exact'],draws,unavailable)
        result[reading]=dict(record=summaries(record_stats,['verb_seq_exact','event_count_exact'],draws),
            main=main,secondary=summaries(secondary_stats,['verb_precision','verb_recall',*attribute_keys],draws,unavailable),
            counts=dict(records=len(gold),verb_exact_records=int(sum(r['verb_seq_exact'][0] for r in record_stats)),
                aligned_events=aligned,relation_exact_records=relation_records,
                relation_exact_events=int(main['relation']['numerator']),part_set_exact_events=int(main['part4']['numerator']),
                repeat_exact_events=int(main['repeat']['numerator'])))
    result['protocol']=dict(bootstrap_records=True,bootstrap_replicates=bootstrap,seed=seed,ci='percentile 0.025/0.975',
        primary_alignment='exact whole-record verb sequence',secondary_alignment='ordered LCS per reading; ties advance parser',
        reference_field_availability=available,identity_order_checked=True)
    return result,details


def reference_as_parser(gold):
    out=[]
    for row in gold:
        spans=reference_spans(row);events=[]
        for g,span in zip(row['events'],spans):
            slots={}
            if g.get('repeat_count') is not None:slots['repeat_count']=str(g['repeat_count'])
            sides=side(g,True)
            if sides:slots['body_parts']=[x+'_hand' for x in sorted(sides)]
            for k in ('direction','manner'):
                if k in g:slots[k]=g[k]
            if g.get('target'):slots.update(target=g['target']['text'],target_relation=g['target']['relation'])
            events.append(dict(verb=g['verb'],slots=slots,relation_to_prev=g.get('relation_to_prev'),
                               parts_hint=sorted({{'left_hand':'lhand','right_hand':'rhand'}.get(x,x) for x in part4(g,True)}),
                               local_start=min(span),local_end=max(span)))
        out.append(dict(record_id=row['record_id'],caption=row['caption'],lemma_tokens=[m.group().lower() for m in WORD.finditer(row['caption'])],events=events))
    return out


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__.split(chr(10)*2)[0])
    ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--parser',type=Path,required=True)
    ap.add_argument('--lexicon',type=Path,required=True)
    ap.add_argument('--parser-is-reference',action='store_true',help='--parser holds reference-format annotations (e.g. a second annotator); convert them with reference_as_parser')
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--normalization',type=Path,default=Path(__file__).resolve().parent/'verb_normalization.json');ap.add_argument('--details',type=Path)
    args=ap.parse_args()
    normalization={} if args.normalization is None else json.loads(args.normalization.read_text())['mapping']
    set_lexicon(args.lexicon)
    reference=rows(args.reference);parser=rows(args.parser)
    if args.parser_is_reference:parser=reference_as_parser(parser)
    result,details=compare(reference,parser,normalization)
    with args.out.open('x') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    if args.details:
        with args.details.open('x') as stream:
            for row in details:stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(json.dumps({k:v['counts'] for k,v in result.items() if k!='protocol'}))


if __name__=='__main__':main()
