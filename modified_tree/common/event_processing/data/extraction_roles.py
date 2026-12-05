"""Bounded expression ownership before Event projection, not a public graph.

One transient plan supplies candidate layout, actual core components, direct slot
writers and argument-only inheritance. Legacy profiles never call this writer.
"""
from collections import defaultdict
from dataclasses import dataclass, replace
import re
from .action_concepts import action_name_tables, NOMINAL_CARRIER_EQUIVALENTS, RECONCILE_NOMINAL_CARRIERS
from .caption_frames import NOUN_DETERMINERS, POSSESSIVES, BODY_OBJECT_PARTICLES, MAINTENANCE_FRAMES, ACTION_NP_HEADS, instrumental_marker, nominal_corridor, collection_content_start, BODY_ACTOR_NOUNS, COMPOUND_RELATIONS

PROFILE = "role_bound_v1"
CONFIGURATIONS = {"up": "up", "down": "down", "upward": "up", "upwards": "up",
                  "downward": "down", "downwards": "down", "raised": "up", "lowered": "down",
                  "bent": "bent", "straight": "straight", "crossed": "crossed",
                  "extended": "extended", "pointed": "pointing", "forward": "forward",
                  "forwards": "forward", "backward": "backward", "backwards": "backward",
                  "high": "high", "low": "low", "still": "motionless", "motionless": "motionless",
                  "outstretched": "extended", "angled": "angled"}
BODY_ATTRIBUTE_FORMS = frozenset({'outstretched','raised','lowered','bent','extended','crossed','angled'})
BODY_NP_QUALITIES = frozenset({'alternating'})
# A local anatomical view for surface orientation only. Never make palm a
# global hand alias for motion arguments, contact targets or editing writers.
BODY_SURFACES = {'palm': 'hand', 'palms': 'hand'}
SURFACE_ORIENTATIONS = {'up':'up', 'down':'down', 'forward':'forward', 'forwards':'forward',
    'backward':'backward', 'backwards':'backward', 'left':'left', 'right':'right'}
DIRECTIONS = {"forward": "forward", "forwards": "forward", "backward": "backward",
              "backwards": "backward", "up": "up", "down": "down", "upward": "up",
              "upwards": "up", "downward": "down", "downwards": "down", "sideways": "sideways",
              "sideway": "sideways", "clockwise": "clockwise", "counterclockwise": "counterclockwise",
              "counter-clockwise": "counterclockwise"}
DETERMINERS = NOUN_DETERMINERS | {'both'}
BOUNDARIES = {"then", "while", "whilst", "before", "after", "but"}
TYPES = {"front", "side", "circular", "roundhouse", "short", "high", "low"}
LOCOMOTION = {"walk", "run", "jog", "step", "march", "crawl", "jump", "hop", "slide"}
TRANSFERS = {"raise", "lower", "lift", "move", "bring", "hold", "carry", "put", "set", "drop", "throw"}
CONTACTS = {"touch", "tap", "pet", "pat", "rub", "wipe", "brush", "stroke", "hit", "poke"}
# Positive grammatical control for a source-posture adjunct after a complete
# nonreferential thing pronoun. No body prior or blanket transitive-verb rule:
# lift/lower/move can instead predicate the object's posture; it needs coreference.
ACTOR_SOURCE_OBJECT_CORES = CONTACTS | {"throw", "toss", "hurl", "catch"}
THING_PRONOUNS = frozenset({"something", "anything", "everything"})
CONFIG_RELATIONS = {"on", "against", "beside", "by", "above", "below", "under", "over", "behind", "in"}
BODY_DESCRIPTORS = {"upper", "lower", "top", "bottom"}
# Additional positively known self-support frames. Keep them separate from
# locomotion: membership supplies no motion direction, terrain or core prior.
BODY_SUPPORT_CORES = {"balance"}
# Contextual self-propulsion valence, not unconditional transition verbs or
# body priors. A vertical particle, actor-controlled gap and posture goal are
# all required; explicit objects and pointing/contact frames do not qualify.
DIRECTED_POSTURE_ENTRY_CORES = frozenset({'drive','push','pull','press','propel','kick'})
# Positive manner vocabulary for a direct PP link, not an arbitrary -ly rule.
# The lightweight backend has no RB tag for these; nouns like jelly/family must
# never be promoted to manner just because they share that spelling suffix.
FRAME_ADVERBS = {"carefully", "steadily", "gently"}
# Reviewed concrete action-name uses, NOT a body-routing or verb allow-list.
# Generic movement/motion and instrument/food homonyms need separate evidence.
NOMINAL_BODY_ACTIONS = set().union(*action_name_tables()['body'].values())
# Strong realization carriers differ from use/make/with, which also introduce
# tools and products. Positive carrier/name compatibility, never a tap blacklist.
# Compatibility views; live role readers use action_name_tables below.
NOMINAL_BODY_FRAMES = action_name_tables()['body']
NOMINAL_MODIFIERS = {"small", "large", "expressive", "rhythmic"} | TYPES
NOMINAL_SCOPE_GUARDS = {"not", "no", "never", "without", "about", "if", "will", "would", "can", "could",
    "may", "might", "should", "plan", "intend", "hope", "want", "try", "prepare", "consider",
    "describe", "discuss", "mention", "watch", "another"}
RELATION_OPENERS = CONFIG_RELATIONS | {"at", "to", "toward", "towards", "into", "onto",
    "from", "of", "near", "with", "using", "for", "as"}
# Semantic qualities of a generic motion NP, not verb aliases or a blacklist.
MOTION_QUALITIES = {"rhythmic", "controlled", "focused", "gentle", "quick", "slow", "small",
                    "large", "smooth", "rapid", "deliberate", "subtle", "repetitive"}
GENERIC_BODY_MOTION_MODES = {"modifier", "separate_event"}

# Reviewed conventional nominal uses, not a verb vocabulary or body prior.
# Reuse the existing body-action carrier knowledge and take idiom aliases.
TURN_NOMINAL_DIRECTIONS = {'left':'left', 'leftward':'left', 'right':'right', 'rightward':'right',
    'clockwise':'clockwise', 'counterclockwise':'counterclockwise',
    'counter-clockwise':'counterclockwise', 'anticlockwise':'counterclockwise', 'anti-clockwise':'counterclockwise'}
# These are mention frames, not a general nonphysical/assertion blacklist.
NOMINAL_MENTION_CARRIERS = frozenset({'describe','discuss','mention'})


def action_nominal_knowledge(parser, concepts=None):
    """The single positive carrier/name view, shared by uses/guards."""
    return action_name_tables(concepts,only=('guard_nominal',))['guard_nominal']


def nominal_guard_context(tokens, caption, matches, parser, frame, *, explicit_other_subject=False):
    """Share clause/subject guard exclusions between admission and retirement."""
    start=frame
    while start>0 and not re.search(r'[.!?;]',caption[matches[start-1].end():matches[start].start()]):
        start-=1
    prefix=tokens[start:frame];guards=NOMINAL_SCOPE_GUARDS
    subject_words=parser.PEOPLE_WORDS|set(BODY_ACTOR_NOUNS)
    if explicit_other_subject and prefix[:1]==['another'] and len(prefix)>1 and prefix[1] in subject_words:
        guards=guards-{'another'}
    return start,guards


def nominal_scope_guarded(tokens, caption, matches, parser, frame, *,
                          explicit_other_subject=False, prior_frames=None):
    """Scope blockers also govern a synthetic candidate's internal prefix."""
    start,_=nominal_guard_context(tokens,caption,matches,parser,frame,
        explicit_other_subject=explicit_other_subject)
    # A certified, closed mention before a coordinator supplies its own scope.
    # Only that exact carrier stops guarding a later finite/progressive action;
    # plan/negation/modality or an unclosed topic remain conservative blockers.
    closed_mentions={f['carrier'] for f in (prior_frames or {}).values()
        if f['kind']=='mention' and start<=f['carrier']<frame and f['end']+1<frame
        and tokens[f['end']+1] in {'and','then','while','whilst'}}
    return any(j not in closed_mentions for j,_ in nominal_guard_uses(
        tokens,caption,matches,parser,frame,explicit_other_subject=explicit_other_subject))


def nominal_guard_uses(tokens,caption,matches,parser,frame,*,explicit_other_subject=False):
    """Actual guarding uses, distinct from word identity or NP descriptions.

    An attributed person and a closed direct object before an independently
    finite coordinated predicate do not govern that predicate. Unclassified
    complements, verbal coordination, modality and negation stay conservative.
    The same qualification is used for admission and candidate retirement.
    """
    from .lexical_forms import canonical_lemma
    from .predicate_structure import determined_participle
    from .caption_frames import nominal_descriptor_end
    from .manner_expressions import ADVERBS,DEGREES
    start,guards=nominal_guard_context(tokens,caption,matches,parser,frame,
        explicit_other_subject=explicit_other_subject)
    surfaces=[m.group().lower() for m in matches]
    people=parser.PEOPLE_WORDS|set(BODY_ACTOR_NOUNS)
    for j in range(start,frame):
        word=canonical_lemma(tokens[j],parser);raw=surfaces[j]
        if word not in guards and not word.endswith("n't"):continue
        if (j+1<frame and tokens[j+1] in people
                and determined_participle(tokens,j,raw,determiners=NOUN_DETERMINERS)
                and nominal_corridor(caption,matches,j,j+1)):continue
        # A narrow positive clause boundary, not a reset at any coordinator:
        # prepared [a meal] and demonstrates ..., versus plans to dance and
        # perform ... . Both guard and new predicate need finite-form evidence.
        inflected=(raw!=word and raw.endswith(('s','ed')) or raw in parser._IRREGULAR_VERB_FORMS)
        finite=(surfaces[frame]!=canonical_lemma(tokens[frame],parser)
                and surfaces[frame].endswith(('s','ed'))
                or surfaces[frame] in parser._IRREGULAR_VERB_FORMS)
        first=j+1
        if inflected and finite and first<frame and surfaces[first] in NOUN_DETERMINERS:
            head=nominal_descriptor_end(surfaces,first+1)
            if (head+1<frame and surfaces[head].isalpha()
                    and surfaces[head] not in RELATION_OPENERS|BOUNDARIES|NOUN_DETERMINERS|guards|{'and','or'}
                    and surfaces[head+1] in {'and','then','while','whilst'}
                    and all(t in ADVERBS|DEGREES|{'then'} for t in surfaces[head+2:frame])
                    and nominal_corridor(caption,matches,j,frame)):
                continue
        yield j,word


def nominal_realization(tokens, surfaces, caption, matches, parser, frame, adverbs, *,
                        owner_present=False, explicit_other_subject=False, allow_fragment=False,
                        allow_finite_context=False, prior_frames=None):
    """The existing bounded realization guard shared by discovery and roles."""
    if nominal_scope_guarded(tokens,caption,matches,parser,frame,
            explicit_other_subject=explicit_other_subject,prior_frames=prior_frames):return False
    start=frame
    while start>0 and not re.search(r'[.!?;]',caption[matches[start-1].end():matches[start].start()]):
        start-=1
    prefix=tokens[start:frame]
    subject_words=parser.PEOPLE_WORDS|set(BODY_ACTOR_NOUNS)
    if tokens[frame] in {'with','in'}:return owner_present
    people=subject_words|{'he','she','they','i','we','you'}
    previous=frame-1
    if previous>=0 and tokens[previous] in parser.MANNER_WORDS|adverbs:previous-=1
    progressive=surfaces[frame].endswith('ing')
    if previous>=0 and tokens[previous] in {'am','is','are','was','were'}:
        if not progressive:return False
        previous-=1
    finite=previous>=0 and tokens[previous] in people|{'and','then','while','whilst'}
    contextual_finite=(allow_finite_context and any(t in people for t in prefix)
        and (surfaces[frame].endswith('s') or surfaces[frame] in parser._IRREGULAR_VERB_FORMS))
    return finite or progressive and any(t in people for t in prefix) or allow_fragment and frame==0 or contextual_finite


def nominal_carrier_guarded(tokens, surfaces, caption, matches, parser, frame, adverbs):
    """A guard controls this carrier through a fully consumed verbal chain.

    A conservative sentence-prefix admission gate is not a retirement proof:
    intervening predicates/NPs/coordinators or unclassified focus words leave
    existing candidates unresolved. No arbitrary token-distance threshold.
    """
    from .lexical_forms import canonical_lemma
    from .lexical_forms import vocabulary
    from .manner_expressions import ADVERBS,DEGREES
    chain=parser.AUX_WORDS|set(adverbs)|ADVERBS|DEGREES|{'to'}
    people=parser.PEOPLE_WORDS|{'he','she','they','i','we','you'}
    for start,word in reversed(list(nominal_guard_uses(tokens,caption,matches,parser,frame,
                                                     explicit_other_subject=True))):
        if not nominal_corridor(caption,matches,start,frame):continue
        if word=='if' and (tokens[start-1:start]==['as']
                or not any(t in people for t in tokens[start+1:frame])):continue
        allowed=chain|people|NOUN_DETERMINERS if word in {'if','another'} else chain
        if all(t in allowed for t in tokens[start+1:frame]):return True
        # A fully consumed infinitival coordination inherits the same guard:
        # plans to dance and perform a kick. A finite performs or an unknown
        # argument/subject cannot enter this proof merely by following 'and'.
        if surfaces[frame]!=canonical_lemma(tokens[frame],parser):continue
        bases,_=vocabulary()
        if (surfaces[start+1:start+2]!=['to']
                or not nominal_corridor(caption,matches,start,frame)):continue
        cursor=start+2
        while cursor<frame:
            while cursor<frame and surfaces[cursor] in adverbs|ADVERBS|DEGREES:cursor+=1
            if (cursor>=frame or surfaces[cursor] not in bases
                    or surfaces[cursor]!=canonical_lemma(tokens[cursor],parser)):break
            cursor+=1
            while cursor<frame and surfaces[cursor] in adverbs|ADVERBS|DEGREES:cursor+=1
            if cursor>=frame or surfaces[cursor] not in {'and','or'}:break
            cursor+=1
            if cursor<frame and surfaces[cursor]=='to':cursor+=1
            while cursor<frame and surfaces[cursor] in adverbs|ADVERBS|DEGREES:cursor+=1
            if cursor==frame:return True
    return False


def action_nominal_frames(tokens, surfaces, caption, parser, concepts=None, *, mention_candidates=None,
                          existing_candidates=None,quantified_collections=False):
    """Closed, licensed carrier NPs before candidate admission and projection.

    A receipt supplies lexical identity and expression ownership, not editing,
    general assertion proof, or a new public predicate structure. A second
    mention-only pass can reuse already-admitted expression identities; this
    never licenses a new action name or enlarges the closed-NP grammar.
    """
    if not caption or surfaces is None or len(tokens)!=len(surfaces):return {}
    matches=list(re.finditer(r"[A-Za-z0-9\-']+",caption))
    if len(matches)!=len(tokens):return {}
    from types import SimpleNamespace
    from .manner_expressions import quoted_source, ADVERBS
    from .lexical_forms import canonical_lemma
    from .action_concepts import posture_np_head,POSTURE_NP_QUALITIES
    from .caption_frames import (nominal_tail_closed,adjectival_nominal_span,POSTURE_NP_HEADS,
        nominal_coordination_continues,nominal_prefix,nominal_qualities)
    if concepts is None:
        from .action_concepts import load_posture_concepts
        concepts=load_posture_concepts()
    tables=action_name_tables(concepts,only=('nominal','nominal_realizations','maintained_realizations',
        'carrier_forms','lexical_carriers','nominal_roles','maintainable_names','aliases','open_aliases','body'))
    knowledge=tables['nominal']
    realized=tables['nominal_realizations']
    mentions={form:r for forms in realized.values() for form,r in forms.items()
              if tables['nominal_roles'][r['name']]=='action'}
    posture_words={form:core for core,spec in concepts.items()
        for form in [*spec['held_forms'],*(f for f in spec.get('nominal_forms',[])
            if not spec.get('object_homograph'))] if ' ' not in form}
    qualities=nominal_qualities()
    modifiers=NOMINAL_MODIFIERS|qualities|parser.POSTURE_PARTICIPLE_FORMS|set(TURN_NOMINAL_DIRECTIONS)|parser.STEP_UNIT_MODIFIERS|{'big','medium','wide','shallow'}
    quantities=parser.COUNT_WORDS|{'few','more','half','full','quarter','u'}
    tails=RELATION_OPENERS|BOUNDARIES|{'and','or','back','out','around','again','across','along','through','until','when','because','simultaneously'}|set(DIRECTIONS)|set(TURN_NOMINAL_DIRECTIONS)|parser.MANNER_WORDS|FRAME_ADVERBS|ADVERBS
    result={};quote_frame=SimpleNamespace(caption=caption,matches=matches)
    umbrellas=ACTION_NP_HEADS
    expressions=defaultdict(list)
    for c in mention_candidates or existing_candidates or ():
        if 0<=c.trigger_span_start<=c.trigger_idx<=c.trigger_span_end<len(tokens):
            expressions[c.trigger_span_start if mention_candidates is not None else c.trigger_idx].append(c)
    # Conflicting candidate identities at one start do not prove a unique NP.
    expressions={i:cs[0] for i,cs in expressions.items()
                 if len({(c.trigger_idx,c.trigger_span_end,c.canonical_verb) for c in cs})==1}

    def maintained_name(frame,carrier):
        forms=tables['maintained_realizations'].get(carrier,{})
        first=frame+1
        if first<len(surfaces) and surfaces[first] in NOUN_DETERMINERS:first+=1
        allowed=(NOMINAL_MODIFIERS|qualities|POSTURE_NP_QUALITIES|set(posture_words)
                 |set(parser.BODY_PART_CANONICAL)|BODY_DESCRIPTORS|{'left','right','both'})
        for start in range(first,min(len(tokens),frame+8)):
            match=next((tuple(surfaces[start:start+width]) for width in range(min(4,len(tokens)-start),0,-1)
                        if tuple(surfaces[start:start+width]) in forms),None)
            if match is not None:
                semantic=forms[match];name,core,held=(semantic[k] for k in ('name','core','maintenance_core'))
                head=start+len(match)-1;end=head
                if end+1<len(tokens) and tokens[end+1] in POSTURE_NP_HEADS:end+=1
                if (not nominal_corridor(caption,matches,frame,end,descriptive_modifiers=(first,start-1))
                        or nominal_coordination_continues(surfaces,end,parser.COUNT_WORDS)
                        or not nominal_tail_closed(surfaces,caption,matches,end,
                            BOUNDARIES|RELATION_OPENERS|{'and','or'}|parser.MANNER_WORDS|FRAME_ADVERBS|ADVERBS)):
                    return None
                return {'carrier':frame,'head':head,'core':core,'end':end,'name_span':[start,head],
                    'direction_indices':[],'type_indices':[],
                    'quality_indices':[j for j in range(first,start) if surfaces[j] in qualities],
                    'posture_indices':[(j,posture_words[surfaces[j]]) for j in range(first,start) if surfaces[j] in posture_words],
                    'kind':'action','maintenance_core':held,'nominal_role':'action','content_start':first,
                    'declared_slots':semantic['slots']}
            if surfaces[start] not in allowed:break
        return None

    for frame,token in enumerate(tokens):
        actual_carrier=tables['carrier_forms'].get(surfaces[frame],canonical_lemma(token,parser))
        carrier=NOMINAL_CARRIER_EQUIVALENTS.get(actual_carrier,actual_carrier)
        reconcile=actual_carrier in RECONCILE_NOMINAL_CARRIERS
        mentioned=carrier in NOMINAL_MENTION_CARRIERS
        if mention_candidates is not None and not mentioned:continue
        maintenance=MAINTENANCE_FRAMES.get(carrier)=='body_complement'
        quoted=quoted_source(quote_frame,frame)
        if (carrier not in knowledge and not mentioned and not maintenance) or maintenance and quoted:continue
        guarded=(not maintenance and (quoted or nominal_carrier_guarded(
            tokens,surfaces,caption,matches,parser,frame,FRAME_ADVERBS)))
        # Syntax ownership does not depend on a registered semantic name or
        # actual assertion. Its range can only retire modifiers, never admit a
        # head/carrier; certified action/mention/object receipts supersede it.
        syntax=adjectival_nominal_span(tokens,surfaces,caption,matches,frame,parser,tails,
            mentions|realized.get(carrier,{}))
        if syntax is not None:result[frame]=syntax
        purpose_owner=None;candidate_only=False
        if not guarded and not nominal_realization(tokens,surfaces,caption,matches,parser,frame,FRAME_ADVERBS,
                                   explicit_other_subject=True,allow_fragment=True,allow_finite_context=True,prior_frames=result):
            # Provisional known activity; the instrument pass must certify
            # the exact use/tool/to ownership, or retire the candidate again.
            if any(c.trigger_idx==frame and c.canonical_verb==actual_carrier
                    or c.trigger_span_start==frame and c.trigger_idx>frame
                    for c in existing_candidates or ()):
                candidate_only=True  # Reconcile existing cores, never admit one.
            else:
                if reconcile:continue  # Unclassified weak uses still need prior admission.
                if carrier not in set(tables['lexical_carriers'].values()) or frame==0 or surfaces[frame-1]!='to':continue
                owners=[j for j in range(max(0,frame-7),frame-2)
                        if canonical_lemma(tokens[j],parser)=='use'
                        and nominal_corridor(caption,matches,j,frame)
                        and nominal_realization(tokens,surfaces,caption,matches,parser,j,FRAME_ADVERBS)]
                if len(owners)!=1:continue
                purpose_owner=owners[0]
        if maintenance:
            found=(posture_np_head(tokens,surfaces,frame+1,concepts,allow_bare=True)
                   if frame+1<len(tokens) and tokens[frame+1] in NOUN_DETERMINERS else None)
            if found is not None:
                head,end,core,_=found
                if (not (concepts[core].get('object_homograph') and head==end)
                        and nominal_corridor(caption,matches,frame,end)
                        and nominal_tail_closed(surfaces,caption,matches,end,
                            BOUNDARIES|RELATION_OPENERS|{'and','or'}|parser.MANNER_WORDS|FRAME_ADVERBS|ADVERBS)):
                    result[frame]={'carrier':frame,'head':head,'core':core,'end':end,'direction_indices':[],
                        'type_indices':[],'quality_indices':[],'kind':'action','maintenance_core':concepts[core]['static_core']}
                    continue
            if not candidate_only and purpose_owner is None:
                activity=maintained_name(frame,carrier)
                if activity is not None:result[frame]=activity
            continue
        content=collection_content_start(surfaces,frame)
        quantified=False
        if content is None and quantified_collections:
            content=collection_content_start(surfaces,frame,quantifiers=parser.COUNT_WORDS)
            quantified=content is not None
        wrapped=content is not None
        if wrapped and not nominal_corridor(caption,matches,frame,content):continue
        content=content if wrapped else frame+1
        modifier_start=content+(content<len(surfaces) and surfaces[content] in NOUN_DETERMINERS)
        names=({name:core for row in knowledge.values() for name,core in row.items()}
               if mentioned else knowledge[carrier])
        forms=mentions if mentioned else realized[carrier]
        if actual_carrier!=carrier:
            forms={f:r for f,r in forms.items() if tables['nominal_roles'][r['name']]=='action'}
        lexical_argument=any(tables['lexical_carriers'].get(name)==carrier for name in names)
        descriptive=carrier in {'do','perform','repeat'} or lexical_argument
        determined=frame+1<len(tokens) and surfaces[frame+1] in NOUN_DETERMINERS
        unknown_modifiers=0
        for head in range(content,min(len(tokens),frame+8)):
            # A provisional modifier prefix may contain a comma. Only the
            # final known head can certify that it is internal to this NP.
            if re.search(r'[.!?;:]' if descriptive else r'[.!?;,:]',
                         caption[matches[frame].end():matches[head].start()]):break
            surface=surfaces[head]
            matched=None
            for width in range(min(4,len(surfaces)-head,frame+8-head),0,-1):
                form=tuple(surfaces[head:head+width])
                if form in forms:matched=form;break
            semantic=forms.get(matched)
            found=(semantic['name'],semantic['core']) if semantic is not None else None
            name_start=head
            expression=expressions.get(head) if mentioned else None
            concrete=False
            if not mentioned and existing_candidates and head in expressions:
                candidate=expressions[head]
                concrete=(surfaces[head].endswith('ing')
                    and surfaces[head+1:head+2] in (['motion'],['motions'],['movement'],['movements'])
                    and candidate.canonical_verb not in set(concepts)|set(knowledge)|
                        parser.NON_PHYSICAL_OPEN_VOCAB_VERBS|set(parser.BODY_PART_CANONICAL)
                    and candidate.trigger_span_end<=head+1)
                if concrete:expression=candidate
            if expression is not None:
                found=(surface,expression.canonical_verb)
            if found is None and surface.endswith('-turn') and 'turn' in names:found=('turn','turn')
            if found:
                name,core=found
                start=head
                name_end=head+len(matched)-1 if matched is not None else head
                if expression is None:head=name_end
                if expression is not None:head=expression.trigger_idx
                # A known plural head supplies the same nominal evidence as
                # a determiner; the comma still belongs between modifiers.
                plural=(surfaces[head]!=name.split()[-1] and surfaces[head].endswith('s'))
                if not nominal_corridor(caption,matches,frame,head,
                        descriptive_modifiers=(modifier_start,head-1 if semantic and semantic['slots'] else name_start-1)
                        if descriptive and (determined or plural) else None):break
                end=expression.trigger_span_end if expression is not None else head
                if not nominal_corridor(caption,matches,start,end):break
                if head+1<len(tokens) and not re.search(r'[.!?;,:]',caption[matches[head].end():matches[head+1].start()]):
                    pair=(tokens[head],tokens[head+1])
                    if (pair in tables['aliases'] or pair in tables['open_aliases']) and pair not in forms:
                        break  # Preserve an existing compound's canonical identity.
                    if (carrier in {'do','perform','repeat'} and (surfaces[head+1],) in forms
                            and not (matched is not None and len(matched)>1 and surfaces[head+1] in umbrellas)):
                        continue  # The later action-name head owns this same NP.
                    if surfaces[head+1] in umbrellas:end=head+1
                # A short explicit name belongs to the already selected NP,
                # rather than a new call/roll predicate. Keep its raw wording.
                if (end+3<len(tokens) and surfaces[end+1] in {'called','named'}
                        and surfaces[end+2] in {'a','an','the'}
                        and nominal_corridor(caption,matches,end,end+3)):
                    label_end=end+2
                    for j in range(end+3,min(len(tokens),end+6)):
                        if (not nominal_corridor(caption,matches,end,j)
                                or surfaces[j] in tails|NOUN_DETERMINERS
                                or not re.fullmatch('[a-z]+(?:-[a-z]+)*',surfaces[j])):break
                        label_end=j
                    if label_end>=end+3 and (label_end+1==len(tokens)
                            or not nominal_corridor(caption,matches,label_end,label_end+1)
                            or surfaces[label_end+1] in tails):end=label_end
                if end+1<len(tokens) and not re.search(r'[.!?;,:]',caption[matches[end].end():matches[end+1].start()]):
                    repetition=parser._repeat_adverb(surfaces,end+1)
                    count_tail=(repetition is not None
                        and nominal_corridor(caption,matches,end,repetition[0]-1)
                        and (repetition[0]==len(tokens) or surfaces[repetition[0]] in tails
                             or not nominal_corridor(caption,matches,repetition[0]-1,repetition[0])))
                    relation_tail=any(tuple(surfaces[end+1:end+1+len(pattern)])==pattern
                        and nominal_corridor(caption,matches,end,end+len(pattern))
                        for pattern,_ in COMPOUND_RELATIONS)
                    if (not nominal_tail_closed(surfaces,caption,matches,end,tails) and surfaces[end+1:end+3]!=['followed','by']
                            and not (count_tail or relation_tail)):
                        if mentioned:break  # Unknown compound tail is not a closed mention.
                        if not nominal_corridor(caption,matches,frame,head):break
                        # Descriptive-comma action licensing supplies no new
                        # evidence that an unknown higher compound is an object.
                        result[frame]={'carrier':frame,'head':head,'end':head+1,'kind':'higher_np',
                                       'name_span':[name_start,name_end]}
                        if syntax is not None and syntax['end']>=head+1:
                            result[frame]['modifier_span']=syntax['modifier_span']
                        break  # A higher NP head, e.g. seat belt/jump rope/turn signal.
                if guarded:
                    # Complete known NP syntax survives failed assertion, so
                    # neither early fallback nor later candidate reconciliation
                    # can promote its words. No action/body Fact is licensed.
                    result[frame]={'carrier':frame,'head':head,'end':end,
                        'kind':'unlicensed_nominal','name_span':[name_start,name_end],
                        'scope_guarded':True}
                    break
                # Anatomy inside an exact reviewed name is a name component,
                # not an effector license. Outside it the old gate still holds.
                from .caption_frames import QUANTIFIED_BODY_ADJECTIVES,explicit_cardinal
                bodies=[i for i in range(frame+1,name_start) if tokens[i] in parser.BODY_PART_CANONICAL
                    and not (surfaces[i] in QUANTIFIED_BODY_ADJECTIVES and i>content
                             and explicit_cardinal(surfaces[i-1],parser.NUMBER_WORD_TO_INT) is not None)]
                if (bodies and not mentioned and core not in tables['body'].get(carrier,set())
                        and nominal_prefix(tokens,surfaces,content,name_start-1,parser) is None):break
                direction=[i for i in range(frame+1,head) if surfaces[i] in TURN_NOMINAL_DIRECTIONS] if core=='turn' else []
                if core!='turn' and tables['nominal_roles'].get(name,'action')=='action':
                    direction=[i for i in range(frame+1,name_start) if surfaces[i] in DIRECTIONS]
                if core=='turn' and head+1<len(tokens) and surfaces[head+1] in TURN_NOMINAL_DIRECTIONS:
                    direction.append(head+1)
                if mentioned:
                    # Unlike an actual action, a retired mention cannot own an
                    # unbounded trailing PP/adverb by leaving it in a previous
                    # Event's window. Certify only this complete named NP and
                    # its already recognized direct turn-direction modifier.
                    end=max([end,*direction])
                    if nominal_coordination_continues(surfaces,end,quantities):
                        break  # An unmodeled nominal continuation is not a closed topic.
                    if (end+1<len(tokens)
                            and not re.search(r'[.!?;,:]',caption[matches[end].end():matches[end+1].start()])
                            and surfaces[end+1] not in BOUNDARIES|{'and','or'}):break
                    if any(c.trigger_span_start<frame or c.trigger_span_end>end
                           for c in mention_candidates or () if frame<=c.trigger_idx<=end):break
                types=[i for i in range(frame+1,name_start) if surfaces[i] in TYPES]
                result[frame]={'carrier':frame,'head':head,'core':core,'end':end,'direction_indices':direction,
                               'type_indices':types,'quality_indices':[i for i in range(frame+1,name_start)
                                   if surfaces[i] in qualities],'kind':'mention' if mentioned else 'action'}
                if semantic is not None and semantic['slots']:
                    result[frame].update(declared_slots=semantic['slots'],name_span=[name_start,name_end])
                from .manner_expressions import DEGREES
                noun_start=content
                while noun_start<name_start and surfaces[noun_start] in ADVERBS|DEGREES:
                    noun_start+=1
                result[frame].update(nominal_role=tables['nominal_roles'].get(name,'action'),
                                     content_start=noun_start)
                if not mentioned and name in tables['maintainable_names']:
                    result[frame]['posture_indices']=[(j,posture_words[surfaces[j]])
                        for j in range(noun_start,name_start) if surfaces[j] in posture_words]
                if matched is not None and len(matched)>1:result[frame]['name_span']=[name_start,name_end]
                if tables['lexical_carriers'].get(name)==carrier and not mentioned:
                    # A lexical argument's qualities describe that object.
                    # Clear their action projections; reserve the closed NP
                    # before every writer while preserving actual adverbs in
                    # front of its determiner/name (plays slowly a flute).
                    result[frame].update(anchor=frame,lexical_core=carrier,
                                         name_span=[name_start,name_end])
                    if result[frame]['nominal_role']=='argument':
                        result[frame].update(argument_span=[noun_start,end],type_indices=[],quality_indices=[])
                    if purpose_owner is not None:result[frame]['purpose_owner']=purpose_owner
                if quantified:result[frame]['quantified_collection']=True
                if candidate_only or concrete:
                    receipt=result[frame];anchor=receipt.get('anchor',head)
                    existing=[c for c in existing_candidates or ()
                        if (name_start<=c.trigger_idx<=name_end if reconcile else c.trigger_idx==anchor)
                        and c.canonical_verb==receipt.get('lexical_core',core)
                        and (concrete or frame<=c.trigger_span_start) and c.trigger_span_end<=end]
                    if len(existing)!=1:result.pop(frame)
                    else:
                        receipt['candidate_only']=True
                        if reconcile:receipt['anchor']=existing[0].trigger_idx
                break
            if (surface not in NOUN_DETERMINERS|quantities|modifiers
                    and tokens[head] not in parser.BODY_PART_CANONICAL and not surface.isdigit()):
                if nominal_prefix(tokens,surfaces,head,head,parser) is not None:continue
                if (descriptive and determined and surface==tokens[head]
                        and nominal_prefix(tokens,surfaces,modifier_start,head-1,parser) is not None):
                    # Reuse established noun-use decisions with intervening
                    # certified adjectives removed from this grammatical view.
                    # Admission still requires a later registered closed head.
                    view=[surfaces[frame+1],tokens[head],*tokens[head+1:head+3]]
                    if parser._should_skip_trigger(view,1,canonical_lemma(tokens[head],parser)):
                        continue
                if ((descriptive or wrapped) and unknown_modifiers<2
                        and re.fullmatch('[a-z]+(?:-[a-z]+)*',surface)
                        and tokens[head] not in set(parser.verb2parts)|RELATION_OPENERS|BOUNDARIES|
                            parser.PEOPLE_WORDS|parser.AUX_WORDS|NOMINAL_SCOPE_GUARDS|{'and','or'}):
                    unknown_modifiers+=1
                    continue
                if (tokens[head] in parser.AMBIGUOUS_NOUNLIKE_TRIGGERS
                        and tokens[head-1] in NOUN_DETERMINERS
                        and (head+1==len(tokens) or surfaces[head+1] in tails)):
                    result[frame]={'carrier':frame,'head':head,'end':head,'kind':'unlicensed_nominal'}
                break
    return result


def validate_generic_body_motion(mode, profile):
    if mode is not None and mode not in GENERIC_BODY_MOTION_MODES:
        raise ValueError("unknown_generic_body_motion")
    if profile not in {"role_bound_v1", "slot_lean_v1", "slot_lean_v2"}:
        if mode is not None:
            raise ValueError("generic_body_motion_requires_role_profile")
        return None
    return "modifier" if mode is None else mode


@dataclass(frozen=True)
class Fact:
    field: str
    value: object
    indices: tuple
    role: str
    # A body mention's part and side share this actual head token. This is
    # transient pairing, not a new public slot or proof of an unknown role.
    head_index: int = None


class RolePlan:
    def __init__(self, tokens, surfaces, caption, candidates, concepts, projections,
                 source_receipts, nominal_starts, parser, generic_body_motion="modifier", manner_expressions=False,
                 nominal_frames=None):
        self.tokens, self.surfaces, self.caption, self.parser = tokens, surfaces, caption, parser
        self.manner_expressions = manner_expressions
        self.motion_qualities = MOTION_QUALITIES
        if manner_expressions:
            from .manner_expressions import QUALITIES
            self.motion_qualities = MOTION_QUALITIES | QUALITIES
        self.unclaimed_manners = []
        self.matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
        self.facts, self.blocked, self.components = defaultdict(list), defaultdict(set), {}
        self.projections = dict(projections)
        self.candidates = list(candidates)
        self.concepts = concepts
        self.removed = set()
        self.prefix_starts = {}
        self.unresolved = defaultdict(list)
        self.orphaned = []
        self.rebound = defaultdict(list)
        self.finalized = False
        self.body_bindings = {}
        self.body_regions = {}
        self.unbound_body = defaultdict(list)
        # Actual new-frame receipts share one map: extraction alone does not
        # certify editing or pronoun antecedence. Values supply trace rule IDs.
        self.argument_frames = {}
        self.configuration_body = {**parser.BODY_PART_CANONICAL, **BODY_SURFACES}
        self.complete_configuration_heads = set()
        self.configuration_scopes = {}
        self.nominal_frames = nominal_frames or {}
        self.projections.update({f['head']:f['maintenance_core'] for f in self.nominal_frames.values()
                                 if f.get('maintenance_core')})
        self.projections.update({f['anchor']:f['core'] for f in self.nominal_frames.values()
                                 if f.get('lexical_core') and f['kind']=='action'})
        self.instrument_frames = {}
        self.generic_motion_heads = set()
        self.generic_motion_state_heads = set()
        self.adjunct_motion_anchors = set()
        self._existing_nominal_cores()
        for frame in self.nominal_frames.values():
            if frame.get('scope_guarded'):
                self._reserve_unselected_scope(frame['carrier'],frame['end']+1,
                    rule='role_bound_guarded_nominal_scope')
        from .caption_frames import adverbial_spans
        adverbials=adverbial_spans(self)
        nonpredicates={i for a,b in adverbials for i in range(a,b+1)}
        self.candidates=[c for c in self.candidates if c.trigger_idx not in nonpredicates]
        self._prepare_posture_nps()
        from .caption_frames import object_pps, nominal_member_candidates
        self.object_nps=object_pps(self)
        noun_members=nominal_member_candidates(self,self.object_nps)
        self.candidates=[replace(c,trigger_span_start=min(c.trigger_span_start,
                         self.prefix_starts.get(c.trigger_idx,c.trigger_span_start)))
                         for c in self.candidates if c.trigger_idx not in noun_members]
        # Retiring a mentioned core must retire its modifier ownership too.
        # Reuse the existing reservation mask before all slot writers; no
        # unattached predicate graph and no nearest surviving action fallback.
        mentioned={j for f in self.nominal_frames.values() if f['kind']=='mention' or f.get('scope_guarded')
                   for j in range(f['carrier'],f['end']+1)}
        for c in self.candidates:
            self.blocked[c.trigger_idx].update(mentioned)
            self.blocked[c.trigger_idx].update(nonpredicates)
            # The complete recognized object NP owns its internal modifiers;
            # actual post-NP arguments/adverbs remain available to the carrier.
            for f in self.nominal_frames.values():
                if f.get('modifier_span') and not f['modifier_span'][1]<c.trigger_idx<=f['end']:
                    self.blocked[c.trigger_idx].update(range(f['carrier']+1,f['end']+1))
                if f['kind']=='action' and f.get('argument_span'):
                    first,last=f['argument_span']
                    self.blocked[c.trigger_idx].update(range(first,last+1))
        self._instruments()
        self._to_complements()
        self._continuations()
        if manner_expressions:
            from .manner_expressions import prepare
            prepare(self)
        self._generic_motion(generic_body_motion)
        self._sources(source_receipts)
        self._postures()
        self._nominal(nominal_starts)
        self._nominal_qualities()
        self._prepare_body_complements()
        self._arguments()
        self._results()
        self._configurations()
        self._components()
        self.candidates = [c for c in self.candidates if c.trigger_idx not in self.removed]

    def uninterrupted(self, lo, hi):
        if not 0 <= lo <= hi < len(self.matches):
            return False
        return not re.search(r"[.!?;,]", self.caption[self.matches[lo].end():self.matches[hi].start()])

    def _continuations(self):
        """A verified immediate to-complement owns its continuation wrapper."""
        cores=self.candidates;removed=set()
        for a,b in zip(cores,cores[1:]):
            if (a.canonical_verb=='continue' and self.tokens[a.trigger_span_end+1:b.trigger_span_start]==['to']
                    and self.uninterrupted(a.trigger_span_end,b.trigger_span_start)):
                removed.add(a.trigger_idx)
                self.prefix_starts[b.trigger_idx]=a.trigger_span_start
        self.candidates=[c for c in cores if c.trigger_idx not in removed]

    def _existing_nominal_cores(self):
        """One certified expression cannot retain both light carrier and core.

        Failed realization is not new action admission. Only an exact core
        already selected at the registered name can receive its carrier span.
        An adjacent mention + gerund owns this closed nominal expression too;
        this is not a general assertion, negation or purpose factuality parser.
        """
        from .caption_frames import modifier_only_nominal
        carriers=set(action_name_tables(self.concepts,only=('nominal',))['nominal'])|set(NOMINAL_CARRIER_EQUIVALENTS)
        existing={i:f for i,f in self.nominal_frames.items() if not modifier_only_nominal(f)}
        if not any(self.lemma(t) in carriers for t in self.tokens):return
        frames=action_nominal_frames(self.tokens,self.surfaces,self.caption,self.parser,self.concepts,
                                     existing_candidates=self.candidates)
        for frame,receipt in frames.items():
            if frame in existing:continue  # Preserve earlier semantic/purpose proofs.
            if not receipt.get('candidate_only') or receipt['kind']!='action':continue
            anchor=receipt.get('anchor',receipt['head']);end=receipt['end']
            parent=frame-1
            mentioned=(parent>=0 and self.lemma(self.tokens[parent]) in NOMINAL_MENTION_CARRIERS
                and self.surfaces[frame].endswith('ing') and self.uninterrupted(parent,end)
                and nominal_realization(self.tokens,self.surfaces,self.caption,self.matches,self.parser,
                    parent,self.frame_adverbs(),allow_fragment=True,allow_finite_context=True))
            if mentioned:
                receipt=dict(receipt,kind='mention',carrier=parent)
                self.nominal_frames[parent]=receipt
                self.candidates=[c for c in self.candidates if not parent<=c.trigger_idx<=end]
            else:
                self.nominal_frames[frame]=receipt
                self.candidates=[replace(c,trigger_span_start=min(frame,c.trigger_span_start),trigger_span_end=end) if c.trigger_idx==anchor else c
                    for c in self.candidates if c.trigger_idx==anchor or not frame<=c.trigger_idx<=end]

    def _to_complements(self):
        """A bare recognized predicate does not prove a spatial noun argument.

        A determined/side-qualified NP is handled by the existing noun writer.
        Otherwise reserve the unresolved scope from preceding cores only. A
        separately selected predicate keeps its own words and admission policy.
        """
        from .lexical_forms import vocabulary
        bases,_=vocabulary()
        carriers=set(action_name_tables(self.concepts,only=('nominal',))['nominal'])
        t,s=self.tokens,self.surfaces
        retired=set()
        for candidate in self.candidates:
            first=candidate.trigger_span_start
            if (first>0 and s[first-1] in {'to','and','or'}
                    and s[first]==self.lemma(t[first])
                    and nominal_carrier_guarded(t,s,self.caption,self.matches,self.parser,first,self.frame_adverbs())):
                retired.add(candidate.trigger_idx)
        if retired:
            old=[c for c in self.candidates if c.trigger_idx in retired]
            # A guarded predicate cannot leave its explicitly nominal posture
            # complement behind as an independent achieved action. Reuse the
            # complete posture NP proof, without extending assertion scope.
            for candidate in old:
                prep=candidate.trigger_span_end+1
                while prep<len(s) and s[prep] in self.frame_adverbs()|self.parser.MANNER_WORDS:
                    prep+=1
                if prep>=len(s) or s[prep] not in {'in','from','to','into'}:continue
                found=self.posture_expression(prep,syntax_only=True)
                if found is None or not self.uninterrupted(candidate.trigger_idx,found[1]):continue
                form,end,_,_=found
                retired.update(c.trigger_idx for c in self.candidates
                    if form<=c.trigger_idx<=end and (c.extra_slots or {}).get('posture_complement'))
            self.candidates=[c for c in self.candidates if c.trigger_idx not in retired]
            self.instrument_frames={k:v for k,v in self.instrument_frames.items() if v['owner'] not in retired}
            for candidate in old:
                self._reserve_unselected_scope(candidate.trigger_span_start,candidate.trigger_span_end+1,
                    rule='role_bound_guarded_to_complement')
        for start,word in enumerate(t[:-1]):
            core=start+1
            if (word!='to' or s[core] not in bases|set(self.parser.BODY_PART_CANONICAL)|carriers
                    or s[core]!=self.lemma(t[core])
                    or not self.uninterrupted(start,core)):continue
            # A nominal reference head supplies positive noun evidence even
            # without a determiner: to shoulder height / to head level.
            if (t[core] in self.parser.BODY_PART_CANONICAL
                    and s[core+1:core+2] in (['height'],['level'],['length'])
                    and self.uninterrupted(core,core+1)):continue
            if start in self.object_nps:continue
            selected=any(c.trigger_span_start==core for c in self.candidates)
            boundary=core if selected else core+1
            while (boundary<len(t) and self.uninterrupted(start,boundary)
                    and t[boundary] not in BOUNDARIES|{'and','or'}
                    and not any(c.trigger_span_start==boundary for c in self.candidates)):
                boundary+=1
            indices=tuple(range(start,boundary))
            for peer in self.candidates:
                if peer.trigger_idx>=start:continue
                self.blocked[peer.trigger_idx].update(indices)
                self.unresolved[peer.trigger_idx].append((indices,'role_bound_unresolved_to_complement'))

    def _reserve_unselected_scope(self,start,boundary,*,rule):
        """An unselected predicate cannot donate its tail to a live owner.

        Keep complete body coordination together, but stop at a genuine next
        predicate/clause. Reservations assert neither body facts nor an actor.
        """
        while (boundary<len(self.tokens) and self.uninterrupted(start,boundary)
                and self.tokens[boundary] not in BOUNDARIES|{'and','or'}
                and not any(c.trigger_span_start==boundary for c in self.candidates)):
            if self.tokens[boundary]=='with':
                items=self.body_np(boundary+1,len(self.tokens)-1)
                if items and self.uninterrupted(start,items[-1][0]):
                    boundary=items[-1][0]+1
                    continue
            boundary+=1
        indices=tuple(range(start,boundary))
        for peer in self.candidates:
            self.blocked[peer.trigger_idx].update(indices)
            self.unresolved[peer.trigger_idx].append((indices,rule))
        self.candidates=[c for c in self.candidates if c.trigger_idx!=start]

    def _instruments(self):
        """One closed purpose frame settles syntax, admission and arguments.

        NP syntax survives a failed assertion; it never licenses a core or a
        body fact by itself. Complete body and tool prefixes share predicate
        proof, while only explicit body items supply effectors. Existing
        unknown determined-body frames retain their conservative fallback.
        """
        from .caption_frames import (OBJECT_DESCRIPTORS,NOMINAL_OBJECT_GOVERNORS,
            BARE_OBJECT_VALENCE,object_np_reader,nominal_member_candidates)
        from .lexical_forms import NON_PREDICATE_SURFACES,vocabulary
        from .manner_expressions import quoted_source
        p,s,t=self.parser,self.surfaces,self.tokens
        knowledge=action_nominal_knowledge(p,self.concepts)
        names=LOCOMOTION|{v for row in knowledge.values() for pair in row.items() for v in pair}
        bases,_=vocabulary()
        stop=BOUNDARIES|RELATION_OPENERS|NOUN_DETERMINERS|p.SIDE_WORDS|p.AUX_WORDS|p.PEOPLE_WORDS|{
            'and','or','he','she','they','it','still','up','down','out','back'}
        adverbs=(p.MANNER_WORDS|self.frame_adverbs())-set(DIRECTIONS)-p.SIDE_WORDS
        for start,raw in enumerate(s):
            if self.lemma(t[start])!='use':continue
            asserted=(not quoted_source(self,start) and nominal_realization(
                t,s,self.caption,self.matches,p,start,self.frame_adverbs(),explicit_other_subject=True))
            items=self.body_np(start+1,len(t)-1)
            head=items[-1][0] if items else None
            certified_tool=self.object_nps.get(start) if not items else None
            if certified_tool is not None:head=certified_tool[1]
            reader=object_np_reader(self)
            prefix=None
            if head is None:
                prefix=reader(start+1,domain='instrument')
                if prefix is not None:head=prefix[1]
            if head is None:
                # Preserve the old bounded using-adjunct fallback. It supplies
                # no new tool-purpose predicate without complete NP evidence.
                j=start+1
                if j>=len(s) or s[j] not in NOUN_DETERMINERS:continue
                j+=1
                while j<len(s) and s[j] in OBJECT_DESCRIPTORS:j+=1
                if (j>=len(s) or t[j] in names|stop|set(p.BODY_PART_CANONICAL)|NOMINAL_SCOPE_GUARDS
                        or not s[j].isalpha() or s[j].endswith(('ing','ed','ly'))):continue
                head=j
            if not self.uninterrupted(start,head):continue
            complete_tool=not items and (certified_tool is not None or prefix is not None)
            if complete_tool:
                # A certified instrument owns its noun members even when its
                # later purpose cannot be admitted. Do this before binding.
                noun={start:(None,head)}
                self.object_nps.update(noun)
                members=nominal_member_candidates(self,noun)
                self.candidates=[c for c in self.candidates if c.trigger_idx not in members]
            end=head+1
            if end<len(s) and self.uninterrupted(head,end) and s[end]=='to':
                core=end+1
                while core<len(s) and s[core] in adverbs and self.uninterrupted(end,core):core+=1
                if core>=len(s) or not self.uninterrupted(start,core):continue
                following=next((c for c in self.candidates if c.trigger_span_start==core),None)
                activity=self.nominal_frames.get(core)
                verified_activity=(following is not None and activity is not None
                    and activity.get('purpose_owner')==start and activity.get('anchor')==core
                    and (items or certified_tool is not None))
                recognized=(s[core] in bases|BARE_OBJECT_VALENCE|NOMINAL_OBJECT_GOVERNORS
                    and s[core]==self.lemma(t[core]))
                object_start=following.trigger_span_end+1 if following is not None else core+1
                receipt=None if verified_activity else reader(object_start,bare=recognized,
                    selected=s[core] in BARE_OBJECT_VALENCE)
                if receipt is not None:
                    anchor=following.trigger_idx if following is not None else core
                    noun={anchor:(None,receipt[1])}
                    self.object_nps.update(noun)
                    members=nominal_member_candidates(self,noun)
                    self.candidates=[c for c in self.candidates if c.trigger_idx not in members]
                    for peer in self.candidates:
                        self.blocked[peer.trigger_idx].update(range(object_start,receipt[1]+1))
                if not asserted:
                    if recognized or following is not None or verified_activity:
                        if following is not None:
                            self.candidates=[c for c in self.candidates if c.trigger_idx!=following.trigger_idx]
                        self._reserve_unselected_scope(start,receipt[1]+1 if receipt else core+1,
                            rule='role_bound_unasserted_purpose_scope')
                    continue
                blocked=(stop|NON_PREDICATE_SURFACES|p.MANNER_WORDS|self.frame_adverbs()
                    |((NOMINAL_SCOPE_GUARDS|p.NON_PHYSICAL_OPEN_VOCAB_VERBS|NOMINAL_OBJECT_GOVERNORS)-BARE_OBJECT_VALENCE))
                if s[core] in blocked:
                    if following is not None:
                        self.candidates=[c for c in self.candidates if c.trigger_idx!=following.trigger_idx]
                    self._reserve_unselected_scope(start,receipt[1]+1 if receipt else core+1,
                        rule='role_bound_unselected_purpose_scope')
                    continue
                if verified_activity:activity['purpose_verified']=True
                if following is None:
                    positive=(recognized and receipt is not None)
                    # Existing body+bare+determined-object admission is kept;
                    # extending to bare plurals/tools needs the shared proof.
                    legacy=(bool(items) and s[core].isalpha() and len(s[core])>=3
                        and s[core]==t[core] and s[core] not in NOMINAL_SCOPE_GUARDS
                        and not s[core].endswith(('ing','ed'))
                        and core+2<len(s) and s[core+1] in NOUN_DETERMINERS
                        and self.uninterrupted(core,core+2) and s[core+2] not in stop-p.PEOPLE_WORDS)
                    if not positive and not legacy:
                        unselected_tool=(complete_tool and s[core].isalpha() and len(s[core])>=3
                            and s[core]==t[core] and s[core] not in stop|NON_PREDICATE_SURFACES|NOMINAL_SCOPE_GUARDS
                            and not s[core].endswith(('ing','ed')))
                        if recognized or unselected_tool:
                            self._reserve_unselected_scope(start,core+1,rule='role_bound_unselected_purpose_scope')
                        continue
                    following=p.TriggerCandidate(trigger_idx=core,canonical_verb=s[core],
                        trigger_span_start=core,trigger_span_end=core)
                    self.candidates.append(following)
                anchor=following.trigger_idx
                if receipt is not None:
                    # A newly admitted owner also needs the NP reservation;
                    # it was not present when the earlier peers were masked.
                    self.blocked[anchor].update(range(object_start,receipt[1]+1))
                self.instrument_frames[start]={'kind':'body_purpose' if items else 'tool_purpose',
                    'head':head,'owner':anchor,'items':items}
                self.candidates=[replace(c,trigger_span_start=start) if c.trigger_idx==anchor else c
                                 for c in self.candidates if c.trigger_idx!=start]
            else:
                if not asserted:continue
                # A finite/progressive independent use is not a connector.
                if (raw!='using' or start==0 or t[start-1] in p.AUX_WORDS|BOUNDARIES|{'and','or'}
                        or end<len(s) and self.uninterrupted(head,end)
                        and s[end] not in BOUNDARIES|RELATION_OPENERS|{'and','or'}):continue
                owner=next((c for c in reversed(sorted(self.candidates,key=lambda c:c.trigger_idx))
                            if c.trigger_span_end<start),None)
                if owner is None:continue
                gap=t[owner.trigger_span_end+1:start]
                if (any(w not in p.MANNER_WORDS|self.frame_adverbs()|set(DIRECTIONS)|p.SIDE_WORDS for w in gap)
                        or re.search(r'[.!?;:]',self.caption[self.matches[owner.trigger_span_end].end():self.matches[start].start()])):continue
                self.instrument_frames[start]={'kind':'using_adjunct','head':head,'owner':owner.trigger_idx,'items':items}
                self.candidates=[c for c in self.candidates if c.trigger_idx not in {start,head}]
        unverified={f['anchor'] for f in self.nominal_frames.values()
                    if f.get('purpose_owner') is not None and not f.get('purpose_verified')}
        self.candidates=[c for c in self.candidates if c.trigger_idx not in unverified]
        for i in unverified:
            self.projections.pop(i,None)
            self.nominal_frames[i]['kind']='unverified_purpose'
        self.candidates.sort(key=lambda c:c.trigger_idx)

    def raw(self, lo, hi):
        return self.caption[self.matches[lo].start():self.matches[hi].end()]

    def lemma(self,token):
        from .lexical_forms import canonical_lemma
        return canonical_lemma(token,self.parser)

    def frame_adverbs(self):
        """Shared positive lexical knowledge, not an attachment certificate."""
        if getattr(self,'manner_expressions',False):
            from .manner_expressions import ADVERBS
            return FRAME_ADVERBS | ADVERBS
        return FRAME_ADVERBS

    def explicit_pair_relation(self, previous, current):
        """A closed simultaneous cue on a final-core pair, never an and rule.

        None means no new claim; a record with relation=None records an explicit
        conflict and prevents the ordinary inference from silently choosing it.
        This transient receipt does not introduce public relation types/graphs.
        """
        from .manner_expressions import quoted_source
        cores=self.candidates
        left=next((c for c in cores if c.trigger_idx==previous),None)
        right=next((c for c in cores if c.trigger_idx==current),None)
        if left is None or right is None or left.trigger_span_end>=right.trigger_span_start:
            return None
        s=self.surfaces
        # A hard clause boundary is stronger than a nearby keyword.
        if re.search(r'[.!?;]',self.caption[self.matches[left.trigger_idx].end():self.matches[right.trigger_idx].start()]):
            return None
        start=left.trigger_span_start
        while start>0:
            if (s[start-1] in BOUNDARIES or re.search(r'[.!?;]',self.caption[
                    self.matches[start-1].end():self.matches[start].start()])):
                break
            start-=1
        following=next((c.trigger_span_start for c in cores if c.trigger_idx>current),len(s))
        end=following
        for j in range(right.trigger_span_end+1,following):
            if s[j] in BOUNDARIES or re.search(r'[.!?;]',self.caption[
                    self.matches[j-1].end():self.matches[j].start()]):
                end=j;break
        markers=[]
        for j in range(start,end):
            size=4 if s[j:j+4]==['at','the','same','time'] else 1 if s[j]=='simultaneously' else 0
            if not size or j+size>end or not self.uninterrupted(j,j+size-1) or quoted_source(self,j):
                continue
            stop=j+size
            suffix=j>right.trigger_span_end
            gap=left.trigger_span_end<j and stop<=right.trigger_span_start
            leading=stop<=left.trigger_span_start
            if not (suffix or gap or leading):continue
            if suffix and stop<len(s) and not (s[stop] in BOUNDARIES|{'and'} or re.search(
                    r'[.!?;,]',self.caption[self.matches[stop-1].end():self.matches[stop].start()])):
                continue  # e.g. the same time OF DAY is a non-closed temporal NP.
            if gap and any(t not in self.parser.PEOPLE_WORDS | self.parser.AUX_WORDS | {
                    'he','she','they','a','an','the'} for t in s[stop:right.trigger_span_start]):
                continue
            guards={'not','never','without','almost','nearly','perhaps','maybe','if','whether',
                    'will','would','might','may','could','pretend'}
            local=s[start:end]
            if any(t in guards or t.endswith("n't") for t in local):continue
            markers.append((j,stop))
        if len(markers)!=1:return None
        gap=s[left.trigger_span_end+1:right.trigger_span_start]
        # Exact cues disagree: preserve uncertainty, not precedence by scan order.
        if any(t in {'then','before','after','circlethen'} for t in gap):
            return {'relation':None,'basis':'conflicting_explicit_temporal_cues','cue':markers[0]}
        if 'and' not in gap:return None
        group=[c for c in cores if start<=c.trigger_idx<end]
        if [c.trigger_idx for c in group]!=[previous,current]:
            return None  # No guessed expansion across a three-way coordination.
        return {'relation':'parallel','basis':'closed_explicit_pair_cue','cue':markers[0]}

    def fact(self, owner, field, value, lo, hi, role, *, reserve=True, head_index=None):
        fact = Fact(field, value, tuple(range(lo, hi + 1)), role, head_index)
        self.facts[owner].append(fact)
        if reserve:
            self.blocked[owner].update(fact.indices)
        return fact

    def finalize(self, candidates, replacement_receipts=None):
        """Validate ownership once, after pruning and bounded repeat recovery.

        Only the recognizer which replaced a core can license reassignment.
        An ordinary discarded candidate does not donate facts to its neighbor.
        Removed core components are not inherited as another core's reserves.
        """
        if self.finalized:
            raise ValueError("role_plan_already_finalized")
        prior = {c.trigger_idx: c for c in self.candidates}
        selected = {c.trigger_idx: c for c in candidates}
        if len(selected) != len(candidates):
            raise ValueError("duplicate_final_core_anchor")
        receipts = replacement_receipts or {}
        starts = {}
        for old in sorted(prior.keys() - selected.keys()):
            receipt = receipts.get(old, {})
            target = receipt.get("replacement")
            source = prior[old]
            dest = selected.get(target)
            boundary = receipt.get("expression_start")
            licensed = (dest is not None and receipt.get("rule") == "concrete_motion_replaces_generic"
                        and isinstance(boundary, int) and source.trigger_span_end < boundary <= dest.trigger_idx
                        and self.tokens[boundary] == "in" and old < target
                        and not re.search(r"[.!?;]", self.caption[
                            self.matches[source.trigger_span_end].end():self.matches[dest.trigger_idx].start()])
                        and not any(t in BOUNDARIES | self.parser.PEOPLE_WORDS | {"he", "she", "they", "someone"}
                                    for t in self.tokens[source.trigger_span_end + 1:dest.trigger_idx]))
            original_facts = self.facts.get(old, [])
            fs = []
            if licensed:
                for f in original_facts:
                    indices = tuple(i for i in f.indices if i < boundary)
                    literal = self.raw(indices[0], indices[-1]).lower() if indices else ""
                    # A clipped source must still support any literal reference
                    # or qualifier; do not silently keep a value from outside it.
                    supported = not isinstance(f.value, dict) or all(
                        str(f.value[k]).lower() in literal for k in ("reference", "qualifier", "degree") if k in f.value)
                    if indices and supported and (f.head_index is None or f.head_index < boundary):
                        fs.append(replace(f, indices=indices))
                    else:
                        self.orphaned.append(f)
            if licensed and fs:
                self.facts[target].extend(fs)
                self.rebound[target].extend(fs)
                self.blocked[target].update(self.blocked.get(old, set()) - set(self.components.get(old, ())))
                self.unresolved[target].extend(self.unresolved.get(old, []))
                starts[target] = min(starts.get(target, dest.trigger_span_start), source.trigger_span_start)
            else:
                if not licensed:
                    self.orphaned.extend(original_facts)
                self.orphaned.extend(Fact("body_parts", None, indices, "unresolved")
                                     for indices, _ in self.unresolved.get(old, []))
        for mapping in (self.facts, self.blocked, self.unresolved, self.projections, self.rebound):
            for old in set(mapping) - selected.keys():
                del mapping[old]
        for anchor, indices in self.components.items():
            self.blocked[anchor].difference_update(indices)
        self.components = {}
        # Do not recreate dead owners while clearing component reservations.
        self.blocked = defaultdict(set, {i: v for i, v in self.blocked.items() if i in selected})
        self.candidates = [replace(c, trigger_span_start=starts.get(c.trigger_idx, c.trigger_span_start))
                           for c in candidates]
        if not self.manner_expressions:
            self.prefix_modifiers()
        self._components()
        if self.manner_expressions:
            from .manner_expressions import collect
            collect(self)
        # A grammatical NP may retain text for one already admitted core.
        # Apply this only after semantic binding: it must neither enlarge the
        # lexical trigger nor license a carrier, slot, or unknown action name.
        from .caption_frames import modifier_only_nominal
        for frame in self.nominal_frames.values():
            if not modifier_only_nominal(frame) or frame['carrier'] in selected:
                continue
            noun_start = frame['modifier_span'][1] + 1
            heads = [c for c in self.candidates
                     if noun_start <= c.trigger_idx <= frame['end']
                     and noun_start <= c.trigger_span_start <= c.trigger_span_end <= frame['end']]
            if len(heads) == 1:
                core = heads[0]
                self.prefix_starts[core.trigger_idx] = min(
                    self.prefix_starts.get(core.trigger_idx, core.trigger_span_start), frame['carrier'])
        for owner, fs in self.facts.items():
            if owner not in selected or any(not f.indices or min(f.indices) < 0
                    or max(f.indices) >= len(self.tokens) or (f.head_index is not None and
                    (not 0 <= f.head_index < len(self.tokens) or self.tokens[f.head_index] not in
                     (self.configuration_body if f.field == 'manner_state' else self.parser.BODY_PART_CANONICAL)))
                    for f in fs):
                raise ValueError("invalid_final_role_binding")
            field_order = {field: i for i, field in enumerate(dict.fromkeys(f.field for f in fs))}
            # Order multi-values by source, without changing the writer's field
            # order or losing the head linking a part to its own side.
            fs.sort(key=lambda f: (field_order[f.field], min(f.indices), max(f.indices)))
        self.finalized = True

    def argument(self, owner, head, side_index=None, *, plural=False, role="effector"):
        """One body mention supplies coupled part/side facts for known frames."""
        if any(f.field == "body_parts" and f.head_index == head for f in self.facts[owner]):
            return
        self.fact(owner, "body_parts", self.parser.BODY_PART_CANONICAL[self.tokens[head]],
                  head, head, role, head_index=head)
        if side_index is not None:
            self.fact(owner, "side", self.tokens[side_index], side_index, side_index,
                      role, head_index=head)
        elif plural:
            self.fact(owner, "side", "both", head, head, role, head_index=head)

    def relation_attachment(self, candidate, index, reserved, end):
        """Bounded direct PP receipt shared by support and spatial projection.

        Noun objects may precede a direct spatial PP, but do not prove bodily
        self-support. An earlier unowned PP prevents skipping to its nested PP.
        A positively recognized instrumental body NP is not such a barrier.
        """
        prefix = [i for i in range(candidate.trigger_span_end+1, index) if i not in reserved]
        modifiers = set(DIRECTIONS) | self.parser.MANNER_WORDS | self.frame_adverbs() | {"left", "right"}
        direct_support = (self.uninterrupted(candidate.trigger_span_end, index)
                          and all(self.tokens[i] in modifiers for i in prefix))
        for i in prefix:
            instrument = instrumental_marker(self.tokens[i], self.surfaces[i])
            if self.tokens[i] not in RELATION_OPENERS and not instrument:
                continue
            if instrument:
                items = self.body_np(i+1, index-1)
                if items and all(j in reserved or self.tokens[j] in modifiers
                                 for j in range(items[-1][0]+1, index)):
                    continue
            return False, False
        # A determined anatomy-shaped noun with an owner/compound is not a
        # certified human body mention (leg of a chair; hand rail).
        items = self.body_np(index+1, end)
        if items and self.tokens[items[-1][0]+1:items[-1][0]+2] in (["of"], ["rail"]):
            return False, False
        return True, direct_support

    def body_np(self, start, end, *, configuration=False, attributes=()):
        """Bounded body NP items; no arbitrary jump to a body word in the tail."""
        result, i = [], start
        anatomy = self.configuration_body if configuration else self.parser.BODY_PART_CANONICAL
        while i <= end:
            single = self.tokens[i:i + 2] == ["one", "of"]
            both_of = self.tokens[i:i + 2] == ["both", "of"]
            subset_start = i
            if single or both_of:
                i += 2
            begin = i
            qualifiers, descriptors = ([subset_start] if both_of else []), []
            while i <= end and (self.tokens[i] in DETERMINERS | {"left", "right", "one", "other"}
                               or self.surfaces[i] in BODY_DESCRIPTORS|BODY_ATTRIBUTE_FORMS|BODY_NP_QUALITIES|set(attributes)):
                single = single or self.tokens[i] == "one"
                if self.tokens[i] in {"left", "right", "both"}:
                    qualifiers.append(i)
                if self.surfaces[i] in BODY_DESCRIPTORS:
                    descriptors.append(i)
                i += 1
            if i > end or self.tokens[i] not in anatomy or not self.uninterrupted(begin, i):
                break
            side = qualifiers[0] if len({self.tokens[j] for j in qualifiers}) == 1 else None
            plural = not single and not qualifiers and self.surfaces[i] in {
                "hands", "arms", "legs", "feet", "knees", "elbows", "forearms", "shoulders", "ankles", "hips",
                *(('palms',) if configuration else ())}
            result.append((i, side, plural))
            if self.tokens[i] == "body" and descriptors:
                self.body_regions[i] = {"region": self.surfaces[descriptors[-1]], "region_index": descriptors[-1]}
            head = i
            i += 1
            if i > end or self.tokens[i] != "and" or not re.fullmatch(
                    r"\s*,?\s*", self.caption[self.matches[head].end():self.matches[i].start()]):
                break
            i += 1
        return result

    def body_np_start(self, head, floor, *, configuration=False, attributes=()):
        """Reuse the same NP recognizer for state/argument scope and side."""
        begin = head
        scope=self.configuration_scopes.get(head)
        if scope and scope['preposed']:
            from .caption_frames import BODY_STATE_DEGREES
            attributes=set(attributes)|{self.surfaces[scope['predicate']]}|BODY_STATE_DEGREES
        while begin > floor and (self.tokens[begin-1] in DETERMINERS | {"left", "right", "one", "of", "other"}
                                 or self.surfaces[begin-1] in BODY_DESCRIPTORS|BODY_ATTRIBUTE_FORMS|BODY_NP_QUALITIES|set(attributes)):
            begin -= 1
        items = self.body_np(begin, head, configuration=configuration,attributes=attributes)
        return (begin, items[-1]) if items and items[-1][0] == head else (head, None)

    def foot_measure(self, candidate, begin, head):
        prefix = self.tokens[begin:head]
        return (candidate.canonical_verb in LOCOMOTION | {"move", "rise"}
                and self.parser.BODY_PART_CANONICAL[self.tokens[head]] == "foot"
                and any(t in {"one", "a", "an"} for t in prefix)
                and not any(t in POSSESSIVES | {"left","right","both"} for t in prefix))

    def direct_body_start(self, candidate, end, reserved):
        """Cross only bounded motion-particle/body-NP frames, not arbitrary PPs.

        The semantic class supplies no body identity. Actual paired body heads
        must still be explicit and unreserved. CONTACTS use their target path.
        """
        begin = candidate.trigger_span_end + 1
        motion = TRANSFERS | {'kick', 'stretch', 'reach', 'extend', 'push', 'pull', 'swing'}
        if candidate.canonical_verb not in motion:
            return begin
        start = begin
        anchors = {c.trigger_idx for c in self.candidates}
        while (start <= end and start < begin + 2 and self.tokens[start] in BODY_OBJECT_PARTICLES
               and start not in reserved and start not in anchors):
            start += 1
        if start == begin or start > end or not self.uninterrupted(candidate.trigger_span_end, start):
            return begin
        items = self.body_np(start, end)
        if not items or any(self.tokens[head+1:head+2] in (['of'], ['rail']) for head,_,_ in items):
            return begin
        return start

    def owner(self, idx, *, adjunct=False):
        for c in reversed(self.candidates):
            if c.trigger_idx >= idx or c.trigger_idx in self.removed:
                continue
            if self.uninterrupted(c.trigger_span_end, idx):
                return c
            if adjunct and not re.search(r"[.!?;]", self.caption[
                    self.matches[c.trigger_span_end].end():self.matches[idx].start()]) and not any(
                    t in self.parser.PEOPLE_WORDS | {"he", "she", "they"}
                    for t in self.tokens[c.trigger_span_end + 1:idx]):
                return c
        return None

    def _sources(self, receipts):
        for idx, r in receipts.items():
            found=self.posture_expression(r['start'])
            if found is None or (found[0],found[1])!=(idx,r['end']):continue
            owner = next((c for c in self.candidates
                          if c.trigger_span_start <= r["governor"] <= c.trigger_span_end), None)
            if (owner is not None and nominal_realization(self.tokens,self.surfaces,self.caption,self.matches,
                    self.parser,owner.trigger_span_start,self.frame_adverbs(),allow_fragment=True,
                    prior_frames=self.nominal_frames)):
                self.fact(owner.trigger_idx, "source_state", found[3],
                          r["start"], r["end"], "source_state")

    def _prepare_posture_nps(self):
        """Certify NP syntax before object/head admission, never actor truth.

        Explicit posture heads make internal posture words nominal modifiers.
        A bare posture noun keeps its candidate until a role is certified.
        Outside writers cannot appropriate either NP's internal descriptors.
        """
        from .caption_frames import POSTURE_NP_HEADS
        from .caption_frames import nominal_tail_closed
        from .manner_expressions import quoted_source
        self.posture_nps={}
        retired=set()
        for prep,word in enumerate(self.tokens):
            if word not in {'from','to','into'}:continue
            found=self.posture_expression(prep,syntax_only=True)
            if found is None:
                # A complete anatomy NP with a posture head has syntax even
                # without a registered posture identity. Reserve its words;
                # do not invent an actor state, effector or physical target.
                items=self.body_np(prep+1,len(self.tokens)-1)
                end=items[-1][0]+1 if items else len(self.tokens)
                if (end<len(self.tokens) and self.tokens[end] in POSTURE_NP_HEADS
                        and self.uninterrupted(prep,end)
                        and nominal_tail_closed(self.surfaces,self.caption,self.matches,end,
                            BOUNDARIES|RELATION_OPENERS|{'and','for'})):
                    for c in self.candidates:
                        if not prep<c.trigger_idx<=end:
                            self.blocked[c.trigger_idx].update(range(prep,end+1))
                continue
            form,end,_,_=found
            inside=[c for c in self.candidates if form<=c.trigger_idx<=end
                    and prep<c.trigger_span_start<=c.trigger_span_end<=end]
            if any(c.canonical_verb not in self.concepts for c in inside):continue
            self.posture_nps[prep]=found
            if self.tokens[end] in POSTURE_NP_HEADS:
                retired.update(c.trigger_idx for c in inside)
                # Some early candidates absorb the whole carrier prefix into
                # a posture complement. Scope must be tested at its NP head,
                # not before that prefix (which misses its own negation).
                retired.update(c.trigger_idx for c in self.candidates
                    if form<=c.trigger_idx<=end and (c.extra_slots or {}).get('posture_complement')
                    and c.trigger_span_start<=prep and c.canonical_verb in self.concepts
                    and (nominal_scope_guarded(self.tokens,self.caption,self.matches,self.parser,form,
                            prior_frames=self.nominal_frames) or quoted_source(self,form)))
            for c in self.candidates:
                if not form<=c.trigger_idx<=end:
                    self.blocked[c.trigger_idx].update(range(prep,end+1))
        self.removed.update(retired)
        self.candidates=[c for c in self.candidates if c.trigger_idx not in retired]

    def posture_expression(self, prep, *, syntax_only=False):
        """One closed actor-posture NP; registered names, not bare-form guessing."""
        from .manner_expressions import quoted_source
        t,s=self.tokens,self.surfaces
        from .action_concepts import posture_np_head
        determined=prep+1<len(t) and t[prep+1] in DETERMINERS
        found=posture_np_head(t,s,prep+1,self.concepts,determiners=DETERMINERS,allow_bare=determined)
        if found is None:return None
        j,end,core,quality=found
        people=self.parser.PEOPLE_WORDS|{'he','she','they','i','we','you'}
        subject=end+1
        if subject<len(t) and t[subject] in DETERMINERS:subject+=1
        front_subject=t[prep] in {'from','in'} and subject<len(t) and t[subject] in people
        # A person in a posture raises ... closes at the real next predicate;
        # a posture position sign/book does not close merely at position.
        subject_prefix=self.posture_subject_prefix(prep)
        next_core=any(c.trigger_span_start==end+1 for c in self.candidates)
        from .caption_frames import nominal_tail_closed
        if (not nominal_tail_closed(s,self.caption,self.matches,end,BOUNDARIES|RELATION_OPENERS|{'and','for'})
                and not front_subject and not (subject_prefix and next_core)):
            return None
        if not self.uninterrupted(prep,end) or not syntax_only and quoted_source(self,prep):return None
        value={'value':(self.concepts[core]['held_forms'] or [core])[0]}
        if quality<j:value['qualifier']=self.raw(quality,j-1)
        return j,end,core,value

    def posture_subject_prefix(self, index):
        """A bounded clause-initial person subject, not the nearest person word."""
        start=index
        while start>max(0,index-3) and self.surfaces[start-1] in {'still','whilst','while','am','is','are','was','were'}:
            start-=1
        if start==0 or self.tokens[start-1] not in self.parser.PEOPLE_WORDS|{'he','she','they','i','we','you'}:
            return False
        start-=1
        if start>0 and self.tokens[start-1] in DETERMINERS:start-=1
        return start==0 or bool(re.search(r'[.!?;]',self.caption[
            self.matches[start-1].end():self.matches[start].start()]))

    def _postures(self):
        """Strong posture meaning/use before lifetime, spans and slot writers.

        The existing registry supplies all families. Closed NPs are not bare
        to-infinitives or proof that an object has the actor's posture. Static
        evidence cannot be inferred from -ing or finite morphology alone.
        """
        from .manner_expressions import quoted_source
        t,s=self.tokens,self.surfaces
        degrees={'very','quite','almost','nearly','completely','perfectly','entirely'}
        transitions=LOCOMOTION | {'move','rise','return','go','come','land','transition'} | set(self.concepts)
        transitions.update(label for spec in self.concepts.values() for label in spec['entry_particles'].values())
        completed={'stop','end','finish'}
        static_carriers={core for core,kind in MAINTENANCE_FRAMES.items()
                         if kind in {'intransitive','posture_location'}}
        reflexives={'himself','herself','themselves','yourself','myself','oneself','ourselves'}
        by_index={c.trigger_idx:c for c in self.candidates}
        updated={}

        def realized(c, *, fragment=False):
            return (not self.parser._body_subject_slots(t,c.trigger_span_start)
                    and nominal_realization(t,s,self.caption,self.matches,self.parser,c.trigger_span_start,
                        self.frame_adverbs(),allow_fragment=fragment)
                    and not quoted_source(self,c.trigger_idx))

        def claim(owner,field,value,prep,end,inside):
            if not any(f.field==field and set(range(prep,end+1))<=set(f.indices) for f in self.facts[owner]):
                self.fact(owner,field,value,prep,end,field)
            self.removed.update(c.trigger_idx for c in inside)

        def actor_gap(prior,prep,*,locomotor_support=False,actor_result=False):
            """Consume a complete argument corridor, never an enlarged scan.

            At most one direct argument, one instrument and one count phrase;
            complete grammar must account for every gap token. Thing pronouns
            need a positive source-control frame, never result/in permission.
            This proves posture attachment, not an effector or edit permission.
            """
            i=prior.trigger_span_end+1
            modifiers=degrees|self.parser.MANNER_WORDS|self.frame_adverbs()|BODY_OBJECT_PARTICLES
            direct=False;instrument=False;repetition=False;extended=False
            owned_support=False;displaced=False
            while i<prep:
                count=self.parser._repeat_adverb(t,i)
                if count is not None:
                    if repetition or count[0]>prep or count[1]<1:return False
                    repetition=True;extended=True;i=count[0]
                    continue
                if t[i] in modifiers:
                    # Out extends the support configuration; up/forward alone
                    # can instead lead those feet to a physical destination.
                    displaced=displaced or t[i]=='out'
                    i+=1
                    continue
                marker=instrumental_marker(t[i],s[i])
                if marker:
                    if instrument:return False
                    instrument=True;start=i;i+=1
                    receipt=self.instrument_frames.get(start,{})
                    items=(receipt['items'] if receipt.get('kind')=='using_adjunct'
                           and receipt['owner']==prior.trigger_idx and receipt['head']<prep
                           else self.body_np(i,prep-1))
                elif not direct and not instrument:
                    direct=True
                    if t[i] in reflexives:
                        i+=1
                        continue
                    if (t[i] in THING_PRONOUNS and t[prep]=='from'
                            and prior.canonical_verb in ACTOR_SOURCE_OBJECT_CORES):
                        extended=True;i+=1
                        continue
                    items=self.body_np(i,prep-1)
                    if actor_result and (t[i] not in POSSESSIVES or not items
                            or any(self.parser.BODY_PART_CANONICAL.get(t[h]) not in {'body','torso','hip'}
                                   for h,_,_ in items)):
                        return False
                    owned_support=(t[i] in POSSESSIVES and bool(items)
                        and all(self.parser.BODY_PART_CANONICAL.get(t[v[0]]) in {'hand','foot'} for v in items))
                else:return False
                if not items:return False
                i=items[-1][0]+1
            # New complete corridors cannot bridge punctuation or a reserved
            # purpose/mentioned scope merely because all words are recognized.
            return ((not extended or nominal_corridor(self.caption,self.matches,prior.trigger_span_end,prep)
                    and not set(range(prior.trigger_span_end+1,prep))&self.blocked[prior.trigger_idx])
                    and (not locomotor_support or prior.canonical_verb in LOCOMOTION
                         and owned_support and displaced and not instrument
                         and nominal_corridor(self.caption,self.matches,prior.trigger_span_end,prep)
                         and not set(range(prior.trigger_span_end+1,prep))&self.blocked[prior.trigger_idx]))

        def posture_owner(prep):
            # A still-unclassified bare source NP cannot become the governor
            # of the following endpoint. Its candidate is retired only after
            # positive role certification, unlike explicit position/pose heads.
            nominal={c.trigger_idx for first,(form,last,_,_) in self.posture_nps.items()
                     for c in self.candidates if form<=c.trigger_idx<=last
                     and first<c.trigger_span_start<=c.trigger_span_end<=last}
            return next((c for c in reversed(self.candidates) if c.trigger_idx<prep
                         and c.trigger_idx not in self.removed|nominal
                         and self.uninterrupted(c.trigger_span_end,prep)),None)

        def paired_goal(end):
            nxt=end+1
            if t[nxt:nxt+1] in (['on'],['in'],['at']):
                nxt+=1
                if t[nxt:nxt+1] and t[nxt] in DETERMINERS:nxt+=1
                begin=nxt
                while nxt<min(len(t),begin+2) and t[nxt] not in RELATION_OPENERS|BOUNDARIES|{
                        'and','or','he','she','they'}|self.parser.PEOPLE_WORDS|set(self.parser.BODY_PART_CANONICAL):
                    nxt+=1
                if nxt==begin:return None
            if t[nxt:nxt+1]!=['to'] or not self.uninterrupted(end,nxt):return None
            goal=self.posture_expression(nxt)
            if goal is None:return None
            if any(end<c.trigger_idx<nxt and c.trigger_idx not in self.removed for c in self.candidates):return None
            return nxt,goal

        for prep,word in enumerate(t):
            if word not in {'from','to','into','in'}: continue
            found=self.posture_expression(prep)
            if found is None: continue
            form,end,core,value=found
            inside=[c for c in self.candidates if prep<=c.trigger_idx<=end]
            posture=by_index.get(form)
            if any(not (form<=c.trigger_idx<=end and c.canonical_verb in self.concepts) for c in inside): continue
            prior=posture_owner(prep)
            gap=t[prior.trigger_span_end+1:prep] if prior else []
            support_result=(prior is not None and word in {'to','into'}
                            and actor_gap(prior,prep,locomotor_support=True))
            # An unqualified physical homograph is not an actor posture merely
            # because a target/preposition reader can find it. An independently
            # licensed locomotor support corridor supplies the missing control.
            if self.concepts[core].get('object_homograph') and form==end and not support_result:continue
            adjacent=(prior is not None and len(gap)<=2 and all(
                w in degrees|self.parser.MANNER_WORDS|{'back','up','down'} for w in gap))
            # An already-owned source receipt can bridge its own bounded
            # location PP. Never search through arbitrary words/new predicates.
            if prior is not None and not adjacent:
                for f in self.facts[prior.trigger_idx]:
                    if f.field!='source_state' or min(f.indices)!=prior.trigger_span_end+1: continue
                    tail=t[max(f.indices)+1:prep]
                    if tail[:1] in (['on'],['in'],['at']):
                        tail=tail[1:]
                        if tail and tail[0] in DETERMINERS: tail=tail[1:]
                        adjacent=(1<=len(tail)<=2 and not any(w in RELATION_OPENERS|BOUNDARIES|
                            set(self.parser.BODY_PART_CANONICAL)|self.parser.PEOPLE_WORDS|
                            {'and','he','she','they'} for w in tail))
            if (word=='in' and adjacent and prior.canonical_verb in static_carriers
                    and self.projections.get(prior.trigger_idx) not in {
                        v for spec in self.concepts.values() for v in spec['entry_particles'].values()}
                    and realized(prior,fragment=True)):
                self.projections[form]=self.concepts[core]['static_core']
                self.removed.update(c.trigger_idx for c in inside if c.trigger_idx!=form)
                if posture is not None:
                    self.removed.add(prior.trigger_idx)
                    updated[form]=replace(posture,trigger_span_start=prior.trigger_span_start,trigger_span_end=end)
                else:
                    # A registered nominal head need not have survived the
                    # generic verb detector (e.g. squat). The realized static
                    # carrier supplies the predicate; no guessed lexical verb.
                    updated[prior.trigger_idx]=replace(prior,trigger_idx=form,canonical_verb=core,
                        trigger_span_start=prior.trigger_span_start,trigger_span_end=end)
                continue
            if prior is not None and realized(prior):
                pair=paired_goal(end) if word=='from' else None
                if (pair is not None and actor_gap(prior,prep,actor_result=True)
                        and prior.canonical_verb in transitions|{'lower'}):
                    goal_prep,(goal_form,goal_end,goal_core,goal_value)=pair
                    # A bare object homograph lacks posture evidence. Explicit
                    # position/pose heads and unambiguous registered names do.
                    if not (self.concepts[core].get('object_homograph') and form==end
                            or self.concepts[goal_core].get('object_homograph') and goal_form==goal_end):
                        goal_inside=[c for c in self.candidates if goal_prep<=c.trigger_idx<=goal_end]
                        if all(goal_form<=c.trigger_idx<=goal_end and c.canonical_verb in self.concepts
                               for c in goal_inside):
                            claim(prior.trigger_idx,'source_state',value,prep,end,inside)
                            claim(prior.trigger_idx,'result_state',goal_value,goal_prep,goal_end,goal_inside)
                            continue
                reflexive_gap=[w for w in gap if w not in degrees|self.parser.MANNER_WORDS|{'back','up','down'}]
                self_lower=(prior.canonical_verb=='lower' and actor_gap(prior,prep) and
                    (not reflexive_gap or reflexive_gap in [[v] for v in reflexives]
                     or reflexive_gap[-1:] in (['body'],['torso']) and
                        all(w in POSSESSIVES|{'own','body','torso'} for w in reflexive_gap)))
                entry=self.projections.get(prior.trigger_idx) in {
                    label for spec in self.concepts.values() for label in spec['entry_particles'].values()}
                up_frame=prior.canonical_verb in {'get','get_up'} and (prior.canonical_verb=='get_up' or 'up' in gap)
                endpoint=(adjacent and (prior.canonical_verb in completed or up_frame or entry)
                    or self_lower and (word!='in' or 'down' in gap)
                    or adjacent and prior.canonical_verb in {'somersault','cartwheel'})
                vertical=any(w in {'up','down'} for w in t[prior.trigger_idx:prep])
                directed_entry=(prior.canonical_verb.split('_')[0] in DIRECTED_POSTURE_ENTRY_CORES
                                and vertical and actor_gap(prior,prep,actor_result=True))
                if ((word in {'to','into'} and (prior.canonical_verb in transitions
                        and actor_gap(prior,prep,actor_result=True) or support_result or directed_entry))
                        or word in {'to','into','in'} and endpoint):
                    claim(prior.trigger_idx,'result_state',value,prep,end,inside)
                    continue
                if word=='from' and actor_gap(prior,prep) and prior.canonical_verb not in {'remain','stay'}:
                    # Uncertified from-X-to-Y retains unresolved granularity.
                    if t[end+1:end+2]==['to'] and self.posture_expression(end+1) is not None:continue
                    claim(prior.trigger_idx,'source_state',value,prep,end,inside)
                    continue
                if (word=='in' and actor_gap(prior,prep) and prior.canonical_verb not in
                        set(self.concepts)|completed|{'remain','stay','lower','get','get_up'}):
                    claim(prior.trigger_idx,'manner_state',value,prep,end,inside)
                    continue
            leading=prep==0 or bool(re.search(r'[.!?;]',self.caption[
                self.matches[prep-1].end():self.matches[prep].start()]))
            if word in {'from','in'} and leading:
                following=next((c for c in self.candidates if c.trigger_idx>end),None)
                if following is None or not realized(following):
                    continue
                start=end+1
                if start<len(t) and t[start] in DETERMINERS: start+=1
                people=self.parser.PEOPLE_WORDS|{'he','she','they','i','we','you'}
                if start>=len(t) or t[start] not in people: continue
                tail=t[start+1:following.trigger_span_start]
                if (len(tail)>3 or any(w not in self.frame_adverbs()|self.parser.MANNER_WORDS|
                        {'is','are','was','were'} for w in tail)
                        or re.search(r'[.!?;]',self.caption[
                            self.matches[end].end():self.matches[following.trigger_idx].start()])):
                    continue
                if word=='from':
                    claim(following.trigger_idx,'source_state',value,prep,end,inside)
                elif posture is not None:
                    self.projections[form]=self.concepts[core]['static_core']
                    updated[form]=replace(posture,trigger_span_start=prep,trigger_span_end=end)
            elif word=='in' and posture is not None and self.posture_subject_prefix(prep):
                self.projections[form]=self.concepts[core]['static_core']
                updated[form]=replace(posture,trigger_span_start=prep,trigger_span_end=end)

        for original in self.candidates:
            i,core=original.trigger_idx,original.canonical_verb
            if core not in self.concepts or i in self.removed: continue
            c=updated.get(i,original);spec=self.concepts[core]
            initial=(i>0 and s[i] in spec['held_forms'] and not s[i].endswith('ing')
                     and self.lemma(t[i-1]) in {'start','begin'} and self.uninterrupted(i-1,i)
                     and self.realized_nominal_frame(i-1) and not quoted_source(self,i-1))
            copula=i-1
            while copula>max(0,i-4) and s[copula] in degrees|{'still'}:copula-=1
            copular_hold=(s[i] in spec['held_forms'] and not s[i].endswith('ing')
                and copula>=0 and t[copula] in {'am','is','are','was','were'}
                and self.posture_subject_prefix(copula) and self.uninterrupted(copula,i)
                and not quoted_source(self,i))
            if (not realized(c) and not initial and not copular_hold) or t[c.trigger_span_end] in {'exercise','exercises'}: continue
            suffix=c.trigger_span_end+1
            j=suffix
            while j<min(len(t),suffix+3) and s[j] in degrees and self.uninterrupted(i,j): j+=1
            entry=self.projections.get(i) in set(spec['entry_particles'].values())
            held_still=(s[i] in spec['held_forms'] and i>0 and t[i-1]=='still'
                        and not any(w in spec['entry_particles'] for w in t[i+1:c.trigger_span_end+2]))
            if copular_hold:
                self.projections[i]=spec['static_core']
                entry=False
                c=replace(c,trigger_span_start=min(copula,c.trigger_span_start))
            if not entry and held_still:
                self.projections[i]=spec['static_core']
                c=replace(c,trigger_span_start=min(i-1,c.trigger_span_start))
            if (not entry and j<len(t) and t[j] in {'still','motionless','stationary'}
                    and self.uninterrupted(i,j)):
                self.projections[i]=spec['static_core']
                c=replace(c,trigger_span_end=j)
            # A past posture after start is a given initial configuration,
            # unlike start crouching (entry/activity) or has crouched (perfect).
            if initial:
                self.projections[i]=spec['static_core']
                c=replace(c,trigger_span_start=i-1)
                self.removed.add(i-1)
            updated[i]=c
        # Same explicit subject, same family and an explicit maintained predicate:
        # keep the actual predicate anchor; do not merge separate clauses/actors.
        for c in self.candidates:
            i,core=c.trigger_idx,c.canonical_verb
            if core not in self.concepts or self.projections.get(i)!=self.concepts[core]['static_core']:
                continue
            attribute=by_index.get(i-2)
            if (attribute is not None and attribute.canonical_verb==core and i>=3
                    and s[i-2] in self.concepts[core]['held_forms'] and t[i-3] in DETERMINERS
                    and t[i-1] in self.parser.PEOPLE_WORDS and self.uninterrupted(i-3,i)
                    and self.projections.get(i-2)==self.concepts[core]['static_core']):
                self.removed.add(i-2)
        self.candidates=[updated.get(c.trigger_idx,c) for c in self.candidates if c.trigger_idx not in self.removed]

    def realized_nominal_frame(self, frame, *, explicit_other_subject=False):
        """Shared bounded realization guard; never a general actor/scope proof."""
        return nominal_realization(self.tokens,self.surfaces,self.caption,self.matches,self.parser,
            frame,self.frame_adverbs(),owner_present=(self.owner(frame) is not None
            if self.tokens[frame] in {'with','in'} else False),explicit_other_subject=explicit_other_subject,
            prior_frames=self.nominal_frames)

    def _generic_motion(self, mode):
        """Classify bounded generic NPs once, before arguments/windows/writers.

        The same receipts supply both output organizations. Concrete participles
        are not qualities: waving motion stays on the existing concrete path.
        Noun-shaped but unlicensed phrases reserve their evidence as unresolved,
        not as an executor of the nearest surviving predicate.
        """
        if mode not in GENERIC_BODY_MOTION_MODES:
            raise ValueError("unknown_generic_body_motion")
        body = self.parser.BODY_PART_CANONICAL
        qualities = getattr(self, 'motion_qualities', MOTION_QUALITIES)
        permitted = set(body) | DETERMINERS | BODY_DESCRIPTORS | qualities | {
            "left", "right", "one", "other", "of", "and"}
        for head, surface in enumerate(self.surfaces):
            if surface not in {"motion", "motions", "movement", "movements"}:
                continue
            start = head
            while start > 0 and self.surfaces[start-1] in permitted and self.uninterrupted(start-1, head):
                start -= 1
            if start == head:
                continue  # No positive NP evidence: finite "motions" is not banned.
            frame = start-1
            quality = [i for i in range(start, head) if self.surfaces[i] in qualities]
            begin = start
            while begin < head and self.surfaces[begin] in qualities | DETERMINERS:
                begin += 1
            items = self.body_np(begin, head-1) if begin < head else []
            if items and any(self.surfaces[i] not in qualities
                             for i in range(items[-1][0]+1, head)):
                items = []
            if not items and not quality:
                continue
            # This shape is a noun even if not currently asserted as an action.
            self.candidates = [c for c in self.candidates if not start <= c.trigger_idx <= head]
            end = head
            if head+1 < len(self.tokens) and self.tokens[head+1] in DIRECTIONS and self.uninterrupted(head, head+1):
                end += 1
            closed = (end+1 == len(self.tokens) or not self.uninterrupted(end,end+1)
                      or self.tokens[end+1] in BOUNDARIES | (RELATION_OPENERS-{"of"}) | {"and"})
            carrier = self.lemma(self.tokens[frame]) if frame >= 0 else None
            actual = (frame >= 0 and self.uninterrupted(frame,head) and closed
                      and carrier in {"with", "in", "make", "do", "perform"}
                      and self.realized_nominal_frame(frame,explicit_other_subject=True)
                      and (bool(items) or carrier in {"with","in"}))
            # An in-motion body NP is not certified as an independent activity;
            # explicit quality-only in/with phrases are whole-action manner.
            if not actual or items and carrier == "in":
                self.orphaned.append(Fact("body_parts", None, tuple(range(start,end+1)), "unresolved"))
                continue
            owner = self.owner(frame)
            if items and (carrier in {"make", "do", "perform"} or mode == "separate_event"):
                self.candidates = [c for c in self.candidates if c.trigger_idx != frame]
                c = self.parser.TriggerCandidate(trigger_idx=head,canonical_verb="move",
                    trigger_span_start=frame,trigger_span_end=head)
                self.candidates.append(c)
                self.candidates.sort(key=lambda c:c.trigger_idx)
                if carrier == "with":
                    self.adjunct_motion_anchors.add(head)
                self.generic_motion_heads.add(head)
                for part,side,plural in items:
                    self.argument(head,part,side,plural=plural)
                    self.argument_frames[(head,part)] = 'nominal_effector'
                for i in quality:
                    self.fact(head,"manner",self.surfaces[i],i,i,"generic_motion_manner")
                if end > head:
                    self.fact(head,"direction",DIRECTIONS[self.tokens[end]],end,end,"generic_motion_direction")
            elif owner is not None:
                if items:
                    for part,side,plural in items:
                        value = "moving" + ("_"+DIRECTIONS[self.tokens[end]] if end > head else "")
                        record = {"value":value,"body_parts":[body[self.tokens[part]]]}
                        if side is not None or plural:
                            record["side"] = self.tokens[side] if side is not None else "both"
                        if quality:
                            record["qualifier"] = " ".join(self.surfaces[i] for i in quality)
                        self.fact(owner.trigger_idx,"manner_state",record,frame,end,
                                  "generic_motion_manner_state",head_index=part)
                        self.generic_motion_state_heads.add((owner.trigger_idx,part))
                else:
                    for i in quality:
                        self.fact(owner.trigger_idx,"manner",self.surfaces[i],i,i,"generic_motion_manner")
                self.blocked[owner.trigger_idx].update(range(frame,end+1))

    def _nominal(self, starts):
        updated = []
        forms = {f for s in self.concepts.values() for f in s["held_forms"]}
        attributes={c.trigger_idx for head,start in starts.items() if any(p.trigger_idx==head for p in self.candidates)
            for c in self.candidates if start<=c.trigger_idx<head}
        for c in self.candidates:
            if c.trigger_idx in attributes:
                self.removed.add(c.trigger_idx)
                continue
            i, start = c.trigger_idx, starts.get(c.trigger_idx)
            frame=next((f for f in self.nominal_frames.values()
                        if f.get('anchor',f['head'])==i and f['kind']=='action'),None)
            if frame is not None:
                for j in frame['direction_indices']:
                    self.fact(i,'direction',(TURN_NOMINAL_DIRECTIONS|DIRECTIONS)[self.surfaces[j]],j,j,
                              'motion_direction' if c.canonical_verb=='turn' else 'named_np_direction')
                for field,value in frame.get('declared_slots',{}).items():
                    first,last=frame['name_span']
                    self.fact(i,field,value,first,last,'action_type')
                for j in frame['type_indices']:
                    self.fact(i,'style',self.surfaces[j],j,j,'action_type')
                for j in frame['quality_indices']:
                    self.fact(i,'manner',self.surfaces[j],j,j,
                              'nominal_quality' if self.surfaces[j] in BODY_NP_QUALITIES else 'named_np_quality')
                if frame.get('maintenance_core') and frame.get('name_span'):
                    self.blocked[i].update(range(frame['carrier']+1,frame.get('name_span',[i])[0]))
                from .caption_frames import BODY_STATE_DEGREES
                for j,posture in frame.get('posture_indices',[]):
                    if start==j and not frame.get('maintenance_core'):continue
                    record={'value':(self.concepts[posture]['held_forms'] or [posture])[0]}
                    begin=j
                    while begin>frame['carrier']+1 and self.surfaces[begin-1] in BODY_STATE_DEGREES|{'nearly'}:begin-=1
                    if begin<j:record['qualifier']=' '.join(self.surfaces[begin:j])
                    self.fact(i,'manner_state',record,begin,j,'manner_state')
            if start is not None:
                value = self.surfaces[start]
                if value in forms:
                    field = "source_state" if value == "standing" and c.canonical_verb == "jump" else "manner_state"
                    if not (frame and frame.get('maintenance_core') and
                            any(j==start for j,_ in frame.get('posture_indices',[]))):
                        self.fact(i, field, {"value": value}, start, start, field)
                else:
                    self.fact(i, "style", value, start, start, "action_type")
                for j in range(start+1,i):
                    if j in attributes:
                        self.fact(i,'manner',self.surfaces[j],j,j,'action_type')
            # Preserve nominal adjective types which the old left-span rule lost.
            j = c.trigger_span_start - 1
            if j >= 0 and self.surfaces[j] in TYPES and self.uninterrupted(j, i):
                left = j - 1
                if left >= 0 and self.tokens[left] in DETERMINERS:
                    left -= 1
                if left >= 0 and self.lemma(self.tokens[left]) in {"do", "perform", "make"}:
                    self.fact(i, "style", self.surfaces[j], j, j, "action_type")
                    c = replace(c, trigger_span_start=j)
            c = self._nominal_body(c,attribute_start=start)
            updated.append(c)
        self.candidates = updated

    def _nominal_body(self, candidate, *, attribute_start=None):
        """Claim anatomy inside an already selected, realized action-name NP.

        Body words are modifiers of the action name here, not a previous core's
        direct argument. A carrier/with frame and a closed NP are positive
        evidence; neither the routing prior nor suffix alone licenses binding.
        This does not create candidates or certify general assertion/actor scope.
        """
        i,core = candidate.trigger_idx,candidate.canonical_verb
        body_frames=action_name_tables(self.concepts,only=('body',))['body']
        receipt=next((f for f in self.nominal_frames.values() if f['head']==i and f['kind']=='action'),None)
        if not any(core in cores for cores in body_frames.values()) or self.surfaces[i] not in {core,core+'s',core+'es'}:
            return candidate
        if i+1 < len(self.tokens) and self.uninterrupted(i,i+1):
            tail = BOUNDARIES | RELATION_OPENERS | set(DIRECTIONS) | self.parser.MANNER_WORDS | {"and"}
            if self.tokens[i+1] not in tail and not (receipt and receipt['end']>i):
                return candidate  # A higher NP head (circle exercise machine).
        head = i-1
        while head >= 0 and self.surfaces[head] in NOMINAL_MODIFIERS:
            head -= 1
        if head < 0 or self.tokens[head] not in self.parser.BODY_PART_CANONICAL:
            return candidate
        start = head
        floor=receipt.get('content_start',0) if receipt else 0
        permitted = set(self.parser.BODY_PART_CANONICAL) | DETERMINERS | BODY_DESCRIPTORS | {
            "left", "right", "one", "other", "of", "and"}
        while start > floor and self.tokens[start-1] in permitted and self.uninterrupted(start-1,i):
            start -= 1
        items = self.body_np(start,head)
        if not items or items[-1][0] != head or not self.uninterrupted(start,i):
            return candidate
        phrase_start = start
        while phrase_start > floor and (self.surfaces[phrase_start-1] in NOMINAL_MODIFIERS | DETERMINERS
                or attribute_start is not None and attribute_start<=phrase_start-1<i):
            phrase_start -= 1
        frame = receipt['carrier'] if receipt else phrase_start-1
        if frame < 0 or not self.uninterrupted(frame,i):
            return candidate
        carrier = self.lemma(self.tokens[frame])
        if core not in body_frames.get(carrier,()):
            return candidate
        if not self.realized_nominal_frame(frame):
            return candidate
        for body,side,plural in items:
            self.argument(i,body,side,plural=plural)
            self.argument_frames[(i,body)] = 'nominal_effector'
        return replace(candidate,trigger_span_start=min(frame,candidate.trigger_span_start))

    def _nominal_qualities(self):
        """Reviewed alternation quality in explicit limb/rhythm NPs, not all ing.

        A finite/adjunct alternate outside this nominal frame stays a predicate.
        Generic rhythm/tempo parsing and arbitrary noun-head recovery stay out.
        """
        from .manner_expressions import quoted_source
        qualities=set(self.motion_qualities)|{'steady','rapid'}
        for c in self.candidates:
            i=c.trigger_idx
            if self.surfaces[i] not in BODY_NP_QUALITIES or i+1>=len(self.tokens) or quoted_source(self,i):continue
            head=i+1
            if self.tokens[head] not in set(self.parser.BODY_PART_CANONICAL)|{'rhythm'}:continue
            if (head+1<len(self.tokens) and self.uninterrupted(head,head+1)
                    and self.tokens[head+1] not in BOUNDARIES|RELATION_OPENERS|{'and','or'}):continue
            start=i
            while start>0 and self.surfaces[start-1] in qualities|DETERMINERS:
                if re.search(r'[.!?;]',self.caption[self.matches[start-1].end():self.matches[i].start()]):break
                start-=1
            frame=start-1
            if frame<0 or self.tokens[frame] not in {'with','in'}:continue
            owner=self.owner(frame,adjunct=True)
            if owner is None:continue
            self.removed.add(i)
            self.fact(owner.trigger_idx,'manner',self.surfaces[i],i,i,'nominal_quality')

    def _results(self):
        for c in self.candidates:
            i = c.trigger_idx
            if c.canonical_verb != "face" or i < 1 or self.tokens[i - 1] != "to":
                continue
            owner = self.owner(c.trigger_span_start)
            if owner is None or owner.canonical_verb not in {"turn", "rotate", "pivot"}:
                continue
            if i + 1 < len(self.tokens) and self.tokens[i + 1] in {"left", "right", "forward", "backward"}:
                self.fact(owner.trigger_idx, "result_state", {"value": "facing_" + self.tokens[i + 1]},
                          i - 1, i + 1, "result_state")
                self.removed.add(i)

    def _arguments(self):
        purpose_owners=set()
        for start,frame in self.instrument_frames.items():
            if frame['kind'] not in {'body_purpose','tool_purpose'}:continue
            owner=frame['owner'];purpose_owners.add(owner)
            for head,side,plural in frame['items']:
                self.argument(owner,head,side,plural=plural)
            for peer in self.candidates:
                self.blocked[peer.trigger_idx].update(range(start,frame['head']+2))
        updated = []
        for c in self.candidates:
            # A determined body NP can contain a verb-shaped region adjective.
            # Its actual NP head licenses suppression; never blacklist lower.
            if c.canonical_verb not in CONTACTS:
                for head, _, _ in self.body_np(c.trigger_span_end + 1, len(self.tokens)-1):
                    for j in range(c.trigger_span_end+1, head):
                        if (self.surfaces[j] in BODY_DESCRIPTORS and j > 0
                                and self.tokens[j-1] in DETERMINERS | {"left", "right"}):
                            self.removed.update(peer.trigger_idx for peer in self.candidates if peer.trigger_idx == j)
            subject = {}
            self.parser._body_subject_slots(self.tokens, c.trigger_idx, _receipt=subject)
            if subject and self.uninterrupted(subject["body_idx"], c.trigger_idx):
                head, begin = subject["body_idx"], subject["body_idx"]
                while begin > 0 and self.tokens[begin - 1] in (
                        set(self.parser.BODY_PART_CANONICAL) | DETERMINERS | BODY_DESCRIPTORS | {"left", "right", "and"}) and self.uninterrupted(begin-1, head):
                    begin -= 1
                clause_start = (begin == 0 or self.tokens[begin-1] in BOUNDARIES | {"and", "with"}
                                or re.search(r"[.!?;:]", self.caption[self.matches[begin-1].end():self.matches[begin].start()]))
                if c.extra_slots.get("body_part_subject") or clause_start and c.trigger_span_start == c.trigger_idx:
                    for body, side, plural in self.body_np(begin, head):
                        self.argument(c.trigger_idx, body, side, plural=plural)
                    c = replace(c, extra_slots={**c.extra_slots, "body_part_subject": True})
            if c.extra_slots.get("body_part_subject") and not any(f.field == "body_parts" for f in self.facts[c.trigger_idx]):
                c = replace(c, extra_slots={k:v for k,v in c.extra_slots.items() if k != "body_part_subject"})
            receipt = {}
            if c.trigger_idx not in purpose_owners:
                self.parser._carrier_effector_slots(self.tokens, c.trigger_span_start, _receipt=receipt)
            if receipt:
                start, body = receipt["carrier_idx"], receipt["body_idx"]
                gap = self.tokens[start + 1:c.trigger_span_start]
                if (self.uninterrupted(start, c.trigger_span_start) and gap.count("to") == 1
                        and not any(t in BOUNDARIES | self.parser.PEOPLE_WORDS | {"he", "she", "they"} for t in gap)):
                    side = body - 1 if body > 0 and self.tokens[body - 1] in {"left", "right", "both"} else None
                    self.argument(c.trigger_idx, body, side)
                    for peer in self.candidates:
                        self.blocked[peer.trigger_idx].update(range(start, c.trigger_span_start))
                    c = replace(c, trigger_span_start=start)
            updated.append(c)
        self.candidates = updated

    def _phrase_end(self, start):
        end = start
        while end + 1 < len(self.tokens):
            j = end + 1
            if not self.uninterrupted(end, j) or self.tokens[j] in BOUNDARIES | {"with", "and"}:
                break
            duration_unit = (self.tokens[j] in {"step", "steps"} and j > 0
                             and (self.tokens[j - 1].isdigit() or self.tokens[j - 1] in self.parser.NUMBER_WORD_TO_INT)
                             and "for" in self.tokens[start:j])
            if any(c.trigger_idx == j and j not in self.removed for c in self.candidates) and not duration_unit:
                break
            end = j
        return end

    def prefix_modifiers(self):
        """Bind a coordinated core's prefixed manner before assigning windows.

        Only an explicit coordinator/clause punctuation licenses reassignment;
        a previous core's trailing manner is not swept into the next predicate.
        """
        for c in self.candidates:
            j = c.trigger_span_start - 1
            end = j
            while (j >= 0 and self.tokens[j] in self.parser.MANNER_WORDS
                   and self.tokens[j] not in set(DIRECTIONS) | {"back"}
                   and self.uninterrupted(j, c.trigger_span_start)):
                j -= 1
            start = j + 1
            if start > end:
                continue
            explicit = j >= 0 and (self.tokens[j] in BOUNDARIES | {"and"}
                or bool(re.search(r"[,;]", self.caption[self.matches[j].end():self.matches[start].start()])))
            if not explicit:
                continue
            self.prefix_starts[c.trigger_idx] = start
            for idx in range(start, end + 1):
                self.fact(c.trigger_idx, "manner", self.tokens[idx], idx, idx, "motion_manner")
            for peer in self.candidates:
                if peer.trigger_idx != c.trigger_idx:
                    self.blocked[peer.trigger_idx].update(range(start, end + 1))

    def _configuration_coordination(self, owner, separator):
        """Recover a bounded body-NP chain, not just a previous state slot.

        An item can already be a configuration OR a plain instrument NP. Stop at
        a new predicate, unknown words, subject, or sentence boundary. A comma
        immediately before an explicit 'and' is allowed, not arbitrary crossing.
        Return plain preceding NPs for independent argument/scope disposition.
        """
        plain = []
        while separator > owner.trigger_span_end and self.tokens[separator] == "and":
            previous = separator - 1
            gap = self.caption[self.matches[previous].end():self.matches[separator].start()]
            if not re.fullmatch(r"\s*,?\s*", gap):
                return None
            if any(f.field == "manner_state" and f.indices[-1] == previous
                   for f in self.facts[owner.trigger_idx]):
                return plain
            if self.tokens[previous] not in self.parser.BODY_PART_CANONICAL:
                return None
            left = previous - 1
            while left > owner.trigger_span_end and self.tokens[left] in DETERMINERS | {"left", "right"}:
                left -= 1
            if not self.uninterrupted(left + 1, previous):
                return None
            plain.insert(0, (left + 1, previous))
            if self.tokens[left] == "with" and self.uninterrupted(left, previous):
                return plain
            separator = left
        return None

    def _coordinate_arguments(self, owner, plain, configuration_part):
        """Bind a clear preceding instrument; abstain on shared-tail scope.

        Same-anatomy coordinated heads can share the last state modifier. Plain
        limbs in posture/locomotion descriptions also lack instrument evidence.
        Do not force these into active arguments or invent extra state records.
        """
        for start, head in plain:
            part = self.parser.BODY_PART_CANONICAL[self.tokens[head]]
            if part == configuration_part or owner.canonical_verb in self.concepts or owner.canonical_verb in LOCOMOTION:
                indices = tuple(range(start, head + 1))
                self.blocked[owner.trigger_idx].update(indices)
                self.unresolved[owner.trigger_idx].append((indices, "role_bound_unresolved_coordination_scope"))
                continue
            side = next((j for j in range(start, head) if self.tokens[j] in {"left", "right", "both"}), None)
            self.argument(owner.trigger_idx, head, side,
                          plural=self.surfaces[head] in {"hands", "arms", "legs", "feet"})

    def _maintenance_end(self, owner, head, predicate, *, known_value):
        """Certify a closed direct body complement; never a suffix-only verb veto."""
        from .manner_expressions import quoted_source
        from .lexical_forms import NON_PREDICATE_SURFACES
        from .caption_frames import MAINTENANCE_PROPERTIES
        start=owner.trigger_span_start
        if (predicate!=head+1 or not self.uninterrupted(start,predicate)
                or quoted_source(self,start)
                or not nominal_realization(self.tokens,self.surfaces,self.caption,self.matches,
                    self.parser,start,self.frame_adverbs())):return None
        raw=self.surfaces[predicate]
        if not known_value and raw not in MAINTENANCE_PROPERTIES and (
                len(raw)<=4 or not raw.endswith('ed') or raw in NON_PREDICATE_SURFACES):return None
        from .caption_frames import body_complement_end
        return body_complement_end(self,start,head,predicate,legacy=True)

    def _prepare_body_complements(self):
        """Claim bounded complements before provisional cores become owners.

        One transient per-head receipt supplies lifetime, reserves and the
        existing state writer. A dynamic subject keeps its actual predicate.
        """
        from .caption_frames import body_complement_end,BODY_STATE_DEGREES,MAINTENANCE_PROPERTIES
        from .lexical_forms import NON_PREDICATE_SURFACES,resolve
        from .manner_expressions import quoted_source
        t,s=self.tokens,self.surfaces
        whole_states={j for fs in self.facts.values() for f in fs
                      if f.field.endswith('_state') and f.head_index is None for j in f.indices}
        def participle(j):
            return 0<=j<len(t) and (s[j] in BODY_ATTRIBUTE_FORMS or
                len(s[j])>4 and s[j].endswith('ed') and s[j] not in NON_PREDICATE_SURFACES)
        for head,token in enumerate(t):
            if token not in self.parser.BODY_PART_CANONICAL or head in whole_states:continue
            before=head-1
            while before>=0 and t[before] in DETERMINERS|{'left','right'}:before-=1
            preposed=participle(before)
            if preposed:
                predicate=before;degree=before
                while degree>0 and t[degree-1] in BODY_STATE_DEGREES:degree-=1
                start,item=self.body_np_start(head,0,attributes={s[predicate]})
                if degree<predicate:start=min(start,degree)
                # Degree belongs inside the determined NP, not outside its with.
                while start>0 and t[start-1] in DETERMINERS|{'left','right'}:start-=1
                items=self.body_np(start,head,attributes={s[predicate]}|BODY_STATE_DEGREES)
                item=items[-1] if len(items)==1 and items[0][0]==head else None
                mode='static'
            else:
                start,item=self.body_np_start(head,0)
                predicate=head+1;degree=predicate;mode='static'
                if s[predicate:predicate+1]==['being']:
                    mode='process';predicate+=1;degree=predicate
                while predicate<len(t) and t[predicate] in BODY_STATE_DEGREES:predicate+=1
                if predicate>=len(t):continue
                if not (participle(predicate) or s[predicate] in set(CONFIGURATIONS)|MAINTENANCE_PROPERTIES):continue
            if item is None or not self.uninterrupted(start,max(head,predicate)) or quoted_source(self,start):continue
            left=start-1
            previous=next((r for r in self.configuration_scopes.values() if r['end']+1==left
                           and left>=0 and t[left]=='and'),None)
            with_frame=left>=0 and t[left]=='with'
            owner=(next((c for c in self.candidates if c.trigger_idx==previous['governor']),None)
                   if previous else self.owner(left if with_frame else start,adjunct=True))
            if owner is None or not nominal_realization(t,s,self.caption,self.matches,self.parser,
                    owner.trigger_span_start,self.frame_adverbs(),prior_frames=self.nominal_frames):continue
            own=self.body_np(owner.trigger_span_end+1,head,attributes={s[predicate]} if preposed else ())
            direct_maintenance=(MAINTENANCE_FRAMES.get(owner.canonical_verb)=='body_complement'
                                and len(own)==1 and own[0][0]==head)
            maintenance=previous['maintenance'] if previous else direct_maintenance
            if not (with_frame or previous or maintenance):continue
            if any(lo<head<=end for opener,(_,end) in self.object_nps.items()
                   for lo in [opener]):continue
            if any(f['carrier']<start<=head<=f['end'] for f in self.nominal_frames.values()
                   if f['kind'] in {'action','mention'}):continue
            end=body_complement_end(self,start,head,predicate)
            if end is None:continue
            at=[c for c in self.candidates if c.trigger_idx==predicate]
            # A licensed nonliteral/synthetic core (e.g. elliptical second
            # kick at "followed by") is not a lexical adjective candidate.
            if any(c.canonical_verb!=self.lemma(t[predicate]) for c in at):continue
            if any(c.trigger_span_start<start or c.trigger_span_end>end for c in at):continue
            if mode=='process' and len(at)!=1:continue
            known=s[predicate] in CONFIGURATIONS
            legacy=(self._maintenance_end(owner,head,predicate,known_value=known)
                    if direct_maintenance and not preposed else None)
            new=(mode=='process' or not known or preposed and (s[predicate] not in BODY_ATTRIBUTE_FORMS
                 or predicate!=head-1 or degree<predicate)
                 or maintenance and legacy is None or previous is not None and previous['new'])
            if direct_maintenance and legacy is not None and not preposed and mode=='static':new=False
            if (preposed and not known and resolve(s[predicate],t[predicate],self.parser._IRREGULAR_VERB_FORMS,
                    extra_bases=self.concepts.keys())['status']!='resolved'):
                mode='attribute'
            receipt=dict(start=start,head=head,predicate=predicate,end=end,preposed=preposed,
                degree_start=degree,item=item,governor=owner.trigger_idx,maintenance=maintenance,
                chain=previous is not None,mode=mode,new=bool(new),opener=left if with_frame else start)
            self.configuration_scopes[head]=receipt
            if mode!='process':self.removed.update(c.trigger_idx for c in at)
            else:
                side=item[1];self.argument(predicate,head,side,plural=item[2])
                self.argument_frames[(predicate,head)]='configuration_process'
                self.candidates=[replace(c,extra_slots={**c.extra_slots,'body_part_subject':True})
                                 if c.trigger_idx==predicate else c for c in self.candidates]
                self.prefix_starts[predicate]=receipt['opener']
            for c in self.candidates:
                if mode=='process' and c.trigger_idx==predicate:continue
                self.blocked[c.trigger_idx].update([predicate] if mode=='attribute' else range(receipt['opener'],end+1))
        self.candidates=[c for c in self.candidates if c.trigger_idx not in self.removed]

    def _complete_configuration_end(self, owner, start, head, predicate):
        """Close one body/surface expression, not an arbitrary direction scan.

        The same receipt reserves position/reference/orientation before any
        spatial or motion slot is projected. Unknown tails keep the old fallback.
        """
        from .manner_expressions import quoted_source
        if (not self.uninterrupted(start,predicate) or quoted_source(self,start)
                or not nominal_realization(self.tokens,self.surfaces,self.caption,self.matches,
                    self.parser,owner.trigger_span_start,self.frame_adverbs())):return None
        end=predicate
        if self.surfaces[predicate]=='out' and self.tokens[end+1:end+2]==['to']:
            ref=end+2
            if ref<len(self.tokens) and self.tokens[ref] in DETERMINERS:ref+=1
            if ref>=len(self.tokens) or self.surfaces[ref] not in {'side','sides'}:return None
            end=ref
        if not self.uninterrupted(head,end):return None
        if end+1<len(self.tokens) and not re.search(r'[.!?;,:]',
                self.caption[self.matches[end].end():self.matches[end+1].start()]):
            if self.tokens[end+1] not in BOUNDARIES|{'with','and'}:return None
            if self.tokens[end+1]=='and':
                next_start=end+2
                # A following body NP or actual core can close coordination;
                # bare direction alternatives cannot certify a static state.
                if (not self.body_np(next_start,len(self.tokens)-1,configuration=True)
                        and not any(c.trigger_span_start==next_start for c in self.candidates)):
                    return None
        return end

    def _configurations(self):
        body = self.configuration_body
        # A whole-actor state already owns its complete expression. An adjacent
        # hand cannot re-read 'in a standing position' as the hand's location
        # and thereby steal the explicit instrument from the core action.
        state_reserved={i for fs in self.facts.values() for f in fs
                        if f.field in {'source_state','result_state','manner_state'}
                        and f.head_index is None for i in f.indices}
        for idx, token in enumerate(self.tokens):
            if token not in body:
                continue
            scope=self.configuration_scopes.get(idx)
            if scope and scope['mode']!='static':continue
            new_scope=scope is not None and scope['new']
            j = idx + 1
            preposed = scope['preposed'] if new_scope else idx>0 and self.surfaces[idx-1] in BODY_ATTRIBUTE_FORMS
            if j<len(self.tokens) and self.tokens[j] in {"is", "are", "was", "were"}:
                j += 1
            degree_start = j
            while (j < min(len(self.tokens), idx + 4)
                   and self.tokens[j] in {"slightly", "fully", "partially", "completely", "very", "quite", "almost"}
                   and self.uninterrupted(idx, j)):
                j += 1
            if j >= len(self.tokens) and not preposed:
                continue
            if preposed:
                j=idx-1
                degree_start=j
            if new_scope:
                j=scope['predicate'];degree_start=scope['degree_start'];preposed=scope['preposed']
            if not self.uninterrupted(min(idx,j), max(idx,j)):
                continue
            if j in state_reserved:
                continue
            surface_body=token in BODY_SURFACES
            complete=surface_body or self.surfaces[j]=='out'
            if surface_body:
                orientation=SURFACE_ORIENTATIONS.get(self.surfaces[j])
                if orientation is None:continue
                value='palm_facing_'+orientation
            else:
                value='out' if complete else CONFIGURATIONS.get(self.surfaces[j])
            if new_scope and value is None:value=self.surfaces[j]
            relation = None
            if self.tokens[j:j + 3] == ["in", "front", "of"]:
                value, relation = "in_front_of", "in_front_of"
            elif self.tokens[j] == "at" and "level" in self.tokens[j + 1:j + 5]:
                value, relation = "at_level", "at"
            elif self.tokens[j] in CONFIG_RELATIONS and j + 1 < len(self.tokens):
                # The anatomy is the subject of a bounded position phrase, not
                # necessarily the executor of the enclosing action. Frame gates
                # below protect a direct "places hand on hip" argument.
                stop = self._phrase_end(j)
                content = [k for k in range(j + 1, stop + 1)
                           if self.tokens[k] not in DETERMINERS | {"left", "right"}]
                if content:
                    value = relation = self.tokens[j]
            # Body-state candidates at the adjective must not govern themselves.
            np_start, np_item = self.body_np_start(idx, 0, configuration=surface_body)
            owner = self.owner(np_start, adjunct=True)
            if new_scope:owner=next((c for c in self.candidates if c.trigger_idx==scope['governor']),None)
            if owner is None:
                continue  # Bare scene/command configurations are not forced into actions.
            np_start, np_item = self.body_np_start(idx, owner.trigger_span_end+1, configuration=surface_body)
            left = np_start - 1
            with_frame = left >= 0 and self.tokens[left] == "with"
            preceding = self._configuration_coordination(owner, left) if left >= 0 else None
            coordinated = preceding is not None
            if new_scope and scope['chain']:coordinated=True
            own_np = self.body_np(owner.trigger_span_end+1, idx, configuration=surface_body)
            maintain = (MAINTENANCE_FRAMES.get(owner.canonical_verb)=='body_complement'
                        and len(own_np)==1 and own_np[0][0]==idx)
            if new_scope:maintain=scope['maintenance']
            new_maintenance = maintain and not complete and (value is None or owner.canonical_verb=='maintain' or new_scope)
            maintenance_end=None
            if new_maintenance:
                maintenance_end=(scope['end'] if new_scope else self._maintenance_end(owner,idx,j,known_value=value is not None))
                if maintenance_end is None:continue
                if value is None:value=self.surfaces[j]
            if value is None:continue
            comma_frame=(left>=owner.trigger_span_end and bool(re.fullmatch(r'\s*,\s*',
                self.caption[self.matches[left].end():self.matches[np_start].start()]))
                and self.surfaces[j] in BODY_ATTRIBUTE_FORMS)
            if not surface_body and not with_frame and not coordinated and self.foot_measure(owner, np_start, idx):
                continue
            omitted_with = (owner.canonical_verb in LOCOMOTION and left >= owner.trigger_span_end
                            and all(t in self.parser.MANNER_WORDS | DETERMINERS | {"step", "steps", "left", "right"}
                                    or t.isdigit() or t in self.parser.NUMBER_WORD_TO_INT
                                    for t in self.tokens[owner.trigger_span_end + 1:idx]))
            if not (with_frame or coordinated or maintain or omitted_with or comma_frame):
                continue
            complete_end=None
            if complete:
                # New permission requires a complete NP and a closed local
                # complement. Do not reuse the broad legacy phrase-end guess.
                if np_item is None or not (with_frame or coordinated or maintain):continue
                complete_end=(scope['end'] if new_scope else self._complete_configuration_end(owner,np_start,idx,j))
                if complete_end is None:continue
            # A scene PP can modify the whole coordinated instrument phrase:
            # "juggle with feet and knees in a room" is not a knee pose. Extend
            # spatial configurations only with an actual body-local reference;
            # adjective configurations (leg forward/bent) need no such NP.
            if preceding and relation is not None and not any(
                    t in body for t in self.tokens[j + 1:self._phrase_end(j) + 1]):
                continue
            if preceding:
                self._coordinate_arguments(owner, preceding, body[token])
            # Reserve complete body configuration, including reference/qualifier.
            for c in self.candidates:
                if c.trigger_idx == j and (self.surfaces[j] in CONFIGURATIONS or new_maintenance):
                    self.removed.add(j)
            phrase_anchor = j + 2 if self.tokens[j + 1:j + 3] == ["and", "out"] else j
            end = (scope['end'] if new_scope else complete_end if complete else maintenance_end if new_maintenance
                   else self._phrase_end(phrase_anchor))
            start = left if with_frame else max(owner.trigger_span_end + 1, left + 1)
            record = {"value": value, "body_parts": [body[token]]}
            if token == "body" and idx in self.body_regions:
                region = self.body_regions[idx]["region"]
                record["body_region"] = {"top":"upper", "bottom":"lower"}.get(region, region)
            if j > degree_start:
                record["degree"] = self.raw(degree_start, j - 1)
            side = (self.tokens[np_item[1]] if np_item and np_item[1] is not None else
                    "both" if np_item and np_item[2] else None)
            if side:
                record["side"] = side
            if self.tokens[j + 1:j + 3] == ["and", "out"]:
                record["value"] += "_and_out"
            elif self.tokens[j + 1:j + 2] in (["out"], ["up"], ["down"]) and value == "straight":
                record["value"] += "_" + self.tokens[j + 1]
            ref = next((k for k in range(j, end + 1)
                        if self.tokens[k] in CONFIG_RELATIONS | {"at", "to", "toward", "towards"}
                        or self.tokens[k:k + 3] == ["in", "front", "of"]), None)
            if new_scope:
                from .caption_frames import body_reference_at
                ref=next((k for k in range(max(idx,j)+1,end+1) if body_reference_at(self,k)),None)
            if ref is not None:
                size = 3 if self.tokens[ref:ref + 3] == ["in", "front", "of"] else 1
                if new_scope:size,relation=body_reference_at(self,ref)
                stop = next((k for k in range(ref + size, end + 1) if self.tokens[k] == "for"), end + 1)
                words = [t for t in self.tokens[ref + size:stop] if t not in DETERMINERS]
                if words:
                    record.update(relation=relation or ("in_front_of" if size == 3 else self.tokens[ref]),
                                  reference=" ".join(words))
            if value == "pointing":
                lateral = next((k for k in range(j + 1, end + 1)
                                if self.tokens[k] in {"left", "right"} and k == end), None)
                if lateral is not None:
                    record["value"] = "pointing_" + self.tokens[lateral]
                    record.pop("relation", None)
                    record.pop("reference", None)
            qualifier = next((k for k in range(j + 1, end + 1) if self.tokens[k] == "for"), None)
            if qualifier is not None:
                record["qualifier"] = self.raw(qualifier, end)
                self.removed.update(c.trigger_idx for c in self.candidates
                                    if qualifier <= c.trigger_idx <= end and c.canonical_verb == "step")
            self.fact(owner.trigger_idx, "manner_state", record, start, end, "manner_state", head_index=idx)
            if complete or new_scope:
                self.complete_configuration_heads.add((owner.trigger_idx,idx))
            if maintain:
                if owner.canonical_verb in {"keep", "maintain"}:
                    self.projections[owner.trigger_idx] = "maintain_pose"
                side_idx = next((k for k in range(start, idx) if self.tokens[k] == side), None)
                if not surface_body:
                    self.argument(owner.trigger_idx, idx, side_idx, plural=side == "both" and side_idx is None)
                if new_maintenance:
                    self.argument_frames[(owner.trigger_idx,idx)]='maintenance_state'

    def _components(self):
        updated = []
        realized_aliases=action_name_tables(self.concepts,only=('realized_aliases',))['realized_aliases']
        for c in self.candidates:
            i, core = c.trigger_idx, c.canonical_verb
            previous_components = set(self.components.get(i, ()))
            head = core.split("_")[0]
            heads = [j for j in range(c.trigger_span_start, c.trigger_span_end + 1)
                     if self.lemma(self.tokens[j]) == head]
            indices = {heads[0] if heads else i}
            if tuple(self.lemma(t) for t in self.tokens[c.trigger_span_start:c.trigger_span_end+1]) in realized_aliases:
                indices.update(range(c.trigger_span_start,c.trigger_span_end+1))
            for frame in self.nominal_frames.values():
                if frame.get('anchor',frame['head'])==i and frame.get('name_span'):
                    first,last=frame['name_span']
                    indices.update(range(first,last+1))
            indices.update(f['carrier'] for f in self.nominal_frames.values()
                           if f['head']==i and f.get('maintenance_core'))
            if core in self.concepts and self.projections.get(i) == self.concepts[core]["static_core"]:
                indices.update(j for j in range(c.trigger_span_start, c.trigger_span_end + 1)
                               if self.tokens[j] in {"still", "motionless", "stationary"})
            if NOMINAL_CARRIER_EQUIVALENTS.get(self.lemma(self.tokens[c.trigger_span_start]),
                    self.lemma(self.tokens[c.trigger_span_start])) in {"use", "perform", "do", "take"} or (
                    any(owner==i and rule=='nominal_effector'
                        for (owner,_),rule in self.argument_frames.items())
                    and self.lemma(self.tokens[c.trigger_span_start]) in {"make", "repeat"}):
                indices.add(c.trigger_span_start)
            if core.endswith(("_up", "_down")) or core in self.concepts:
                particle = core.rsplit("_", 1)[-1] if "_" in core else None
                particles = {particle} if particle else set(self.concepts[core]["entry_particles"])
                end = next((j for j in range(min(indices) + 1, min(len(self.tokens), min(indices) + 5))
                            if self.tokens[j] in particles and self.uninterrupted(min(indices), j)
                            and j not in self.blocked[i] - previous_components), None)
                if end is not None:
                    indices.add(end)
                    c = replace(c, trigger_span_end=max(c.trigger_span_end, end))
            elif core in {"put", "set"}:
                end = next((j for j in range(i + 1, min(len(self.tokens), i + 5))
                            if self.tokens[j] == "down" and self.uninterrupted(i, j)
                            and j not in self.blocked[i] - previous_components), None)
                if end is not None:
                    indices.add(end)
                    c = replace(c, trigger_span_end=max(c.trigger_span_end, end))
            self.components[i] = tuple(sorted(indices))
            self.blocked[i].update(indices)
            updated.append(c)
        self.candidates = updated

    def project(self, candidate, local_tokens, local_start, local_end, trace=None):
        """Single role-bound writer; no old slot scan followed by deletion."""
        if not self.finalized or candidate.trigger_idx not in {c.trigger_idx for c in self.candidates}:
            raise ValueError("project_requires_finalized_core")
        p, anchor = self.parser, candidate.trigger_idx
        slots = {k: v for k, v in candidate.extra_slots.items()
                 if k not in {"static_configuration", "passive_body_posture", "side", "effector", "body_parts"}}
        facts = list(self.facts[anchor])
        reserved = set(self.blocked[anchor])
        for indices in self.unclaimed_manners:
            local = [i for i in indices if local_start <= i <= local_end]
            reserved.update(local)
            if trace is not None and local:
                trace.recognize("manner", None, [i-local_start for i in local],
                                "role_bound_unresolved_manner_attachment", role="unresolved")
        for f in self.orphaned:
            indices = [i for i in f.indices if local_start <= i <= local_end]
            reserved.update(indices)
            if indices and trace is not None:
                trace.recognize(f.field, f.value, [i - local_start for i in indices],
                                "role_bound_unresolved_retired_owner", role="unresolved")
        if trace is not None:
            for indices, rule in self.unresolved[anchor]:
                local = [i for i in indices if local_start <= i <= local_end]
                if local:
                    trace.recognize("body_parts", None, [i - local_start for i in local], rule, role="unresolved")
        # Body-local support is an argument for locomotion/posture, not an
        # external destination. Generic scene "on a platform" stays spatial.
        support_start = len(self.facts[anchor])
        if candidate.canonical_verb in LOCOMOTION | set(self.concepts) | BODY_SUPPORT_CORES:
            for i in range(candidate.trigger_span_end+1, local_end):
                if self.tokens[i] != "on" or i in reserved:
                    continue
                attached, direct = self.relation_attachment(candidate, i, reserved, local_end)
                if not attached or not direct:
                    continue
                for head, side, plural in self.body_np(i+1, local_end):
                    if head not in reserved:
                        # Preserve tested old support receipts/permissions. Newly
                        # covered cores have truthful support evidence, not an
                        # automatic effector-side editing authorization.
                        role = "support" if candidate.canonical_verb in BODY_SUPPORT_CORES else "effector"
                        self.argument(anchor, head, side, plural=plural, role=role)
                        self.blocked[anchor].update(range(i, head+1))
        facts += self.facts[anchor][support_start:]
        reserved.update(self.blocked[anchor])
        # Repeated path operators are not spatial destinations or a last axis.
        for pattern in (("side", "to", "side"), ("back", "and", "forth"), ("up", "and", "down")):
            for i in range(local_start, local_end - len(pattern) + 2):
                if tuple(self.tokens[i:i + len(pattern)]) == pattern and not reserved.intersection(range(i, i + len(pattern))):
                    facts.append(Fact("path_relation", "oscillating", tuple(range(i, i + len(pattern))), "repeated_path"))
                    reserved.update(range(i, i + len(pattern)))
        spatial = []
        # Contacted anatomy is a target, not the limb executing the contact.
        if candidate.canonical_verb in CONTACTS:
            before_with = next((i for i in range(candidate.trigger_span_end + 1, local_end + 1)
                                if self.tokens[i] == "with"), local_end + 1)
            direct = next((i for i in range(candidate.trigger_span_end + 1, before_with)
                           if self.tokens[i] in p.BODY_PART_CANONICAL and i not in reserved), None)
            if direct is not None and all(t in DETERMINERS | {"left", "right"}
                    for t in self.tokens[candidate.trigger_span_end + 1:direct]):
                spatial += [Fact("target_relation", "contact", (candidate.trigger_idx,), "contact"),
                            Fact("target", p.BODY_PART_CANONICAL[self.tokens[direct]], (direct,), "contact", direct),
                            Fact("target_role", "contact", (candidate.trigger_idx, direct), "contact", direct)]
                if direct > 0 and self.tokens[direct - 1] in {"left", "right"}:
                    spatial.append(Fact("target_side", self.tokens[direct - 1], (direct - 1,), "target", direct))
                reserved.update(range(candidate.trigger_span_end + 1, direct + 1))
        for offset in range(len(local_tokens)):
            if spatial:
                break
            i = local_start + offset
            if i in reserved:
                continue
            patterns = list(COMPOUND_RELATIONS) + p.RELATION_PATTERNS + ([(('off',), 'off')] if candidate.canonical_verb in CONTACTS else [])
            for pattern, name in patterns:
                if tuple(self.tokens[i:i + len(pattern)]) != pattern:
                    continue
                if len(pattern)>1 and not self.uninterrupted(i,i+len(pattern)-1):
                    continue
                if any(j in reserved for j in range(i, i + len(pattern))):
                    continue
                end = min(local_end, self._phrase_end(i + len(pattern) - 1))
                object_np=getattr(self,'object_nps',{}).get(i+len(pattern)-1)
                bounded_object_np=object_np is not None and object_np[0] is not None
                if bounded_object_np:end=min(end,object_np[0])
                # This batch certifies on-body ownership only. Applying a
                # generic earlier-PP veto to every spatial relation would erase
                # normal source-to-goal pairs (from a bowl into a wok).
                on_body = name == "on" and bool(self.body_np(i+len(pattern), end))
                attached = (self.relation_attachment(candidate, i, reserved, end)[0]
                            if on_body else True)
                if not attached:
                    reserved.update(range(i, end+1))
                    if trace is not None:
                        trace.recognize("target", None, [j-local_start for j in range(i, end+1)],
                                        "role_bound_unresolved_relation_attachment", role="unresolved")
                    continue
                begin = i + len(pattern)
                content = [j for j in range(begin, end + 1) if self.tokens[j] not in DETERMINERS | p.SIDE_WORDS
                           and (not self.manner_expressions or j not in reserved)]
                if not content:
                    continue
                # Noun phrase boundary, not the entire remaining modifier tail.
                stop = next((j for j in range(content[0] + 1, end + 1)
                             if self.tokens[j] in DIRECTIONS or self.tokens[j] in p.MANNER_WORDS
                             or p._repeat_adverb(self.tokens,j) is not None
                             or self.manner_expressions and j in reserved
                             or self.tokens[j] in {"in", "on", "at", "with", "for", "to", "toward", "towards"}), end + 1)
                words = [j for j in range(i + len(pattern), stop)
                         if self.tokens[j] not in DETERMINERS | p.SIDE_WORDS]
                if not words:
                    continue
                end = stop - 1
                target_i = words[0]
                target = p.BODY_PART_CANONICAL.get(self.tokens[target_i], self.tokens[target_i])
                target_indices = (target_i,)
                if self.tokens[target_i] not in p.BODY_PART_CANONICAL and len(words) > 1:
                    target = " ".join((self.surfaces if bounded_object_np else self.tokens)[k] for k in words)
                    target_indices = tuple(range(target_i, words[-1] + 1))
                role = "goal" if name in {"to", "toward", "into"} else "reference"
                if name == "off" and candidate.canonical_verb in CONTACTS:
                    role = "contact"
                if candidate.canonical_verb in LOCOMOTION and role == "reference":
                    role = "location"
                spatial.append(Fact("target_relation", name, tuple(range(i, i + len(pattern))), role))
                head = target_i if target in p.BODY_PART_CANONICAL.values() else None
                spatial.append(Fact("target", target, target_indices, role, head))
                spatial.append(Fact("target_role", role, tuple(range(i, end + 1)), role, head))
                if target_i > 0 and self.tokens[target_i - 1] in {"left", "right"} and target in p.BODY_PART_CANONICAL.values():
                    spatial.append(Fact("target_side", self.tokens[target_i - 1], (target_i - 1,), "target", target_i))
                reserved.update(range(i, end + 1))
                break
            if spatial:
                break  # One direct relation is supported; remaining text is preserved.
        facts += spatial
        # Positive body facts require a bounded direct/subject/instrument frame.
        # Configuration and spatial-target heads have already reserved their use.
        starts = []
        if candidate.canonical_verb not in CONTACTS:
            starts.append((self.direct_body_start(candidate, local_end, reserved), True))
        for i in range(candidate.trigger_span_end + 1, local_end):
            if i not in reserved and (instrumental_marker(self.tokens[i], self.surfaces[i]) or
                    self.tokens[i] == "in" and candidate.canonical_verb in {"hold", "carry", "grasp", "clutch"}):
                starts.append((i + 1, False))
        before = len(self.facts[anchor])
        for start, direct in starts:
            for head, side, plural in self.body_np(start, local_end):
                if head in reserved or side is not None and side in reserved:
                    continue
                if self.tokens[head:head+2] in (["hand", "rail"], ["hands", "rail"]):
                    continue
                if direct and self.foot_measure(candidate, start, head):
                    continue  # Measure/body ambiguity is not positive anatomy.
                self.argument(anchor, head, side, plural=plural)
                if direct and start != candidate.trigger_span_end + 1:
                    self.argument_frames[(anchor,head)] = 'body_frame_particle'
                elif not direct and self.surfaces[start-1] == 'using':
                    self.argument_frames[(anchor,head)] = 'body_frame_instrument'
                elif 'its' in self.tokens[start:head]:
                    self.argument_frames[(anchor,head)] = 'body_frame_possessive'
        facts += self.facts[anchor][before:]
        reserved.update(self.blocked[anchor])
        direction, manners = [], []
        for off, tok in enumerate(local_tokens):
            i = local_start + off
            if i in reserved:
                continue
            if tok in p.BODY_PART_CANONICAL and not (tok in {"hand", "hands"} and self.tokens[i + 1:i + 2] == ["rail"]):
                self.unbound_body[anchor].append(i)
                if trace is not None:
                    trace.recognize("body_parts", p.BODY_PART_CANONICAL[tok], [off],
                                    "role_bound_unresolved_body_mention", role="unresolved", body_head_index=i)
                    if i > local_start and self.tokens[i-1] in {"left", "right", "both"}:
                        trace.recognize("side", self.tokens[i-1], [off-1],
                                        "role_bound_unresolved_body_mention", role="unresolved", body_head_index=i)
            if candidate.canonical_verb == "face" and tok in set(DIRECTIONS) | {"left", "right"}:
                facts.append(Fact("manner_state", {"value": "facing_" + DIRECTIONS.get(tok, tok)},
                                  (i,), "manner_state"))
            elif tok in DIRECTIONS:
                is_counter = tok == "clockwise" and i > 0 and self.tokens[i - 1] == "counter"
                direction.append(Fact("direction", "counterclockwise" if is_counter else DIRECTIONS[tok],
                                      (i - 1, i) if is_counter else (i,), "motion_direction"))
            elif tok == "back":
                if candidate.canonical_verb in {"step", "lean", "bend"}:
                    direction.append(Fact("direction", "backward", (i,), "motion_direction"))
                elif any(t in {"original", "started", "starting"} for t in local_tokens[off + 1:]):
                    facts.append(Fact("path_relation", "return", (i,), "return_path"))
                elif trace is not None:
                    trace.recognize("direction", None, [off], "role_bound_unresolved_back", role="unresolved")
            elif tok in {"left", "right"} and self.tokens[i + 1:i + 2] not in [[b] for b in p.BODY_PART_CANONICAL]:
                prev_idx = i - 1
                while prev_idx >= local_start and self.tokens[prev_idx] in {"a", "an", "the"}:
                    prev_idx -= 1
                prev = self.tokens[prev_idx] if prev_idx >= local_start else None
                if prev in {"to", "toward", "towards"} or i == candidate.trigger_span_end + 1:
                    direction.append(Fact("direction", tok, (i,), "motion_direction"))
            if not self.manner_expressions and tok in p.MANNER_WORDS and tok not in DIRECTIONS and tok != "back":
                manners.append(Fact("manner", tok, (i,), "motion_manner"))
        facts += manners
        paired = {}
        for f in facts:
            if f.field == "body_parts" and f.head_index is not None and f.role in {"effector", "support"}:
                paired[f.head_index] = {"part": f.value, "side": None, "head_index": f.head_index,
                                       **({"role": f.role} if f.role != "effector" else {}),
                                       **self.body_regions.get(f.head_index, {})}
        for f in facts:
            if f.field == "side" and f.head_index in paired and f.role in {"effector", "support"}:
                paired[f.head_index]["side"] = f.value
        bindings = [paired[i] for i in sorted(paired)]
        self.body_bindings[anchor] = bindings
        sides = {b["side"] for b in bindings}
        scalar = (next(iter(sides)) if sides and None not in sides and len(sides) == 1 else
                  "both" if bindings and None not in sides and len({(b["part"], b.get("region")) for b in bindings}) == 1 else None)
        direction += [f for f in facts if f.field=='direction']
        facts = [f for f in facts if f.field!='direction']
        if len({d.value for d in direction}) == 1:
            facts += direction
        elif direction and trace is not None:
            for f in direction:
                trace.recognize("direction", f.value, [i - local_start for i in f.indices],
                                "role_bound_multiple_directions", role="unresolved")
        groups = defaultdict(list)
        for fact in facts:
            groups[fact.field].append(fact)
        for field, fs in groups.items():
            values = [f.value for f in fs]
            matches = []
            if trace is not None:
                matches = [trace.recognize(field, f.value, [i - local_start for i in f.indices],
                           "role_bound_" + (self.argument_frames.get((anchor,f.head_index),f.role)
                               if f.role=="effector" else f.role)
                           + ("_core_replacement" if any(f is r for r in self.rebound[anchor]) else ""),
                           role=f.role, body_head_index=f.head_index) for f in fs]
            if field == "path_relation" and len(set(values)) > 1:
                if trace is not None:
                    for f in fs:
                        trace.recognize(field, f.value, [i - local_start for i in f.indices],
                                        "role_bound_mixed_path_relations", role="unresolved")
                continue
            if field in {"source_state", "result_state", "manner_state", "manner"}:
                value = values
            elif field == "body_parts":
                value = sorted(set(values))
            elif field == "side":
                if scalar is None:
                    continue  # Literal per-head claims remain in trace, not a false scalar.
                value = scalar
            elif field=='style' and any(f.get('anchor',f['head'])==anchor
                    and f.get('declared_slots',{}).get('style') for f in self.nominal_frames.values()):
                types=list(dict.fromkeys(values))
                value=types[0] if len(types)==1 else types
            else:
                value = values[0]
            slots[field] = value
            if trace is not None:
                derived = field == "side" and value == "both" and not any(self.tokens[i] == "both" for f in fs for i in f.indices)
                trace.assign(field, value, matches, "role_bound_projection", origin="derived" if derived else "explicit")
        if groups.get("body_parts"):
            effectors = {self.effector(b["part"], b.get("region")) for b in bindings}
            effector = next(iter(effectors)) if len(effectors) == 1 else None
            if effector:
                slots["effector"] = effector
            if trace is not None and effector:
                trace.assign("effector", effector, [], "role_bound_argument_effector", origin="derived",
                             depends_on=[{"field_path": "/slots/body_parts"}])
        count_reserved = reserved - set(self.components[anchor])
        from .caption_frames import COUNT_ADVERB_IDIOMS
        for i in range(max(0,local_start-3),local_end+1):
            for phrase in COUNT_ADVERB_IDIOMS:
                if (tuple(self.tokens[i:i+len(phrase)])==phrase
                        and self.uninterrupted(i,i+len(phrase)-1)):
                    count_reserved.update(range(i,i+len(phrase)))
        count_tokens = [t if local_start + i not in count_reserved else "" for i, t in enumerate(local_tokens)]
        quantity=self.nominal_quantity(candidate,local_start,local_end,count_reserved)
        slots.update(p._extract_repeat_slots(count_tokens, _trace=trace, ground_steps=True,
                                            nominal_count=quantity))
        if candidate.canonical_verb in LOCOMOTION and any(t in {"stair", "stairs", "upstairs", "downstairs"} for t in count_tokens):
            slots["terrain"] = "stairs"
        return slots

    def nominal_quantity(self,candidate,local_start,local_end,reserved):
        """One final core's certified action-NP count, never a nearby numeral.

        Nominal roles, independently of carrier realization, license event units.
        Argument amounts, maintenance/purpose-only frames
        and unmodeled quantities grant no new count. Anatomy within the same
        certified NP may share its span; that is no independent edit permission.
        """
        from .caption_frames import NON_COUNT_QUANTITY_HEADS,explicit_cardinal,COLLECTION_HEAD_FORMS,QUANTIFIED_BODY_ADJECTIVES
        if any(w in COLLECTION_HEAD_FORMS for w in self.surfaces[:candidate.trigger_idx]):
            grouped=action_nominal_frames(self.tokens,self.surfaces,self.caption,self.parser,self.concepts,
                                          quantified_collections=True)
            groups=[f for f in grouped.values() if f.get('quantified_collection') and f['kind']=='action'
                    and f.get('nominal_role','action')=='action'
                    and f.get('anchor',f['head'])==candidate.trigger_idx
                    and f['core']==self.projections.get(candidate.trigger_idx,candidate.canonical_verb)]
            if len(groups)==1:
                f=groups[0];first=max(local_start,f['carrier']+1);end=min(local_end+1,f['end']+1)
                if first<end:return first-local_start,end-local_start,None
        frames=[f for f in self.nominal_frames.values() if f['kind']=='action'
            and f.get('anchor',f['head'])==candidate.trigger_idx
            and f.get('nominal_role','action')=='action'
            and not any(f.get(k) for k in ('maintenance_core','candidate_only'))]
        if len(frames)!=1:return None
        f=frames[0];first=f.get('content_start',f['carrier']+1)
        name=f.get('name_span',[f['head']])[0];end=f['end']+1
        if not local_start<=first<name<end<=local_end+1:return None
        if self.surfaces[first] in {'a','an'}:return None
        if self.surfaces[first] in NOUN_DETERMINERS:first+=1
        if first>=name or first in reserved:return None
        raw=self.surfaces[first]
        value=explicit_cardinal(raw,self.parser.NUMBER_WORD_TO_INT)
        if value is None:return None
        if self.surfaces[first+1:first+2] and self.surfaces[first+1] in QUANTIFIED_BODY_ADJECTIVES:
            return None
        # Extra cardinal/measure/scale heads are a different quantity structure.
        if any(w.isdigit() or w in self.parser.COUNT_WORDS|NON_COUNT_QUANTITY_HEADS
               for w in self.surfaces[first+1:name]):return None
        if not nominal_corridor(self.caption,self.matches,first,end-1,
                                descriptive_modifiers=(first+1,name-1)):return None
        return first-local_start,end-local_start,value

    @staticmethod
    def effector(part, region=None):
        if part == "body" and region in {"lower", "bottom"}:
            return "lower"
        return ("hands" if part == "hand" else "arms" if part in {"arm", "elbow", "forearm"}
                else "lower" if part in {"foot", "leg", "knee", "ankle"} else "spine")

    def parts_hint(self, candidate, slots, trace=None):
        """Project each binding separately; priors never supply body/side facts."""
        bindings = self.body_bindings.get(candidate.trigger_idx, [])
        state_routing=(not bindings and self.projections.get(candidate.trigger_idx)=='maintain_pose')
        if state_routing:
            bindings=[{'part':f.value['body_parts'][0],'side':f.value.get('side'),
                       'head_index':f.head_index} for f in self.facts[candidate.trigger_idx]
                      if f.field=='manner_state' and (candidate.trigger_idx,f.head_index)
                      in self.complete_configuration_heads]
        prior = self.parser._parts_hint_from_event(candidate.canonical_verb, {k:v for k,v in slots.items()
                if k not in {"side", "effector"}})
        explicit = set()
        for b in bindings:
            group = self.effector(b["part"], b.get("region"))
            if group in {"hands", "arms"}:
                explicit.update(["lhand"] if b["side"] == "left" else ["rhand"] if b["side"] == "right" else ["lhand", "rhand"])
            else:
                explicit.add(group)
        support = set()
        if candidate.canonical_verb == "shake" and any(b["part"] == "body" and not b.get("region") for b in bindings):
            support.update(prior)  # Preserve the existing macro shake-body rule.
        if bindings and not candidate.extra_slots.get("body_part_subject") and (candidate.canonical_verb in LOCOMOTION | {"swim", "rise", "get_up"} | set(self.concepts)
                or candidate.canonical_verb == "rest" and not slots.get("target_relation")):
            support.update(p for p in prior if p in {"spine", "lower"})
        if bindings and explicit == {"spine"} and candidate.canonical_verb in {"turn", "rotate", "twist"}:
            support.update(p for p in prior if p == "lower")
        result = self.parts_from_bindings(bindings, support) if bindings else [
            p for p in ("spine", "lhand", "rhand", "lower") if p in set(prior)]
        if trace is not None:
            inherited = next((b.get("source_event_index") for b in bindings if "source_event_index" in b), None)
            origin = ("explicit_configuration_routing" if state_routing and bindings else
                      "inherited_body_bindings" if inherited is not None else "explicit_with_core_prior" if support - explicit
                      else "explicit_body_bindings" if bindings else "core_prior")
            trace.frame["parts"] = {"origin": origin, "depends_on": (
                [{"event_index":inherited,"field_path":"/slots/body_parts"}] if inherited is not None else
                [{"field_path":"/slots/manner_state"}] if state_routing and bindings else
                [{"field_path":"/slots/body_parts"}] if bindings else []),
                "body_bindings": [dict(b) for b in bindings], "prior_core": candidate.canonical_verb,
                "prior_parts": prior, "core_support_parts": sorted(support)}
        return result

    @classmethod
    def parts_from_bindings(cls, bindings, core_support_parts=()):
        """Same bounded routing projection for an authenticated edit snapshot."""
        explicit = set(core_support_parts)
        for b in bindings:
            group = cls.effector(b['part'], b.get('region'))
            if group in {'hands', 'arms'}:
                explicit.update(['lhand'] if b['side'] == 'left' else ['rhand']
                                if b['side'] == 'right' else ['lhand', 'rhand'])
            else:
                explicit.add(group)
        return [p for p in ('spine', 'lhand', 'rhand', 'lower') if p in explicit]

    def inherit(self, candidate, local_tokens, slots, events, trace=None):
        """Inherit an explicit argument for a direct pronoun, never a mask bit."""
        if (not events or slots.get("body_parts") or self.unbound_body[candidate.trigger_idx]
                or "other" in local_tokens or candidate.canonical_verb not in TRANSFERS):
            return
        tail = self.tokens[candidate.trigger_span_end + 1:candidate.trigger_span_end + 3]
        if not candidate.extra_slots.get("anaphoric_repeat") and (not tail or tail[0] not in {"it", "them"}):
            return
        previous = events[-1]
        if self.projections.get(previous.trigger_idx)=='maintain_pose' and any(owner==previous.trigger_idx
                for owner,_ in self.complete_configuration_heads):return
        if any(f['head']==previous.trigger_idx and f.get('maintenance_core')
               for f in self.nominal_frames.values()):return
        prior_bindings = self.body_bindings.get(previous.trigger_idx, [])
        if not previous.slots.get('body_parts') and tail[:1]==['them']:
            # A retired body-state predicate must not erase its literal plural
            # referent. Only one terminal, explicit configuration can supply it;
            # no competing NP/actor, singular it or general state propagation.
            states=[f for f in self.facts.get(previous.trigger_idx,())
                if f.field=='manner_state' and f.head_index is not None
                and f.value.get('value') in {'extended','angled'} and len(f.value.get('body_parts',[]))==1
                and self.surfaces[f.head_index] in {'arms','hands','legs','feet'}
                and self.tokens[max(f.indices)+1:candidate.trigger_idx] in (['and'],['and','then'])]
            if len(states)==1 and not re.search(r'[.!?;]',self.caption[
                    self.matches[previous.trigger_idx].end():self.matches[candidate.trigger_idx].start()]):
                fact=states[0];state=fact.value
                if trace is not None:
                    trace.post('body_parts',state['body_parts'],'role_bound_state_referent',len(events)-1,'/slots/manner_state')
                    if state.get('side'):trace.post('side',state['side'],'role_bound_state_referent',len(events)-1,'/slots/manner_state')
                slots['body_parts']=list(state['body_parts'])
                if state.get('side'):slots['side']=state['side']
                self.body_bindings[candidate.trigger_idx]=[{'part':state['body_parts'][0],
                    'side':state.get('side'),'head_index':fact.head_index,'source_event_index':len(events)-1}]
                return
        if not previous.slots.get("body_parts") or not prior_bindings:
            return
        if any(b.get('role', 'effector') != 'effector' for b in prior_bindings):
            return  # Newly known support is not a certified transferred argument.
        if any((previous.trigger_idx,b['head_index']) in self.argument_frames for b in prior_bindings):
            return  # A newly certified extraction frame is not a proven pronoun antecedent.
        gap = self.tokens[previous.trigger_idx + 1:candidate.trigger_idx]
        if any(t in self.parser.PEOPLE_WORDS | {"he", "she", "they", "someone"} for t in gap):
            return
        for field in ("body_parts", "effector", "side"):
            if field in previous.slots:
                slots[field] = previous.slots[field]
                if trace is not None:
                    trace.post(field, slots[field], "role_bound_argument_inheritance", len(events) - 1)
        self.body_bindings[candidate.trigger_idx] = [{**b, "source_event_index": len(events)-1} for b in prior_bindings]
