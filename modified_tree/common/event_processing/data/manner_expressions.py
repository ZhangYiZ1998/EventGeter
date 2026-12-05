"""Bounded manner expressions, before windows and slots; not a POS fallback.

Lexical families supply semantic evidence, not ownership or editing permission.
The selected core and closed expression must independently support attachment.
"""
from dataclasses import dataclass
import re
from .caption_frames import instrumental_marker

# One semantic inventory for adverb and generic-motion adjective uses. Values
# stay lexical: membership never makes gently interchangeable with carefully.
FAMILIES = {
    "speed": ({"slowly", "quickly", "rapidly", "swiftly", "hurriedly", "leisurely", "lazily", "sluggishly"}, {"slow", "quick", "rapid", "fast"}),
    "gentleness": ({"gently", "softly"}, {"gentle", "soft"}),
    "force": ({"forcefully", "powerfully", "vigorously", "energetically", "briskly", "hard",
               "aggressively", "violently", "firmly", "heavily", "lightly"},
              {"forceful", "powerful", "vigorous", "energetic"}),
    "control": ({"carefully", "steadily", "deliberately", "precisely", "cautiously",
                 "carelessly", "randomly", "aimlessly", "incautiously"},
                {"careful", "steady", "deliberate", "precise", "controlled", "focused"}),
    "rhythm": ({"rhythmically", "regularly", "repetitively"}, {"rhythmic", "regular", "repetitive"}),
    "fluidity": ({"smoothly", "fluidly", "gracefully"}, {"smooth", "fluid", "graceful"}),
    "extent": ({"slightly", "subtly", "loosely", "fully", "deeply", "widely", "wildly"}, {"slight", "subtle", "small", "large"}),
    "onset": ({"suddenly", "abruptly", "gradually"}, set()),
    "coordination": ({"unsteadily", "shakily", "awkwardly", "clumsily", "stiffly", "erratically", "jerkily"}, set()),
    "affect": ({"casually", "confidently", "calmly", "happily", "angrily", "hesitantly", "excitedly",
                "nervously", "jauntily", "joyfully", "sadly", "playfully"}, set()),
}
# OEWN-reviewed admissions preserve their lexical values: briskly's energetic
# relation does not assert force or a speed axis; cautiously is not carefully.
# These coarse inventory groups never authorize synonym/antonym replacement.
ADVERBS = frozenset(w for adv, _ in FAMILIES.values() for w in adv) | {"fast"}
QUALITIES = frozenset(w for _, adj in FAMILIES.values() for w in adj)
DEGREES = {"very", "quite", "too", "so", "rather", "somewhat", "almost", "nearly",
           "more", "less", "most", "least", "as", "fairly", "extremely"}
WITH_NOUNS = {"force", "care", "precision", "caution", "ease", "energy"}
NOUN_DEGREES = {"great", "considerable", "extreme"}
PACE_QUALITIES = {"slow", "quick", "rapid", "fast", "steady", "high", "low", "controlled"}
REPEATED_PATHS = (("side", "to", "side"), ("back", "and", "forth"), ("up", "and", "down"))
# Grammatical continuations, not positive manner labels. A following unparsed
# predicate/noun is deliberately not licensed by this boundary vocabulary.
CONTINUATIONS = {"through", "across", "along", "around", "away", "out", "outward", "outwards",
                 "inward", "inwards", "off", "back", "again", "next", "past", "upstairs", "downstairs"}


@dataclass(frozen=True)
class Expression:
    start: int
    end: int
    value: str
    role: str


def closed(plan, end, lexical):
    """A head must finish its NP, not merely precede another compound noun."""
    from .extraction_roles import BOUNDARIES, DIRECTIONS, RELATION_OPENERS
    t, s = plan.tokens, plan.surfaces
    if end + 1 == len(t) or not plan.uninterrupted(end, end + 1):
        return True
    initial_body = (end + 3 < len(t) and plan.lemma(t[end+1]) in {'start', 'begin'}
                    and t[end+2] == 'with' and bool(plan.body_np(end+3, len(t)-1)))
    return (t[end+1] in (BOUNDARIES | RELATION_OPENERS | set(DIRECTIONS) | CONTINUATIONS
                         | {'and','or','enough','rather','than','as'})
            or initial_body or instrumental_marker(t[end+1],s[end+1]) or s[end+1] in lexical
            or any(f['kind']=='action' and f.get('lexical_core')
                   and f.get('content_start')==end+1
                   for f in plan.nominal_frames.values())
            or any(c.trigger_span_start == end+1 for c in plan.candidates))


def nominal_expressions(plan):
    """One bounded NP recognizer for early core lifetime and late projection.

    Closure/lexical head compatibility establishes a nominal expression, not
    an asserted owner. Surface qualities distinguish controlled from controls;
    punctuation may coordinate qualities, never bridge a clause boundary.
    """
    from .extraction_roles import DIRECTIONS
    s = plan.surfaces
    lexical = ADVERBS | (plan.parser.MANNER_WORDS - set(DIRECTIONS) - {'back'})
    frames = {
        'manner': ({'in'}, QUALITIES, True), 'way': ({'in'}, QUALITIES, True),
        'pace': ({'at'}, PACE_QUALITIES, True), 'speed': ({'at'}, PACE_QUALITIES, True),
        **{head:({'with'}, NOUN_DEGREES | ({'high','low'} if head=='energy' else set()), False)
           for head in WITH_NOUNS},
    }
    permitted = set().union(*(quality for _,quality,_ in frames.values()))
    expressions=[]
    for i, prep in enumerate(s):
        if prep not in {'in','at','with'}:
            continue
        j=i+1
        if j<len(s) and s[j] in {'a','an','the'}: j+=1
        while j<len(s) and s[j] in DEGREES: j+=1
        quality=[]
        while j<len(s) and s[j] in permitted:
            quality.append(j); j+=1
            if j+1<len(s) and s[j]=='and' and s[j+1] in permitted: j+=1
        if j>=len(s) or s[j] not in frames:
            continue
        preps, allowed, require_quality = frames[s[j]]
        if prep not in preps or require_quality and not quality or any(s[k] not in allowed for k in quality):
            continue
        intact=all(plan.uninterrupted(k,k+1) or (k in quality and k+1 in quality and re.fullmatch(
            r'\s*,\s*',plan.caption[plan.matches[k].end():plan.matches[k+1].start()])) for k in range(i,j))
        if intact and closed(plan,j,lexical) and s[j+1:j+2] not in (['of'],['or']):
            expressions.append(Expression(i,j,' '.join(s[i:j+1]),'manner_expression'))
    return expressions


def prepare(plan):
    """Remove NP-internal candidates before any candidate owns role facts."""
    plan.nominal_manners = tuple(nominal_expressions(plan))
    nominal = {i for e in plan.nominal_manners for i in range(e.start,e.end+1)}
    plan.candidates = [c for c in plan.candidates if c.trigger_idx not in nominal]


def protect_nominal_sources(plan, anchor, start, end, next_start):
    """Legacy surface cuts cannot split an already-owned, closed NP.

    Only certified manner sources inside the current core interval are covered;
    no reassignment, next-core stealing or orphan expansion is authorized.
    """
    for fact in plan.facts[anchor]:
        if fact.role == 'manner_expression' and (next_start < 0 or max(fact.indices) < next_start):
            start=min(start,min(fact.indices)); end=max(end,max(fact.indices))
    return start,end


def quoted_source(plan, start):
    """Conservatively leave quoted lexical evidence unresolved, not asserted.

    This is a bounded source guard, not actor/polarity or full quotation syntax.
    Apostrophes inside ordinary possessives/contractions are not opening quotes.
    """
    prefix=plan.caption[:plan.matches[start].start()]
    prefix=re.sub(r"(?<=\w)[’'](?=\w)",'',prefix)
    # The established input convention permits one decorative whole-caption
    # quote pair. Do not confuse that wrapper with a word mentioned inside it.
    caption=re.sub(r"(?<=\w)[’'](?=\w)",'',plan.caption.strip())
    pairs={'“':'”','‘':'’','"':'"',"'":"'"}
    if len(caption)>1 and pairs.get(caption[0])==caption[-1]:
        opening,closing=caption[0],caption[-1]
        sole_pair=(caption.count(opening)==2 if opening==closing else
                   caption.count(opening)==caption.count(closing)==1)
        if sole_pair:
            prefix=prefix.replace(opening,'',1)
    return (prefix.count('"') % 2 == 1 or bool(re.search(r"(?:^|\s)'[^']*$",prefix))
            or prefix.count('“') > prefix.count('”') or prefix.count('‘') > prefix.count('’'))


def collect(plan):
    """Select actual sources once, after final cores, before local windows.

    Unclaimed known expressions stay unresolved; neither a nearby core nor an
    empty remaining slot is affirmative evidence. No new core is invented.
    """
    from .extraction_roles import BOUNDARIES, DIRECTIONS
    t, s = plan.tokens, plan.surfaces
    cores = plan.candidates
    anchors = {c.trigger_idx for c in cores}
    reserved = set().union(*plan.blocked.values()) if plan.blocked else set()
    reserved.update(i for f in plan.orphaned for i in f.indices)
    legacy = plan.parser.MANNER_WORDS - set(DIRECTIONS) - {"back"}
    lexical = ADVERBS | legacy

    shapes = getattr(plan,'nominal_manners',None)
    nominal = {e.start:e for e in (nominal_expressions(plan) if shapes is None else shapes)}
    expressions = []
    consumed = set(reserved)
    for i in range(len(t)):
        if i in consumed:
            continue
        e=nominal.get(i)
        if e is not None and not consumed.intersection(range(e.start,e.end+1)):
            if quoted_source(plan,e.start):
                plan.unclaimed_manners.append(tuple(range(e.start,e.end+1)))
            else:
                expressions.append(e)
            consumed.update(range(e.start,e.end+1))
            continue
        if s[i] not in lexical and t[i] not in legacy:
            continue
        if s[i+1:i+2] == ['or'] and i+2 < len(s) and s[i+2] in lexical:
            plan.unclaimed_manners.append(tuple(range(i, i+3)))
            consumed.update(range(i, i+3))
            continue
        start = i
        while start > 0 and s[start - 1] in DEGREES and start - 1 not in consumed and plan.uninterrupted(start - 1, i):
            start -= 1
        end = i
        if (i + 1 < len(t) and (s[i + 1] == "enough" or s[i + 1] == "as" and s[start] == "as")
                and plan.uninterrupted(i, i + 1)):
            end += 1
        # Preserve a complete explicit alternative as a qualifier of the first
        # expression. It cannot become a second independently editable speed.
        if s[i + 1:i + 3] == ["rather", "than"] and i + 3 < len(s) and s[i + 3] in lexical:
            end = i + 3
        # Flat/adjective forms cannot be stolen from a determined object NP.
        flat = {"fast", "hard", "leisurely"}
        adjectival_np = (start > 0 and s[start-1] in {"a", "an", "the"}
            or s[i] not in ADVERBS - flat and i > 0 and s[i-1] in {
                "of", "with", "at", "in", "into", "on"})
        following_core = (end + 1 < len(t) and plan.uninterrupted(end, end+1)
                          and any(c.trigger_span_start == end + 1 for c in cores))
        nominal_prefix = following_core and s[i] not in ADVERBS - {"fast", "hard"}
        if (quoted_source(plan,start) or adjectival_np or nominal_prefix
                or not (closed(plan,end,lexical) or end > i)):
            plan.unclaimed_manners.append(tuple(range(start, end + 1)))
            consumed.update(range(start, end + 1))
            continue
        value = t[i] if t[i] in legacy else s[i]
        expressions.append(Expression(start, end, value,
                                      "motion_manner" if start == end else "qualified_manner"))
        consumed.update(range(start, end + 1))

    nonclausal = set()
    for pattern in REPEATED_PATHS:
        for i in range(len(t) - len(pattern) + 1):
            indices = set(range(i, i + len(pattern)))
            if tuple(t[i:i + len(pattern)]) == pattern and not indices & reserved and plan.uninterrupted(i, i + len(pattern) - 1):
                nonclausal.update(indices)
    # Two selected adjacent modifiers may coordinate; an unknown following
    # predicate is not licensed by the mere presence of and.
    for a, b in zip(expressions, expressions[1:]):
        if b.start == a.end + 2 and t[a.end + 1] == "and" and plan.uninterrupted(a.end, b.start):
            nonclausal.add(a.end + 1)

    modifier_sources={i for e in expressions for i in range(e.start,e.end+1)}
    # The actual predicate of using-body-to-X starts later than its carrier.
    # An adjacent modifier before that instrumental link belongs to the prior
    # action unless there is independent prefix/clause evidence. Do not treat
    # the carrier's window start as the next actual predicate for ownership.
    instrumental_complements={f['owner'] for start,f in getattr(plan,'instrument_frames',{}).items()
                              if f['kind']=='body_purpose' and s[start]=='using'}
    for e in expressions:
        prior = [c for c in cores if c.trigger_idx < e.start]
        previous = prior[-1] if prior else None
        fresh_prefix = (previous is None or e.start>0 and t[e.start-1] in BOUNDARIES | {'and','or'}
                        or bool(re.search(r'[.!?;,]',plan.caption[
                            plan.matches[previous.trigger_idx].end():plan.matches[e.start].start()])))
        prefix = [c for c in cores if c.trigger_span_start > e.end
                  and (fresh_prefix or c.trigger_idx not in instrumental_complements)
                  and (c.trigger_span_start==e.end+1 or fresh_prefix)
                  and all(j in modifier_sources or t[j]=='and' and j in nonclausal
                          for j in range(e.end+1,c.trigger_span_start))
                  and plan.uninterrupted(e.end, c.trigger_span_start)]
        owner = prefix[0] if len(prefix) == 1 else None
        if owner is None:
            c = prior[-1] if prior else None
            if c is not None:
                gap = range(c.trigger_idx + 1, e.start)
                local_nonclausal = set(nonclausal)
                for j in gap:
                    if t[j] == 'and' and j > 0 and t[j-1] in plan.parser.BODY_PART_CANONICAL:
                        begin, _ = plan.body_np_start(j-1, c.trigger_span_end+1)
                        items = plan.body_np(begin, e.start-1)
                        if any(head < j for head, _, _ in items) and any(head > j for head, _, _ in items):
                            local_nonclausal.add(j)
                hard_boundary = re.search(r"[.!?;]", plan.caption[
                    plan.matches[c.trigger_idx].end():plan.matches[e.start].start()])
                crossing = any(t[j] in BOUNDARIES | {"and", "or"} and j not in local_nonclausal for j in gap)
                # An unparsed bare infinitive can introduce another action;
                # do not bind its trailing manner to the surviving prior core.
                uncertain_infinitive = any(t[j] == 'to' and j+1 < e.start
                    and t[j+1] not in {"a","an","the","his","her","their","left","right"}
                    and t[j+1] not in set(DIRECTIONS) | set(plan.parser.BODY_PART_CANONICAL) for j in gap)
                if not hard_boundary and not crossing and not uncertain_infinitive and not any(j in anchors for j in gap):
                    owner = c
        if owner is None:
            plan.unclaimed_manners.append(tuple(range(e.start, e.end + 1)))
            continue
        plan.fact(owner.trigger_idx, "manner", e.value, e.start, e.end, e.role)
        if owner in prefix:
            plan.prefix_starts[owner.trigger_idx] = min(e.start, plan.prefix_starts.get(owner.trigger_idx, e.start))
        for c in cores:
            plan.blocked[c.trigger_idx].update(range(e.start, e.end + 1))
