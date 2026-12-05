"""Small shared caption grammar facts, not action or edit authorization.

Surface forms and lemmas have different grammatical roles. These constants
never change source tokens, supply a body part, or imply an asserted action.
"""
import re

ARTICLES = frozenset({'a', 'an', 'the'})
POSSESSIVES = frozenset({'his', 'her', 'their', 'my', 'our', 'your', 'its'})
NOUN_DETERMINERS = ARTICLES | POSSESSIVES
# Existing body-assertion actor nouns, shared as lexical subject evidence only.
# Membership is not an actor graph, coreference or general assertion proof.
BODY_ACTOR_NOUNS = ('man','woman','person','boy','girl','child','dancer','character','someone')
# Existing legacy attributive decisions are a compatibility contract. Opt-in
# role/macro profiles explicitly use the complete inventory instead.
LEGACY_DETERMINERS = NOUN_DETERMINERS - {'its'}
BODY_OBJECT_PARTICLES = frozenset({'up', 'down', 'out', 'back', 'forward', 'away', 'outward'})
OBJECT_DESCRIPTORS = frozenset({'wooden','metal','plastic','cardboard','rubber','gymnastic','plyometric','distant','nearby',
    'silver','golden','red','blue','green','black','white','yellow'})
MATERIAL_DESCRIPTORS = frozenset({'wooden','metal','plastic','cardboard','rubber','foam'})
# Shared valence knowledge, not body identity, state values or edit permission.
MAINTENANCE_FRAMES = {'keep':'body_complement', 'hold':'body_complement',
    'maintain':'body_complement', 'remain':'intransitive', 'stay':'intransitive',
    'stand':'posture_location'}
# Scalar body properties use the same closed maintenance complement proof as
# participles. Membership alone never establishes a predicate or edit right.
MAINTENANCE_PROPERTIES = frozenset({'upright'})
BODY_STATE_DEGREES = frozenset({'slightly','fully','partially','completely','very','quite','almost'})
SPATIAL_REFERENCE_PREPOSITIONS = frozenset({'in','on','into','onto','at','under','over','behind',
    'beside','near','against','from','to','toward','towards'})
# Role profiles recognize complete relations before their internal operators.
# Legacy RELATION_PATTERNS is a compatibility contract and stays untouched.
COMPOUND_RELATIONS = ((('next','to'),'next_to'),)
# Temporal idioms containing a count word do not state an action count.
COUNT_ADVERB_IDIOMS = {('at','once'),('for','once'),('once','in','a','while')}
# Whole adverbials own their words before noun-like predicate and slot writers.
# This is phrase knowledge, not a global exclusion of row or spatial in.
NON_PREDICATE_ADVERBIALS = COUNT_ADVERB_IDIOMS | {('in','a','row'),('repeatedly',),
    ('over','and','over'),('again','and','again')}
# Positive quantity heads, not action-specific exclusions. A numeral followed
# by these words does not supply a simple count of the later action noun.
NON_COUNT_QUANTITY_HEADS = frozenset({'second','seconds','minute','minutes',
    'degree','degrees','meter','meters','metre','metres','hundred','thousand','million'})
# A numeral in these anatomy adjectives counts effectors, not action events.
# This grammatical evidence neither binds a body part nor supplies its side.
QUANTIFIED_BODY_ADJECTIVES = frozenset({'handed','footed','legged','armed'})
# Positive transitive selection valence. This supplies grammar evidence, not
# membership in the motion Event inventory and not a blacklist of noun heads.
NOMINAL_OBJECT_GOVERNORS = frozenset({'find','seek','locate','select','choose'})
# Reviewed bare-object valence, independent of motion/body-routing classes.
# A finite spelling alone does not distinguish 'turns juggling balls' (an
# adjunct/action) from 'holds juggling balls' (an object NP). An explicit NP
# determiner can supply additional evidence without extending this inventory.
BARE_OBJECT_VALENCE = frozenset({'hold','carry','grab','grasp','clutch','grip','wield',
    'lift','lower','raise','bring','throw','drop','put','set','place','pick',
    'touch','tap','pet','pat','rub','wipe','brush','stroke','hit','poke',
    'secure','attach','fasten','pack','store','arrange','sort','stack','prepare','push','pull'})
POSTURE_NP_HEADS = frozenset({'position','pose','posture','stance'})
ACTION_NP_HEADS = frozenset({'motion','motions','movement','movements','move','moves',
                           'exercise','exercises','sequence','sequences','routine','routines','step','steps',
                           'variation','variations'})
# Postnominal place adverbs can finish an NP without becoming its noun head,
# execution manner or motion direction. Attributive indoor/outdoor stay distinct.
LOCATIVE_ADVERBS = frozenset({'underwater','underground','indoors','outdoors','overhead'})
# Collection grammar, shared with the existing nominal-attribute recognizer.
# Singular headers avoid flattening multiple groups into one repeat_count.
COLLECTION_HEAD_FORMS = {'series':'series','set':'set','sets':'set',
                         'sequence':'sequence','sequences':'sequence'}


def explicit_cardinal(surface,values):
    """A positive explicit integer; knowing its value supplies no noun role."""
    if surface.isdigit():return int(surface) if int(surface)>0 else None
    return values.get(surface) if surface not in {'once','twice','thrice'} else None


def adverbial_spans(plan):
    """Closed reviewed phrases only; 'in a row of chairs' stays a noun PP."""
    from .extraction_roles import BOUNDARIES, RELATION_OPENERS, FRAME_ADVERBS
    from .manner_expressions import ADVERBS, quoted_source
    s=plan.surfaces
    tails=(BOUNDARIES|RELATION_OPENERS|FRAME_ADVERBS|ADVERBS|{'and','or'})-{'of'}
    result=[]
    for start in range(len(s)):
        if quoted_source(plan,start):continue
        for phrase in sorted(NON_PREDICATE_ADVERBIALS,key=lambda p:(-len(p),p)):
            end=start+len(phrase)-1
            if (tuple(s[start:end+1])!=phrase or not plan.uninterrupted(start,end)):
                continue
            if (end+1<len(s) and plan.uninterrupted(end,end+1)
                    and s[end+1] not in tails):continue
            result.append((start,end))
            break
    return result


def collection_content_start(surfaces,carrier,*,quantifiers=None):
    """Locate a determined singular collection header, not an action/scope proof."""
    if (0<=carrier and carrier+4<len(surfaces) and surfaces[carrier+1] in NOUN_DETERMINERS
            and surfaces[carrier+2] in COLLECTION_HEAD_FORMS.values()
            and surfaces[carrier+3]=='of'):
        return carrier+4
    # Opt-in negative quantity-scope proof, never default action admission.
    # The same head/of grammar can reveal a second layer outside local_text.
    if quantifiers is not None and 0<=carrier<len(surfaces):
        start=carrier+1
        if start<len(surfaces) and surfaces[start] in NOUN_DETERMINERS:start+=1
        if (start+2<len(surfaces) and surfaces[start] in quantifiers
                and surfaces[start+1] in COLLECTION_HEAD_FORMS and surfaces[start+2]=='of'):
            return start+3
    return None


# Reviewed lexical NOUN USES in named grammatical domains, not non-verb words.
# Tool senses: LU:R04/NU:D05/LU:C04; compound referents: LU:R02 and the registered
# rock-face review. No inference from WordNet noun existence or verb2parts.
# New members require sense/context review and counterexamples before freezing.
ENTITY_NP_USES = {
    ('exercise','ball'): frozenset({'object','instrument','reference'}),
    ('plant',): frozenset({'object','reference'}),
    ('leash',): frozenset({'object','instrument'}),
    ('block',): frozenset({'object','instrument','reference'}),
    ('hammer',): frozenset({'object','instrument'}),
    ('brush',): frozenset({'object','instrument'}),
    ('drum',): frozenset({'object','instrument','reference'}),
    ('drum','kit'): frozenset({'object','instrument','reference'}),
    ('rock',): frozenset({'object','instrument','reference'}),
    ('rock','face'): frozenset({'reference','path'}),
}
# Positive path valence is independent of body routing and Event admission.
ENTITY_PATH_GOVERNORS = frozenset({'walk','run','jog','crawl','climb','ascend','descend','cross','traverse'})


def nominal_corridor(caption,matches,start,end,*,descriptive_modifiers=None):
    """One bounded nominal link, strict unless a known head owns modifiers.

    The optional inclusive modifier range is supplied only after positive
    carrier/name recognition. It licenses one internal comma, not a clause,
    an adjacent head/carrier comma, or punctuation in an unknown fallback.
    """
    if not caption or not 0<=start<=end<len(matches):return False
    commas=0
    for i in range(start,end):
        gap=caption[matches[i].end():matches[i+1].start()]
        if re.search(r'[.!?;:]',gap):return False
        if ',' in gap:
            if descriptive_modifiers is None:return False
            first,last=descriptive_modifiers
            if not first<=i<last:return False
            commas+=gap.count(',')
    return commas<=1


def _object_wrappers():
    from .extraction_roles import NOMINAL_SCOPE_GUARDS
    from .predicate_structure import ACTION_NOUN_CARRIERS
    return ACTION_NOUN_CARRIERS|NOMINAL_SCOPE_GUARDS|{'use','start','begin','end','finish','continue','go','come','fall'}


def _material_name_head(plan,start,first,head,tails,named_forms):
    """Material description + exact complete name proves a bounded artifact.

    Shared by spatial and lexical object readers. Name identity without the
    material/argument/closure proof supplies no object or predicate permission.
    """
    s=plan.surfaces
    if not set(s[first:head])&MATERIAL_DESCRIPTORS:return None
    for width in range(min(4,len(s)-head),0,-1):
        end=head+width-1
        if (tuple(s[head:end+1]) in named_forms and plan.uninterrupted(start,end)
                and (end+1==len(s) or not plan.uninterrupted(end,end+1) or s[end+1] in tails)):
            return end
    return None


def _named_object_head(plan,start,first,tails,named_forms,action_names,*,domain='object'):
    """Known nominal modifier + independent closed head, shared by NP readers.

    The caller supplies an actual determined argument/reference context. A
    complete action name, body/posture head or open unknown tail is not an
    artifact proof. Neither the action's name nor its adjectives fill slots.
    """
    from .extraction_roles import NOMINAL_SCOPE_GUARDS
    from .lexical_forms import NON_PREDICATE_SURFACES
    from .manner_expressions import quoted_source
    p,t,s=plan.parser,plan.tokens,plan.surfaces
    tails=tails|{'that','which','where'}
    excluded=(tails|NOUN_DETERMINERS|POSTURE_NP_HEADS|ACTION_NP_HEADS|p.SIDE_WORDS|
              p.PEOPLE_WORDS|p.AUX_WORDS|set(p.BODY_PART_CANONICAL)|NOMINAL_SCOPE_GUARDS|
              NON_PREDICATE_SURFACES|LOCATIVE_ADVERBS)
    def member(marker,first):
        if first>=len(s) or quoted_source(plan,marker):return None
        noun=nominal_descriptor_end(s,first)
        width=next((w for w in range(min(4,len(s)-noun),0,-1)
                    if tuple(s[noun:noun+w]) in named_forms
                    or w==1 and s[noun] in ACTION_NP_HEADS),None)
        if width is None:return None
        head=noun+width
        noun_use=(head<len(s) and domain in ENTITY_NP_USES.get((plan.lemma(t[head]),),()))
        material=bool(set(s[first:noun])&MATERIAL_DESCRIPTORS)
        if (head>=len(s) or s[head] in excluded
                or plan.lemma(t[head]) in action_names and not (noun_use or material)
                or s[head].endswith(('ing','ed'))
                or not re.fullmatch('[a-z]+(?:-[a-z]+)*',s[head])
                or nominal_descriptor_end(s,head)>head
                or not nominal_corridor(plan.caption,plan.matches,marker,head)):
            return None
        if any(c.trigger_span_start<marker or c.trigger_span_end>head for c in plan.candidates
               if first<=c.trigger_idx<=head):return None
        # A competing head predicate is not positive ordinary-entity evidence
        # (e.g. a kick spin). Abstain; dedicated noun-sense readers can still
        # certify their reviewed senses in the appropriate grammatical domain.
        if any(c.trigger_idx==head for c in plan.candidates) and not (noun_use or material):return None
        if (head+1<len(s) and nominal_corridor(plan.caption,plan.matches,head,head+1)
                and s[head+1] not in tails):return None
        return head
    head=member(start,first)
    # Coordination shares a noun use only with another positively certified
    # determined member. Actual predicates and action NPs remain outside.
    while head is not None and s[head+1:head+2] in (['and'],['or']) and head+2<len(s):
        marker=head+2
        if not (s[marker] in NOUN_DETERMINERS
                or explicit_cardinal(s[marker],p.NUMBER_WORD_TO_INT) is not None):break
        content=marker+1
        if (s[marker] in NOUN_DETERMINERS and content<len(s)
                and explicit_cardinal(s[content],p.NUMBER_WORD_TO_INT) is not None):content+=1
        following=member(marker,content)
        if following is None or not nominal_corridor(plan.caption,plan.matches,start,following):break
        head=following
    return head


def object_pps(plan):
    """Closed object NPs; not 'everything after a preposition'.

    The same range governs candidate lifetime and the spatial target writer.
    Determiners and nominal plural complements are positive grammatical facts.
    Bare infinitives, reviewed action names and unknown compound tails abstain.
    """
    from .extraction_roles import BOUNDARIES, RELATION_OPENERS, LOCOMOTION, action_nominal_knowledge
    s=plan.surfaces;by_head={c.trigger_idx:c for c in plan.candidates}
    old_preps=SPATIAL_REFERENCE_PREPOSITIONS
    preps=old_preps|{'with','by','between','among','of'}
    new_spatial={'on','under','over','behind','beside','near','by','between','among'}
    # These are positive action-name/posture inventories already used by core
    # admission, not object-word exclusions or verb/body-part priors.
    knowledge=action_nominal_knowledge(plan.parser,plan.concepts)
    action_names=LOCOMOTION|{v for names in knowledge.values() for pair in names.items() for v in pair}
    from .action_concepts import action_name_tables
    named_forms=action_name_tables(plan.concepts,only=('mention_forms',))['mention_forms']
    protected={f['head'] for f in plan.nominal_frames.values() if f['kind']=='action'}
    result={}
    for i,word in enumerate(s):
        if word not in preps:continue
        j=i+1
        determined=j<len(s) and s[j] in NOUN_DETERMINERS
        if determined:j+=1
        quantified=(j<len(s) and explicit_cardinal(s[j],plan.parser.NUMBER_WORD_TO_INT) is not None)
        if quantified:j+=1
        first=j
        if determined or quantified:
            head=_named_object_head(plan,i,first,BOUNDARIES|RELATION_OPENERS|preps|{'and','or'},
                                    named_forms,action_names,
                                    domain='instrument' if word=='with' else 'reference')
            if head is not None and not protected.intersection(range(first,head+1)):
                result[i]=(None,head)
                continue
        while j<len(s) and (s[j] in OBJECT_DESCRIPTORS|MATERIAL_DESCRIPTORS or len(s[j])>4 and s[j].endswith('ed')):j+=1
        described=j>first
        # A material description can select an artifact whose complete name
        # also names a posture (a foam head stand). Reserve the full reviewed
        # expression before its internal body word/stand candidate is read.
        if described and set(s[first:j])&MATERIAL_DESCRIPTORS:
            from .action_concepts import action_name_tables
            forms=action_name_tables(plan.concepts,only=('mention_forms',))['mention_forms']
            end=_material_name_head(plan,i,first,j,BOUNDARIES|RELATION_OPENERS|preps|{'and','or'},forms)
            if end is not None:
                result[i]=(end,end)
                continue
        if (j>=len(s) or not plan.uninterrupted(i,j)
                or plan.tokens[j] in plan.parser.BODY_PART_CANONICAL
                or s[j] in BOUNDARIES|RELATION_OPENERS|NOUN_DETERMINERS|{'and','or','still'}):continue
        prior_described=described and word in old_preps
        if not prior_described:
            # Spatial plural complements (or an of-complement) establish noun
            # use; an arbitrary suffix elsewhere does not. Do not erase a
            # licensed nominal action or a posture/source/result expression.
            # An of-complement inherits noun evidence only from an already
            # classified head, not from a quantity/carrier ('couple of jabs').
            nominal_parent=word=='of' and any(head==i-1 for _,head in result.values())
            # Source/goal/instrument PPs also realize unclassified actions:
            # goes into a spin, begins with a stretch, ends with a roll.
            # Do not close that semantic gap with a noun-specific blacklist.
            if word not in new_spatial and not nominal_parent:continue
            plural=(word in {'between','among'} or nominal_parent) and s[j].endswith('s') and s[j]!=plan.tokens[j]
            # Spatial plural collection + explicit of-complement is a noun
            # use even when its head also names an exercise (rows of chairs).
            collection=(word in {'between','among'} and plural and (determined or quantified)
                        and s[j+1:j+2]==['of'])
            if (not (determined or quantified or described or plural)
                    or j in protected or plan.tokens[j] in plan.parser.SIDE_WORDS
                    or plan.tokens[j] in action_names and not collection
                    or s[j].endswith(('ing','ed'))
                    or any(t not in OBJECT_DESCRIPTORS for t in s[first:j])):continue
        candidate=by_head.get(j)
        if candidate and (candidate.trigger_span_start<i or candidate.trigger_span_end>j):continue
        if j+1<len(s) and plan.uninterrupted(j,j+1) and s[j+1] not in BOUNDARIES|RELATION_OPENERS|preps|{'and','or'}:
            # Another finite core may follow the completed NP, but an object
            # determiner or arbitrary compound tail does not establish closure.
            if not prior_described or j+1 not in by_head:continue
        # A classified head does not prove the end of a full NP (of/body/etc.
        # complements may follow). Preserve old complete target expressions;
        # only the pre-existing described-head grammar certifies a new bound.
        result[i]=(j if prior_described else None,j)
    result.update(_direct_object_nps(plan,result,action_names))
    result.update(nominal_object_spans(plan))
    for opener,receipt in entity_object_spans(plan).items():
        result.setdefault(opener,receipt)  # Never weaken an existing target bound.
    return result


def entity_object_spans(plan):
    """Known noun sense + closed NP grammar before candidate layout.

    A complete compound licenses all its members through object_nps. It does
    not assert an actor posture, create an entity graph, or authorize editing.
    """
    from .extraction_roles import BOUNDARIES,RELATION_OPENERS,nominal_realization
    from .lexical_forms import canonical_lemma
    from .manner_expressions import quoted_source
    p,t,s=plan.parser,plan.tokens,plan.surfaces
    spatial={'in','on','at','under','over','behind','beside','near','against','from','to',
             'into','onto','toward','towards','by','between','among','around'}
    tails=(BOUNDARIES|RELATION_OPENERS|spatial|p.MANNER_WORDS|plan.frame_adverbs()|{'and','or'})-{'of'}
    protected={j for f in plan.nominal_frames.values() if f['kind']=='action'
               for j in range(f['carrier'],f['end']+1)}
    candidates={c.trigger_idx:c for c in plan.candidates}

    def noun_head(start,domain):
        if (start>=len(t) or quoted_source(plan,start) or not (t[start] in NOUN_DETERMINERS
                or explicit_cardinal(s[start],p.NUMBER_WORD_TO_INT) is not None)):return None
        j=nominal_descriptor_end(s,start+1,extra=p.SIDE_WORDS)
        for phrase,domains in ENTITY_NP_USES.items():
            if domain not in domains:continue
            end=j+len(phrase)-1
            plural=phrase[-1]+('es' if phrase[-1].endswith(('s','x','z','ch','sh')) else 's')
            if (end>=len(s) or tuple(s[j:end])!=phrase[:-1] or s[end] not in {phrase[-1],plural}
                    or not nominal_corridor(plan.caption,plan.matches,start,end)
                    or protected.intersection(range(start,end+1))):continue
            if any(c.trigger_span_start<start or c.trigger_span_end>end for c in plan.candidates
                   if start<=c.trigger_idx<=end):continue
            if (end+1<len(t) and nominal_corridor(plan.caption,plan.matches,end,end+1)
                    and s[end+1] not in tails):continue
            return end
        return None

    result={}
    for i,raw in enumerate(s):
        if quoted_source(plan,i):continue
        if raw in spatial or instrumental_marker(t[i],raw):
            domain='reference' if raw in spatial else 'instrument'
            head=noun_head(i+1,domain)
            if head is not None:result[i]=(None,head)
        core=canonical_lemma(t[i],p);c=candidates.get(i)
        selected_object=c is not None and core in BARE_OBJECT_VALENCE
        path=c is not None and core in ENTITY_PATH_GOVERNORS
        # Finite use may be absent from the Event list, but not from grammar.
        if not (selected_object or path or core=='use'):continue
        if not nominal_realization(t,s,plan.caption,plan.matches,p,i,plan.frame_adverbs()):continue
        start=c.trigger_span_end+1 if c is not None else i+1
        domain='instrument' if core=='use' else 'object'
        head=noun_head(start,domain) if selected_object or core=='use' else None
        if head is None and path:
            if start<len(s) and s[start] in {'up','down','across','over'}:start+=1
            head=noun_head(start,'path')
        if head is not None and nominal_corridor(plan.caption,plan.matches,i,head):result[i]=(None,head)
    return result


def _bare_object_spans(plan):
    """Bounded compound objects and grammatical, possibly unselected governors.

    Reuse the existing receipt shape. Its key is the actual grammatical opener;
    its head closes the certified nominal prefix, not an invented object graph.
    """
    from .extraction_roles import (BOUNDARIES,RELATION_OPENERS,
        LOCOMOTION,action_nominal_knowledge,nominal_realization)
    from .lexical_forms import regular_forms,NON_PREDICATE_SURFACES
    from .manner_expressions import quoted_source
    p,s,t=plan.parser,plan.surfaces,plan.tokens
    knowledge=action_nominal_knowledge(p,plan.concepts)
    names=LOCOMOTION|{v for row in knowledge.values() for pair in row.items() for v in pair}
    protected={f['head'] for f in plan.nominal_frames.values() if not modifier_only_nominal(f)}
    stop=(BOUNDARIES|RELATION_OPENERS|NOUN_DETERMINERS|p.SIDE_WORDS|p.AUX_WORDS|p.PEOPLE_WORDS|
          p.MANNER_WORDS|plan.frame_adverbs()|NON_PREDICATE_SURFACES|{'and','or','still','he','she','they'})
    tail=BOUNDARIES|RELATION_OPENERS|p.MANNER_WORDS|plan.frame_adverbs()|{'and','or','between','among'}
    candidates={c.trigger_idx:c for c in plan.candidates}
    governor_forms={form:core for core in NOMINAL_OBJECT_GOVERNORS for form in regular_forms(core)}
    wrappers=_object_wrappers()
    result={}
    for i,raw in enumerate(s):
        if quoted_source(plan,i):continue
        core=governor_forms.get(raw)
        selector=core in NOMINAL_OBJECT_GOVERNORS
        c=candidates.get(i)
        if not selector and (c is None or c.canonical_verb in wrappers
                             or MAINTENANCE_FRAMES.get(c.canonical_verb)=='intransitive'):
            continue
        infinitive=selector and raw==core and i>0 and s[i-1]=='to' and plan.uninterrupted(i-1,i)
        realized=nominal_realization(t,s,plan.caption,plan.matches,p,i,plan.frame_adverbs())
        if not infinitive and not realized:continue
        j=(c.trigger_span_end+1 if c is not None else i+1)
        nominal=j<len(s) and s[j] in NOUN_DETERMINERS
        if nominal:j+=1
        if j<len(s) and (s[j].isdigit() or s[j] in p.COUNT_WORDS):j+=1;nominal=True
        while j<len(s) and s[j] in OBJECT_DESCRIPTORS:j+=1
        modifier=j
        ing=(j<len(s) and len(s[j])>4 and s[j].endswith('ing')
             and s[j] not in p.NON_ACTION_ING_PRONOUNS)
        if ing:
            j+=1
            while j<len(s) and s[j] in OBJECT_DESCRIPTORS:j+=1
        # Keep doing/running may be progressive action continuation, not an
        # undetermined object. The existing transfer/contact class supplies
        # stronger object valence; do not infer it from any surviving core.
        if not selector:
            if not ing:continue
            if not nominal and c.canonical_verb not in BARE_OBJECT_VALENCE:continue
        if (j>=len(s) or not plan.uninterrupted(i,j) or j in protected
                or t[j] in p.BODY_PART_CANONICAL or s[j] in stop|POSTURE_NP_HEADS|ACTION_NP_HEADS
                or plan.lemma(t[j]) in names):continue
        plural=len(s[j])>3 and s[j].endswith('s') and not s[j].endswith(('ss','us','is'))
        if not (plural or selector and nominal):continue
        if not selector and any(s[k] in p.PEOPLE_WORDS or t[k] in p.BODY_PART_CANONICAL
                                for k in range(modifier,j+1)):continue
        from .action_concepts import action_name_tables
        tables=action_name_tables(plan.concepts,only=('aliases','open_aliases'))
        pairs=set(tables['aliases'])|set(tables['open_aliases'])
        if any(tuple(t[k:k+2]) in pairs or tuple(s[k:k+2]) in pairs for k in range(modifier,j)):
            continue
        if j+1<len(s) and plan.uninterrupted(j,j+1) and s[j+1] not in tail:continue
        result[i]=(None,j)
    return result



def object_np_reader(plan):
    """Complete determined objects own modifiers, before action/body binding.

    Keep the established bare-plural frames, but do not make the determiner's
    immediate neighbor decide an entire NP. One bounded head/reference reader
    serves prefix participles, reduced relatives and verb-shaped noun heads.
    Receipts retain their existing (target_end, member_end) representation.
    """
    from .extraction_roles import (BOUNDARIES,RELATION_OPENERS,NOMINAL_MODIFIERS,
        MOTION_QUALITIES,DIRECTIONS,LOCOMOTION,action_nominal_knowledge,nominal_realization)
    from .lexical_forms import canonical_lemma,NON_PREDICATE_SURFACES,COLOR_SURFACES,vocabulary
    from .manner_expressions import quoted_source
    p,t,s=plan.parser,plan.tokens,plan.surfaces
    bases,_=vocabulary()
    candidates={c.trigger_idx:c for c in plan.candidates}
    protected={j for f in plan.nominal_frames.values() if not modifier_only_nominal(f)
               for j in range(f['carrier']+1,f['end']+1)}
    knowledge=action_nominal_knowledge(p,plan.concepts)
    names=LOCOMOTION|{v for row in knowledge.values() for pair in row.items() for v in pair}
    from .action_concepts import action_name_tables
    tables=action_name_tables(plan.concepts,only=('nominal_name_forms','mention_forms'))
    named_forms=tables['nominal_name_forms'];action_forms=tables['mention_forms']
    physical=OBJECT_DESCRIPTORS|MATERIAL_DESCRIPTORS|COLOR_SURFACES|{'long','short','thick','thin'}
    descriptors=physical|NOMINAL_MODIFIERS|nominal_qualities()
    tails=BOUNDARIES|RELATION_OPENERS|SPATIAL_REFERENCE_PREPOSITIONS|set(DIRECTIONS)|p.MANNER_WORDS|plan.frame_adverbs()|{
        'and','or','that','which','around','between','among'}
    stops=(tails|NOUN_DETERMINERS|p.SIDE_WORDS|p.AUX_WORDS|p.PEOPLE_WORDS|
           set(p.BODY_PART_CANONICAL)|POSTURE_NP_HEADS|ACTION_NP_HEADS|NON_PREDICATE_SURFACES)

    def closed(end):
        return (end+1==len(s) or not plan.uninterrupted(end,end+1) or s[end+1] in tails)

    def participle(i):
        return (i<len(s) and len(s[i])>4 and s[i].endswith(('ed','ing'))
                and s[i] not in NON_PREDICATE_SURFACES|bases)

    def nominal(start,*,relative=True,ed_head=False,bare=False,domain='object',selected=False):
        if start>=len(s):return None
        determined=s[start] in NOUN_DETERMINERS or explicit_cardinal(s[start],p.NUMBER_WORD_TO_INT) is not None
        if not determined and not bare:return None
        first=start+1 if determined else start
        if determined and first<len(s) and explicit_cardinal(s[first],p.NUMBER_WORD_TO_INT) is not None:first+=1
        if determined:
            head=_named_object_head(plan,start,first,tails,action_forms,names,domain=domain)
            if head is not None and not protected.intersection(range(start,head+1)):
                return head,head,True,False,True
        prefixes=[(first,False,False)];j=first;has_participle=False;named_prefix=False
        while j<min(len(s),first+4):
            width=next((w for w in range(min(4,len(s)-j),1,-1)
                        if tuple(s[j:j+w]) in named_forms),None)
            if width is None:
                # A body-qualified activity still needs a separate entity head:
                # neck stretch diagram is an object; neck stretch alone is not.
                for name in range(j+1,min(len(s),j+4)):
                    prefix=nominal_prefix(t,s,j,name-1,p)
                    if prefix is None or not prefix[1]:continue
                    size=next((w for w in range(min(4,len(s)-name),0,-1)
                               if tuple(s[name:name+w]) in action_forms),None)
                    if size is not None:width=name-j+size;break
            if width is not None:named_prefix=True;j+=width
            elif s[j] in descriptors:j+=1
            elif s[j] in plan.frame_adverbs()|p.MANNER_WORDS|set(DIRECTIONS) and participle(j+1):j+=1
            elif participle(j):has_participle=True;j+=1
            else:break
            prefixes.append((j,has_participle,named_prefix))
        # Backtracking distinguishes an ed noun head from an ed modifier that
        # actually has a following head; a suffix alone never closes the NP.
        for noun,modified,named in reversed(prefixes):
            for width in (1,2):
                head=noun+width-1
                if (head>=len(s) or not plan.uninterrupted(start,head)
                        or protected.intersection(range(start,head+1))):continue
                words=s[noun:head+1]
                # Adjacency/determiners do not prove a compound ending in a
                # finite candidate. An independently known entity head (yoga
                # blocks) may do so; an unknown brush walks compound may not.
                finite=candidates.get(head)
                entity_head=domain in ENTITY_NP_USES.get((plan.lemma(t[head]),),())
                if (width>1 and finite is not None
                        and s[head].endswith('s') and s[head]!=plan.lemma(t[head])
                        and not participle(head)
                        and not entity_head):continue
                entity=domain in ENTITY_NP_USES.get(tuple(words),()) or domain in ENTITY_NP_USES.get(tuple(plan.lemma(t[k]) for k in range(noun,head+1)),())
                # Positive transitive selection can license an unstemmed bare
                # plural; shared token normalization is not noun-number proof.
                plural=(len(s[head])>3 and s[head].endswith('s')
                        and not s[head].endswith(('ss','us','is')))
                if not determined and not (set(s[first:noun])&physical
                        or s[head].endswith('s') and s[head]!=t[head]
                        or selected and plural):continue
                if any(w in stops or (plan.lemma(t[k]) in names and not entity
                                      and not (selected and k==head))
                       or not re.fullmatch('[a-z]+(?:-[a-z]+)*',w)
                       or participle(k) and not (ed_head and k==head and w.endswith('ed'))
                       for k,w in enumerate(words,noun)):continue
                end=head;attachment=False
                # A certified noun head may own a closed of-complement. The
                # same recursive reader keeps count/group nouns and their
                # members together, without creating another object graph.
                if (s[head+1:head+2]==['of'] and plan.uninterrupted(head,head+1)):
                    content=nominal(head+2,relative=False,bare=True,domain='reference')
                    if content is None:continue
                    end=content[1];attachment=True
                next_i=end+1
                if relative and next_i<len(s) and s[next_i].endswith('ed') and participle(next_i):
                    at=candidates.get(next_i)
                    if at is not None and (at.canonical_verb!=plan.lemma(t[next_i])
                            or at.trigger_span_start<next_i or at.trigger_span_end>next_i):continue
                    relation=body_reference_at(plan,next_i+1)
                    if relation is None and s[next_i+1:next_i+2] in (['around'],['with']):
                        relation=(1,s[next_i+1])
                    if relation is None:
                        if not (next_i+1==len(s) or not plan.uninterrupted(next_i,next_i+1)
                                or s[next_i+1] in BOUNDARIES|{'and','or','that','which'}):continue
                        end=next_i
                    else:
                        ref=next_i+1+relation[0]
                        body=plan.body_np(ref,len(t)-1)
                        ref_end=body[0][0] if len(body)==1 and closed(body[0][0]) else None
                        if ref_end is None:
                            receipt=nominal(ref,relative=False,bare=True,domain='reference')
                            if receipt is None:continue
                            ref_end=receipt[1]
                        if s[next_i+1]=='by' and any(w in p.PEOPLE_WORDS|{'another','he','she','they'}
                                                               for w in s[ref:ref_end+1]):continue
                        end=ref_end
                    if not plan.uninterrupted(start,end):continue
                    attachment=True
                if not closed(end):continue
                return head,end,modified or named,attachment,named
        return None

    return nominal


def nominal_object_spans(plan):
    """Project the common closed-NP reader before action/body binding."""
    from .extraction_roles import nominal_realization
    from .lexical_forms import canonical_lemma,COLOR_SURFACES
    from .manner_expressions import quoted_source
    p,t,s=plan.parser,plan.tokens,plan.surfaces
    candidates={c.trigger_idx:c for c in plan.candidates}
    physical=OBJECT_DESCRIPTORS|MATERIAL_DESCRIPTORS|COLOR_SURFACES|{'long','short','thick','thin'}
    result=_bare_object_spans(plan)
    nominal=object_np_reader(plan)

    wrappers=_object_wrappers()
    for i,raw in enumerate(s):
        if quoted_source(plan,i):continue
        core=canonical_lemma(t[i],p);c=candidates.get(i)
        tool=core=='use' and raw!='using'
        selector=core in NOMINAL_OBJECT_GOVERNORS
        adjunct=instrumental_marker(t[i],raw)
        if not (adjunct or tool or selector or c is not None
                and c.canonical_verb not in wrappers
                and MAINTENANCE_FRAMES.get(c.canonical_verb)!='intransitive'):continue
        if not adjunct and not nominal_realization(t,s,plan.caption,plan.matches,p,i,plan.frame_adverbs()):continue
        start=c.trigger_span_end+1 if c is not None and not adjunct else i+1
        if start>=len(s) or not plan.uninterrupted(i,start):continue
        selected_transitive=(c is not None and c.canonical_verb in BARE_OBJECT_VALENCE and c.canonical_verb not in MAINTENANCE_FRAMES)
        receipt=nominal(start,ed_head=tool or selector,bare=adjunct or selected_transitive,
                        domain='instrument' if tool or adjunct else 'object',selected=selected_transitive)
        if receipt is None:continue
        head,end,modified,attachment,named=receipt
        action_head=candidates.get(head)
        entity_description=bool(set(s[start:head])&(MATERIAL_DESCRIPTORS|COLOR_SURFACES))
        if (action_head is not None and action_head.canonical_verb==s[head]
                and action_head.trigger_span_start==action_head.trigger_span_end==head
                and not entity_description and (c is None or c.canonical_verb not in BARE_OBJECT_VALENCE
                                               or c.canonical_verb in MAINTENANCE_FRAMES)):
            continue  # An existing action head is not an unknown artifact.
        posture_forms=p.POSTURE_PARTICIPLE_FORMS|{w for spec in plan.concepts.values() for w in spec['held_forms']}
        if (c is not None and c.canonical_verb in MAINTENANCE_FRAMES
                and set(s[start:head])&posture_forms
                and not named and not set(s[start:head])&(MATERIAL_DESCRIPTORS|COLOR_SURFACES)):
            continue  # A held posture/activity is not proved to be an artifact.
        # Existing entity/argument readers retain ordinary bare complements.
        # The new proof covers complete modifiers/relations, not every unknown
        # noun after hold/with (which may instead name a maintained activity).
        descriptive_plural=(adjunct and set(s[start:head])&physical and s[head].endswith('s') and s[head]!=t[head])
        if not (modified or attachment or descriptive_plural or selected_transitive or (tool or selector) and s[head].endswith('ed')):continue
        result[i]=(None,end)
        for peer in plan.candidates:
            plan.blocked[peer.trigger_idx].update(range(start,end+1))
    return result


def nominal_qualities():
    """One reviewed quality class for NP scope and activity projection."""
    from .extraction_roles import MOTION_QUALITIES,BODY_NP_QUALITIES
    from .manner_expressions import QUALITIES
    return MOTION_QUALITIES|BODY_NP_QUALITIES|QUALITIES


def nominal_prefix(tokens,surfaces,start,end,parser,*,extra=()):
    """Classify a bounded prefix; the caller must still certify its head.

    Registered participial forms prove syntax, not a new manner/type value.
    Anatomy is explicit source evidence, not a binding or body-prior license.
    """
    from .lexical_forms import resolve
    from .manner_expressions import DEGREES
    qualities=nominal_qualities();qs=[];bodies=[]
    grammar=NOUN_DETERMINERS|parser.COUNT_WORDS|DEGREES|{'left','right','both','upper','lower','top','bottom'}|set(extra)
    for i in range(start,end+1):
        raw=surfaces[i]
        if raw in qualities:qs.append(i)
        elif tokens[i] in parser.BODY_PART_CANONICAL:bodies.append(i)
        elif raw in grammar or raw.isdigit():continue
        elif (len(raw)>4 and raw.endswith('ed') and
                resolve(raw,tokens[i],parser._IRREGULAR_VERB_FORMS)['status']=='resolved'):continue
        else:return None
    return qs,bodies


def nominal_descriptor_end(surfaces,start,*,extra=()):
    """A bounded descriptive prefix; the caller must still prove a noun head.

    Motion qualities are descriptions here, not ordinary-object semantics.
    An ed ending becomes a modifier only when a licensed closed head follows.
    """
    from .extraction_roles import NOMINAL_MODIFIERS
    descriptors=OBJECT_DESCRIPTORS|MATERIAL_DESCRIPTORS|NOMINAL_MODIFIERS|nominal_qualities()|set(extra)
    j=start
    while j<min(len(surfaces),start+3) and (surfaces[j] in descriptors
            or len(surfaces[j])>4 and surfaces[j].endswith('ed')):j+=1
    return j


def nominal_tail_closed(surfaces,caption,matches,end,tails):
    """A complete head followed by a boundary or a closed place adverbial.

    No permission from an unknown suffix. A following noun still prevents
    closure, including after a locative (kick underwater camera equipment).
    The adverb remains outside the trigger/name expression.
    """
    j=end+1
    if j>=len(surfaces) or not nominal_corridor(caption,matches,end,j):return True
    if surfaces[j] in tails:return True
    # A recognized adverbial can close an action NP without supplying an
    # exact count. Consume the complete expression; a following unknown noun
    # still prevents closure. This is syntax, not manner/edit authorization.
    for phrase in NON_PREDICATE_ADVERBIALS:
        stop=j+len(phrase)
        if (tuple(surfaces[j:stop])==phrase
                and nominal_corridor(caption,matches,end,stop-1)):
            return (stop==len(surfaces) or not nominal_corridor(caption,matches,stop-1,stop)
                    or surfaces[stop] in tails)
    if surfaces[j] not in LOCATIVE_ADVERBS:return False
    return (j+1==len(surfaces) or not nominal_corridor(caption,matches,j,j+1)
            or surfaces[j+1] in tails)


def nominal_coordination_continues(surfaces,end,quantifiers=()):
    """An unmodeled determined/quantified NP is not a completed complement."""
    return (surfaces[end+1:end+2] in (['and'],['or']) and end+2<len(surfaces)
            and (surfaces[end+2] in NOUN_DETERMINERS|set(quantifiers) or surfaces[end+2].isdigit()))


def body_reference_at(plan,index,*,legacy=False):
    """Use existing relation patterns before consuming their internal words."""
    from .extraction_roles import CONFIG_RELATIONS
    if legacy:
        return (1,plan.tokens[index]) if index<len(plan.tokens) and plan.tokens[index] in CONFIG_RELATIONS else None
    patterns=[(('in','front','of'),'in_front_of'),*COMPOUND_RELATIONS,*plan.parser.RELATION_PATTERNS,
              *(( (word,),word) for word in CONFIG_RELATIONS|SPATIAL_REFERENCE_PREPOSITIONS)]
    for words,name in sorted(patterns,key=lambda p:-len(p[0])):
        if tuple(plan.tokens[index:index+len(words)])==words:return len(words),name
    return None


def body_complement_end(plan,start,head,predicate,*,legacy=False):
    """Close one body complement before assigning its owner or motion role.

    Shared reference grammar for direct maintenance and accompanying states.
    Legacy mode retains the earlier maintenance boundary/permission contract.
    A preposition requires an independently bounded body/object reference; no
    arbitrary scan through an infinitive, actor, unknown noun tail or clause.
    """
    from .extraction_roles import BOUNDARIES,CONFIG_RELATIONS,DIRECTIONS
    t,s=plan.tokens,plan.surfaces
    end=max(head,predicate)
    if s[end+1:end+2] in (['together'],['apart']):end+=1
    if not legacy and end+1<len(t) and t[end+1] in set(DIRECTIONS)|{'out','outward','outwards'}:
        end+=1
    prep=end+1
    relation=body_reference_at(plan,prep,legacy=legacy)
    if relation is not None:
        ref=prep+relation[0]
        receipt=plan.object_nps.get(prep)
        if receipt is not None:
            end=receipt[1]
        else:
            items=plan.body_np(ref,len(t)-1)
            if len(items)==1:
                end=items[0][0]
            elif not legacy:
                j=ref+(ref<len(t) and t[ref] in NOUN_DETERMINERS)
                if j>=len(t) or s[j] not in {'side','sides'}:return None
                end=j
            else:return None
        if not legacy and t[prep]=='by' and any(w in plan.parser.PEOPLE_WORDS|{'he','she','they','another'}
                                                for w in t[ref:end+1]):return None
    if not plan.uninterrupted(start,end):return None
    if end+1<len(t) and not re.search(r'[.!?;,:]',plan.caption[
            plan.matches[end].end():plan.matches[end+1].start()]):
        next_word=t[end+1]
        if next_word not in BOUNDARIES|{'and','or'}|({ 'with'} if not legacy else set()):return None
        if not legacy and next_word in {'and','or'}:
            following=end+2
            actual=any(c.trigger_span_start==following and (s[following].endswith('s')
                       or s[following] in plan.parser._IRREGULAR_VERB_FORMS) for c in plan.candidates)
            if (following>=len(t) or not (plan.body_np(following,len(t)-1)
                    or t[following] in BOUNDARIES or actual)):return None
    return end


def modifier_only_nominal(receipt):
    """Grammar proof alone must not preempt a semantic head/object reader."""
    return receipt['kind']=='unlicensed_nominal' and bool(receipt.get('modifier_span'))


def adjectival_nominal_span(tokens,surfaces,caption,matches,frame,parser,tails,forms=()):
    """Determined NP syntax, independently of action identity/assertion.

    Existing descriptive forms plus at most two nominal head components.
    Return only a modifier range; never admit or name an action. A known
    semantic receipt takes precedence over this unlicensed syntax fallback.
    """
    first=frame+1
    if first>=len(surfaces):return None
    determined=surfaces[first] in NOUN_DETERMINERS
    if determined:first+=1
    if first<len(surfaces) and (surfaces[first] in parser.COUNT_WORDS or surfaces[first].isdigit()):first+=1
    head=nominal_descriptor_end(surfaces,first)
    if head==first:return None
    from .extraction_roles import NOMINAL_SCOPE_GUARDS
    stops=(tails|LOCATIVE_ADVERBS|NOUN_DETERMINERS|parser.PEOPLE_WORDS|parser.AUX_WORDS|
           set(parser.BODY_PART_CANONICAL)|NOMINAL_SCOPE_GUARDS)
    end=head-1
    for unit in range(2):
        start=end+1
        if start>=len(surfaces):break
        width=next((w for w in range(min(4,len(surfaces)-start),0,-1)
                    if tuple(surfaces[start:start+w]) in forms),1)
        end=start+width-1
        if not determined and not (tuple(surfaces[start:end+1]) in forms
                and surfaces[end].endswith('s')):break
        if (surfaces[start] in stops or not re.fullmatch('[a-z]+(?:-[a-z]+)*',surfaces[start])
                or nominal_descriptor_end(surfaces,start)>start):break
        if not nominal_corridor(caption,matches,frame,end,descriptive_modifiers=(first,head-1)):break
        if nominal_tail_closed(surfaces,caption,matches,end,tails):
            # Grammar alone protects the adjective prefix. A nominal component
            # (dance in dance routine) may itself supply the action concept;
            # retiring that component still needs the semantic/object reader.
            modifier_end=head-1
            return {'carrier':frame,'head':end,'end':end,'kind':'unlicensed_nominal',
                    'modifier_span':[first,modifier_end]}
    return None


def nominal_member_candidates(plan,receipts):
    """All contained candidates share the NP head's certified noun use."""
    candidates={c.trigger_idx:c for c in plan.candidates}
    members={head for _,head in receipts.values()}
    for opener,(_,head) in receipts.items():
        # Nominal syntax is not ordinary-object semantics. The posture/action
        # writer still needs its modifier candidate to select core versus state.
        if plan.tokens[head] in POSTURE_NP_HEADS|ACTION_NP_HEADS:continue
        owner=candidates.get(opener)
        start=owner.trigger_span_end+1 if owner is not None else opener+1
        for c in plan.candidates:
            if start<=c.trigger_span_start<=c.trigger_idx<=c.trigger_span_end<=head:
                members.add(c.trigger_idx)
    # A descriptive with-NP can type an existing action noun without being an
    # ordinary object. Retire only its modifier candidates, preserving the
    # existing head and complete raw prefix; do not admit a new predicate.
    from .action_concepts import action_name_tables
    from .extraction_roles import BOUNDARIES,RELATION_OPENERS
    from .manner_expressions import quoted_source
    forms=action_name_tables(plan.concepts,only=('mention_forms',))['mention_forms']
    s=plan.surfaces
    tail=BOUNDARIES|RELATION_OPENERS|plan.frame_adverbs()|plan.parser.MANNER_WORDS|{'and','or'}
    for prep,word in enumerate(s):
        if word!='with' or quoted_source(plan,prep):continue
        first=prep+1
        determined=first<len(s) and s[first] in NOUN_DETERMINERS
        if determined:first+=1
        head=nominal_descriptor_end(s,first)
        if head==first or head>=len(s):continue
        end=None
        for width in range(min(4,len(s)-head),0,-1):
            if tuple(s[head:head+width]) in forms:end=head+width-1;break
        if end is None and s[head] in ACTION_NP_HEADS:end=head
        if end is None or not (determined or s[end].endswith('s')):continue
        if not nominal_corridor(plan.caption,plan.matches,prep,end):continue
        if (end+1<len(s) and nominal_corridor(plan.caption,plan.matches,end,end+1)
                and s[end+1] not in tail):continue
        for c in plan.candidates:
            if first<=c.trigger_span_start<=c.trigger_idx<=c.trigger_span_end<head:
                members.add(c.trigger_idx)
            elif c.trigger_idx==end and c.trigger_span_end==end:
                plan.prefix_starts[c.trigger_idx]=min(c.trigger_span_start,prep)
    return members


def _direct_object_nps(plan, spatial, action_names):
    """Actual lexical predicate + closed nominal argument, before core layout.

    A positive argument receipt is not a complete NP/actor/semantic proof.
    Unclassified carrier complements retain their existing fallback.
    """
    from .extraction_roles import BOUNDARIES, RELATION_OPENERS, LOCOMOTION, NOMINAL_SCOPE_GUARDS, nominal_realization
    from .manner_expressions import quoted_source
    from .action_concepts import action_name_tables
    p=plan.parser;s=plan.surfaces
    named_forms=action_name_tables(plan.concepts,only=('mention_forms',))['mention_forms']
    wrappers=_object_wrappers()
    protected={f['head'] for f in plan.nominal_frames.values() if not modifier_only_nominal(f)}
    spatial_heads={head for _,head in spatial.values()}
    tail=BOUNDARIES|RELATION_OPENERS|p.MANNER_WORDS|plan.frame_adverbs()|{'and','or','between','among'}
    result={}
    for c in plan.candidates:
        start=c.trigger_span_start
        if c.trigger_idx in spatial_heads or c.canonical_verb in wrappers or quoted_source(plan,start):continue
        raw=s[start]
        inflected=(raw!=plan.tokens[start] and raw.endswith(('s','ed','ing')) or raw in p._IRREGULAR_VERB_FORMS)
        if not inflected or not nominal_realization(plan.tokens,s,plan.caption,plan.matches,p,start,
                                                    plan.frame_adverbs()):continue
        j=c.trigger_span_end+1
        if j>=len(s):continue
        nominal=s[j] in NOUN_DETERMINERS|p.COUNT_WORDS or s[j].isdigit()
        if s[j] in NOUN_DETERMINERS:j+=1
        if j<len(s) and (s[j] in p.COUNT_WORDS or s[j].isdigit()):j+=1
        first_descriptor=j
        while j<len(s) and s[j] in OBJECT_DESCRIPTORS|MATERIAL_DESCRIPTORS:j+=1
        if nominal and c.canonical_verb in BARE_OBJECT_VALENCE:
            material_head=_material_name_head(plan,start,first_descriptor,j,tail,named_forms)
            if material_head is not None:
                result[c.trigger_idx]=(None,material_head)
                continue
        # An explicitly determined object may have a complete action name as
        # its modifier: a tap dance shoe, a push-up bar. The independent noun
        # head supplies object use, never the action-name inventory alone.
        named_modifier=False
        if nominal and c.canonical_verb in BARE_OBJECT_VALENCE:
            head=_named_object_head(plan,start,first_descriptor,tail,named_forms,action_names)
            if head is not None:j=head;named_modifier=True
        # An unanchored participle may modify a person whose finite predicate
        # follows: 'a man walking stumbles'. A bare s-form is not then proof of
        # a plural object. Explicit auxiliaries or positive NP markers/descriptors
        # distinguish 'is carrying brushes' / 'holding a wooden box'.
        auxiliary=start>0 and plan.tokens[start-1] in {'am','is','are','was','were'}
        needs_nominal=(raw.endswith('ing') and not auxiliary
                       or c.canonical_verb in LOCOMOTION|set(plan.concepts))
        if needs_nominal and not nominal and j==first_descriptor:continue
        # Hold/keep may maintain an unclassified action concept ('a stretch'),
        # not just grasp an artifact. Require explicit entity-description proof
        # for this maintenance class; absence from the action-name table is not
        # evidence that its bare complement is an object.
        if c.canonical_verb in MAINTENANCE_FRAMES and j==first_descriptor and not named_modifier:continue
        if j>=len(s) or re.search(r'[.!?;,:]',plan.caption[plan.matches[start].end():plan.matches[j].start()]):continue
        lemma=plan.tokens[j]
        if (j in protected or lemma in action_names|p.SIDE_WORDS|set(p.BODY_PART_CANONICAL)
                or s[j] in BOUNDARIES|RELATION_OPENERS|NOUN_DETERMINERS|{'and','or'}
                or s[j].endswith(('ing','ed'))):continue
        if not nominal and not (s[j].endswith('s') and s[j]!=lemma):continue
        candidate=next((a for a in plan.candidates if a.trigger_idx==j),None)
        if candidate and (candidate.trigger_span_start<j or candidate.trigger_span_end>j):continue
        if j+1<len(s) and plan.uninterrupted(j,j+1) and s[j+1] not in tail:continue
        result[c.trigger_idx]=(None,j)  # Head lifetime only; never truncate a full target.
    return result


def instrumental_marker(lemma, surface):
    """A finite use/uses is not the participial connector using."""
    return lemma == 'with' or surface.lower() == 'using'
