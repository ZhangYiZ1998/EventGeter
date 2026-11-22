"""Profile-local lexical forms. Knowing a word is not asserting an action.

The frozen vocabulary is independent of current routing masks. Exact registered
forms precede productive forms; ambiguous or unsupported known-stem repairs are
not selected. Unknown vocabulary retains the previous open-vocabulary path.
"""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re

REGISTRY_PATH=Path(__file__).resolve().parents[1]/'configs/lexical_forms_v1.json'
POLICY='lexical_forms_v1'
# Lexical classes, not action/body priors; suffix shape is not a predicate.
COLOR_SURFACES=frozenset({'red','blue','green','black','white','yellow','orange','purple','pink','brown','grey','gray'})
NON_PREDICATE_SURFACES=COLOR_SURFACES|frozenset({
    'during',
    'outward','outwards','inward','inwards','forward','forwards','backward','backwards',
    'upward','upwards','downward','downwards','clockwise','counterclockwise'})


def regular_forms(base):
    forms={'base':base,'s':base+'s'}
    if base.endswith(('s','x','z','ch','sh','o')):
        forms['s']=base+'es'
    if len(base)>1 and base.endswith('y') and base[-2] not in 'aeiou':
        forms.update(s=base[:-1]+'ies',ed=base[:-1]+'ied',ing=base+'ing')
    elif base.endswith('ie'):
        forms.update(ed=base+'d',ing=base[:-2]+'ying')
    elif base.endswith('e'):
        forms.update(ed=base+'d',ing=(base if base.endswith(('ee','ye','oe')) else base[:-1])+'ing')
    else:
        # Short one-vowel CVC verbs require doubling (hop/hopped), unlike
        # native doubled bases (drill/drilled). Longer stress is not inferred.
        short_cvc=(len(base)>=3 and sum(c in 'aeiou' for c in base)==1
            and base[-3] not in 'aeiou' and base[-2] in 'aeiou'
            and base[-1] not in 'aeiouwxy')
        stem=base+base[-1] if short_cvc else base
        forms.update(ed=stem+'ed',ing=stem+'ing')
    variants=set(forms.values())
    # British final-l doubling and its undoubled spelling share one base.
    # Native ll remains ll, not an invitation to delete a consonant.
    if base.endswith('l') and not base.endswith('ll'):
        variants.update({base+'led',base+'ling'})
    return variants


@lru_cache(maxsize=8)
def _vocabulary(content,extra_bases):
    data=json.loads(content)
    if data.get('schema')!='motion.lexical_forms.v1':
        raise ValueError('unsupported_lexical_forms_registry')
    words=data['base_forms']
    if len(words)!=len(set(words)) or not all(re.fullmatch('[a-z]+',w) for w in words):
        raise ValueError('invalid_lexical_base_forms')
    bases=frozenset(words)|frozenset(extra_bases)
    if not all(re.fullmatch('[a-z]+',w) for w in bases):
        raise ValueError('invalid_extra_lexical_base')
    forms=defaultdict(set)
    for base in sorted(bases):
        for form in regular_forms(base):
            forms[form].add(base)
    for form,base in data.get('reviewed_irregular_forms',{}).items():
        if not re.fullmatch('[a-z]+',form) or base not in bases:
            raise ValueError('invalid_reviewed_irregular_form')
        forms[form].add(base)
    return bases,{k:tuple(sorted(v)) for k,v in forms.items()}


def vocabulary(extra_bases=()):
    # Cache by content, not only pathname: edits must not leave stale knowledge
    # behind a freshly changed runtime fingerprint.
    return _vocabulary(REGISTRY_PATH.read_text(),tuple(sorted(set(extra_bases))))


def resolve(surface,input_lemma,irregular,*,extra_bases=(),trusted_lemma=False):
    bases,forms=vocabulary(extra_bases)
    candidates=([input_lemma] if trusted_lemma and input_lemma in bases else
                [irregular[surface]] if surface in irregular and irregular[surface] in bases
                else [surface] if surface in bases else list(forms.get(surface,())))
    result={'surface':surface,'input_lemma':input_lemma,'canonical_lemma':None,
        'candidates':candidates,'status':'unknown','rule_id':POLICY,
        'basis':'trusted_backend_lemma' if trusted_lemma and input_lemma in bases else 'registered_surface_form'}
    if len(candidates)==1:
        result.update(status='resolved',canonical_lemma=candidates[0])
    elif candidates:
        result['status']='ambiguous'
    elif input_lemma in bases:
        result['status']='unverified_form'
    return result


def normalize(tokens,surfaces,irregular,*,extra_bases=(),excluded=(),trusted_indices=()):
    if len(tokens)!=len(surfaces):
        raise ValueError('unaligned_lexical_forms')
    result=list(tokens);hints={};receipts=[]
    for i,(token,raw) in enumerate(zip(tokens,surfaces)):
        if raw in excluded:
            continue
        decision=resolve(raw,token,irregular,extra_bases=extra_bases,trusted_lemma=i in trusted_indices)
        if decision['status']=='unknown':
            continue
        hints[i]=decision
        canonical=decision['canonical_lemma']
        result[i]=canonical if canonical is not None else raw
        if raw!=canonical or result[i]!=token or decision['status']!='resolved':
            receipts.append({'token_index':i,**decision})
    return result,hints,receipts


def canonical_lemma(token,parser):
    decision=resolve(token,token,parser._IRREGULAR_VERB_FORMS)
    return decision['canonical_lemma'] or parser._open_vocab_verb_lemma(token)
