"""Bounded macro cores decided before Event spans, not a predicate graph.

The registry supplies posture families, not caption-specific exceptions.
Unresolved lexical uses retain their old core. Static posture means
maintenance of that posture, never a dense assertion of joint inactivity.
"""
from dataclasses import replace
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import re
from .caption_frames import NOUN_DETERMINERS, POSTURE_NP_HEADS, MAINTENANCE_FRAMES

LEGACY_PROFILE = "legacy_v1"
MACRO_PROFILE = "macro_core_v1"
ROLE_PROFILE = "role_bound_v1"
LEAN_PROFILE = "slot_lean_v1"
LEAN_V2_PROFILE = "slot_lean_v2"
ROLE_PROFILES = {ROLE_PROFILE, LEAN_PROFILE, LEAN_V2_PROFILE}
REGISTRY_PATH = Path(__file__).resolve().parent.parent / "configs/posture_concepts_v1.json"
ACTION_NAMES_PATH = REGISTRY_PATH.with_name("action_names_v1.json")
PEOPLE = {"person", "man", "woman", "human", "figure", "someone", "somebody"}
DETERMINERS = NOUN_DETERMINERS
POSTURE_NP_QUALITIES = frozenset({'very','quite','almost','nearly','completely','perfectly',
    'entirely','upright','deep','low','steady','static','stationary','motionless','still'})
# These are realization classes, not extra licenses on individual names.
NOMINAL_CARRIER_EQUIVALENTS = {'execute':'perform','demonstrate':'perform'}
RECONCILE_NOMINAL_CARRIERS = frozenset({'demonstrate'})


def _action_name_tables(content, posture_names):
    # Both reviewed sources determine carrier eligibility. A same-process
    # vocabulary edit must invalidate this validation just like a name edit.
    from .lexical_forms import REGISTRY_PATH as lexical_path
    return _compile_action_name_tables(content,posture_names,lexical_path.read_text())


@lru_cache(maxsize=8)
def _compile_action_name_tables(content, posture_names, lexical_content):
    """Compile reviewed identities/compatibilities; no grammar or body prior."""
    data=json.loads(content)
    required={'schema','posture_carriers','nominal_names','phrases'}
    if (not isinstance(data,dict) or not required<=set(data) or set(data)-required-{'carrier_forms'}
            or data['schema']!='motion.action_names.v1'
            or not isinstance(data['nominal_names'],dict)
            or not isinstance(data['phrases'],list)):
        raise ValueError('invalid_action_name_registry')
    def words(value,allowed):
        return (isinstance(value,list) and all(isinstance(w,str) and w in allowed for w in value)
                and len(value)==len(set(value)))
    carriers={'do','perform','repeat','take','make','play'}
    if not words(data['posture_carriers'],{'do','perform','repeat'}):
        raise ValueError('invalid_posture_action_carriers')
    knowledge={c:{} for c in sorted(carriers)};body={};legacy_take={}
    identities={};realizations={};lexical_carriers={};nominal_roles={};maintained={}
    from .lexical_forms import _vocabulary
    lexical_bases,lexical_forms=_vocabulary(lexical_content,())
    for name,spec in data['nominal_names'].items():
        lexical_carrier=spec.get('lexical_carrier') if isinstance(spec,dict) else None
        if lexical_carrier is not None and (not isinstance(lexical_carrier,str)
                or not re.fullmatch('[a-z]+',lexical_carrier)
                or lexical_carrier not in carriers|lexical_bases):
            raise ValueError('invalid_action_lexical_carrier')
        compatible=carriers|({lexical_carrier} if lexical_carrier else set())
        if (not isinstance(name,str) or not re.fullmatch('[a-z]+(?:[- ][a-z]+)*',name)
                or not isinstance(spec,dict)
                or not {'core','carriers','body_carriers'}<=set(spec)
                or set(spec)-{'core','carriers','body_carriers','legacy_take','forms','lexical_carrier','nominal_role','maintenance'}
                or not isinstance(spec['core'],str)
                or not re.fullmatch('[a-z]+(?:_[a-z]+)*',spec['core'])
                or not words(spec['carriers'],compatible)
                or not words(spec['body_carriers'],carriers|{'use','with'})
                or type(spec.get('legacy_take',False)) is not bool
                or not spec['carriers']):
            raise ValueError('invalid_action_name_member')
        role=spec.get('nominal_role','argument' if lexical_carrier else 'action')
        if not isinstance(role,str) or role not in {'action','argument'} or role=='argument' and lexical_carrier is None:
            raise ValueError('invalid_action_nominal_role')
        nominal_roles[name]=role
        if 'maintenance' in spec:
            held=spec['maintenance']
            allowed={c for c,kind in MAINTENANCE_FRAMES.items() if kind=='body_complement'}
            if (role!='action' or not isinstance(held,dict) or set(held)!={'core','carriers'}
                    or not isinstance(held['core'],str) or not re.fullmatch('[a-z]+(?:_[a-z]+)*',held['core'])
                    or not words(held['carriers'],allowed) or not held['carriers']):
                raise ValueError('invalid_action_maintenance')
            maintained[name]=held
        if lexical_carrier is not None:
            if (lexical_carrier not in spec['carriers'] or lexical_carrier in spec['body_carriers']
                    or role=='argument' and (spec['carriers']!=[lexical_carrier]
                        or spec['body_carriers'] or spec.get('legacy_take'))):
                raise ValueError('invalid_action_lexical_carrier')
            lexical_carriers[name]=lexical_carrier
        forms=spec.get('forms')
        if forms is None:
            if not name.isalpha():raise ValueError('compound_action_name_requires_forms')
            forms=[name,name+'s',name+'es']
        if (not isinstance(forms,list) or not forms
                or any(not isinstance(f,str) or not re.fullmatch(
                    '[a-z]+(?:-[a-z]+)*(?: [a-z]+(?:-[a-z]+)*){0,3}',f) for f in forms)
                or len(forms)!=len(set(forms)) or name not in forms):
            raise ValueError('invalid_action_name_forms')
        realizations[name]=[tuple(f.split()) for f in forms]
        core=spec['core'];identities[name]=core
        for c in spec['carriers']:knowledge.setdefault(c,{})[name]=core
        for c in spec['body_carriers']:body.setdefault(c,set()).add(core)
        if spec.get('legacy_take'):
            if 'take' not in spec['carriers']:raise ValueError('invalid_legacy_take_name')
            legacy_take[name]=core
    for entry in posture_names:
        # Private legacy callers pass family keys. Production includes the
        # audited forms so editing the posture registry invalidates the cache.
        core,posture_forms=(entry,()) if isinstance(entry,str) else entry
        if core in identities and (identities[core]!=core or nominal_roles[core]!='action'):
            raise ValueError('conflicting_posture_action_name')
        identities[core]=core
        nominal_roles.setdefault(core,'action')
        realizations.setdefault(core,[(core,),(core+'s',),(core+'es',)])
        realizations[core]=list(dict.fromkeys([*realizations[core],
                                             *(tuple(f.split()) for f in posture_forms)]))
        for c in data['posture_carriers']:knowledge[c][core]=core
    # Exact reviewed expressions share the same carrier/name knowledge.
    # Old entries retain their three historical forms; no new finite lexicon.
    owners={}
    for name,core in identities.items():
        for form in realizations[name]:
            if form in owners and owners[form]!=core:
                raise ValueError('conflicting_action_name_form')
            owners[form]=core
    aliases={};open_aliases={};seen=set();realized_aliases=set()
    for row in data['phrases']:
        if (not isinstance(row,dict) or not {'tokens','core','slots','open_vocab_only'}<=set(row)
                or set(row)-{'tokens','core','slots','open_vocab_only','realized_only'}
                or not isinstance(row['tokens'],list) or len(row['tokens'])!=2
                or any(not isinstance(t,str) or not re.fullmatch('[a-z]+(?:-[a-z]+)*',t)
                       for t in row['tokens'])
                or not isinstance(row['core'],str)
                or not re.fullmatch('[a-z]+(?:_[a-z]+)*',row['core'])
                or type(row['open_vocab_only']) is not bool
                or type(row.get('realized_only',False)) is not bool
                or not isinstance(row['slots'],dict) or set(row['slots'])-{'style'}
                or any(not isinstance(v,str) or not re.fullmatch('[a-z]+(?:-[a-z]+)*',v)
                       for v in row['slots'].values())):
            raise ValueError('invalid_action_phrase_member')
        key=tuple(row['tokens'])
        if key in seen:raise ValueError('conflicting_action_phrase')
        seen.add(key)
        if row.get('realized_only'):realized_aliases.add(key)
        (open_aliases if row['open_vocab_only'] else aliases)[key]=(row['core'],row['slots'])
    # A nominal receipt must not silently discard an existing alias's core or
    # extra slots. Those identities continue down their original shared path.
    for form,core in owners.items():
        alias=aliases.get(form,open_aliases.get(form))
        if len(form)>1 and alias is not None and (alias!=(core,{}) or form not in realized_aliases):
            raise ValueError('action_name_overlaps_lexical_alias')
    expressions={carrier:{form:(name,core) for name,core in sorted(names.items())
        for form in realizations[name]} for carrier,names in knowledge.items()}
    maintenance_forms={c:{form:(name,identities[name],held['core'])
        for name,held in maintained.items() if c in held['carriers'] for form in realizations[name]}
        for c in sorted({c for held in maintained.values() for c in held['carriers']})}
    # One compiled semantic result is shared by the NP and alias readers.
    # Compatibility tables above retain their historical pair/tuple shapes.
    nominal_realizations={c:{f:dict(name=name,core=core,slots={})
        for f,(name,core) in forms.items()} for c,forms in expressions.items()}
    from .lexical_forms import regular_forms
    for form in sorted(realized_aliases):
        core,slots=aliases.get(form,open_aliases.get(form))
        for carrier,names in knowledge.items():
            compatible=[name for name,value in names.items()
                        if value==core and nominal_roles[name]=='action']
            if not compatible:continue
            name=min(compatible,key=lambda n:(n!=core,len(n),n))
            variants={form}
            if form[-1]==name and name.isalpha():
                variants.update((*form[:-1],f[0]) for f in realizations[name]
                    if len(f)==1 and f[0] in regular_forms(name))
            for variant in variants:
                result=dict(name=name,core=core,slots=deepcopy(slots))
                old=nominal_realizations[carrier].get(variant)
                if old is not None and (old['core'],old['slots'])!=(core,slots):
                    raise ValueError('conflicting_nominal_realization')
                nominal_realizations[carrier][variant]=result
    maintained_realizations={c:{} for c in maintenance_forms}
    for carrier,forms in nominal_realizations.items():
        for form,result in forms.items():
            held=maintained.get(result['name'])
            if held is None:continue
            for c in held['carriers']:
                value={**result,'maintenance_core':held['core']}
                old=maintained_realizations[c].get(form)
                if old is not None and old!=value:raise ValueError('conflicting_maintained_realization')
                maintained_realizations[c][form]=value
    # Contextual forms are usable only after the compatible named NP closes.
    # They never enter general finite normalization or candidate admission.
    carrier_forms=data.get('carrier_forms',{})
    if not isinstance(carrier_forms,dict):raise ValueError('invalid_contextual_carrier_forms')
    for form,carrier in carrier_forms.items():
        if (not isinstance(form,str) or not re.fullmatch('[a-z]+',form)
                or not isinstance(carrier,str) or carrier not in set(lexical_carriers.values())
                or form in lexical_bases and form!=carrier
                or lexical_forms.get(form) and carrier not in lexical_forms[form]):
            raise ValueError('invalid_contextual_carrier_form')
    mentioned={form:value for names in expressions.values() for form,value in names.items()
               if nominal_roles[value[0]]=='action'}
    guard_nominal={carrier:{name:core for name,core in names.items() if nominal_roles[name]=='action'}
                   for carrier,names in knowledge.items()}
    return dict(nominal=knowledge,body=body,legacy_take=legacy_take,
                aliases=aliases,open_aliases=open_aliases,
                nominal_forms=expressions,mention_forms=mentioned,
                lexical_carriers=lexical_carriers,guard_nominal=guard_nominal,
                realized_aliases=realized_aliases,nominal_roles=nominal_roles,carrier_forms=carrier_forms,
                maintenance_forms=maintenance_forms,maintainable_names=set(maintained),
                nominal_realizations=nominal_realizations,maintained_realizations=maintained_realizations,
                nominal_name_forms=frozenset(f for forms in nominal_realizations.values() for f in forms if len(f)>1))


def action_name_tables(concepts=None, *, only=None):
    """Read by content; return independent tables from one audited source.

    Existing posture membership is composed, not copied. A named action is not
    automatically a finite verb, a body-binding license or an editable slot.
    """
    if concepts is None:concepts=load_posture_concepts()
    compiled=_action_name_tables(ACTION_NAMES_PATH.read_text(),tuple(
        (core,tuple(spec.get('nominal_forms',()))) for core,spec in sorted(concepts.items())))
    return deepcopy(compiled if only is None else {key:compiled[key] for key in only})


def load_posture_concepts():
    """Read and validate the versioned, extensible family collection.

    No mutable process-global registry or guessed new ontology. Adding a member
    changes this audited config, needs examples, and changes the runtime hash.
    """
    data = json.loads(REGISTRY_PATH.read_text())
    if data.get("schema") != "motion.posture_concepts.v1" or not isinstance(data.get("concepts"), dict):
        raise ValueError("invalid_posture_concept_registry")
    concepts, labels, forms = data["concepts"], set(), set()
    for core, spec in concepts.items():
        if (not isinstance(core, str) or not re.fullmatch(r"[a-z]+", core)
                or not isinstance(spec, dict)
                or not {'static_core','held_forms','entry_particles'}<=set(spec)
                or set(spec)-{'static_core','held_forms','entry_particles','nominal_forms','object_homograph'}
                or not isinstance(spec["static_core"], str)
                or not re.fullmatch(r"[a-z]+_[a-z_]+", spec["static_core"])
                or not isinstance(spec["held_forms"], list)
                or not spec['held_forms'] and not spec.get('nominal_forms')
                or any(not isinstance(f, str) or not re.fullmatch(r"[a-z]+", f) for f in spec["held_forms"])
                or not isinstance(spec.get('nominal_forms',[]),list)
                or any(not isinstance(f,str) or not re.fullmatch(r'[a-z]+(?:-[a-z]+)*(?: [a-z]+(?:-[a-z]+)*){0,3}',f)
                       for f in spec.get('nominal_forms',[]))
                or len(set(spec.get('nominal_forms',[])))!=len(spec.get('nominal_forms',[]))
                or type(spec.get('object_homograph',False)) is not bool
                or not isinstance(spec["entry_particles"], dict)
                or any(not isinstance(p, str) or not re.fullmatch(r"[a-z]+", p)
                       or not isinstance(v, str) or not re.fullmatch(r"[a-z]+_[a-z_]+", v)
                       for p, v in spec["entry_particles"].items())):
            raise ValueError("invalid_posture_concept_member")
        own_labels = [spec["static_core"], *spec["entry_particles"].values()]
        own_forms = spec["held_forms"]
        # Equivalent entry expressions may share one macro core; do not force
        # an ever-finer verb taxonomy merely to make registry values unique.
        if (spec["static_core"] in spec["entry_particles"].values() or labels.intersection(own_labels)
                or len(set(own_forms)) != len(own_forms) or forms.intersection(own_forms)):
            raise ValueError("conflicting_posture_concept_member")
        labels.update(own_labels)
        forms.update(own_forms)
    nominal_owners={}
    for core,spec in concepts.items():
        for form in {core,*spec['held_forms'],*spec.get('nominal_forms',[])}:
            if form in nominal_owners and nominal_owners[form]!=core:
                raise ValueError('conflicting_posture_nominal_form')
            nominal_owners[form]=core
    return concepts


def posture_np_head(tokens,surfaces,start,concepts,*,determiners=NOUN_DETERMINERS,allow_bare=False):
    """Shared posture-NP head, not closure/actor/assertion/edit authorization."""
    forms={tuple(form.split()):core for core,spec in concepts.items()
           for form in [core,*spec['held_forms'],*spec.get('nominal_forms',[])]}
    bare={tuple(form.split()):core for core,spec in concepts.items() for form in spec.get('nominal_forms',[])}
    j=start
    if j<len(tokens) and tokens[j] in determiners:j+=1
    quality=j
    descriptors=POSTURE_NP_QUALITIES
    while j<min(len(tokens),quality+2) and surfaces[j] in descriptors:j+=1
    if j>=len(tokens):return None
    for width in range(min(4,len(tokens)-j),0,-1):
        form=tuple(surfaces[j:j+width]);end=j+width-1
        if form in forms and end+1<len(tokens) and tokens[end+1] in POSTURE_NP_HEADS:
            return j,end+1,forms[form],quality
        if allow_bare and form in bare:return j,end,bare[form],quality
    return None


def validate_profile(profile, *, open_vocab, allowed_verbs, use_caption_nlp=None):
    if profile not in {LEGACY_PROFILE, MACRO_PROFILE, *ROLE_PROFILES}:
        raise ValueError("unknown_event_profile")
    if profile == MACRO_PROFILE and (not open_vocab or allowed_verbs is not None
                                     or use_caption_nlp is False):
        raise ValueError("macro_core_requires_full_caption_profile")
    if profile in ROLE_PROFILES and (not open_vocab or allowed_verbs is not None
                                    or use_caption_nlp is False):
        raise ValueError("role_bound_requires_full_caption_profile")


def normalize_posture_forms(tokens, surfaces, concepts):
    """Normalize registered surface forms, including broken fallback lemmas.

    This is lexical normalization, not proof of posture sense/assertion truth.
    Caption characters and token positions are never changed.
    """
    forms = {form: core for core, spec in concepts.items() for form in spec["held_forms"]}
    return [forms.get(surface, token) for token, surface in zip(tokens, surfaces)]


def prepare_macro_cores(candidates, tokens, surfaces, caption, *, manner_words,
                        body_subject, lemma, concepts, static_words=frozenset({"still", "motionless"})):
    """Return candidate layout and a core projection, with no public sidecar.

    Shared legacy inference still uses lexical cores while constructing Events;
    the selected macro names are serialized only after that common inference.
    The selection and carrier removal happen BEFORE contextual pruning/spans.
    """
    matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
    if len(matches) != len(tokens) or len(surfaces) != len(tokens):
        raise ValueError("macro_core_unaligned_tokens")

    def uninterrupted(lo, hi):
        return not re.search(r"[,.!?;:]", caption[matches[lo].end():matches[hi].start()])

    by_index = {c.trigger_idx: c for c in candidates}
    projections, updated, removed = {}, {}, set()
    for candidate in candidates:
        core, i = candidate.canonical_verb, candidate.trigger_idx
        if (core not in concepts or candidate.extra_slots.get("static_configuration")
                or candidate.extra_slots.get("body_part_subject")
                or body_subject(tokens, candidate.trigger_span_start)):
            continue
        lo, hi = candidate.trigger_span_start, candidate.trigger_span_end
        spec = concepts[core]
        # An executed exercise or a nominal posture modifier is not maintenance.
        if tokens[hi] in {"exercise", "exercises"}:
            continue
        # Copular past posture forms describe a configuration; perfect has/had
        # does not. This is one class-wide frame, not a crouch-only exception.
        copular_held = (surfaces[i] in spec["held_forms"] and not surfaces[i].endswith("ing")
                        and i > 0 and tokens[i - 1] in {"am", "is", "are", "was", "were"}
                        and uninterrupted(i - 1, i))
        # Family-specific entry particles share one bounded frame mechanism.
        j = hi + 1
        while (j < min(len(tokens), hi + 4) and tokens[j] in manner_words | {"back"}
               and tokens[j] not in spec["entry_particles"]):
            j += 1
        if (j < len(tokens) and tokens[j] in spec["entry_particles"] and uninterrupted(lo, j)
                and not surfaces[i].endswith("ing") and not copular_held):
            projections[i] = spec["entry_particles"][tokens[j]]
            updated[i] = replace(candidate, trigger_span_end=j)
            continue

        static = copular_held
        if (copular_held and j < len(tokens) and tokens[j] in spec["entry_particles"]
                and uninterrupted(lo, j)):
            hi = j
        # A literal person posture descriptor, not every -ing word or noun.
        if (surfaces[i] in spec["held_forms"] and i > 0 and i + 1 < len(tokens)
                and tokens[i - 1] in DETERMINERS and tokens[i + 1] in PEOPLE
                and uninterrupted(i - 1, i + 1)):
            static = True

        suffix = hi + 1
        if suffix < len(tokens) and tokens[suffix] in {"completely", "perfectly", "entirely"}:
            suffix += 1
        if suffix < len(tokens) and tokens[suffix] in static_words and uninterrupted(lo, suffix):
            static, hi = True, suffix
        elif tokens[suffix:suffix + 2] == ["in", "place"] and uninterrupted(lo, suffix + 1):
            static, hi = True, suffix + 1

        carrier = by_index.get(lo - 1)
        if (carrier and lemma(tokens[carrier.trigger_idx]) in {"remain", "stay"}
                and carrier.trigger_span_end == lo - 1
                and surfaces[i] in spec["held_forms"]
                and uninterrupted(carrier.trigger_span_start, i)
                and not body_subject(tokens, carrier.trigger_span_start)):
            static = True
            removed.add(carrier.trigger_idx)
            lo = carrier.trigger_span_start
        if static:
            projections[i] = spec["static_core"]
            updated[i] = replace(candidate, trigger_span_start=lo, trigger_span_end=hi)

    return ([updated.get(c.trigger_idx, c) for c in candidates if c.trigger_idx not in removed],
            projections)
