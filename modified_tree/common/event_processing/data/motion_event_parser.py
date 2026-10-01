"""Parse HumanML3D text records into structured motion events.

Event and span positions are zero-based token indices over the normalized lemma
sequence, not character offsets or motion frames. Global ``local_start`` and
``local_end`` endpoints are inclusive; trigger-local endpoints are inclusive offsets
within ``local_text``. Default verb detection uses the shared ``verb2parts`` map;
callers can opt into POS-supported open-vocabulary discovery.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    import nltk
    from nltk.stem import WordNetLemmatizer
except Exception:
    nltk = None
    WordNetLemmatizer = None

from common.part_assign import verb2parts


PART4_NAMES = ["spine", "lhand", "rhand", "lower"]


STOPWORDS = {
    "a",
    "an",
    "the",
    "this",
    "that",
    "these",
    "those",
    "he",
    "she",
    "they",
    "their",
    "his",
    "her",
    "its",
    "person",
    "man",
    "woman",
    "human",
    "someone",
    "somebody",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "does",
    "do",
    "did",
    "starts",
    "start",
    "begin",
    "begins",
    "began",
    "now",
    "finally",
}

PEOPLE_WORDS = {
    "person",
    "man",
    "woman",
    "human",
    "someone",
    "somebody",
    "figure",
}

AUX_WORDS = {
    "am",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
}

COUNT_WORDS = {
    "bunch",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "few",
    "several",
    "many",
    "multiple",
    "single",
    "twice",
    "thrice",
    "once",
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "10",
}

# A counted ``step`` after a nearby displacement predicate is normally its
# distance/unit noun, even when the lightweight POS heuristic calls it a verb.
# Keep the asserting ``take N steps`` carrier and independently predicated
# ``steps`` outside this rule.
COUNTED_STEP_OWNER_VERBS = {
    "advance", "back", "climb", "dash", "jog", "move", "pace", "retreat",
    "run", "shuffle", "sidestep", "skip", "stroll", "walk",
}

RELATION_PRECEDENCE = [
    ("while", "parallel"),
    ("whilst", "parallel"),
    ("simultaneously", "parallel"),
    # Events are emitted in textual trigger order.  In the infix form "A before
    # B", the current event B is after A; "A after B" is the inverse.
    ("before", "after"),
    ("after", "before"),
    ("then", "then"),
]

BOUNDARY_TOKENS = {r for r, _ in RELATION_PRECEDENCE} | {
    ",",
    ";",
}

EXPLICIT_RELATION_TOKENS = {token for token, _ in RELATION_PRECEDENCE} | {"and"}
RIGHT_CUT_RELATION_TOKENS = {"then", "while", "whilst", "before", "after"}

SIDE_WORDS = {"left", "right", "both"}
MANNER_WORDS = {
    "slight",
    "slightly",
    "slow",
    "slowly",
    "quick",
    "quickly",
    "regular",
    "regularly",
    "straight",
    "sideways",
    "sideway",
    "forward",
    "forwards",
    "backward",
    "backwards",
    "back",
    "upward",
    "downward",
    "high",
    "low",
    "drunk",
    "flying",
    "fly",
    "fullbody",
    "full-body",
}

BODY_PART_CANONICAL = {
    "head": "head",
    "neck": "neck",
    "chest": "chest",
    "shoulder": "shoulder",
    "shoulders": "shoulder",
    "arm": "arm",
    "arms": "arm",
    "hand": "hand",
    "hands": "hand",
    "elbow": "elbow",
    "elbows": "elbow",
    "forearm": "forearm",
    "forearms": "forearm",
    "hip": "hip",
    "hips": "hip",
    "waist": "waist",
    "torso": "torso",
    "body": "body",
    "leg": "leg",
    "legs": "leg",
    "knee": "knee",
    "knees": "knee",
    "foot": "foot",
    "feet": "foot",
    "ankle": "ankle",
    "ankles": "ankle",
}

# Non-finite complement frames do not all have the same event semantics.  These
# closed, corpus-audited families promote the concrete complement to the event
# head and retain the preceding catenative verb as a semantic slot.  Termination
# frames are deliberately excluded: ``stop punching`` is headed by ``stop``.
COMPLEMENT_HEAD_CARRIERS = {
    "begin": ("aspect", "begin"),
    "start": ("aspect", "start"),
    "continue": ("aspect", "continue"),
    "keep": ("aspect", "keep"),
    "resume": ("aspect", "resume"),
    "attempt": ("modality", "attempt"),
    "intend": ("modality", "intend"),
    "try": ("modality", "try"),
    "mimic": ("simulation", "mimic"),
    "practice": ("simulation", "practice"),
    "pretend": ("simulation", "pretend"),
    "simulate": ("simulation", "simulate"),
    "appear": ("evidential", "appear"),
    "seem": ("evidential", "seem"),
}

# A body-part displacement can be the realization/setup of the following
# purpose predicate rather than a separately timed event.  The anatomy guard is
# essential: ``move forward to kick`` remains two events.
BODY_PART_PURPOSE_CARRIERS = {
    "bring", "extend", "lift", "lower", "move", "raise",
}

# Unlike the carrier families above, these predicates denote the termination
# boundary itself.  Their directly attached -ing complement is retained as the
# action being terminated, not promoted to a second event.
TERMINATION_HEAD_CARRIERS = {"cease", "finish", "quit", "stop"}

RELATION_PATTERNS = [
    (("in", "front", "of"), "in_front_of"),
    (("on",), "on"),
    (("onto",), "on"),
    (("above",), "above"),
    (("over",), "above"),
    (("under",), "under"),
    (("below",), "under"),
    (("behind",), "behind"),
    (("toward",), "toward"),
    (("towards",), "toward"),
    (("to",), "to"),
    (("into",), "into"),
]

ACTION_PHRASE_ALIASES = {
    ("flying", "kick"): ("kick", {"style": "flying"}),
    ("fly", "kick"): ("kick", {"style": "flying"}),
    ("jump", "hop"): ("jump", {"style": "hop"}),
    ("fullbody", "jump"): ("jump", {"style": "fullbody"}),
    ("full-body", "jump"): ("jump", {"style": "fullbody"}),
}

OPEN_VOCAB_ACTION_PHRASES = {
    ("get", "up"): ("get_up", {}),
    ("jump", "jack"): ("jumping_jack", {}),
    ("jump", "jacks"): ("jumping_jack", {}),
    ("pick", "up"): ("pick_up", {}),
    ("put", "away"): ("put_away", {}),
    ("stand", "up"): ("stand_up", {}),
    ("throw", "punch"): ("punch", {}),
}

# ``take`` frequently realizes an action noun rather than an independent
# manipulation event.  Entries map the noun to the semantic event lemma.
OPEN_VOCAB_TAKE_ACTION_NOUNS = {
    "bow": "bow",
    "hop": "hop",
    "jump": "jump",
    "leap": "leap",
    "seat": "sit",
    "step": "step",
}

# Open-vocabulary action nouns whose candidate span already starts at a preceding
# light ``take``.  The contextual pruning pass removes only that redundant
# carrier; it does not promote these words independently or treat ``take`` as a
# light verb outside the protected source span.
OPEN_VOCAB_TAKE_SUBSUMED_ACTIONS = {
    "balance",
    "crouch",
    "drink",
    "hold",
    "jog",
    "kick",
    "kneel",
    "look",
    "move",
    "pace",
    "sidestep",
    "sit",
    "skip",
    "stroll",
    "stride",
    "swat",
    "swing",
    "swirl",
    "throw",
    "turn",
    "uppercut",
    "walk",
}

# Bounded conventional action nouns recovered only under an asserting carrier
# such as ``do`` or ``perform``. This is deliberately not a general activity
# lexicon: broad labels such as yoga or parkour need their own event policy.
OPEN_VOCAB_ASSERTED_ACTION_NOUNS = {
    "handstand": "handstand",
    "push-up": "push_up",
    "pushup": "push_up",
    "sit-up": "sit_up",
    "situp": "sit_up",
}

# Additional atomic action nouns accepted only under the listed asserting
# carriers.  This remains a corpus-audited allow-list rather than a generic noun
# promotion rule.
OPEN_VOCAB_CARRIER_ACTION_NOUNS = {
    "airkick": ("kick", {"do", "perform"}, {"style": "air"}),
    "catwalk": ("catwalk", {"do", "perform"}, {}),
    "high-five": ("high_five", {"do", "give", "make"}, {}),
    "highfive": ("high_five", {"do", "give", "make"}, {}),
    "sidekick": ("kick", {"do", "perform"}, {"style": "side"}),
    "split": ("split", {"do", "perform"}, {}),
}

OPEN_VOCAB_PART_PRIORS = {
    "catwalk": ["lower"],
    "comb": ["lhand", "rhand"],
    "curtsey": ["spine", "lower"],
    "do": ["lhand", "rhand"],
    "get_up": ["spine", "lower"],
    "give": ["lhand", "rhand"],
    "jumping_jack": ["lhand", "rhand", "lower"],
    "handstand": ["spine", "lhand", "rhand", "lower"],
    "high_five": ["lhand", "rhand"],
    "outstretch": ["lhand", "rhand"],
    "pick_up": ["lhand", "rhand"],
    "position": ["lhand", "rhand"],
    "put_away": ["lhand", "rhand"],
    "push_up": ["spine", "lhand", "rhand", "lower"],
    "t-pose": ["spine", "lhand", "rhand", "lower"],
    "spring": ["spine", "lower"],
    "set": ["lhand", "rhand"],
    "stand_up": ["spine", "lower"],
    "sit_up": ["spine", "lower"],
    "split": ["lower"],
    "cartwheel": ["spine", "lhand", "rhand", "lower"],
    "support": ["lhand", "rhand"],
    "unravel": ["lhand", "rhand"],
}

AMBIGUOUS_NOUNLIKE_TRIGGERS = {
    "hand",
    "leg",
    "head",
    "motion",
    "knee",
    "pace",
    "circle",
    "curve",
    "clockwise",
    "counterclockwise",
    "walk",
    "pose",
    "bow",
    "open",
    "balance",
    "ride",
    "cup",
    "sit",
    "squat",
    "lower",
    "speed",
    "steady",
    "wind",
    "watch",
}

NON_PHYSICAL_OPEN_VOCAB_VERBS = {
    "believe",
    "describe",
    "know",
    "mean",
    "need",
    "say",
    "think",
    "want",
}

ALWAYS_SKIP_NOUNLIKE_TRIGGERS = {
    "clockwise",
    "counter",
    "counterclockwise",
    "elbow",
    "hand",
    "head",
    "knee",
    "lead",
    "leg",
    "level",
    "motion",
    "palm",
    "shape",
    "speed",
    "stuff",
    "toe",
    "wind",
}

NUMBER_WORD_TO_INT = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "once": 1,
    "twice": 2,
    "thrice": 3,
}

_IRREGULAR_VERB_FORMS = {
    "began": "begin",
    "beginning": "begin",
    "bent": "bend",
    "brought": "bring",
    "came": "come",
    "coming": "come",
    "ceased": "cease",
    "ceases": "cease",
    "ceasing": "cease",
    "did": "do",
    "does": "do",
    "doing": "do",
    "elevating": "elevate",
    "gave": "give",
    "giving": "give",
    "getting": "get",
    "got": "get",
    "held": "hold",
    "had": "have",
    "has": "have",
    "having": "have",
    "holding": "hold",
    "making": "make",
    "mimicked": "mimic",
    "mimicking": "mimic",
    "lying": "lie",
    "tying": "tie",
    "ran": "run",
    "running": "run",
    "sat": "sit",
    "seated": "sit",
    "sitting": "sit",
    "stood": "stand",
    "standing": "stand",
    # Exact corpus typos are safer than unrestricted edit-distance repair.
    "standind": "stand",
    "gestruring": "gesture",
    "swung": "swing",
    "swinging": "swing",
    "shook": "shake",
    "shaken": "shake",
    "throwing": "throw",
    "threw": "throw",
    "taken": "take",
    "took": "take",
    "walking": "walk",
    "walked": "walk",
    "raises": "raise",
    "raised": "raise",
    "raising": "raise",
    "bends": "bend",
    "bending": "bend",
}

# Exact corpus repairs are intentionally separate from productive morphology.
# They correct known forms without allowing edit-distance guesses.
EXACT_LEMMA_REPAIRS = {
    "excersising": "exercise",
    "forwsrd": "forward",
    "forwsrds": "forward",
    "outstretche": "outstretch",
    "outstretched": "outstretch",
    "scrathing": "scratch",
}

OPEN_VOCAB_NON_EVENTS = {
    "across",
    "afterward",
    "afterwards",
    "backward",
    "backwards",
    "downward",
    "downwards",
    "during",
    "forward",
    "forwards",
    "inward",
    "inwards",
    "left",
    "outward",
    "outwards",
    "perhaps",
    "red",
    "right",
    "rightward",
    "rightwards",
    "side",
    "sideways",
    "sometime",
    "sometimes",
    "together",
    "toward",
    "towards",
    "this",
    "upward",
    "upwards",
}

# A single adjective may refine a counted step without changing the fact that
# the numeral counts the step unit (for example, ``one diagonal step``).
STEP_UNIT_MODIFIERS = {
    "backward",
    "diagonal",
    "forward",
    "hesitant",
    "large",
    "lateral",
    "short",
    "sideways",
    "small",
}

# These are already base verbs even though their spelling ends in a productive
# inflectional suffix.  Protecting the lexical base prevents rules such as
# ``spring -> spr`` when upstream lemma/POS annotations are inconsistent.
OPEN_VOCAB_SUFFIX_BASE_FORMS = {
    "bring",
    "cling",
    "fling",
    "sing",
    "sling",
    "spring",
    "sting",
    "swing",
}

# Open-vocabulary lemmatization cannot consult a closed action inventory, so a
# small morphology lexicon preserves common silent-e bases that are otherwise
# truncated by the productive ``-ing`` rule (for example, dangle -> dangling).
OPEN_VOCAB_SILENT_E_BASE_FORMS = {
    "alternate",
    "angle",
    "argue",
    "cause",
    "cease",
    "celebrate",
    "choke",
    "complete",
    "compare",
    "continue",
    "create",
    "dangle",
    "demonstrate",
    "drive",
    "engage",
    "exaggerate",
    "examine",
    "excite",
    "fire",
    "include",
    "increase",
    "indicate",
    "locate",
    "lose",
    "nudge",
    "organize",
    "practice",
    "recline",
    "replace",
    "separate",
    "simulate",
    "skate",
    "sneeze",
    "surprise",
    "tremble",
    "wrestle",
}

# Only these historical open-vocabulary bases may be promoted to predicates from
# a bare form after an explicit subject. Keep this decision separate from the
# larger silent-e morphology lexicon above.
OPEN_VOCAB_BASE_PREDICATE_FORMS = {
    "dangle",
    "practice",
    "separate",
}

# Productive suffix removal normally undoubles the final consonant (``running``
# -> ``run``), but these observed bases already end in a doubled consonant.
OPEN_VOCAB_DOUBLE_CONSONANT_BASE_FORMS = {
    "add",
    "call",
    "express",
    "miss",
    "tell",
}

NON_ACTION_ING_PRONOUNS = {
    "anything",
    "everything",
    "nothing",
    "something",
    "thing",
}


def _normalize_surface_token(tok: str) -> str:
    return re.sub(r"[^a-z0-9\-']", "", tok.lower()).strip()


def _is_verb_pos(pos: Optional[str]) -> bool:
    up = str(pos or "").strip().upper()
    return up == "VERB" or up.startswith("VB")


def _penn_to_wordnet_pos(pos: Optional[str]) -> str:
    up = str(pos or "").strip().upper()
    if up.startswith("VB"):
        return "v"
    if up.startswith("NN"):
        return "n"
    if up.startswith("JJ"):
        return "a"
    if up.startswith("RB"):
        return "r"
    return "n"


def _heuristic_verb_lemma(tok: str) -> str:
    tok = _normalize_surface_token(tok)
    if not tok:
        return tok
    collapsed = re.sub(r"(.)\1{2,}", r"\1\1", tok)
    if collapsed != tok:
        collapsed_lemma = _heuristic_verb_lemma(collapsed)
        if collapsed_lemma in verb2parts:
            return collapsed_lemma
    if tok in verb2parts:
        return tok
    if tok in _IRREGULAR_VERB_FORMS:
        cand = _IRREGULAR_VERB_FORMS[tok]
        if cand in verb2parts:
            return cand
    candidates = []
    if tok.endswith("ies") and len(tok) > 3:
        candidates.append(tok[:-3] + "y")
    if tok.endswith("es") and len(tok) > 2:
        candidates.append(tok[:-2])
        candidates.append(tok[:-1])
    if tok.endswith("s") and len(tok) > 1:
        candidates.append(tok[:-1])
    if tok.endswith("ing") and len(tok) > 4:
        stem = tok[:-3]
        candidates.extend([stem, stem + "e"])
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            candidates.append(stem[:-1])
    if tok.endswith("ed") and len(tok) > 3:
        stem = tok[:-2]
        candidates.extend([stem, stem + "e"])
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            candidates.append(stem[:-1])
    seen = set()
    for cand in candidates:
        cand = _normalize_surface_token(cand)
        if not cand or cand in seen:
            continue
        seen.add(cand)
        if cand in verb2parts:
            return cand
    return tok


def _open_vocab_verb_lemma(tok: str) -> str:
    """Return a conservative base form without requiring a parts-map entry."""

    tok = _normalize_surface_token(tok)
    if not tok:
        return tok
    tok = re.sub(r"(.)\1{2,}", r"\1\1", tok)
    if tok in _IRREGULAR_VERB_FORMS:
        return _IRREGULAR_VERB_FORMS[tok]
    if tok in OPEN_VOCAB_SUFFIX_BASE_FORMS:
        return tok
    if tok.endswith("ing") and len(tok) > 4:
        stem = tok[:-3]
        if (
            len(stem) >= 2
            and stem[-1] == stem[-2]
            and stem not in OPEN_VOCAB_DOUBLE_CONSONANT_BASE_FORMS
        ):
            stem = stem[:-1]
        silent_e = stem + "e"
        if silent_e in OPEN_VOCAB_SILENT_E_BASE_FORMS:
            return silent_e
        return stem
    if tok.endswith("ied") and len(tok) > 4:
        return tok[:-3] + "y"
    if tok.endswith("ed") and len(tok) > 3:
        stem = tok[:-2]
        if (
            len(stem) >= 2
            and stem[-1] == stem[-2]
            and stem not in OPEN_VOCAB_DOUBLE_CONSONANT_BASE_FORMS
        ):
            stem = stem[:-1]
        silent_e = stem + "e"
        if silent_e in OPEN_VOCAB_SILENT_E_BASE_FORMS:
            return silent_e
        return stem
    if tok.endswith("ies") and len(tok) > 3:
        return tok[:-3] + "y"
    if tok.endswith(("ches", "oes", "ses", "shes", "xes", "zes")) and len(tok) > 4:
        return tok[:-2]
    if tok.endswith("s") and len(tok) > 2:
        return tok[:-1]
    return tok


def _free_text_nlp_preprocess(
    caption: str, *, use_optional_nltk: bool = False
) -> Tuple[List[str], List[str], List[str]]:
    """Create aligned lemma, POS, and surface tokens for caption-only input.

    Deterministic local motion-verb heuristics are the default. NLTK tagging and
    WordNet lemmatization may be opted into explicitly; missing resources then
    fall back to the local rules. Side words are never verb-lemmatized because
    WordNet can map ``left`` to ``leave``.
    """

    surface_tokens = [tok for tok in re.findall(r"[A-Za-z0-9\-']+", str(caption)) if tok]
    if not surface_tokens:
        return [], [], []

    tagged_tokens: List[str] = []
    pos_tags: List[str] = []
    lemma_tokens: List[str] = []

    pos_pairs = None
    if use_optional_nltk and nltk is not None:
        try:
            pos_pairs = nltk.pos_tag(surface_tokens)
        except Exception:
            pos_pairs = None

    lemmatizer = None
    if use_optional_nltk and WordNetLemmatizer is not None:
        try:
            lemmatizer = WordNetLemmatizer()
            _ = lemmatizer.lemmatize("walking", "v")
        except Exception:
            lemmatizer = None

    for raw_tok in surface_tokens:
        norm_tok = _normalize_surface_token(raw_tok)
        pos = ""
        lemma = norm_tok
        if pos_pairs is not None:
            pos = str(pos_pairs[len(pos_tags)][1])
        # SIDE_WORDS ("left", "right", "both") are spatial modifiers in motion descriptions.
        # "left" lemmatizes to "leave" under WordNet (a valid motion verb), which causes
        # "wave left and right arm" to be misidentified as three serial events.
        # Guard: never lemmatize or heuristic-map side words into verb triggers.
        if norm_tok not in SIDE_WORDS:
            if lemmatizer is not None and norm_tok:
                try:
                    lemma = _normalize_surface_token(lemmatizer.lemmatize(norm_tok, _penn_to_wordnet_pos(pos)))
                except Exception:
                    lemma = norm_tok
            if not lemma or lemma not in verb2parts:
                mapped_lemma = _heuristic_verb_lemma(norm_tok)
                if mapped_lemma in verb2parts:
                    lemma = mapped_lemma
            if not lemma:
                lemma = norm_tok
        if not pos and lemma in verb2parts and lemma != norm_tok:
            pos = "VB_HEUR"
        tagged_tokens.append(raw_tok)
        pos_tags.append(pos)
        lemma_tokens.append(lemma)
    return lemma_tokens, pos_tags, tagged_tokens


def _canonical_parts_from_verb(verb: str) -> List[str]:
    """Collapse a verb's five-part mapping into current mask4 hint names.

    Hands expand to both ``lhand`` and ``rhand``. Current behavior maps any of the
    source legs, orientation, or trajectory bits to ``lower``, yielding labels from
    ``mask4=[spine,lhand,rhand,lower]``.
    """

    mask5 = verb2parts.get(verb)
    if mask5 is None:
        return list(OPEN_VOCAB_PART_PRIORS.get(verb, []))
    out: List[str] = []
    if len(mask5) >= 1 and bool(mask5[0]):
        out.append("spine")
    if len(mask5) >= 2 and bool(mask5[1]):
        out.extend(["lhand", "rhand"])
    if len(mask5) >= 5 and bool(mask5[2] or mask5[3] or mask5[4]):
        out.append("lower")
    return out


@dataclass
class ParsedTextLine:
    """Parsed HumanML3D text record and token-level provenance.

    ``lemma_tokens``, ``pos_tags``, and ``tagged_tokens`` are position-aligned.
    ``f_tag`` and ``to_tag`` are optional HumanML3D subclip times in seconds; this
    parser stores them but does not crop or convert them to frames.
    """

    raw_line: str
    caption: str
    lemma_tokens: List[str]
    pos_tags: List[str]
    tagged_tokens: List[str]
    f_tag: Optional[float]
    to_tag: Optional[float]
    file_id: Optional[str] = None
    line_idx: Optional[int] = None


@dataclass
class MotionEvent:
    """Structured event extracted from one normalized caption-token sequence.

    ``trigger_idx`` and ``local_start``/``local_end`` are global zero-based token
    indices; local endpoints are inclusive. ``trigger_local_start`` and
    ``trigger_local_end`` are inclusive offsets within ``local_text``. ``parts_hint``
    uses names from ``mask4=[spine,lhand,rhand,lower]``. ``relation_to_prev`` is one
    of ``parallel``, ``before``, ``after``, ``then``, ``seq``, or ``None``. ``slots``
    may contain side, manner, body-parts, direction, target relation/target,
    effector, catenative-frame metadata, attached/complement actions, and
    phrase-alias metadata such as style.
    """

    verb: str
    trigger_lemma: str
    trigger_idx: int
    local_text: str
    parts_hint: List[str]
    relation_to_prev: Optional[str] = None
    modifier_text: str = ""
    local_start: Optional[int] = None
    local_end: Optional[int] = None
    trigger_local_start: Optional[int] = None
    trigger_local_end: Optional[int] = None
    slots: Dict[str, Any] = field(default_factory=dict)
    verb_source: str = "unknown"
    parts_source: str = "unknown"
    relation_source: str = "unknown"
    repeat_source: str = "unknown"
    span_source: str = "unknown"
    modifier_action_sources: List[str] = field(default_factory=list)

    def to_dict(self, *, include_provenance: bool = False) -> Dict[str, Any]:
        """Serialize semantic fields and optionally parser-evidence provenance."""

        payload = asdict(self)
        if not include_provenance:
            for key in (
                "verb_source",
                "parts_source",
                "relation_source",
                "repeat_source",
                "span_source",
                "modifier_action_sources",
            ):
                payload.pop(key, None)
        return payload

    def provenance_dict(self) -> Dict[str, Any]:
        """Return parser-evidence sources without repeating semantic labels."""

        return {
            "verb_source": self.verb_source,
            "parts_source": self.parts_source,
            "relation_source": self.relation_source,
            "repeat_source": self.repeat_source,
            "span_source": self.span_source,
            "modifier_action_sources": list(self.modifier_action_sources),
        }


@dataclass
class TriggerCandidate:
    trigger_idx: int
    canonical_verb: str
    extra_slots: Dict[str, Any] = field(default_factory=dict)
    trigger_span_start: Optional[int] = None
    trigger_span_end: Optional[int] = None
    verb_source: str = "lexical_token"

    def __post_init__(self):
        if self.trigger_span_start is None:
            self.trigger_span_start = int(self.trigger_idx)
        if self.trigger_span_end is None:
            self.trigger_span_end = int(self.trigger_idx)


def parse_text_line(
    raw_line: str,
    *,
    file_id: Optional[str] = None,
    line_idx: Optional[int] = None,
    use_caption_nlp: bool = False,
    use_optional_nltk: bool = False,
) -> ParsedTextLine:
    """Parse one HumanML3D text line into caption and aligned token fields.

    Args:
        raw_line: ``caption#lemma/POS ...#from_tag#to_tag`` record. Missing fields
            are allowed; caption-only input is tokenized and lemmatized locally.
        file_id: Optional source identifier retained as provenance.
        line_idx: Optional zero-based source-line index retained as provenance.
        use_caption_nlp: Ignore provided lemma/POS tags and reprocess the caption
            with deterministic local rules by default.
        use_optional_nltk: Opt into installed NLTK POS/WordNet evidence when
            locally reprocessing a caption. Pin its package/data versions when
            enabling this option because they can alter event detection.

    Returns:
        A ``ParsedTextLine``. Malformed or empty time tags become ``None`` rather
        than raising. Provided tagged tokens are split at their final ``/``; when no
        tagged sequence exists, local heuristics are used unless NLTK is
        explicitly requested.
    """

    parts = raw_line.rstrip("\n").split("#")
    caption = parts[0].strip()
    tagged = parts[1].strip() if len(parts) > 1 else ""
    tagged_tokens = [tok for tok in tagged.split() if tok]
    lemma_tokens: List[str] = []
    pos_tags: List[str] = []
    for tok in tagged_tokens:
        if "/" in tok:
            lemma, pos = tok.rsplit("/", 1)
            lemma_tokens.append(_normalize_surface_token(lemma))
            pos_tags.append(pos)
        else:
            lemma_tokens.append(_normalize_surface_token(tok))
            pos_tags.append("")
    if caption and (use_caption_nlp or not lemma_tokens):
        lemma_tokens, pos_tags, tagged_tokens = _free_text_nlp_preprocess(
            caption, use_optional_nltk=use_optional_nltk
        )
    lemma_tokens = [EXACT_LEMMA_REPAIRS.get(token, token) for token in lemma_tokens]

    def _parse_tag(idx: int) -> Optional[float]:
        if len(parts) <= idx:
            return None
        val = parts[idx].strip()
        if not val:
            return None
        try:
            out = float(val)
        except Exception:
            return None
        return out

    return ParsedTextLine(
        raw_line=raw_line.rstrip("\n"),
        caption=caption,
        lemma_tokens=lemma_tokens,
        pos_tags=pos_tags,
        tagged_tokens=tagged_tokens,
        f_tag=_parse_tag(2),
        to_tag=_parse_tag(3),
        file_id=file_id,
        line_idx=line_idx,
    )


def _normalize_allowed_verbs(allowed_verbs: Optional[Iterable[str]]) -> Optional[Set[str]]:
    if allowed_verbs is None:
        return None
    out = {str(v).strip().lower() for v in allowed_verbs if str(v).strip()}
    return out if out else set()


def _verb_allowed(verb: str, allowed_verbs: Optional[Set[str]]) -> bool:
    return allowed_verbs is None or str(verb) in allowed_verbs


def _carrier_effector_slots(tokens: Sequence[str], trigger_idx: int) -> Dict[str, Any]:
    """Recover an effector from a nearby ``use <body part> to`` carrier.

    The carrier is not an event, but its anatomy is an argument of the concrete
    predicate: ``uses the right hand to tap`` should assign the tap to the right
    hand even though the parser's conservative local span starts at ``tap``.
    """

    for carrier_idx in range(trigger_idx - 1, max(-1, trigger_idx - 9), -1):
        carrier = _open_vocab_verb_lemma(tokens[carrier_idx])
        if carrier != "use":
            continue
        between = list(tokens[carrier_idx + 1 : trigger_idx])
        if "to" not in between:
            continue
        for body_idx, token in enumerate(between):
            canonical = BODY_PART_CANONICAL.get(token)
            if canonical is None:
                continue
            side = None
            if body_idx > 0 and between[body_idx - 1] in {"left", "right", "both"}:
                side = between[body_idx - 1]
            if canonical in {"hand", "arm", "elbow", "wrist"}:
                slots: Dict[str, Any] = {"effector": "hands"}
            elif canonical in {"leg", "knee", "foot", "ankle"}:
                slots = {"effector": "lower"}
            else:
                continue
            if side is not None:
                slots["side"] = side
            return slots
        return {}
    return {}


def _body_subject_slots(tokens: Sequence[str], trigger_idx: int) -> Dict[str, Any]:
    """Recover an adjacent anatomy subject, allowing one intervening auxiliary."""

    body_idx = trigger_idx - 1
    if body_idx >= 0 and tokens[body_idx] in AUX_WORDS:
        body_idx -= 1
    if body_idx < 0 or tokens[body_idx] not in BODY_PART_CANONICAL:
        return {}
    if body_idx >= 2 and tokens[body_idx - 2] in {
        "above",
        "behind",
        "below",
        "near",
        "on",
        "over",
        "to",
        "toward",
        "towards",
        "under",
    }:
        # ``above their head, is moving it`` makes head a spatial reference,
        # not the subject separated from moving by the auxiliary.
        return {}

    body_part = BODY_PART_CANONICAL[tokens[body_idx]]
    slots: Dict[str, Any] = {
        "body_parts": [body_part],
        "body_part_subject": True,
    }
    if body_part in {"body", "chest", "hip", "torso", "waist"}:
        slots["effector"] = "spine"
    elif body_part in {"arm", "elbow", "forearm", "hand"}:
        slots["effector"] = "arms"
    elif body_part in {"ankle", "foot", "knee", "leg"}:
        slots["effector"] = "lower"

    side = None
    if body_idx >= 1 and tokens[body_idx - 1] in {"left", "right", "both"}:
        side = tokens[body_idx - 1]
    elif (
        body_idx >= 2
        and tokens[body_idx - 2] in {"left", "right", "both"}
        and tokens[body_idx - 1] in {"her", "his", "its", "my", "our", "their", "your"}
    ):
        side = tokens[body_idx - 2]
    elif (
        body_idx >= 3
        and tokens[body_idx - 1] == "and"
        and tokens[body_idx - 2] in BODY_PART_CANONICAL
        and tokens[body_idx - 3] in {"left", "right", "both"}
    ):
        # Coordinated anatomy can share its explicit side:
        # ``the right hand and arm pointing``.
        side = tokens[body_idx - 3]
    if side is not None:
        slots["side"] = side
    return slots


def _detect_trigger_candidates(
    tokens: Sequence[str],
    pos_tags: Optional[Sequence[str]] = None,
    surface_tokens: Optional[Sequence[str]] = None,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
) -> List[TriggerCandidate]:
    """Detect ordered canonical motion-verb triggers in normalized tokens.

    ``allowed_verbs=None`` permits every shared motion verb, while an empty iterable
    permits none. The allow-list is normalized to lowercase and is applied after
    multi-token action aliases are canonicalized. POS and phrase-context rules
    suppress noun-like false positives.
    """

    allowed_set = _normalize_allowed_verbs(allowed_verbs)
    out: List[TriggerCandidate] = []
    n = len(tokens)
    alias_consumed_trigger_positions = set()
    for i in range(n):
        if i in alias_consumed_trigger_positions:
            continue
        surface_i = (
            _normalize_surface_token(surface_tokens[i])
            if surface_tokens is not None and i < len(surface_tokens)
            else tokens[i]
        )
        head_lemma = _open_vocab_verb_lemma(tokens[i])
        negated_carrier = i > 0 and tokens[i - 1] in {"never", "not"}
        carrier_left = [
            _open_vocab_verb_lemma(token)
            for token in tokens[max(0, i - 4) : i]
        ]
        unrealized_frame = (
            (i > 0 and tokens[i - 1] == "like")
            or any(token in {"attempt", "fail"} for token in carrier_left)
        )
        if (
            open_vocab
            and head_lemma in {"do", "give", "make", "perform"}
            and not negated_carrier
            and not unrealized_frame
        ):
            asserted_action = None
            action_start = None
            action_end = None
            action_slots: Dict[str, Any] = {}
            for noun_idx in range(i + 1, min(n, i + 9)):
                if tokens[noun_idx] in EXPLICIT_RELATION_TOKENS | {"after", "before", "while", "whilst"}:
                    break
                if tokens[noun_idx] in {"never", "not"}:
                    break
                noun = _open_vocab_verb_lemma(tokens[noun_idx])
                if head_lemma in {"do", "perform"} and noun == "cart" and noun_idx + 1 < n:
                    wheel = _open_vocab_verb_lemma(tokens[noun_idx + 1])
                    if wheel == "wheel":
                        asserted_action = "cartwheel"
                        action_start = noun_idx
                        action_end = noun_idx + 1
                        break
                if noun in {"air", "cat", "high", "side"} and noun_idx + 1 < n:
                    compound = (noun, _open_vocab_verb_lemma(tokens[noun_idx + 1]))
                    compound_key = {
                        ("air", "kick"): "airkick",
                        ("cat", "walk"): "catwalk",
                        ("high", "five"): "high-five",
                        ("side", "kick"): "sidekick",
                    }.get(compound)
                    spec = OPEN_VOCAB_CARRIER_ACTION_NOUNS.get(str(compound_key))
                    if spec is not None and head_lemma in spec[1]:
                        asserted_action = spec[0]
                        action_start = noun_idx
                        action_end = noun_idx + 1
                        action_slots = dict(spec[2])
                        break
                canonical = (
                    OPEN_VOCAB_ASSERTED_ACTION_NOUNS.get(noun)
                    if head_lemma in {"do", "perform"}
                    else None
                )
                if canonical is None:
                    spec = OPEN_VOCAB_CARRIER_ACTION_NOUNS.get(noun)
                    if spec is not None and head_lemma in spec[1]:
                        canonical = spec[0]
                        action_slots = dict(spec[2])
                if canonical is not None:
                    asserted_action = canonical
                    action_start = noun_idx
                    action_end = noun_idx
                    break
            fails_after_action = (
                action_end is not None
                and any(
                    _open_vocab_verb_lemma(token) == "fail"
                    for token in tokens[action_end + 1 : min(n, action_end + 5)]
                )
            )
            if (
                asserted_action is not None
                and action_start is not None
                and action_end is not None
                and not fails_after_action
            ):
                if _verb_allowed(asserted_action, allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=action_end,
                            canonical_verb=asserted_action,
                            extra_slots={
                                "asserted_action_noun": True,
                                **action_slots,
                            },
                            trigger_span_start=i,
                            trigger_span_end=action_end,
                            verb_source="guarded_action_nominal",
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, action_end + 1))
                continue
        if open_vocab and head_lemma in {
            "assume",
            "do",
            "end",
            "finish",
            "perform",
            "strike",
        }:
            # Named poses are predicates only when a carrier/result frame asserts
            # them.  ``stand in a T-pose`` remains one stand event whose parts are
            # refined later, while ``do/end in a T-pose`` gets its own state.
            pose_idx = next(
                (
                    j
                    for j in range(i + 1, min(n, i + 7))
                    if tokens[j] in {"t-pose", "tpose"}
                    or (j > i + 1 and tokens[j - 1 : j + 1] == ["t", "pose"])
                ),
                None,
            )
            if pose_idx is not None:
                canonical = "t-pose" if head_lemma in {"end", "finish"} else "pose"
                if _verb_allowed(canonical, allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=pose_idx,
                            canonical_verb=canonical,
                            extra_slots={
                                "named_t_pose": True,
                                "purpose_pose": head_lemma not in {"end", "finish"},
                            },
                            trigger_span_start=i,
                            trigger_span_end=pose_idx,
                            verb_source="guarded_named_pose",
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, pose_idx + 1))
                continue
        if open_vocab and head_lemma in {"do", "make", "perform"}:
            compound_turn_idx = next(
                (
                    j
                    for j in range(i + 1, min(n, i + 6))
                    if tokens[j].endswith("-turn")
                ),
                None,
            )
            if compound_turn_idx is not None:
                if _verb_allowed("turn", allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=compound_turn_idx,
                            canonical_verb="turn",
                            trigger_span_start=i,
                            trigger_span_end=compound_turn_idx,
                            verb_source="guarded_action_nominal",
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, compound_turn_idx + 1))
                continue
        if open_vocab and head_lemma == "make":
            # A visible ``make a [modifier] circle`` construction realizes the
            # semantic circle action when a with/use phrase supplies an active
            # arm or hand. Passive locations such as hands in pockets do not.
            circle_idx = next(
                (
                    j
                    for j in range(i + 1, min(n, i + 6))
                    if tokens[j] == "circle"
                    and not any(
                        token in EXPLICIT_RELATION_TOKENS
                        for token in tokens[i + 1 : j]
                    )
                ),
                None,
            )
            if circle_idx is not None:
                active_body_idx = next(
                    (
                        j
                        for j in range(circle_idx + 1, min(n, circle_idx + 10))
                        if tokens[j] in {"arm", "arms", "hand", "hands"}
                        and any(
                            token in {"use", "using", "with"}
                            for token in tokens[circle_idx + 1 : j]
                        )
                        and (
                            j + 1 >= n
                            or tokens[j + 1] not in {"at", "by", "in", "inside", "on"}
                        )
                        and not any(
                            _is_verb_pos(pos_tags[k] if pos_tags is not None else None)
                            or (
                                surface_tokens is not None
                                and k < len(surface_tokens)
                                and _normalize_surface_token(surface_tokens[k]).endswith(("ing", "ed"))
                            )
                            for k in range(circle_idx + 1, j)
                        )
                        and not (
                            j + 1 < n
                            and surface_tokens is not None
                            and j + 1 < len(surface_tokens)
                            and _normalize_surface_token(surface_tokens[j + 1]).endswith(("ing", "ed"))
                            and _open_vocab_verb_lemma(tokens[j + 1]) not in {"end", "finish"}
                        )
                    ),
                    None,
                )
                if active_body_idx is not None:
                    extra: Dict[str, Any] = {
                        "effector": "arms",
                        "body_parts": [BODY_PART_CANONICAL[tokens[active_body_idx]]],
                    }
                    if active_body_idx > 0 and tokens[active_body_idx - 1] in {
                        "left",
                        "right",
                        "both",
                    }:
                        extra["side"] = tokens[active_body_idx - 1]
                    if _verb_allowed("circle", allowed_set):
                        out.append(
                            TriggerCandidate(
                                trigger_idx=circle_idx,
                                canonical_verb="circle",
                                extra_slots=extra,
                                trigger_span_start=i,
                                trigger_span_end=circle_idx,
                                verb_source="guarded_action_nominal",
                            )
                        )
                    alias_consumed_trigger_positions.update(range(i + 1, circle_idx + 1))
                    continue
        if open_vocab and head_lemma == "have":
            # ``have/has/had a seat`` is the sitting idiom, not a seat event.
            if (
                i + 2 < n
                and tokens[i + 1] in {"a", "an"}
                and tokens[i + 2] == "seat"
            ):
                if (
                    i + 3 < n
                    and tokens[i + 3] in {"belt", "cover", "cushion"}
                    and not _is_verb_pos(
                        pos_tags[i + 3] if pos_tags is not None and i + 3 < len(pos_tags) else None
                    )
                ):
                    alias_consumed_trigger_positions.update({i + 1, i + 2, i + 3})
                    continue
                if _verb_allowed("sit", allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=i + 2,
                            canonical_verb="sit",
                            trigger_span_start=i,
                            trigger_span_end=i + 2,
                            verb_source="guarded_action_nominal",
                        )
                    )
                alias_consumed_trigger_positions.update({i + 1, i + 2})
                continue
        if (
            open_vocab
            and surface_i == "followed"
            and i + 2 < n
            and tokens[i + 1] == "by"
            and out
        ):
            body_idx = next(
                (
                    j
                    for j in range(i + 2, min(n, i + 6))
                    if tokens[j] in BODY_PART_CANONICAL
                ),
                None,
            )
            if body_idx is not None and not any(
                token in EXPLICIT_RELATION_TOKENS
                for token in tokens[i + 2 : body_idx]
            ):
                source = out[-1]
                if _verb_allowed(source.canonical_verb, allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=i,
                            canonical_verb=source.canonical_verb,
                            extra_slots={"elliptical_followed_by": True},
                            trigger_span_start=i,
                            trigger_span_end=body_idx,
                            verb_source="elliptical_inheritance",
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, body_idx + 1))
                continue
        if open_vocab and _open_vocab_verb_lemma(tokens[i]) == "take":
            # Collapse light-verb action nouns such as ``take a seat`` and
            # ``take two more steps``.  A relation/preposition before the noun
            # makes it a different construction and stops the short scan.
            matched_action_noun = False
            for noun_idx in range(i + 1, min(n, i + 6)):
                if tokens[noun_idx] in EXPLICIT_RELATION_TOKENS | {
                    "after",
                    "before",
                    "of",
                    "to",
                    "while",
                    "whilst",
                    "with",
                }:
                    break
                noun = _open_vocab_verb_lemma(tokens[noun_idx])
                canonical = OPEN_VOCAB_TAKE_ACTION_NOUNS.get(noun)
                if canonical is None:
                    continue
                if noun == "jump" and noun_idx + 1 < n and tokens[noun_idx + 1] == "rope":
                    # ``take a jump rope`` manipulates an object; the later
                    # ``jump(ing) rope`` predicate, if any, is detected itself.
                    break
                if _verb_allowed(canonical, allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=noun_idx,
                            canonical_verb=canonical,
                            trigger_span_start=i,
                            trigger_span_end=noun_idx,
                            verb_source="guarded_action_nominal",
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, noun_idx + 1))
                matched_action_noun = True
                break
            if matched_action_noun:
                continue
        if open_vocab and _open_vocab_verb_lemma(tokens[i]) == "throw":
            # Action-noun support may contain an article/adjective, unlike the
            # adjacent ``throw punches`` alias above.
            for punch_idx in range(i + 1, min(n, i + 5)):
                if tokens[punch_idx] in EXPLICIT_RELATION_TOKENS | {
                    "after",
                    "before",
                    "to",
                    "while",
                    "whilst",
                    "with",
                }:
                    break
                if _open_vocab_verb_lemma(tokens[punch_idx]) != "punch":
                    continue
                if _verb_allowed("punch", allowed_set):
                    out.append(
                        TriggerCandidate(
                            trigger_idx=punch_idx,
                            canonical_verb="punch",
                            extra_slots=_carrier_effector_slots(tokens, punch_idx),
                            trigger_span_start=i,
                            trigger_span_end=punch_idx,
                            verb_source="guarded_action_nominal",
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, punch_idx + 1))
                break
            else:
                punch_idx = -1
            if punch_idx >= 0 and punch_idx < n and _open_vocab_verb_lemma(tokens[punch_idx]) == "punch":
                continue
        if (
            open_vocab
            and surface_i == "seated"
            and i + 1 < n
            and tokens[i + 1] in {"pose", "position", "posture"}
        ):
            left = list(tokens[max(0, i - 7) : i])
            source_of_transition = "from" in left and (
                (
                    "up" in left
                    and any(_open_vocab_verb_lemma(tok) in {"get", "stand"} for tok in left)
                )
                or any(_open_vocab_verb_lemma(tok) == "rise" for tok in left)
            )
            if source_of_transition:
                continue
            if _verb_allowed("sit", allowed_set):
                out.append(
                    TriggerCandidate(
                        trigger_idx=i,
                        canonical_verb="sit",
                        extra_slots={"posture_complement": True},
                        verb_source="guarded_named_pose",
                    )
                )
            continue
        if (
            open_vocab
            and i + 2 < n
            and tokens[i] == "stand"
            and tokens[i + 2] == "up"
            and tokens[i + 1] in MANNER_WORDS | {"back"}
        ):
            if _verb_allowed("stand_up", allowed_set):
                out.append(
                    TriggerCandidate(
                        trigger_idx=i + 2,
                        canonical_verb="stand_up",
                        trigger_span_start=i,
                        trigger_span_end=i + 2,
                        verb_source="lexical_phrase_alias",
                    )
                )
            alias_consumed_trigger_positions.update({i + 1, i + 2})
            continue
        if i + 1 < n:
            phrase = (
                (_open_vocab_verb_lemma(tokens[i]) if open_vocab else tokens[i]),
                tokens[i + 1],
            )
            phrase_spec = ACTION_PHRASE_ALIASES.get(phrase)
            if phrase_spec is None and open_vocab:
                phrase_spec = OPEN_VOCAB_ACTION_PHRASES.get(phrase)
            if phrase_spec is not None:
                if phrase == ("pick", "up") and any(
                    tok in {"intensity", "pace", "speed"} for tok in tokens[i + 2 : i + 6]
                ):
                    alias_consumed_trigger_positions.add(i + 1)
                    continue
                verb, extra = phrase_spec
                if not _verb_allowed(verb, allowed_set):
                    continue
                out.append(
                    TriggerCandidate(
                        trigger_idx=i + 1,
                        canonical_verb=verb,
                        extra_slots=dict(extra),
                        trigger_span_start=i,
                        trigger_span_end=i + 1,
                        verb_source="lexical_phrase_alias",
                    )
                )
                alias_consumed_trigger_positions.add(i + 1)
                continue
        lemma = tokens[i]
        surface = (
            _normalize_surface_token(surface_tokens[i])
            if surface_tokens is not None and i < len(surface_tokens)
            else lemma
        )
        if open_vocab and (lemma in NON_ACTION_ING_PRONOUNS or len(lemma) <= 1):
            continue
        if open_vocab and surface in OPEN_VOCAB_NON_EVENTS:
            continue
        light_action_noun = any(
            _open_vocab_verb_lemma(token) in {"do", "make", "perform", "take"}
            for token in tokens[max(0, i - 4) : i]
        ) and not any(
            token in EXPLICIT_RELATION_TOKENS for token in tokens[max(0, i - 4) : i]
        ) and lemma in verb2parts
        posture_pos = (
            str(pos_tags[i]).upper()
            if pos_tags is not None and i < len(pos_tags)
            else ""
        )
        posture_noun = (
            lemma in {"crouch", "kneel", "pose", "sit", "squat", "stand"}
            and i + 1 < n
            and tokens[i + 1] in {"pose", "position", "posture"}
            and posture_pos != "ADJ"
            and not posture_pos.startswith("JJ")
        )
        action_noun = (
            (i + 1 < n and tokens[i + 1] == "motion")
            or light_action_noun
            or posture_noun
        )
        if action_noun and lemma not in verb2parts:
            lemma = _heuristic_verb_lemma(lemma)
        pos = ""
        if pos_tags is not None and i < len(pos_tags):
            pos = str(pos_tags[i]).upper()
        prev_token = tokens[i - 1] if i > 0 else None
        finite_predicate_context = (
            prev_token in PEOPLE_WORDS
            or prev_token in {"and", "but", "he", "she", "they", "then"}
            or prev_token in BODY_PART_CANONICAL
        )
        explicit_clause_subject = prev_token in PEOPLE_WORDS or prev_token in {
            "he",
            "she",
            "they",
        }
        controlled_infinitive_context = (
            prev_token == "to"
            and i >= 2
            and _open_vocab_verb_lemma(tokens[i - 2])
            in COMPLEMENT_HEAD_CARRIERS
        )
        open_predicate = open_vocab and (
            _is_verb_pos(pos)
            or lemma.endswith("ing")
            or lemma.endswith("ed")
            or surface in _IRREGULAR_VERB_FORMS
            or (lemma == "set" and "down" in tokens[i + 1 : i + 5])
            or (surface.endswith("s") and len(surface) > 3 and finite_predicate_context)
            or (lemma in OPEN_VOCAB_BASE_PREDICATE_FORMS and explicit_clause_subject)
            or controlled_infinitive_context
        )
        if open_predicate and lemma not in verb2parts:
            lemma = _open_vocab_verb_lemma(lemma)
        if lemma in OPEN_VOCAB_NON_EVENTS:
            continue
        if open_predicate and lemma in NON_PHYSICAL_OPEN_VOCAB_VERBS:
            continue
        if lemma in verb2parts or open_predicate:
            if open_vocab and lemma == "pick" and "up" in tokens[i + 1 : i + 5]:
                lemma = "pick_up"
            elif open_vocab and lemma == "put" and "away" in tokens[i + 1 : i + 5]:
                lemma = "put_away"
            if not _verb_allowed(lemma, allowed_set):
                continue
            if lemma in BODY_PART_CANONICAL:
                prev = tokens[i - 1] if i > 0 else None
                subject_like = prev in PEOPLE_WORDS or prev in {"he", "she", "they", "someone", "somebody"}
                if not subject_like:
                    continue
            if lemma in AMBIGUOUS_NOUNLIKE_TRIGGERS and not action_noun and not _is_verb_pos(pos):
                prev = tokens[i - 1] if i > 0 else None
                clause_predicate_context = (
                    prev in PEOPLE_WORDS
                    or prev in {"he", "she", "they", "someone", "somebody", "stop"}
                )
                infinitive_context = prev == "to" and not (
                    lemma == "open"
                    and i + 1 < n
                    and tokens[i + 1] in {"area", "circle", "motion", "position", "shape", "space"}
                )
                if not (
                    infinitive_context
                    or (lemma == "walk" and clause_predicate_context)
                    or action_noun
                ):
                    continue
            prior_step_locomotion_idx = None
            if lemma == "step":
                prior_step_locomotion_idx = next(
                    (
                        j
                        for j in range(i - 1, max(-1, i - 7), -1)
                        if _open_vocab_verb_lemma(tokens[j]) in COUNTED_STEP_OWNER_VERBS
                    ),
                    None,
                )
            step_unit_context = i > 0 and (
                tokens[i - 1] in COUNT_WORDS
                or (
                    tokens[i - 1] in {"a", "an", "the"}
                    and prior_step_locomotion_idx is not None
                )
            )
            if lemma == "step" and (not _is_verb_pos(pos) or step_unit_context):
                # The broader displacement family is safe for an explicitly
                # counted unit, but a bare ``step`` after ``turn`` may be a
                # second finite predicate even when POS evidence is missing.
                owner_verbs = (
                    COUNTED_STEP_OWNER_VERBS
                    if step_unit_context
                    else {"climb", "jog", "run", "walk"}
                )
                prior_locomotion_idx = next(
                    (
                        j
                        for j in range(i - 1, max(-1, i - 7), -1)
                        if _open_vocab_verb_lemma(tokens[j]) in owner_verbs
                    ),
                    None,
                )
                direct_take_count = "take" in tokens[max(0, i - 3) : i] and any(
                    tok in COUNT_WORDS for tok in tokens[max(0, i - 2) : i]
                )
                if (
                    prior_locomotion_idx is not None
                    and not direct_take_count
                    and not any(
                        tok in EXPLICIT_RELATION_TOKENS
                        for tok in tokens[prior_locomotion_idx + 1 : i]
                    )
                ):
                    continue
            if i > 0 and tokens[i - 1] == "stop" and surface.endswith("ing"):
                continue
            if _should_skip_trigger(tokens, i, lemma, surface_tokens=surface_tokens):
                continue
            trigger_span_start = i
            candidate_slots = _carrier_effector_slots(tokens, i) if open_vocab else {}
            if posture_noun or (
                lemma in {"crouch", "kneel", "sit", "squat", "stand"}
                and i >= 2
                and tokens[i - 1] in {"a", "the"}
                and tokens[i - 2] in {"from", "in"}
            ):
                candidate_slots["posture_complement"] = True
            subject_slots = _body_subject_slots(tokens, i)
            if subject_slots and (
                surface.endswith(("ing", "ed"))
                or surface in _IRREGULAR_VERB_FORMS
                or (
                    surface.endswith("s")
                    and any(
                        part in {"body", "chest", "hip", "torso", "waist"}
                        for part in subject_slots.get("body_parts", [])
                    )
                    and "upper" in tokens[max(0, i - 4) : i]
                )
            ):
                candidate_slots.update(subject_slots)
            independently_finite_surface = (
                surface.endswith("s")
                and i > 0
                and tokens[i - 1]
                not in COUNT_WORDS | STEP_UNIT_MODIFIERS | {"a", "an", "more", "the"}
            )
            if (action_noun or not _is_verb_pos(pos)) and not independently_finite_surface:
                for light_idx in range(i - 1, max(-1, i - 7), -1):
                    if _open_vocab_verb_lemma(tokens[light_idx]) not in {
                        "do",
                        "make",
                        "repeat",
                        "take",
                    }:
                        continue
                    if any(
                        tok in EXPLICIT_RELATION_TOKENS
                        for tok in tokens[light_idx + 1 : i]
                    ):
                        break
                    if any(
                        item.trigger_idx > light_idx for item in out
                    ):
                        break
                    trigger_span_start = light_idx
                    break
            out.append(
                TriggerCandidate(
                    trigger_idx=i,
                    canonical_verb=lemma,
                    extra_slots=candidate_slots,
                    trigger_span_start=trigger_span_start,
                    trigger_span_end=i,
                    verb_source=(
                        "guarded_action_nominal"
                        if trigger_span_start < i
                        else "lexical_token"
                    ),
                )
            )
    dedup: List[TriggerCandidate] = []
    seen = set()
    for item in out:
        key = (item.trigger_idx, item.canonical_verb)
        if key in seen:
            continue
        seen.add(key)
        dedup.append(item)
    dedup.sort(key=lambda x: x.trigger_idx)
    return dedup


def _add_static_configuration_candidates(
    tokens: Sequence[str],
    triggers: Sequence[TriggerCandidate],
    *,
    open_vocab: bool,
) -> List[TriggerCandidate]:
    """Add observable straight-limb states that have no lexical predicate.

    Captions frequently encode a concurrent pose as ``standing with arms straight
    out`` or ``with a hand at shoulder level``. Directional straight-limb phrases
    emit ``extend``; an undirected ``arms straight`` emits ``straighten``. The rule
    avoids duplicating states already governed by a concrete limb action.
    """

    if not open_vocab:
        return list(triggers)

    out = list(triggers)
    governing_limb_actions = {
        "bring",
        "drop",
        "extend",
        "hold",
        "lift",
        "lower",
        "move",
        "point",
        "put",
        "raise",
        "reach",
        "spread",
        "stretch",
    }
    body_tokens = {
        "arm": "hands",
        "arms": "hands",
        "feat": "lower",
        "feet": "lower",
        "foot": "lower",
        "hand": "hands",
        "hands": "hands",
        "leg": "lower",
        "legs": "lower",
    }
    for body_idx, body_token in enumerate(tokens[:-1]):
        effector = body_tokens.get(body_token)
        if effector is None:
            continue

        # A small-clause body position has no lexical verb but asserts an
        # observable configuration: ``with hand at shoulder level``.
        level_end = None
        if body_idx + 3 < len(tokens) and tokens[body_idx + 1] == "at":
            if tokens[body_idx + 3] == "level":
                level_end = body_idx + 3
            elif (
                body_idx + 4 < len(tokens)
                and tokens[body_idx + 2] in {"a", "an", "the"}
                and tokens[body_idx + 4] == "level"
            ):
                level_end = body_idx + 4
        if level_end is not None:
            previous = next(
                (item for item in reversed(out) if item.trigger_idx < body_idx),
                None,
            )
            gap_start = previous.trigger_idx + 1 if previous is not None else 0
            gap = list(tokens[gap_start:body_idx])
            if "with" in gap or previous is None or previous.extra_slots.get("static_configuration"):
                extra: Dict[str, Any] = {
                    "effector": effector,
                    "static_configuration": True,
                }
                if body_token in {"arms", "feet", "hands", "legs", "feat"}:
                    extra["side"] = "both"
                out.append(
                    TriggerCandidate(
                        trigger_idx=body_idx + 1,
                        canonical_verb="position",
                        extra_slots=extra,
                        trigger_span_start=body_idx,
                        trigger_span_end=level_end,
                        verb_source="inferred_static_configuration",
                    )
                )

        straight_idx = body_idx + 1
        if tokens[straight_idx] in AUX_WORDS:
            straight_idx += 1
        if straight_idx >= len(tokens) or tokens[straight_idx] != "straight":
            continue
        phrase_end = straight_idx
        canonical_verb = "straighten"
        if straight_idx + 1 < len(tokens) and tokens[straight_idx + 1] in {"down", "out", "up"}:
            phrase_end = straight_idx + 1
            canonical_verb = "extend"
        elif (
            straight_idx + 2 < len(tokens)
            and list(tokens[straight_idx + 1 : straight_idx + 3]) == ["in", "front"]
        ):
            phrase_end = straight_idx + 2
            canonical_verb = "extend"
        if any(
            item.trigger_span_start is not None
            and item.trigger_span_end is not None
            and int(item.trigger_span_start) <= body_idx <= int(item.trigger_span_end)
            for item in out
        ):
            continue

        previous = next(
            (item for item in reversed(out) if item.trigger_idx < body_idx),
            None,
        )
        if previous is not None:
            gap = list(tokens[previous.trigger_idx + 1 : body_idx])
            if (
                previous.canonical_verb in governing_limb_actions
                and not any(tok in EXPLICIT_RELATION_TOKENS for tok in gap)
            ):
                continue

        extra: Dict[str, Any] = {
            "effector": effector,
            "static_configuration": True,
        }
        if body_token in {"arms", "feet", "hands", "legs", "feat"}:
            extra["side"] = "both"
        out.append(
            TriggerCandidate(
                trigger_idx=phrase_end,
                canonical_verb=canonical_verb,
                extra_slots=extra,
                trigger_span_start=body_idx,
                trigger_span_end=phrase_end,
                verb_source="inferred_static_configuration",
            )
        )

    out.sort(key=lambda item: item.trigger_idx)
    return out


def _add_anaphoric_repeat_candidates(
    tokens: Sequence[str],
    triggers: Sequence[TriggerCandidate],
) -> List[TriggerCandidate]:
    """Recover repeated actions expressed only by a pro-form or noun phrase.

    The fallback is intentionally conservative: a clause needs ``again`` or
    ``once more``, must contain no already detected action, and must either share
    a lexical anchor with a prior action clause or use an explicit pro-form such
    as ``do it again``.  The recovered candidate inherits the referenced verb but
    keeps the repetition phrase as its trigger span.
    """

    if not triggers:
        return []

    out = list(triggers)
    original = list(triggers)
    cue_repeat_candidates: List[TriggerCandidate] = []
    generic_reference_tokens = {
        "action",
        "again",
        "do",
        "earlier",
        "it",
        "more",
        "motion",
        "previous",
        "same",
        "thing",
    }
    clause_boundaries = {"after", "and", "before", "then"}

    for cue_idx, cue_token in enumerate(tokens):
        if cue_token == "again":
            cue_end = cue_idx
        elif cue_token == "once" and cue_idx + 1 < len(tokens) and tokens[cue_idx + 1] == "more":
            cue_end = cue_idx + 1
        else:
            continue

        boundary_idx = next(
            (j for j in range(cue_idx - 1, max(-1, cue_idx - 13), -1) if tokens[j] in clause_boundaries),
            None,
        )
        clause_start = int(boundary_idx + 1) if boundary_idx is not None else max(0, cue_idx - 8)
        if any(clause_start <= item.trigger_idx <= cue_end for item in original):
            continue

        clause_tokens = list(tokens[clause_start : cue_end + 1])
        anchors = {
            piece[:-1] if piece.endswith("s") and len(piece) > 3 else piece
            for tok in clause_tokens
            if tok not in STOPWORDS and tok not in generic_reference_tokens and len(tok) > 1
            for piece in tok.split("-")
            if piece
        }
        matched_anchor_idx = next(
            (
                j
                for j in range(clause_start - 1, -1, -1)
                if anchors
                & {
                    piece[:-1] if piece.endswith("s") and len(piece) > 3 else piece
                    for piece in tokens[j].split("-")
                    if piece
                }
            ),
            None,
        )

        referenced = None
        if matched_anchor_idx is not None:
            referenced = next(
                (item for item in reversed(original) if item.trigger_idx <= matched_anchor_idx),
                None,
            )
        elif any(tok in generic_reference_tokens for tok in clause_tokens):
            referenced = next(
                (item for item in reversed(original) if item.trigger_idx < clause_start),
                None,
            )
        if referenced is None:
            continue

        extra_slots: Dict[str, Any] = {
            "repeat_text": "again" if cue_token == "again" else "once more"
        }
        if "same" in clause_tokens:
            extra_slots["anaphoric_repeat"] = True
        if cue_token == "once":
            extra_slots["repeat_count"] = 1
        trigger_idx = next(
            (j for j in range(clause_start, cue_end + 1) if tokens[j] == "do"),
            cue_idx,
        )
        repeat_candidate = TriggerCandidate(
            trigger_idx=trigger_idx,
            canonical_verb=referenced.canonical_verb,
            extra_slots=extra_slots,
            trigger_span_start=clause_start,
            trigger_span_end=cue_end,
            verb_source="anaphoric_inheritance",
        )
        out.append(repeat_candidate)
        cue_repeat_candidates.append(repeat_candidate)

    # ``does the same [motion/thing]`` is a repeat even without ``again``.
    # Recover the nearest concrete action; a directly preceding side-transfer
    # merely changes the effector for the earlier action.
    for do_idx, token in enumerate(tokens[:-2]):
        if _open_vocab_verb_lemma(token) != "do":
            continue
        if list(tokens[do_idx + 1 : do_idx + 3]) != ["the", "same"]:
            continue
        cue_end = do_idx + 2
        if cue_end + 1 < len(tokens) and tokens[cue_end + 1] in {"action", "motion", "thing"}:
            cue_end += 1
        if any(do_idx <= item.trigger_idx <= cue_end for item in original):
            continue
        if any(
            int(item.trigger_span_start) <= cue_end
            and int(item.trigger_span_end) >= do_idx
            for item in cue_repeat_candidates
        ):
            continue
        prior = [item for item in original if item.trigger_idx < do_idx]
        if not prior:
            continue
        referenced = prior[-1]
        if referenced.canonical_verb == "shift" and len(prior) >= 2:
            referenced = prior[-2]
        out.append(
            TriggerCandidate(
                trigger_idx=do_idx,
                canonical_verb=referenced.canonical_verb,
                extra_slots={
                    "anaphoric_repeat": True,
                    "repeat_text": " ".join(tokens[do_idx + 1 : cue_end + 1]),
                },
                trigger_span_start=do_idx,
                trigger_span_end=cue_end,
                verb_source="anaphoric_inheritance",
            )
        )

    out.sort(key=lambda item: item.trigger_idx)
    return out


def _relation_from_gap(gap_tokens: Sequence[str]) -> Optional[str]:
    if "circlethen" in gap_tokens:
        # A known caption typo fuses the path noun and an otherwise explicit
        # temporal cue: ``making a half circlethen turns``.
        return "then"
    for i, token in enumerate(gap_tokens[:-1]):
        if token == "as" and gap_tokens[i + 1] in PEOPLE_WORDS | {"he", "she", "they"}:
            return "parallel"
    for i, token in enumerate(gap_tokens):
        if token == "after" and i > 0 and gap_tokens[i - 1] == "then":
            return "then"
        if token == "after" and i > 0 and gap_tokens[i - 1] == "and":
            return "after"
    for i, token in enumerate(gap_tokens[:-1]):
        if token == "after" and gap_tokens[i + 1] in {"that", "this"}:
            return "after"
        if token in {"proceed", "proceeds", "proceeded", "proceeding"} and gap_tokens[i + 1] == "to":
            return "then"
    for token, relation in RELATION_PRECEDENCE:
        if token in gap_tokens:
            return relation
    if "with" in gap_tokens and any(
        _open_vocab_verb_lemma(token) in {"end", "finish"}
        for token in gap_tokens
    ):
        return "seq"
    if gap_tokens and gap_tokens[-1] == "to":
        return "seq"
    if (
        "from" in gap_tokens
        and any(token in AUX_WORDS for token in gap_tokens)
        and not any(token in EXPLICIT_RELATION_TOKENS for token in gap_tokens)
    ):
        return "before"
    return None


def _raw_tokens_cross_punctuation(
    caption: Optional[str], left_idx: int, right_idx: int
) -> bool:
    """Return whether two word-token indices cross a clause boundary.

    Args:
        caption: Original caption whose word order matches the normalized tokens.
        left_idx: Index of the earlier word token.
        right_idx: Index of the later word token.

    Returns:
        True when sentence punctuation, a semicolon, or a comma occurs between
        the two words. Missing or misaligned source text conservatively returns
        false; the caller must still apply token-level boundary guards.
    """

    if not caption or left_idx < 0 or right_idx <= left_idx:
        return False
    matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
    if right_idx >= len(matches):
        return False
    raw_gap = caption[matches[left_idx].end() : matches[right_idx].start()]
    return bool(re.search(r"[.!?;,]", raw_gap))


def _attached_complement_frame(
    tokens: Sequence[str],
    trigger_idx: int,
    *,
    surface_tokens: Optional[Sequence[str]] = None,
    caption: Optional[str] = None,
) -> Optional[Tuple[int, str, str, str]]:
    """Recognize a bounded catenative carrier attached to a concrete predicate.

    Accepted shapes are ``carrier V-ing``, ``carrier to V``, and
    ``carrier to be V-ing``. The complement has no independent subject and may
    not cross punctuation. This helper classifies only carriers whose complement
    is the event head; termination predicates are handled in the opposite
    direction.

    Args:
        tokens: Caption-aligned normalized tokens.
        trigger_idx: Token index of the candidate concrete predicate.
        surface_tokens: Optional original lowercased token forms.
        caption: Optional original caption for punctuation guards.

    Returns:
        ``(carrier_idx, carrier_lemma, slot_name, slot_value)`` when matched;
        otherwise ``None``.
    """

    if trigger_idx <= 0:
        return None
    surface = (
        _normalize_surface_token(surface_tokens[trigger_idx])
        if surface_tokens is not None and trigger_idx < len(surface_tokens)
        else tokens[trigger_idx]
    )
    patterns = [
        (trigger_idx - 1, (), surface.endswith("ing")),
        (trigger_idx - 2, ("to",), True),
        (trigger_idx - 3, ("to", "be"), surface.endswith(("ing", "ed"))),
    ]
    for carrier_idx, connector, form_ok in patterns:
        if carrier_idx < 0 or not form_ok:
            continue
        carrier = _open_vocab_verb_lemma(tokens[carrier_idx])
        frame = COMPLEMENT_HEAD_CARRIERS.get(carrier)
        if frame is None:
            continue
        if tuple(tokens[carrier_idx + 1 : trigger_idx]) != connector:
            continue
        if _raw_tokens_cross_punctuation(caption, carrier_idx, trigger_idx):
            continue
        return carrier_idx, carrier, frame[0], frame[1]
    return None


def _candidate_with_extra_slots(
    candidate: TriggerCandidate, extra_slots: Dict[str, Any]
) -> TriggerCandidate:
    """Copy a trigger candidate while replacing its semantic slot mapping."""

    return TriggerCandidate(
        trigger_idx=candidate.trigger_idx,
        canonical_verb=candidate.canonical_verb,
        extra_slots=extra_slots,
        trigger_span_start=candidate.trigger_span_start,
        trigger_span_end=candidate.trigger_span_end,
        verb_source=candidate.verb_source,
    )


def _prune_contextual_trigger_candidates(
    tokens: Sequence[str],
    triggers: Sequence[TriggerCandidate],
    surface_tokens: Optional[Sequence[str]] = None,
    caption: Optional[str] = None,
) -> List[TriggerCandidate]:
    """Remove candidates that context marks as modifiers or umbrella labels.

    Args:
        tokens: Normalized tokens for the complete caption.
        triggers: Ordered candidates produced by the detection and recovery
            stages.
        surface_tokens: Optional aligned surface forms used to distinguish a
            participial trajectory elaboration from a finite ``move`` event.
        caption: Optional raw caption used only to guard punctuation boundaries.

    Returns:
        A new ordered candidate list. Attached manner actions and instrument
        ``use`` predicates, redundant boxing/jumping-jack umbrella labels, and
        redundant participial angle-move descriptions are omitted as top-level
        events. Manner actions are retained structurally under their owner's
        ``slots.modifier_actions`` list. Inputs are not mutated.
    """
    if not triggers:
        return []

    kept: List[TriggerCandidate] = []
    for idx, item in enumerate(triggers):
        trig_idx = item.trigger_idx
        lemma = item.canonical_verb
        complement_frames: List[Tuple[int, str, str, str]] = []
        frame_probe_idx = int(item.trigger_idx)
        while True:
            frame = _attached_complement_frame(
                tokens,
                frame_probe_idx,
                surface_tokens=surface_tokens,
                caption=caption,
            )
            if frame is None or frame[0] >= frame_probe_idx:
                break
            complement_frames.append(frame)
            frame_probe_idx = frame[0]
        if complement_frames:
            slots = dict(item.extra_slots)
            for _, _, slot_name, slot_value in complement_frames:
                slots.setdefault(slot_name, slot_value)
            frame_values_by_slot: Dict[str, List[str]] = {}
            for _, _, slot_name, slot_value in reversed(complement_frames):
                frame_values_by_slot.setdefault(slot_name, []).append(slot_value)
            for slot_name, values in frame_values_by_slot.items():
                if len(values) > 1:
                    slots[f"{slot_name}_chain"] = values
            item = _candidate_with_extra_slots(item, slots)
        if kept and kept[-1].canonical_verb == "take":
            carrier = kept[-1]
            carrier_idx = int(carrier.trigger_idx)
            protected_start = int(item.trigger_span_start)
            protected_end = int(item.trigger_span_end)
            shared_take_span = protected_start == carrier_idx < int(item.trigger_idx)
            between = list(tokens[carrier_idx + 1 : int(item.trigger_idx)])
            has_relation_or_subject = any(
                token in EXPLICIT_RELATION_TOKENS
                or token in PEOPLE_WORDS
                or token in {"he", "she", "they"}
                for token in between
            )
            crosses_sentence = False
            if shared_take_span and caption:
                matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
                if carrier_idx < len(matches) and int(item.trigger_idx) < len(matches):
                    raw_gap = caption[
                        matches[carrier_idx].end() : matches[int(item.trigger_idx)].start()
                    ]
                    crosses_sentence = bool(re.search(r"[.!?;]", raw_gap))

            surface = (
                _normalize_surface_token(surface_tokens[int(item.trigger_idx)])
                if surface_tokens is not None and int(item.trigger_idx) < len(surface_tokens)
                else tokens[int(item.trigger_idx)]
            )
            simple_noun_surface = surface in {lemma, f"{lemma}s"}
            possessive_turn = lemma == "turn" and any(
                token in {"her", "his", "my", "our", "their", "your"}
                for token in between
            )
            named_posture = (
                lemma in {"crouch", "sit"}
                and surface.startswith(("crouch", "sitt"))
                and protected_end + 1 < len(tokens)
                and tokens[protected_end + 1] in {"pose", "position", "posture"}
            )
            named_balance = lemma == "balance" and between in (
                ["off"],
                ["a", "moment", "to"],
            )
            exact_hold = lemma == "hold" and not between
            subsumed_action = (
                lemma in OPEN_VOCAB_TAKE_SUBSUMED_ACTIONS
                and (simple_noun_surface or named_posture or named_balance)
                and (lemma != "hold" or exact_hold)
            )
            if (
                shared_take_span
                and subsumed_action
                and not possessive_turn
                and not has_relation_or_subject
                and not crosses_sentence
            ):
                # ``take a drink/stride/look`` is one asserted action whose
                # concrete candidate already owns the carrier-to-noun span.
                # Keep genuine take-object events and unresolved gerund/cross-
                # clause overlaps outside this closed, corpus-audited family.
                kept.pop()
        matching_carrier_frames = {
            (carrier_idx, carrier)
            for carrier_idx, carrier, _, _ in complement_frames
        }
        while (
            kept
            and (
                int(kept[-1].trigger_idx), kept[-1].canonical_verb
            ) in matching_carrier_frames
        ):
            # The concrete non-finite complement is the semantic event head;
            # its catenative carrier survives as aspect/modality/simulation
            # metadata rather than a second event.
            carrier = kept.pop()
            nested_slots = dict(carrier.extra_slots)
            nested_slots.update(item.extra_slots)
            item = _candidate_with_extra_slots(item, nested_slots)

        if kept and kept[-1].canonical_verb in TERMINATION_HEAD_CARRIERS:
            carrier = kept[-1]
            gap = list(tokens[int(carrier.trigger_idx) + 1 : int(item.trigger_idx)])
            item_surface = (
                _normalize_surface_token(surface_tokens[int(item.trigger_idx)])
                if surface_tokens is not None
                and int(item.trigger_idx) < len(surface_tokens)
                else tokens[int(item.trigger_idx)]
            )
            if (
                not gap
                and item_surface.endswith("ing")
                and not _raw_tokens_cross_punctuation(
                    caption, int(carrier.trigger_idx), int(item.trigger_idx)
                )
            ):
                slots = dict(carrier.extra_slots)
                slots["complement_action"] = {
                    "verb": item.canonical_verb,
                    "trigger_text": item_surface,
                    "trigger_start": int(item.trigger_idx),
                    "trigger_end": int(item.trigger_idx),
                    "construction": "terminated_action",
                }
                kept[-1] = _candidate_with_extra_slots(carrier, slots)
                continue

        if kept and kept[-1].canonical_verb in BODY_PART_PURPOSE_CARRIERS:
            carrier = kept[-1]
            carrier_idx = int(carrier.trigger_idx)
            item_idx = int(item.trigger_idx)
            gap = list(tokens[carrier_idx + 1 : item_idx])
            has_body_part = any(token in BODY_PART_CANONICAL for token in gap)
            has_boundary_or_subject = any(
                token in EXPLICIT_RELATION_TOKENS
                or token in PEOPLE_WORDS
                or token in {"he", "she", "they"}
                for token in gap
            )
            if (
                gap
                and gap[-1] == "to"
                and has_body_part
                and not has_boundary_or_subject
                and not _raw_tokens_cross_punctuation(caption, carrier_idx, item_idx)
            ):
                carrier_surface = (
                    _normalize_surface_token(surface_tokens[carrier_idx])
                    if surface_tokens is not None and carrier_idx < len(surface_tokens)
                    else tokens[carrier_idx]
                )
                carrier_slots = _extract_slots(
                    tokens[int(carrier.trigger_span_start) : item_idx],
                    extra_slots=carrier.extra_slots,
                )
                semantic_carrier_slots = {
                    key: carrier_slots[key]
                    for key in ("body_parts", "direction", "effector", "manner", "side")
                    if key in carrier_slots
                }
                slots = dict(item.extra_slots)
                modifiers = [
                    dict(value)
                    for value in slots.get("modifier_actions", [])
                    if isinstance(value, dict)
                ]
                modifier = {
                    "verb": carrier.canonical_verb,
                    "trigger_text": carrier_surface,
                    "trigger_start": carrier_idx,
                    "trigger_end": carrier_idx,
                    "phrase_start": int(carrier.trigger_span_start),
                    "phrase_end": item_idx - 1,
                    "construction": "body_part_purpose_carrier",
                }
                if semantic_carrier_slots:
                    modifier["slots"] = semantic_carrier_slots
                modifiers.append(modifier)
                slots["modifier_actions"] = modifiers
                slots["_modifier_action_sources"] = [
                    str(value)
                    for value in slots.get("_modifier_action_sources", [])
                ] + [carrier.verb_source]
                for key in ("effector", "side"):
                    if key in semantic_carrier_slots:
                        slots.setdefault(key, semantic_carrier_slots[key])
                kept.pop()
                item = _candidate_with_extra_slots(item, slots)
                trig_idx = item.trigger_idx
                lemma = item.canonical_verb
        if lemma in {"pace", "step", "stride"} and kept:
            owner_pos = next(
                (
                    kept_idx
                    for kept_idx in range(len(kept) - 1, -1, -1)
                    if kept[kept_idx].canonical_verb in {"jog", "run", "walk"}
                    and all(
                        trailing.canonical_verb == "take"
                        for trailing in kept[kept_idx + 1 :]
                    )
                ),
                None,
            )
            if owner_pos is not None:
                owner = kept[owner_pos]
                owner_end = int(owner.trigger_span_end)
                unit_start = int(item.trigger_span_start)
                unit_end = int(item.trigger_span_end)
                carrier_idx = next(
                    (
                        token_idx
                        for token_idx in range(unit_start, int(item.trigger_idx))
                        if _open_vocab_verb_lemma(tokens[token_idx]) == "take"
                    ),
                    None,
                )
                if carrier_idx is None:
                    carrier_idx = next(
                        (
                            token_idx
                            for token_idx in range(owner_end + 1, int(item.trigger_idx))
                            if _open_vocab_verb_lemma(tokens[token_idx]) == "take"
                        ),
                        None,
                    )
                carrier_surface = (
                    _normalize_surface_token(surface_tokens[carrier_idx])
                    if carrier_idx is not None
                    and surface_tokens is not None
                    and carrier_idx < len(surface_tokens)
                    else ""
                )
                owner_surface = (
                    _normalize_surface_token(surface_tokens[int(owner.trigger_idx)])
                    if surface_tokens is not None
                    and int(owner.trigger_idx) < len(surface_tokens)
                    else ""
                )
                between_owner_and_unit = list(
                    tokens[owner_end + 1 : int(item.trigger_idx)]
                )
                unit_surface = (
                    _normalize_surface_token(surface_tokens[int(item.trigger_idx)])
                    if surface_tokens is not None
                    and int(item.trigger_idx) < len(surface_tokens)
                    else tokens[int(item.trigger_idx)]
                )
                counted_unit = (
                    unit_surface.endswith("s")
                    or any(
                        token in COUNT_WORDS | {"another"}
                        for token in between_owner_and_unit
                    )
                )
                participial_unit = (
                    carrier_surface == "taking"
                    and carrier_idx is not None
                    and tokens[carrier_idx - 1] != "and"
                    and (
                        unit_surface.endswith("s")
                        or any(
                            token.isdigit() and int(token) > 1
                            or token in {"two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"}
                            for token in tokens[carrier_idx + 1 : int(item.trigger_idx)]
                        )
                    )
                )
                relative_finite_unit = (
                    carrier_surface in {"take", "takes"}
                    and owner_surface.endswith("ing")
                    and "who" in tokens[max(0, int(owner.trigger_idx) - 3) : int(owner.trigger_idx)]
                    and unit_surface.endswith("s")
                )
                resumed_stride_unit = (
                    carrier_surface in {"take", "takes"}
                    and owner_surface.endswith("ing")
                    and int(owner.trigger_idx) > 0
                    and tokens[int(owner.trigger_idx) - 1] == "resume"
                    and lemma == "stride"
                    and "another" in tokens[carrier_idx + 1 : int(item.trigger_idx)]
                ) if carrier_idx is not None else False
                boundary = any(
                    token in {"after", "before", "then", "while", "whilst"}
                    or token in PEOPLE_WORDS
                    or token in {"he", "she", "they"}
                    for token in between_owner_and_unit
                )
                obstacle_reading = any(
                    token in {"obstacle", "over"}
                    for token in tokens[int(item.trigger_idx) + 1 : unit_end + 6]
                )
                crosses_sentence = False
                if caption:
                    matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
                    if owner_end < len(matches) and int(item.trigger_idx) < len(matches):
                        raw_gap = caption[
                            matches[owner_end].end() : matches[int(item.trigger_idx)].start()
                        ]
                        crosses_sentence = bool(re.search(r"[.!?;]", raw_gap))
                if (
                    carrier_idx is not None
                    and counted_unit
                    and (
                        participial_unit
                        or relative_finite_unit
                        or resumed_stride_unit
                    )
                    and not boundary
                    and not obstacle_reading
                    and not crosses_sentence
                ):
                    slots = dict(owner.extra_slots)
                    unit_count = next(
                        (
                            int(token)
                            if token.isdigit()
                            else NUMBER_WORD_TO_INT[token]
                            for token in tokens[carrier_idx + 1 : int(item.trigger_idx)]
                            if (token.isdigit() and int(token) >= 1)
                            or token in NUMBER_WORD_TO_INT
                        ),
                        None,
                    )
                    modifiers = [
                        dict(value)
                        for value in slots.get("modifier_actions", [])
                        if isinstance(value, dict)
                    ]
                    modifier = {
                            "verb": lemma,
                            "trigger_text": unit_surface,
                            "trigger_start": int(item.trigger_idx),
                            "trigger_end": int(item.trigger_idx),
                            "phrase_start": carrier_idx,
                            "phrase_end": unit_end,
                            "construction": "counted_gait_unit",
                    }
                    if unit_count is not None:
                        modifier["unit_count"] = unit_count
                    modifiers.append(modifier)
                    slots["modifier_actions"] = modifiers
                    slots["_modifier_action_sources"] = [
                        str(value)
                        for value in slots.get("_modifier_action_sources", [])
                    ] + [item.verb_source]
                    kept[owner_pos:] = [
                        TriggerCandidate(
                            trigger_idx=owner.trigger_idx,
                            canonical_verb=owner.canonical_verb,
                            extra_slots=slots,
                            trigger_span_start=owner.trigger_span_start,
                            trigger_span_end=owner.trigger_span_end,
                            verb_source=owner.verb_source,
                        )
                    ]
                    continue
        if kept:
            previous = kept[-1]
            between = list(
                tokens[int(previous.trigger_span_end) + 1 : int(item.trigger_span_start)]
            )
            right_idx = int(item.trigger_span_end) + 1
            right = tokens[right_idx] if right_idx < len(tokens) else None
            crosses_sentence = False
            if caption and surface_tokens is not None:
                matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
                left_idx = int(previous.trigger_span_end)
                modifier_idx = int(item.trigger_span_start)
                if left_idx < len(matches) and modifier_idx < len(matches):
                    raw_between = caption[matches[left_idx].end() : matches[modifier_idx].start()]
                    crosses_sentence = bool(re.search(r"[.!?;]", raw_between))
            connector_size = 0
            construction = None
            if len(between) >= 3 and between[-3:] in (
                ["as", "in", "a"],
                ["as", "in", "an"],
                ["as", "in", "the"],
            ):
                connector_size = 3
                construction = "as_in_motion"
            elif len(between) >= 2 and between[-2] in {"in", "with"} and between[-1] in {
                "a",
                "an",
                "the",
            }:
                connector_size = 2
                construction = f"{between[-2]}_motion"
            modifier_surface = (
                _normalize_surface_token(surface_tokens[trig_idx])
                if surface_tokens is not None and trig_idx < len(surface_tokens)
                else tokens[trig_idx]
            )
            owner_is_contentful = previous.canonical_verb not in {
                "appear",
                "attempt",
                "begin",
                "continue",
                "do",
                "make",
                "perform",
                "proceed",
                "resume",
                "seem",
                "start",
                "take",
                "try",
                "use",
            }
            adjacent_owner_candidate = idx > 0 and (
                int(triggers[idx - 1].trigger_idx) == int(previous.trigger_idx)
                and triggers[idx - 1].canonical_verb == previous.canonical_verb
            )
            intervening_carrier = any(
                _open_vocab_verb_lemma(token)
                in {
                    "appear",
                    "attempt",
                    "begin",
                    "continue",
                    "do",
                    "make",
                    "perform",
                    "proceed",
                    "resume",
                    "seem",
                    "start",
                    "take",
                    "try",
                    "use",
                }
                for token in between[:-connector_size]
            )
            attached_motion_modifier = (
                connector_size > 0
                and owner_is_contentful
                and adjacent_owner_candidate
                and not intervening_carrier
                and not crosses_sentence
                and not any(
                    token in {"after", "before", "then", "while", "whilst", "simultaneously"}
                    or token in PEOPLE_WORDS
                    or token in {"he", "she", "they"}
                    for token in between
                )
                and int(item.trigger_span_start) == trig_idx
                and int(item.trigger_span_end) == trig_idx
                and modifier_surface.endswith("ing")
                and right in {"motion", "motions", "movement", "movements"}
                and not any(
                    token in EXPLICIT_RELATION_TOKENS
                    or token in PEOPLE_WORDS
                    or token in AUX_WORDS
                    or token in {"and", "but", "he", "or", "she", "they"}
                    for token in between[-connector_size:]
                )
            )
            if attached_motion_modifier:
                slots = dict(previous.extra_slots)
                modifiers = [
                    dict(value)
                    for value in slots.get("modifier_actions", [])
                    if isinstance(value, dict)
                ]
                if lemma != previous.canonical_verb:
                    phrase_start = int(item.trigger_span_start) - connector_size
                    modifiers.append(
                        {
                            "verb": lemma,
                            "trigger_text": modifier_surface,
                            "trigger_start": trig_idx,
                            "trigger_end": trig_idx,
                            "phrase_start": phrase_start,
                            "phrase_end": right_idx,
                            "construction": construction,
                        }
                    )
                    slots["modifier_actions"] = modifiers
                    slots["_modifier_action_sources"] = [
                        str(value)
                        for value in slots.get("_modifier_action_sources", [])
                    ] + [item.verb_source]
                kept[-1] = TriggerCandidate(
                    trigger_idx=previous.trigger_idx,
                    canonical_verb=previous.canonical_verb,
                    extra_slots=slots,
                    trigger_span_start=previous.trigger_span_start,
                    trigger_span_end=previous.trigger_span_end,
                    verb_source=previous.verb_source,
                )
                continue
        if lemma == "jumping_jack" and idx + 2 < len(triggers):
            next_item = triggers[idx + 1]
            next_start = int(next_item.trigger_span_start)
            first_concrete_is_adjacent = next_start <= int(item.trigger_span_end) + 1
            boundary_idx = next(
                (
                    token_idx
                    for token_idx in range(int(item.trigger_span_end) + 1, len(tokens))
                    if tokens[token_idx] in RIGHT_CUT_RELATION_TOKENS
                ),
                len(tokens),
            )
            concrete = [
                candidate
                for candidate in triggers[idx + 1 :]
                if int(candidate.trigger_span_start) < boundary_idx
            ]
            decomposition_tokens = tokens[int(item.trigger_span_end) + 1 : boundary_idx]
            has_leg_description = any(
                token in {"foot", "feet", "leg", "legs"}
                for token in decomposition_tokens
            ) and any(
                candidate.canonical_verb in {"hop", "jump", "spread", "step"}
                for candidate in concrete
            )
            has_arm_description = any(
                token in {"arm", "arms", "hand", "hands"}
                for token in decomposition_tokens
            ) and any(
                candidate.canonical_verb
                in {"bring", "extend", "lift", "lower", "raise", "spread", "sweep"}
                for candidate in concrete
            )
            if (
                first_concrete_is_adjacent
                and len(concrete) >= 2
                and has_leg_description
                and has_arm_description
            ):
                # The named exercise is an umbrella label when the immediately
                # following clause spells out both its leg and arm actions.
                continue
        if lemma == "move" and kept:
            surface = (
                _normalize_surface_token(surface_tokens[trig_idx])
                if surface_tokens is not None and trig_idx < len(surface_tokens)
                else tokens[trig_idx]
            )
            previous = kept[-1]
            gap = list(tokens[int(previous.trigger_span_end) + 1 : int(item.trigger_span_start)])
            right_end = next(
                (
                    int(candidate.trigger_span_start)
                    for candidate in triggers[idx + 1 :]
                ),
                len(tokens),
            )
            right = list(tokens[int(item.trigger_span_end) + 1 : right_end])
            angle_elaboration = (
                bool(right)
                and right[0] == "at"
                and "angle" in right[:6]
                and not any(token in BODY_PART_CANONICAL for token in right)
                and not any(
                    token in {"it", "item", "object", "something", "them", "thing"}
                    for token in right
                )
            )
            if (
                surface.endswith("ing")
                and previous.canonical_verb in {"dash", "jog", "run", "step", "walk"}
                and angle_elaboration
                and not any(
                    token in EXPLICIT_RELATION_TOKENS
                    or token in PEOPLE_WORDS
                    or token in {"he", "she", "they"}
                    for token in gap
                )
            ):
                # ``walks ..., moving at an angle`` refines the locomotion
                # trajectory; it does not assert a second move event.
                continue
        if lemma == "box" and kept and any(
            previous.canonical_verb == "punch" for previous in kept
        ):
            gap_start = kept[-1].trigger_idx + 1
            gap = list(tokens[gap_start:trig_idx])
            if (
                "appear" in {_open_vocab_verb_lemma(tok) for tok in gap}
                and "to" in gap
                and any(tok in AUX_WORDS for tok in gap)
            ):
                # ``punch ... appears to be boxing`` uses boxing as an
                # uncertain umbrella description of the concrete punch.
                continue
        if lemma != "use" or idx == 0:
            kept.append(item)
            continue

        prev_idx = kept[-1].trigger_idx
        prev_lemma = kept[-1].canonical_verb
        gap_tokens = list(tokens[prev_idx + 1 : trig_idx])
        right_content = _content_tokens_right(tokens, trig_idx, limit=6)

        has_explicit_relation = any(tok in EXPLICIT_RELATION_TOKENS for tok in gap_tokens)
        starts_with_instrument = False
        if right_content:
            first = right_content[0]
            second = right_content[1] if len(right_content) > 1 else None
            if first in SIDE_WORDS and second in BODY_PART_CANONICAL:
                starts_with_instrument = True
            elif first in BODY_PART_CANONICAL or first in {"handrail", "support"}:
                starts_with_instrument = True

        # Keep `use` as its own event when it is sentence-level or explicitly
        # coordinated ("while/then/and/before/after ... use ..."). Otherwise,
        # if it directly trails another action and introduces an instrument/body
        # part phrase, treat it as attached to the previous event.
        if prev_lemma in verb2parts and not has_explicit_relation and starts_with_instrument:
            continue

        kept.append(item)
    return kept


def _trim_span(tokens: Sequence[str]) -> List[str]:
    toks = list(tokens)
    edge_tokens = {"and", "to"}
    while toks and (toks[0] in STOPWORDS or toks[0] in BOUNDARY_TOKENS or toks[0] in edge_tokens):
        toks.pop(0)
    while toks and (toks[-1] in STOPWORDS or toks[-1] in BOUNDARY_TOKENS or toks[-1] in edge_tokens):
        toks.pop()
    return toks


def _trim_span_with_bounds(tokens: Sequence[str], start: int, end: int) -> Tuple[List[str], int, int]:
    s = int(start)
    e = int(end)
    edge_tokens = {"and", "to"}
    while s <= e and (tokens[s] in STOPWORDS or tokens[s] in BOUNDARY_TOKENS or tokens[s] in edge_tokens):
        s += 1
    while e >= s and (tokens[e] in STOPWORDS or tokens[e] in BOUNDARY_TOKENS or tokens[e] in edge_tokens):
        e -= 1
    if s > e:
        return [], int(start), int(start) - 1
    return list(tokens[s : e + 1]), s, e


def _find_left_start(tokens: Sequence[str], trigger_idx: int, prev_trigger_idx: int) -> int:
    start = trigger_idx
    floor = prev_trigger_idx + 1
    while start - 1 >= floor:
        prev = tokens[start - 1]
        if prev in BOUNDARY_TOKENS:
            break
        if prev in STOPWORDS:
            break
        if prev == "more" and start - 2 >= floor and tokens[start - 2] in COUNT_WORDS:
            start -= 2
            continue
        if prev in MANNER_WORDS or prev in SIDE_WORDS or prev in BODY_PART_CANONICAL or prev in COUNT_WORDS:
            start -= 1
            continue
        break
    return start


def _find_right_end(tokens: Sequence[str], trigger_idx: int, next_trigger_idx: int) -> int:
    return next_trigger_idx - 1 if next_trigger_idx >= 0 else len(tokens) - 1


def _find_conservative_right_end(
    tokens: Sequence[str],
    start: int,
    end: int,
    trigger_span_end: int,
) -> int:
    """Cut event-local text before explicit next-event relation tails.

    The parser intentionally keeps plain "and" because many motion phrases use it
    inside a single action ("back and forth", "up and down").  We only cut the
    stronger sequence marker "and then" plus explicit temporal/parallel markers.
    """
    start = int(max(0, start))
    end = int(min(len(tokens) - 1, end))
    trigger_span_end = int(trigger_span_end)
    if end <= trigger_span_end:
        return end

    scan_start = max(start, trigger_span_end + 1)
    for i in range(scan_start, end + 1):
        tok = tokens[i]
        if tok == "as" and i + 1 <= end and tokens[i + 1] == "if":
            return max(start, i - 1)
        if tok == "like" and any(
            item in {"be", "go"} for item in tokens[i + 1 : min(end + 1, i + 7)]
        ):
            return max(start, i - 1)
        if tok == "and" and i + 1 <= end and tokens[i + 1] in {
            "appear",
            "begin",
            "proceed",
            "seem",
            "start",
            "try",
        }:
            return max(start, i - 1)
        if tok == "follow" and i + 1 <= end and tokens[i + 1] in {"this", "that"}:
            return max(start, i - 1)
        if tok == "stop" and i + 1 <= end and tokens[i + 1] == "to":
            return max(start, i - 1)
        if tok == "and" and i + 1 <= end and tokens[i + 1] == "then":
            return max(start, i - 1)
        if tok in RIGHT_CUT_RELATION_TOKENS:
            if tok == "then" and i - 1 >= start and tokens[i - 1] == "and":
                return max(start, i - 2)
            return max(start, i - 1)
    return end


def _prev_content_token(tokens: Sequence[str], idx: int) -> Optional[str]:
    j = idx - 1
    while j >= 0:
        tok = tokens[j]
        if tok not in STOPWORDS:
            return tok
        j -= 1
    return None


def _next_content_token(tokens: Sequence[str], idx: int) -> Optional[str]:
    j = idx + 1
    while j < len(tokens):
        tok = tokens[j]
        if tok not in STOPWORDS:
            return tok
        j += 1
    return None


def _content_tokens_right(tokens: Sequence[str], idx: int, limit: int = 5) -> List[str]:
    out: List[str] = []
    j = idx + 1
    while j < len(tokens) and len(out) < limit:
        tok = tokens[j]
        if tok not in STOPWORDS:
            out.append(tok)
        j += 1
    return out


def _content_tokens_left(tokens: Sequence[str], idx: int, limit: int = 5) -> List[str]:
    out: List[str] = []
    j = idx - 1
    while j >= 0 and len(out) < limit:
        tok = tokens[j]
        if tok not in STOPWORDS:
            out.append(tok)
        j -= 1
    return out


def _window_contains(tokens: Sequence[str], start: int, end: int, values: Sequence[str]) -> bool:
    vals = set(values)
    lo = max(0, start)
    hi = min(len(tokens), end)
    return any(tok in vals for tok in tokens[lo:hi])


def _is_directional_face_context(
    tokens: Sequence[str],
    idx: int,
    *,
    prev_raw: Optional[str],
    next_content: Optional[str],
    left_content: Sequence[str],
    right_content: Sequence[str],
) -> bool:
    """Keep face only when it means orientation, not the body-part noun."""
    orientation_targets = {
        "away",
        "backward",
        "backwards",
        "camera",
        "direction",
        "forward",
        "forwards",
        "front",
        "left",
        "opposite",
        "outward",
        "outwards",
        "right",
        "screen",
        "side",
        "us",
    }
    noun_left_markers = {
        "by",
        "cheek",
        "cheeks",
        "cover",
        "front",
        "hold",
        "mouth",
        "near",
        "of",
        "on",
        "palm",
        "scratch",
        "shield",
        "touch",
        "toward",
        "towards",
    }
    possessive_or_article = {"his", "her", "their", "the", "my", "your", "our"}
    if prev_raw in possessive_or_article:
        return False
    if any(tok in noun_left_markers for tok in left_content[:5]):
        return False
    if next_content in {"area", "head"}:
        return False
    if next_content in orientation_targets:
        return True
    if "opposite" in right_content[:3] and "direction" in right_content[:5]:
        return True
    if "from" in right_content[:2] and "side" in right_content[:5]:
        return False
    if next_content in {"up", "down"}:
        # Mostly appears as "palm/forearm facing up/down" or "face down in plank",
        # which is posture/modifier text rather than a standalone face event.
        return False
    return False


def _is_nominal_homograph_context(
    tokens: Sequence[str], idx: int, lemma: str, surface: str
) -> bool:
    """Recognize corpus-backed noun frames for otherwise valid action words.

    Args:
        tokens: Normalized caption tokens.
        idx: Candidate trigger position.
        lemma: Candidate canonical verb.
        surface: Original lowercased trigger token.

    Returns:
        True only when a guarded local construction uses the word as a place,
        count idiom, trajectory noun, held object, or support object instead of
        an independently asserted action. Finite predicates and asserted
        light-carrier action nouns remain eligible.
    """

    left = list(tokens[max(0, idx - 5) : idx])
    previous = left[-1] if left else ""
    if lemma == "place":
        # ``jog in one place``, ``from one place``, and ``all over the
        # place`` are locations. Bare ``to place`` remains a verb infinitive.
        locative_prepositions = {"at", "in", "on", "from", "over", "to"}
        if previous in {"at", "in", "on", "from"}:
            return True
        if len(left) >= 2 and left[-2] in locative_prepositions and previous in {
            "a", "an", "one", "the", "same", "original",
        }:
            return True
        if (
            len(left) >= 3
            and left[-3] in locative_prepositions
            and left[-2] in {"the", "one"}
            and previous in {"same", "original"}
        ):
            return True
    if lemma == "row" and left[-2:] == ["in", "a"]:
        # ``twice in a row`` counts repetitions; ``rows a boat`` is untouched.
        return True
    if lemma == "circle" and previous == "in" and surface == "circles":
        # ``walks in circles`` specifies a path, not a second circle action.
        return True
    if lemma == "drink" and previous in {
        "a", "an", "the", "his", "her", "their", "my", "our", "your", "its",
    }:
        if (
            surface == "drinking"
            and idx + 1 < len(tokens)
            and tokens[idx + 1] in {"motion", "action", "gesture"}
        ):
            return False
        # Preserve the asserted ``take/have a [small] drink`` action noun, but
        # do not turn the object in ``pour/hold a drink`` into drinking.
        article_idx = idx - 1
        carrier_words = tokens[max(0, article_idx - 3) : article_idx]
        if not any(
            _open_vocab_verb_lemma(word) in {"have", "take"}
            for word in carrier_words
        ):
            return True
    if lemma == "rail" and surface in {"rail", "rails", "railing", "railings"}:
        if previous in {
            "a", "an", "the", "his", "her", "their", "my", "our", "your", "its",
            "hand", "hands", "on", "onto", "to", "with",
        }:
            # Named support object; finite ``rows/rails`` outside this frame
            # still proceeds through the normal predicate checks.
            return True
    return False


def _should_skip_trigger(
    tokens: Sequence[str],
    idx: int,
    lemma: str,
    surface_tokens: Optional[Sequence[str]] = None,
) -> bool:
    prev_raw = tokens[idx - 1] if idx - 1 >= 0 else None
    next_raw = tokens[idx + 1] if idx + 1 < len(tokens) else None
    left_raw = list(tokens[max(0, idx - 4) : idx])
    prev_content = _prev_content_token(tokens, idx)
    next_content = _next_content_token(tokens, idx)
    right_content = _content_tokens_right(tokens, idx, limit=6)
    left_content = _content_tokens_left(tokens, idx, limit=6)

    lead_foot_action = (
        lemma == "lead"
        and next_raw == "with"
        and any(tok in {"foot", "feet", "leg", "legs"} for tok in right_content[:4])
    )
    if lemma in ALWAYS_SKIP_NOUNLIKE_TRIGGERS and not lead_foot_action:
        return True

    surface = (
        _normalize_surface_token(surface_tokens[idx])
        if surface_tokens is not None and idx < len(surface_tokens)
        else tokens[idx]
    )
    if _is_nominal_homograph_context(tokens, idx, lemma, surface):
        return True
    nearest_prior_action = next(
        (
            token_idx
            for token_idx in range(idx - 1, max(-1, idx - 6), -1)
            if _open_vocab_verb_lemma(tokens[token_idx]) in verb2parts
        ),
        None,
    )
    if (
        lemma == "outstretch"
        and surface == "outstretched"
        and next_raw in BODY_PART_CANONICAL
        and nearest_prior_action is not None
        and all(
            token in {
                "a", "an", "both", "her", "his", "left", "my", "our",
                "right", "slightly", "the", "their", "your",
            }
            for token in tokens[nearest_prior_action + 1 : idx]
        )
    ):
        # In ``lowers outstretched arms`` the participle describes the source
        # state of the arm argument. A ``with`` posture phrase after a prior
        # action instead asserts a configuration and remains eligible.
        return True
    if (
        lemma == "color"
        and surface in {"color", "colored"}
        and next_raw in set(BODY_PART_CANONICAL) | {"figure"}
    ):
        # HumanML3D captions use rendered-joint colors as noun modifiers (for
        # example, ``blue colored leg``). Preserve genuine predicates such as
        # ``colors a page`` by requiring the anatomy/figure head.
        return True

    if lemma == "do":
        # ``do something`` is an independently asserted, albeit underspecified,
        # action in motion captions. Other uses remain auxiliaries/light verbs.
        generic_physical_action = "something" in right_content[:3]
        if not generic_physical_action:
            return True

    if lemma in {"be", "have", "seem", "wait"}:
        return True

    if (
        lemma == "help"
        and next_raw == "of"
        and (
            (idx >= 1 and tokens[idx - 1] == "with")
            or (idx >= 2 and tokens[idx - 2 : idx] == ["with", "the"])
        )
    ):
        # Instrumental ``with the help of ...`` modifies the active predicate;
        # it does not assert a separate helping action.
        return True

    if (
        lemma == "rail"
        and idx >= 4
        and tokens[idx - 2 : idx] == ["of", "hand"]
        and "help" in tokens[max(0, idx - 4) : idx - 2]
        and "with" in tokens[max(0, idx - 5) : idx - 2]
    ):
        # A plural noun can look finite to the caption-only fallback when its
        # left neighbor is anatomy (``hand rails``).  Keep the whole support
        # phrase attached to the locomotion event.
        return True

    if (
        prev_raw == "to"
        and any(_open_vocab_verb_lemma(tok) == "prepare" for tok in left_raw[-3:])
    ):
        return True

    if lemma == "exercise" and next_raw == "routine" and prev_raw not in {
        "do",
        "does",
        "perform",
        "performs",
    }:
        return True

    if lemma == "jump" and next_raw == "rope" and prev_raw in {"a", "an", "the"}:
        if "take" in {_open_vocab_verb_lemma(tok) for tok in left_content[:4]}:
            return True

    if (
        surface.endswith(("ing", "ed"))
        and lemma not in {"crouch", "kneel", "lie", "sit", "squat", "stand"}
        and prev_raw in {"a", "an", "her", "his", "my", "our", "the", "their", "your"}
        and next_raw is not None
        and next_raw not in BOUNDARY_TOKENS
        and next_raw not in {"action", "motion", "movement", "pose", "position", "posture"}
    ):
        # Participles between a determiner and a nominal head are attributive,
        # not independent predicates (for example, ``a mixing bowl``).
        return True

    if lemma == "end" and next_raw == "up":
        return True

    if lemma in {"end", "finish"} and next_raw == "with" and any(
        _heuristic_verb_lemma(tok) in verb2parts for tok in right_content[:6]
    ):
        # The realized complement owns ``ending/finishing with <action>``.
        return True

    if lemma == "follow" and next_raw == "by":
        # Passive ``followed by`` is a relation frame. A separately guarded
        # elliptical anatomy construction is recovered during candidate scan.
        return True

    for left_tok in reversed(tokens[max(0, idx - 3) : idx]):
        if left_tok in {"and", "but", "or", "then"}:
            break
        if left_tok in {"never", "not"}:
            return True

    if lemma == "go" and next_raw == "to" and any(
        tok in AUX_WORDS for tok in tokens[max(0, idx - 3) : idx]
    ):
        return True
    if (
        idx >= 3
        and tokens[idx - 1] == "to"
        and tokens[idx - 2] == "go"
        and any(tok in AUX_WORDS for tok in tokens[max(0, idx - 4) : idx - 2])
    ):
        return True

    if lemma == "look" and tokens[idx + 1 : idx + 3] in (["as", "if"], ["a", "if"]):
        return True

    if (
        idx >= 3
        and tokens[idx - 2 : idx] == ["if", "to"]
        and tokens[idx - 3] in {"as", "a"}
    ):
        return True

    framed_action = any(_heuristic_verb_lemma(tok) in verb2parts for tok in right_content[:6])
    if lemma in {"appear", "intend", "prepare", "proceed", "try"} and next_raw == "to":
        return True
    # Begin/start only frame an action or name a boundary/state (for example,
    # ``back to the beginning``); neither is an embodied event in this schema.
    if lemma in {"begin", "start"}:
        return True
    visible_shape = lemma == "make" and (
        right_content[:2] == ["figure", "eight"]
        or (
            right_content[:1] == ["circle"]
            and any(
                tokens[body_idx] in {"arm", "arms", "hand", "hands"}
                and any(
                    token in {"use", "using", "with"}
                    for token in tokens[max(idx + 1, body_idx - 4) : body_idx]
                )
                and (
                    body_idx + 1 >= len(tokens)
                    or tokens[body_idx + 1] not in {"at", "by", "in", "inside", "on"}
                )
                for body_idx in range(idx + 1, min(len(tokens), idx + 14))
            )
        )
    )
    if lemma in {"let", "make", "perform", "practice", "use"} and not visible_shape and (
        "motion" in right_content[:6] or framed_action
    ):
        return True
    if lemma == "warm" and next_raw == "up" and any(
        _open_vocab_verb_lemma(tok) == "do" for tok in right_content[:6]
    ) and framed_action:
        return True
    practice_left = list(tokens[max(0, idx - 4) : idx])
    if (
        any(_open_vocab_verb_lemma(tok) == "practice" for tok in practice_left)
        and any(
            practice_left[i : i + 2] == ["as", "if"]
            for i in range(max(0, len(practice_left) - 1))
        )
    ):
        return True
    if lemma == "repeat" and framed_action:
        return True

    if lemma == "take" and any(tok in {"step", "steps"} for tok in right_content[:3]):
        return True
    if lemma == "take" and any(tok in {"break", "rest"} for tok in right_content[:3]):
        return True
    if lemma == "take" and "sip" in right_content[:3]:
        return True

    if (
        lemma == "close"
        and next_raw in {"fist", "fists", "hand", "hands"}
        and prev_raw in {"a", "an", "his", "her", "their", "the"}
    ):
        return True

    if (
        lemma == "punch"
        and prev_raw == "from"
        and any(
            _open_vocab_verb_lemma(tok) in {"block", "defend", "protect", "shield"}
            for tok in left_content[:6]
        )
    ):
        return True

    if (
        lemma == "enter"
        and "position" in right_content[:5]
        and any(tok in {"crouch", "kneel", "sit", "squat", "stand"} for tok in right_content[:5])
    ):
        return True

    if (
        lemma == "go"
        and next_content in {"high", "higher", "low", "lower"}
        and "time" in right_content[:4]
    ):
        return True

    if (
        lemma == "go"
        and next_content in {"fast", "faster", "slow", "slower"}
        and any(
            _heuristic_verb_lemma(tok) in verb2parts
            for tok in tokens[max(0, idx - 10) : idx]
        )
    ):
        return True

    if lemma == "step":
        direct_take_count = "take" in tokens[max(0, idx - 3) : idx] and any(
            tok in COUNT_WORDS for tok in tokens[max(0, idx - 2) : idx]
        )
        if prev_content in {"box"}:
            return True
        if (
            not direct_take_count
            and prev_content in COUNT_WORDS
            and _window_contains(tokens, idx - 5, idx, ["walk", "run"])
        ):
            return True
        if (
            not direct_take_count
            and any(tok in COUNT_WORDS for tok in left_content[:4])
            and _window_contains(tokens, idx - 6, idx, ["walk", "run", "jog"])
        ):
            return True
        if (
            "take" in left_content[:5]
            and any(tok in {"walk", "walking"} for tok in right_content[:4])
        ):
            return True
        if (
            prev_raw in {"some", "the"}
            and _window_contains(tokens, idx - 6, idx, ["move"])
            and not _window_contains(tokens, idx - 6, idx, EXPLICIT_RELATION_TOKENS)
        ):
            return True

    if lemma == "break" and prev_content in {"take"}:
        return True

    if lemma == "place" and (prev_content in {"in", "same", "original"} or prev_raw in {"same", "original"}):
        return True

    if lemma == "cross" and (next_raw == "legged" or next_content in {"leg", "legs", "legged"}):
        return True

    if lemma == "look" and next_raw in {"to", "like"}:
        return next_raw == "like"

    if lemma == "look" and (next_raw in PEOPLE_WORDS or next_content in PEOPLE_WORDS):
        return True

    if lemma == "follow" and next_raw in {"this", "that"}:
        return True

    if lemma == "proceed" and next_raw == "to":
        return True

    if lemma == "pick" and next_raw == "up" and "intensity" in right_content[:5]:
        return True

    if lemma == "face":
        if not _is_directional_face_context(
            tokens,
            idx,
            prev_raw=prev_raw,
            next_content=next_content,
            left_content=left_content,
            right_content=right_content,
        ):
            return True

    if lemma == "close" and (next_content == "to" or prev_content in BODY_PART_CANONICAL):
        return True

    if lemma == "circle" and prev_raw in {
        "a",
        "an",
        "big",
        "circular",
        "large",
        "small",
        "the",
    }:
        return True

    if lemma == "box" and (
        next_content == "step"
        or prev_raw in {"a", "an", "the", "this", "that"}
        or prev_raw in {"heavy", "light", "medium", "small", "large", "sized", "cardboard"}
        or prev_content in {
            "hold",
            "holding",
            "pick",
            "grab",
            "carry",
            "bring",
            "take",
            "put",
            "sized",
            "heavy",
            "shelf",
        }
    ):
        return True

    if lemma == "point" and (
        prev_content in {"start", "starting", "score"}
        or prev_raw in {"start", "starting"}
        or any(tok in {"start", "starting"} for tok in left_raw)
    ):
        return True

    if lemma == "come" and prev_raw == "to":
        return True

    if lemma == "go" and prev_raw in {"let", "lets"}:
        return True

    if (
        lemma == "move"
        and next_raw == "and"
        and idx + 2 < len(tokens)
        and _open_vocab_verb_lemma(tokens[idx + 2]) in {"jog", "run", "walk"}
    ):
        return True
    if lemma == "move":
        before_then = list(tokens[idx + 1 :])
        if "then" in before_then:
            before_then = before_then[: before_then.index("then")]
        elaborations = {
            _open_vocab_verb_lemma(tok)
            for tok in before_then
            if _open_vocab_verb_lemma(tok) in {"jog", "run", "spin", "turn", "walk"}
        }
        if len(elaborations) >= 2 and not any(
            tok in BODY_PART_CANONICAL for tok in before_then
        ):
            return True

    if lemma == "curve" and _window_contains(tokens, idx - 4, idx, ["walk", "run"]):
        return True

    if lemma == "spread" and prev_content in {"leg", "legs"}:
        return True

    if lemma == "stay" and next_content == "steady":
        return True

    if lemma == "lift" and "to" in right_content[:3] and any(tok in {"catch", "throw"} for tok in right_content):
        return True

    if lemma == "stoop" and right_content[:1] == ["to"] and any(tok in {"pick", "place"} for tok in right_content[1:4]):
        return True

    if lemma == "sit" and ("look" in left_raw or "like" in left_raw):
        return True

    if lemma == "pose" and any(
        _heuristic_verb_lemma(tok) in verb2parts for tok in right_content[:6]
    ):
        return True

    if lemma == "come" and (prev_content == "way" or "way" in left_raw):
        return True

    return False


def _is_nominal_back(tokens: Sequence[str], idx: int) -> bool:
    """Distinguish a named back/body region from a backward-motion adverb.

    Args:
        tokens: Tokens in one event-local span.
        idx: Position of the normalized ``back`` token.

    Returns:
        True for guarded noun/adjective frames such as ``their back`` or
        ``back foot``; false for directional ``walk back`` and ``back up``.
    """

    if tokens[idx] != "back":
        return False
    previous = tokens[idx - 1] if idx > 0 else ""
    following = tokens[idx + 1] if idx + 1 < len(tokens) else ""
    return previous in {"a", "an", "the", "my", "your", "his", "her", "its", "our", "their"} or following in {
        "arm", "foot", "hand", "heel", "hip", "knee", "leg", "of", "pocket", "shoulder", "side",
    }


def _extract_slots(local_tokens: Sequence[str], extra_slots: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Extract lightweight semantic slots from one event-local token span.

    Returned fields are present only when detected: ``side`` (left/right/both),
    ``manner`` list, canonical ``body_parts`` list, ``direction``,
    ``target_relation``, ``target``, and derived ``effector``. ``extra_slots`` is
    shallow-copied first, so phrase aliases can seed fields such as ``style``;
    caller dictionaries are not mutated.
    """

    slots: Dict[str, Any] = {}
    if extra_slots:
        slots.update(extra_slots)
    carrier_side_locked = "effector" in slots and "side" in slots

    side_values: List[str] = []
    direction = None
    for i, tok in enumerate(local_tokens):
        if tok == "both":
            side_values.append("both")
            continue
        if tok not in {"left", "right"}:
            continue
        prev_tok = _prev_content_token(local_tokens, i)
        next_tok = _next_content_token(local_tokens, i)
        if next_tok in BODY_PART_CANONICAL:
            # In ``raise the right arm to the left shoulder``, the shoulder is
            # a target and must not widen the right-arm effector to both sides.
            if prev_tok in {"at", "from", "near", "of", "on", "to", "toward", "towards"}:
                continue
            side_values.append(tok)
            continue
        if prev_tok in {"to", "toward", "towards", "face", "facing", "turn"} or next_tok == "side":
            direction = tok
            continue
        if prev_tok in {"at", "from", "near", "of", "on"} and next_tok not in BODY_PART_CANONICAL:
            continue
        side_values.append(tok)
    if side_values and not carrier_side_locked:
        slots["side"] = "both" if "both" in side_values or len(set(side_values)) > 1 else side_values[0]

    manners = [
        tok for idx, tok in enumerate(local_tokens)
        if tok in MANNER_WORDS and not _is_nominal_back(local_tokens, idx)
    ]
    if manners:
        slots["manner"] = manners

    body_parts = [
        BODY_PART_CANONICAL[tok]
        for idx, tok in enumerate(local_tokens)
        if tok in BODY_PART_CANONICAL
        and not (
            tok in {"hand", "hands"}
            and idx + 1 < len(local_tokens)
            and local_tokens[idx + 1] in {"rail", "rails"}
        )
    ]
    if body_parts:
        slots["body_parts"] = sorted(set(body_parts))
    if any(tok in {"t-pose", "tpose"} for tok in local_tokens) or any(
        local_tokens[i : i + 2] == ["t", "pose"]
        for i in range(max(0, len(local_tokens) - 1))
    ):
        slots["named_t_pose"] = True
    for body_idx, token in enumerate(local_tokens):
        if token not in {"arm", "arms", "hand", "hands"}:
            continue
        tail = list(local_tokens[body_idx + 1 : body_idx + 6])
        prefix = list(local_tokens[max(0, body_idx - 5) : body_idx])
        if "with" in prefix and "by" in tail and "side" in tail:
            slots["passive_body_posture"] = True
            break
    for i, tok in enumerate(local_tokens):
        if tok in {"forward", "forwards"}:
            direction = "forward"
        if tok in {"backward", "backwards", "back"} and not _is_nominal_back(local_tokens, i):
            direction = "backward"
        if tok in {"sideways", "sideway", "up", "down"}:
            direction = tok
        if tok == "front":
            direction = "front"
        if tok == "clockwise" and not (i > 0 and local_tokens[i - 1] == "counter"):
            direction = "clockwise"
        if tok in {"counterclockwise", "counter-clockwise"}:
            direction = "counterclockwise"
        if tok == "counter" and i + 1 < len(local_tokens) and local_tokens[i + 1] == "clockwise":
            direction = "counterclockwise"
    if direction is not None:
        slots["direction"] = direction
    if any(tok in {"stair", "stairs", "upstairs", "downstairs"} for tok in local_tokens) or (
        any(tok in {"step", "steps"} for tok in local_tokens)
        and any(tok in {"down", "up"} for tok in local_tokens)
        and "path" not in local_tokens
    ):
        slots["terrain"] = "stairs"

    for patt, rel_name in RELATION_PATTERNS:
        plen = len(patt)
        for i in range(len(local_tokens) - plen + 1):
            if tuple(local_tokens[i : i + plen]) != patt:
                continue
            target = None
            for j in range(i + plen, len(local_tokens)):
                tok = local_tokens[j]
                if tok in STOPWORDS or tok in SIDE_WORDS:
                    continue
                if tok in BODY_PART_CANONICAL:
                    target = BODY_PART_CANONICAL[tok]
                    if j > 0 and local_tokens[j - 1] in {"left", "right"}:
                        slots["target_side"] = local_tokens[j - 1]
                    break
                if re.fullmatch(r"[a-z][a-z\-']*", tok):
                    target = tok
                    break
            slots["target_relation"] = rel_name
            if target is not None:
                slots["target"] = target
            break
        if "target_relation" in slots:
            break

    if "body_parts" in slots and "effector" not in slots:
        effector_parts = list(slots["body_parts"])
        if slots.get("target_relation") and slots.get("target"):
            effector_parts = [
                part for part in effector_parts if part != slots["target"]
            ]
        if "hand" in effector_parts:
            slots["effector"] = "hands"
        elif "arm" in effector_parts or "elbow" in effector_parts:
            slots["effector"] = "arms"
        elif "leg" in effector_parts or "knee" in effector_parts or "foot" in effector_parts:
            slots["effector"] = "lower"
        elif any(part in effector_parts for part in {"chest", "hip", "torso", "waist"}):
            slots["effector"] = "spine"

    for i, tok in enumerate(local_tokens):
        if tok in {"once", "twice", "thrice"}:
            slots["repeat_count"] = NUMBER_WORD_TO_INT[tok]
            break
        unit_idx = i + 1
        if unit_idx < len(local_tokens) and local_tokens[unit_idx] in {
            "additional",
            "distinct",
            "full",
            "more",
            "separate",
        }:
            unit_idx += 1
        if unit_idx >= len(local_tokens) or local_tokens[unit_idx] not in {"time", "times"}:
            continue
        if tok.isdigit() and int(tok) >= 1:
            slots["repeat_count"] = int(tok)
            break
        if tok in NUMBER_WORD_TO_INT:
            slots["repeat_count"] = NUMBER_WORD_TO_INT[tok]
            break

    if "repeat_count" not in slots and any(
        tok in {"climb", "step", "walk"} for tok in local_tokens
    ):
        for i in range(len(local_tokens) - 1):
            count_token = local_tokens[i]
            unit_idx = i + 1
            while (
                unit_idx < len(local_tokens)
                and local_tokens[unit_idx] in STEP_UNIT_MODIFIERS | {"more"}
            ):
                unit_idx += 1
            if unit_idx >= len(local_tokens):
                continue
            if local_tokens[unit_idx] not in {"step", "steps"}:
                continue
            if count_token.isdigit() and int(count_token) >= 1:
                slots["repeat_count"] = int(count_token)
                break
            if count_token in NUMBER_WORD_TO_INT:
                slots["repeat_count"] = NUMBER_WORD_TO_INT[count_token]
                break

    return slots


def _parts_hint_from_event(verb: str, slots: Dict[str, Any]) -> List[str]:
    """Refine a verb prior with an explicitly stated effector and laterality.

    The shared verb map remains the fallback. Explicit anatomy normally narrows a
    broad lexical prior; whole-body actions retain constitutive lower-body support.
    Orientation is represented by ``lower`` in this legacy mask4 contract.
    """

    default = _canonical_parts_from_verb(verb)
    effector = str(slots.get("effector") or "")
    side = str(slots.get("side") or "")
    if slots.get("named_t_pose") and verb in {"stand", "stand_up"}:
        return ["spine", "lhand", "rhand", "lower"]
    if slots.get("named_t_pose") and verb == "pose":
        return ["spine", "lhand", "rhand"]
    if verb == "look":
        # Anatomy in ``look at/on <body part>`` locates the gaze target; it is
        # not the limb executing the orientation event.
        return default
    if verb == "pace" and not effector:
        return ["lower"]
    if verb == "jump" and slots.get("jump_rope"):
        return ["lhand", "rhand", "lower"]
    if verb == "adjust" and slots.get("stance_context"):
        return ["lower"]
    if verb == "shake" and "body" in slots.get("body_parts", []):
        return ["spine", "lhand", "rhand", "lower"]
    if verb == "kick" and any(
        part in {"foot", "knee", "leg"} for part in slots.get("body_parts", [])
    ):
        return ["lower"]
    if (
        verb == "check"
        and slots.get("target_relation") in {"at", "on"}
        and slots.get("target") in BODY_PART_CANONICAL.values()
    ):
        return ["lower"]
    if verb == "climb" and slots.get("terrain") == "stairs" and not effector:
        default = ["lower"]
    if slots.get("passive_body_posture") and verb in {
        "dash",
        "jog",
        "move",
        "run",
        "sidestep",
        "step",
        "walk",
    }:
        return default
    if (
        verb == "shift"
        and slots.get("target_relation") == "to"
        and slots.get("target") in {"foot", "knee", "leg"}
    ):
        return ["spine", "lower"]
    if effector in {"hands", "arms"}:
        desired = ["lhand", "rhand"]
        if side == "left":
            desired = ["lhand"]
        elif side == "right":
            desired = ["rhand"]
        preserved: List[str] = []
        if verb in {"crawl", "swim"} and "lower" in default:
            preserved.append("lower")
        elif verb in {"get_up", "sit", "stand", "stand_up"} or (
            verb == "rest" and slots.get("target_relation") is None
        ):
            preserved.extend(part for part in default if part in {"spine", "lower"})
        elif verb == "stretch" and any(
            part in {"ankle", "foot", "knee", "leg"}
            for part in slots.get("body_parts", [])
        ):
            preserved.append("lower")
        if (
            verb == "move"
            and slots.get("target") in {"arm", "elbow", "forearm", "hand"}
            and slots.get("target_side") in {"left", "right"}
        ):
            target_part = "lhand" if slots["target_side"] == "left" else "rhand"
            if target_part not in desired:
                desired.append(target_part)
            desired = [part for part in ("lhand", "rhand") if part in desired]
        return preserved + desired
    if effector == "lower":
        if (
            slots.get("target_relation")
            and slots.get("target") in {"ankle", "foot", "knee", "leg"}
            and any(part in {"lhand", "rhand"} for part in default)
            and "lower" not in default
        ):
            return default
        return ["lower"]
    if effector == "spine":
        if verb in {"rotate", "turn", "twist"}:
            return ["spine", "lower"]
        return ["spine"]
    return default


def _parts_hint_and_source_from_event(
    verb: str, slots: Dict[str, Any]
) -> Tuple[List[str], str]:
    """Return coarse parts together with their parser-evidence source.

    The source describes how the mask was obtained, not whether it is correct.
    Contextual event-to-event inheritance is assigned later by
    ``extract_motion_events`` because it depends on preceding events.
    """

    parts = _parts_hint_from_event(verb, slots)
    if not parts:
        return parts, "none"

    if any(
        slots.get(key)
        for key in (
            "jump_rope",
            "named_t_pose",
            "passive_body_posture",
            "stance_context",
            "static_configuration",
        )
    ) or verb in {"check", "pace"}:
        return parts, "context_rule"

    effector = str(slots.get("effector") or "")
    if effector:
        default = _canonical_parts_from_verb(verb)
        explicit_parts = {
            "arms": {"lhand", "rhand"},
            "hands": {"lhand", "rhand"},
            "lower": {"lower"},
            "spine": {"spine"},
        }.get(effector, set())
        preserved_prior = any(
            part in default and part not in explicit_parts for part in parts
        )
        return parts, "explicit_plus_prior" if preserved_prior else "explicit_anatomy"

    if slots.get("body_parts"):
        return parts, "context_rule"
    return parts, "verb_prior"


def _termination_complement_action(
    verb: str,
    tokens: Sequence[str],
    surface_tokens: Sequence[str],
    trigger_idx: int,
    caption: str,
) -> Optional[Dict[str, Any]]:
    """Recover an attached -ing action governed by a termination predicate.

    Candidate pruning normally sees only ``stop`` in ``stop punching`` because
    the complement is not an independently asserted event. This helper retains
    the missing lexical action as a slot while keeping the termination boundary
    as the event head. ``stop to punch`` is intentionally excluded because its
    infinitive expresses purpose and therefore remains a separate event.

    Args:
        verb: Canonical event-head verb.
        tokens: Caption-aligned normalized tokens.
        surface_tokens: Original lowercased token forms.
        trigger_idx: Token index of the termination predicate.
        caption: Original caption for punctuation guards.

    Returns:
        A structured complement-action mapping, or ``None`` when no guarded
        directly attached -ing complement exists.
    """

    complement_idx = trigger_idx + 1
    if verb not in TERMINATION_HEAD_CARRIERS or complement_idx >= len(tokens):
        return None
    surface = (
        _normalize_surface_token(surface_tokens[complement_idx])
        if complement_idx < len(surface_tokens)
        else tokens[complement_idx]
    )
    if not surface.endswith("ing") or _raw_tokens_cross_punctuation(
        caption, trigger_idx, complement_idx
    ):
        return None
    complement_verb = _open_vocab_verb_lemma(tokens[complement_idx])
    if not complement_verb or complement_verb in NON_PHYSICAL_OPEN_VOCAB_VERBS:
        return None
    if (
        complement_verb == "pick"
        and complement_idx + 1 < len(tokens)
        and tokens[complement_idx + 1] == "up"
    ):
        complement_verb = "pick_up"
    elif (
        complement_verb == "put"
        and complement_idx + 1 < len(tokens)
        and tokens[complement_idx + 1] == "away"
    ):
        complement_verb = "put_away"
    return {
        "verb": complement_verb,
        "trigger_text": surface,
        "trigger_start": complement_idx,
        "trigger_end": complement_idx,
        "construction": "terminated_action",
    }


def _fold_attached_posture_actions(
    events: Sequence[MotionEvent],
    tokens: Sequence[str],
    surface_tokens: Sequence[str],
    caption: str,
) -> List[MotionEvent]:
    """Keep a subordinate, overlapping posture as its locomotion event's slot.

    Only an explicit ``while/whilst`` followed by a non-finite posture form
    qualifies. Shared body parts alone do not prove that two predicates are one
    action: ``walk while kicking`` and finite ``walk while they squat`` remain
    independent events. The attached posture keeps source-token provenance but
    receives no separate duration or parallel-group membership.

    Args:
        events: Parsed events in source order, modified only for matched owners.
        tokens: Caption-aligned normalized tokens.
        surface_tokens: Original lowercased token forms.
        caption: Original caption for a sentence-boundary guard.

    Returns:
        A new list with matched posture predicates folded into their owner.
    """

    locomotion_verbs = {
        "back", "jog", "move", "pace", "run", "shuffle", "sidestep",
        "step", "stroll", "walk",
    }
    posture_verbs = {"crouch", "squat"}
    allowed_intervening = {"deeply", "partially", "slightly", "still"}
    word_matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
    if len(word_matches) != len(tokens) or len(surface_tokens) != len(tokens):
        return list(events)

    kept: List[MotionEvent] = []
    for event in events:
        owner = kept[-1] if kept else None
        if owner is None or owner.verb not in locomotion_verbs or event.verb not in posture_verbs:
            kept.append(event)
            continue
        idx = event.trigger_idx
        if (
            event.relation_to_prev != "parallel"
            or event.relation_source != "explicit_cue"
            or idx <= owner.trigger_idx
            or event.local_start != idx
            or event.local_end is None
            or owner.local_start is None
            or owner.local_end is None
            or event.slots.get("repeat_count")
            or "lower" not in set(owner.parts_hint) & set(event.parts_hint)
            or not surface_tokens[idx].endswith(("ing", "ed"))
        ):
            kept.append(event)
            continue
        cue_idx = idx - 1
        while cue_idx > owner.local_end and tokens[cue_idx] in allowed_intervening:
            cue_idx -= 1
        if (
            cue_idx <= owner.local_end
            or tokens[cue_idx] not in {"while", "whilst"}
            or any(tok not in allowed_intervening for tok in tokens[cue_idx + 1 : idx])
        ):
            kept.append(event)
            continue
        raw_gap = caption[
            word_matches[owner.trigger_idx].end() : word_matches[idx].start()
        ]
        if re.search(r"[.!?;]", raw_gap):
            kept.append(event)
            continue

        modifier = {
            "verb": event.verb,
            "trigger_text": surface_tokens[idx],
            "trigger_start": idx,
            "trigger_end": idx,
            "phrase_start": cue_idx,
            "phrase_end": event.local_end,
            "construction": "while_posture",
        }
        owner.slots.setdefault("modifier_actions", []).append(modifier)
        owner.modifier_action_sources.append(event.verb_source)
        owner.parts_hint = [
            part for part in PART4_NAMES
            if part in set(owner.parts_hint) | set(event.parts_hint)
        ]
        owner.parts_source = "context_rule"
        owner.local_end = event.local_end
        local_tokens = list(tokens[owner.local_start : owner.local_end + 1])
        owner.local_text = " ".join(local_tokens)
        trigger_start = owner.trigger_local_start or 0
        trigger_end = owner.trigger_local_end if owner.trigger_local_end is not None else trigger_start
        modifier_tokens = local_tokens[:trigger_start] + local_tokens[trigger_end + 1 :]
        owner.modifier_text = " ".join(_trim_span(modifier_tokens))
    return kept


def extract_motion_events(
    record: ParsedTextLine,
    *,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
) -> List[MotionEvent]:
    """Extract ordered structured motion events from a parsed text record.

    Candidate triggers are restricted by ``allowed_verbs``, pruned for attached
    modifier uses, and expanded into conservative local token spans. Strong
    temporal/parallel markers and ``and then`` terminate the previous local span;
    plain ``and`` remains because it often occurs inside one action. Relations are
    inferred from tokens between adjacent triggers.

    Args:
        record: Parsed caption and aligned normalized tokens.
        allowed_verbs: Optional canonical-verb allow-list. ``None`` disables
            filtering; an empty iterable returns no events.
        open_vocab: Also accept POS-supported predicates outside ``verb2parts``.

    Returns:
        Events in trigger order. Global and trigger-local span endpoints are
        inclusive token indices. ``parts_hint`` uses the current coarse
        ``mask4=[spine,lhand,rhand,lower]`` labels; source legs, orientation, and
        trajectory bits all currently collapse to ``lower``. ``record`` is not
        mutated.
    """

    tokens = [tok for tok in record.lemma_tokens if tok]
    if not tokens:
        tokens = [_normalize_surface_token(tok) for tok in re.findall(r"[A-Za-z0-9\-']+", record.caption.lower())]
    tokens = [tok for tok in tokens if tok]
    caption_surfaces = [
        _normalize_surface_token(tok)
        for tok in re.findall(r"[A-Za-z0-9\-']+", record.caption)
    ]
    caption_word_matches = list(re.finditer(r"[A-Za-z0-9\-']+", record.caption))
    if len(caption_surfaces) != len(tokens):
        caption_surfaces = list(tokens)
        caption_word_matches = []
    triggers = _detect_trigger_candidates(
        tokens,
        record.pos_tags,
        surface_tokens=caption_surfaces,
        allowed_verbs=allowed_verbs,
        open_vocab=open_vocab,
    )
    triggers = _add_static_configuration_candidates(
        tokens,
        triggers,
        open_vocab=open_vocab,
    )
    triggers = _add_anaphoric_repeat_candidates(tokens, triggers)
    triggers = _prune_contextual_trigger_candidates(
        tokens,
        triggers,
        surface_tokens=caption_surfaces,
        caption=record.caption,
    )
    if not triggers:
        return []

    events: List[MotionEvent] = []
    prev_trigger_idx = -1
    prev_end = -1
    for trig_ord, trig in enumerate(triggers):
        trig_idx = trig.trigger_idx
        canonical_verb = trig.canonical_verb
        extra_slots = trig.extra_slots
        next_trigger_idx = (
            int(triggers[trig_ord + 1].trigger_span_start)
            if trig_ord + 1 < len(triggers)
            else -1
        )
        start = _find_left_start(tokens, trig_idx, prev_trigger_idx=max(prev_trigger_idx, prev_end))
        start = min(start, int(trig.trigger_span_start))
        end = _find_right_end(tokens, trig_idx, next_trigger_idx)
        end = _find_conservative_right_end(tokens, start, end, int(trig.trigger_span_end))
        if next_trigger_idx >= 0:
            next_candidate = triggers[trig_ord + 1]
            next_predicate_idx = int(next_candidate.trigger_idx)
            next_surface = caption_surfaces[next_predicate_idx]
            body_subject_idx = next_predicate_idx - 1
            if (
                (
                    next_surface.endswith(("ing", "ed"))
                    or next_surface == "bent"
                )
                and body_subject_idx > int(trig.trigger_span_end)
                and tokens[body_subject_idx] in BODY_PART_CANONICAL
            ):
                with_idx = next(
                    (
                        token_idx
                        for token_idx in range(body_subject_idx - 1, int(trig.trigger_span_end), -1)
                        if tokens[token_idx] == "with"
                    ),
                    None,
                )
                if with_idx is not None:
                    # ``spread legs with arms sweeping`` gives the arm noun
                    # phrase to the following reduced clause, not to spread.
                    end = min(end, with_idx - 1)
        if caption_word_matches and next_trigger_idx >= 0:
            raw_between = record.caption[
                caption_word_matches[trig_idx].end() : caption_word_matches[next_trigger_idx].start()
            ]
            comma_offset = raw_between.find(",")
            if comma_offset >= 0:
                comma_pos = caption_word_matches[trig_idx].end() + comma_offset
                word_before_comma = max(
                    (
                        word_idx
                        for word_idx, match in enumerate(caption_word_matches)
                        if match.end() <= comma_pos
                    ),
                    default=trig_idx,
                )
                end = min(end, word_before_comma)
        local_tokens, local_start, local_end = _trim_span_with_bounds(tokens, start, end)
        protected_start = int(trig.trigger_span_start)
        protected_end = int(trig.trigger_span_end)
        if local_tokens and (local_start > protected_start or local_end < protected_end):
            local_start = min(local_start, protected_start)
            local_end = max(local_end, protected_end)
            local_tokens = list(tokens[local_start : local_end + 1])
        if not local_tokens:
            # Candidate pruning can leave ``start > end`` when a protected alias
            # or synthetic repeat overlaps the preceding event.  Provenance must
            # still point into the source token sequence: never serialize the
            # canonical label as though it appeared in the caption.
            local_start = max(0, min(protected_start, len(tokens) - 1))
            local_end = max(local_start, min(protected_end, len(tokens) - 1))
            local_tokens = list(tokens[local_start : local_end + 1])
        if not local_tokens:
            # Trigger candidates are expected to have in-bounds spans.  Retain a
            # defensive source-token fallback for malformed external candidates.
            local_start = max(0, min(trig_idx, len(tokens) - 1))
            local_end = local_start
            local_tokens = list(tokens[local_start : local_end + 1])
        trig_local_start = max(0, int(trig.trigger_span_start) - int(local_start))
        trig_local_end = max(trig_local_start, int(trig.trigger_span_end) - int(local_start))
        trig_local_end = min(trig_local_end, len(local_tokens) - 1)
        modifier_tokens = list(local_tokens)
        del modifier_tokens[trig_local_start : trig_local_end + 1]
        modifier_tokens = _trim_span(modifier_tokens)
        relation_to_prev = None
        relation_source = "record_start"
        if events:
            gap = tokens[prev_trigger_idx + 1 : trig_idx]
            explicit_relation = _relation_from_gap(gap)
            relation_to_prev = explicit_relation
            predicate_span_start = int(trig.trigger_span_start)
            participial_predicate = (
                predicate_span_start == trig_idx
                and caption_surfaces[trig_idx].endswith("ing")
            ) or (
                predicate_span_start < trig_idx
                and caption_surfaces[predicate_span_start].endswith("ing")
            )
            if relation_to_prev is None and caption_word_matches:
                raw_gap = record.caption[
                    caption_word_matches[prev_trigger_idx].end() : caption_word_matches[trig_idx].start()
                ]
                comma_tail = raw_gap.rsplit(",", 1)[-1]
                previous_surface = caption_surfaces[prev_trigger_idx]
                if (
                    "," in raw_gap
                    and prev_trigger_idx == 0
                    and previous_surface.endswith("ing")
                    and any(token in PEOPLE_WORDS for token in gap)
                    and not any(
                        token in {"after", "before", "then", "while", "whilst"}
                        for token in gap
                    )
                ):
                    # An initial reduced participial clause supplies background
                    # overlap for the following explicit-subject main clause.
                    relation_to_prev = "parallel"
                elif (
                    "," in raw_gap
                    and participial_predicate
                    and previous_surface.endswith(("ing", "ed"))
                    and extra_slots.get("body_part_subject")
                    and events[-1].slots.get("body_part_subject")
                    and not any(
                        token in {"after", "before", "then", "while", "whilst"}
                        for token in gap
                    )
                ):
                    relation_to_prev = "parallel"
                elif "," in raw_gap and not re.search(r"[A-Za-z]", comma_tail):
                    current_surface = caption_surfaces[trig_idx]
                    if participial_predicate:
                        relation_to_prev = "parallel"
                    elif (
                        events[-1].verb not in {"kneel", "lie", "pose", "sit", "squat", "stand"}
                        and not (
                            events[-1].verb in {"dash", "jog", "run", "step", "walk"}
                            and canonical_verb in {
                                "bring",
                                "gesture",
                                "lift",
                                "point",
                                "raise",
                                "wave",
                            }
                        )
                        and not (
                            events[-1].verb in {
                                "bring",
                                "gesture",
                                "lift",
                                "lower",
                                "move",
                                "point",
                                "raise",
                                "spread",
                                "wave",
                            }
                            and canonical_verb in {
                                "bring",
                                "gesture",
                                "lift",
                                "lower",
                                "move",
                                "point",
                                "raise",
                                "spread",
                                "wave",
                            }
                        )
                    ):
                        relation_to_prev = "seq"
                elif (
                    "," in raw_gap
                    and canonical_verb == "turn"
                    and predicate_span_start < trig_idx
                    and _open_vocab_verb_lemma(tokens[predicate_span_start])
                    in {"do", "make", "perform"}
                ):
                    relation_to_prev = "seq"
                elif re.search(
                    r",\s*(?:(?:and|then)\s+)*(?:begins?|lets?|starts?)\b",
                    raw_gap,
                    flags=re.IGNORECASE,
                ):
                    relation_to_prev = "seq"
            if any(
                local_tokens[i : i + 3] == ["at", "the", "same"]
                and i + 3 < len(local_tokens)
                and local_tokens[i + 3] == "time"
                for i in range(max(0, len(local_tokens) - 3))
            ) or any(
                local_tokens[i : i + 3] == ["at", "same", "time"]
                for i in range(max(0, len(local_tokens) - 2))
            ):
                relation_to_prev = "parallel"
            if len(local_tokens) >= 3 and local_tokens[-3:] == ["in", "the", "process"]:
                relation_to_prev = "parallel"
            if canonical_verb == "lead" and caption_surfaces[trig_idx].endswith("ing"):
                relation_to_prev = "parallel"
            if (
                relation_to_prev is None
                and participial_predicate
                and not any(tok in AUX_WORDS for tok in gap)
                and not any(tok in {"and", "or"} for tok in gap)
                and not any(
                    gap[i : i + 2] == ["as", "if"]
                    for i in range(max(0, len(gap) - 1))
                )
                and not any(tok in PEOPLE_WORDS or tok in {"he", "she", "they"} for tok in gap)
            ):
                relation_to_prev = "parallel"
            if extra_slots.get("static_configuration") and "with" in gap:
                relation_to_prev = "parallel"
            if extra_slots.get("body_part_subject") and "with" in gap:
                relation_to_prev = "parallel"
            if (
                relation_to_prev is None
                and extra_slots.get("body_part_subject")
                and events[-1].slots.get("body_part_subject")
                and events[-1].relation_to_prev in {"parallel", "then"}
                and "and" in gap
            ):
                # ``with arms bent and forearms pointed`` shares one enclosing
                # reduced-clause overlap scope. The same applies after a new
                # explicit stage boundary: ``then ... legs splayed and arms
                # outstretched`` starts a fresh parallel subgroup.
                relation_to_prev = "parallel"
            if extra_slots.get("posture_complement") and any(
                tok in {"from", "in"} for tok in gap
            ):
                relation_to_prev = "parallel"
            if extra_slots.get("purpose_pose") and relation_to_prev is None:
                relation_to_prev = "seq"
            if (
                relation_to_prev is None
                and canonical_verb == "hold"
                and caption_surfaces[trig_idx] in {"held", "holding"}
                and "with" in gap
            ):
                relation_to_prev = "parallel"
            if (
                relation_to_prev is None
                and canonical_verb in {"close", "grasp", "open"}
                and any(
                    gap[i : i + 2] == ["as", "if"]
                    for i in range(max(0, len(gap) - 1))
                )
                and any(part in {"lhand", "rhand"} for part in events[-1].parts_hint)
            ):
                relation_to_prev = "parallel"
            if (
                extra_slots.get("static_configuration")
                and relation_to_prev is None
                and events[-1].slots.get("static_configuration")
                and events[-1].relation_to_prev == "parallel"
            ):
                relation_to_prev = "parallel"
            if extra_slots.get("anaphoric_repeat") and relation_to_prev is None:
                relation_to_prev = "seq"
            if extra_slots.get("elliptical_followed_by"):
                relation_to_prev = "after"
            if (
                relation_to_prev is None
                and "with" in gap
                and "still" in gap
                and any(event.verb == canonical_verb for event in events)
            ):
                relation_to_prev = "parallel"
            if relation_to_prev is None and "and" in gap:
                previous_verb = events[-1].verb
                manipulation_transition = (
                    previous_verb in {"grab", "pick", "pick_up"}
                    and canonical_verb in {"drop", "place", "put", "put_away", "set"}
                )
                orientation_to_locomotion = (
                    previous_verb in {"face", "orient", "pivot", "rotate", "spin", "turn"}
                    and (
                        canonical_verb in {"dash", "jog", "run", "sidestep", "walk"}
                        or (
                            canonical_verb == "back"
                            and trig_idx + 1 < len(tokens)
                            and tokens[trig_idx + 1] == "up"
                        )
                        or (
                            previous_verb == "pivot"
                            and canonical_verb == "step"
                            and "more" in gap
                        )
                    )
                    and not (
                        caption_surfaces[prev_trigger_idx].endswith("ing")
                        and caption_surfaces[trig_idx].endswith("ing")
                    )
                )
                locomotion_to_posture = (
                    previous_verb in {"dash", "jog", "move", "run", "sidestep", "step", "walk"}
                    and canonical_verb in {"crouch", "get_up", "kneel", "lie", "sit", "squat", "stand", "stand_up", "stop"}
                )
                completed_posture_to_locomotion = (
                    canonical_verb in {"dash", "jog", "run", "step", "walk"}
                    and (
                        previous_verb in {"get_up", "stand_up"}
                        or (
                            previous_verb in {"crouch", "squat"}
                            and events[-1].slots.get("direction") == "down"
                        )
                    )
                )
                orientation_state_change = (
                    previous_verb in {"face", "orient"}
                    and canonical_verb in {"pivot", "rotate", "spin", "turn"}
                )
                if (
                    manipulation_transition
                    or orientation_to_locomotion
                    or locomotion_to_posture
                    or completed_posture_to_locomotion
                    or orientation_state_change
                ):
                    relation_to_prev = "seq"
            if (
                relation_to_prev is None
                and gap
                and caption_surfaces[prev_trigger_idx].endswith("s")
                and caption_surfaces[trig_idx].endswith("s")
                and (
                    not caption_word_matches
                    or ","
                    not in record.caption[
                        caption_word_matches[prev_trigger_idx].end() :
                        caption_word_matches[trig_idx].start()
                    ]
                )
                and not any(
                    token in EXPLICIT_RELATION_TOKENS
                    or token in AUX_WORDS
                    or token in PEOPLE_WORDS
                    or token in BODY_PART_CANONICAL
                    or token in {"he", "she", "they"}
                    for token in gap
                )
            ):
                # Malformed run-on captions sometimes list successive finite
                # predicates without punctuation or a coordinator.
                relation_to_prev = "seq"
            if relation_to_prev is None:
                right_tail = list(tokens[trig_idx + 1 : trig_idx + 6])
                if "after" in right_tail and any(
                    tok in {"instant", "moment", "second"}
                    for tok in right_tail[right_tail.index("after") + 1 :]
                ):
                    relation_to_prev = "after"
            if explicit_relation == "then" and relation_to_prev == "parallel":
                then_idx = max(
                    token_idx
                    for token_idx in range(prev_trigger_idx + 1, trig_idx)
                    if tokens[token_idx] == "then"
                )
                continuation_prefix = list(tokens[then_idx + 1 : predicate_span_start])
                directional_continuation = bool(continuation_prefix) and (
                    continuation_prefix[0]
                    in {
                        "away",
                        "back",
                        "down",
                        "forward",
                        "left",
                        "right",
                        "to",
                        "toward",
                        "towards",
                        "up",
                    }
                )
                parallel_phrase = list(tokens[then_idx + 1 : trig_idx])
                explicit_parallel_after_then = any(
                    token in {"simultaneously", "while", "whilst"}
                    for token in parallel_phrase
                ) or any(
                    parallel_phrase[i : i + len(phrase)] == phrase
                    for phrase in (["at", "same", "time"], ["at", "the", "same", "time"])
                    for i in range(max(0, len(parallel_phrase) - len(phrase) + 1))
                )
                crosses_sentence = False
                if caption_word_matches:
                    raw_then_to_predicate = record.caption[
                        caption_word_matches[then_idx].end() :
                        caption_word_matches[trig_idx].start()
                    ]
                    crosses_sentence = bool(re.search(r"[.!?;]", raw_then_to_predicate))
                if not (
                    directional_continuation
                    or explicit_parallel_after_then
                    or crosses_sentence
                ):
                    # A later reduced-clause/static-state heuristic must not
                    # erase an explicit event-boundary ``then``. Directional
                    # continuations (``then back/to the left with arms ...``)
                    # and cross-sentence scope remain outside this repair.
                    relation_to_prev = "then"
            explicit_local_parallel = any(
                local_tokens[i : i + 4] == ["at", "the", "same", "time"]
                for i in range(max(0, len(local_tokens) - 3))
            ) or any(
                local_tokens[i : i + 3] == ["at", "same", "time"]
                for i in range(max(0, len(local_tokens) - 2))
            )
            if explicit_relation is not None or explicit_local_parallel:
                relation_source = "explicit_cue"
            elif relation_to_prev == "parallel":
                relation_source = "implicit_parallel_rule"
            elif relation_to_prev is None:
                relation_source = "unspecified"
            else:
                relation_source = "implicit_clause_rule"
        slots = _extract_slots(local_tokens, extra_slots=extra_slots)
        if "complement_action" not in slots:
            complement_action = _termination_complement_action(
                canonical_verb,
                tokens,
                caption_surfaces,
                trig_idx,
                record.caption,
            )
            if complement_action is not None:
                slots["complement_action"] = complement_action
        if (
            canonical_verb == "back"
            and trig_idx + 1 < len(tokens)
            and tokens[trig_idx + 1] == "up"
        ):
            # In ``backs up [a few steps]``, ``up`` is a retreat particle,
            # not a vertical direction or evidence of stairs.  The verb is
            # lower-body locomotion, unlike nominal ``back`` in ``their back``.
            slots["direction"] = "backward"
            slots["effector"] = "lower"
            if not any(token in {"stair", "stairs", "upstairs", "downstairs"} for token in local_tokens):
                slots.pop("terrain", None)
        if "repeat_count" not in slots:
            gait_unit_counts = [
                action["unit_count"]
                for action in slots.get("modifier_actions", [])
                if isinstance(action, dict)
                and action.get("construction") == "counted_gait_unit"
                and isinstance(action.get("unit_count"), int)
            ]
            if len(gait_unit_counts) == 1:
                slots["repeat_count"] = gait_unit_counts[0]
        modifier_action_sources = [
            str(value) for value in slots.pop("_modifier_action_sources", [])
        ]
        if (
            canonical_verb in {"bring", "move", "place", "put", "set"}
            and "effector" not in slots
            and slots.get("target_relation")
            and slots.get("target") in BODY_PART_CANONICAL.values()
        ):
            # Deduplicated canonical anatomy cannot distinguish a same-kind
            # source and target (``left hand to right hand``). Recover an
            # effector only when the same anatomy is explicit on both sides of
            # the matched relation phrase; other target-only anatomy stays out.
            relation_start = next(
                (
                    idx
                    for pattern, relation_name in RELATION_PATTERNS
                    if relation_name == slots["target_relation"]
                    for idx in range(len(local_tokens) - len(pattern) + 1)
                    if tuple(local_tokens[idx : idx + len(pattern)]) == pattern
                ),
                None,
            )
            if relation_start is not None:
                source_parts = [
                    BODY_PART_CANONICAL[token]
                    for token in local_tokens[:relation_start]
                    if token in BODY_PART_CANONICAL
                ]
                target_parts = [
                    BODY_PART_CANONICAL[token]
                    for token in local_tokens[relation_start + 1 :]
                    if token in BODY_PART_CANONICAL
                ]
                shared_target = str(slots["target"])
                if shared_target in source_parts and shared_target in target_parts:
                    if shared_target == "hand":
                        slots["effector"] = "hands"
                    elif shared_target in {"arm", "elbow"}:
                        slots["effector"] = "arms"
                    elif shared_target in {"foot", "knee", "leg"}:
                        slots["effector"] = "lower"
                    elif shared_target in {"chest", "hip", "torso", "waist"}:
                        slots["effector"] = "spine"
        if (
            relation_to_prev == "parallel"
            and participial_predicate
            and not slots.get("body_parts")
            and events
            and events[-1].slots.get("body_part_subject")
            and canonical_verb in {"rotate", "turn", "twist"}
        ):
            # A directly attached bare participle inherits the anatomy subject
            # of the preceding reduced clause.
            for key in ("body_parts", "effector", "side"):
                if key in events[-1].slots:
                    slots[key] = events[-1].slots[key]
        if canonical_verb in {"brush", "remove", "wipe"} and "off" in local_tokens:
            off_idx = local_tokens.index("off")
            if any(token in BODY_PART_CANONICAL for token in local_tokens[off_idx + 1 :]):
                # In ``brush something off the knee``, anatomy after ``off`` is
                # the contacted target; hands remain the implicit effector.
                slots["effector"] = "hands"
                target_token = next(
                    token
                    for token in local_tokens[off_idx + 1 :]
                    if token in BODY_PART_CANONICAL
                )
                slots["target_relation"] = "off"
                slots["target"] = BODY_PART_CANONICAL[target_token]
                effector_side = None
                for side_idx, token in enumerate(local_tokens):
                    if token not in {"left", "right"} or not any(
                        body_token in {"arm", "arms", "hand", "hands"}
                        for body_token in local_tokens[side_idx + 1 : side_idx + 3]
                    ):
                        continue
                    if side_idx < off_idx or any(
                        carrier in {"use", "using", "with"}
                        for carrier in local_tokens[off_idx + 1 : side_idx]
                    ):
                        effector_side = token
                        break
                if effector_side is None:
                    slots.pop("side", None)
                else:
                    slots["side"] = effector_side
        if canonical_verb in {"bring", "move"}:
            trigger_local_idx = trig_idx - local_start
            after_trigger = local_tokens[trigger_local_idx + 1 :]
            first_argument = next(
                (token for token in after_trigger if token not in STOPWORDS),
                None,
            )
            object_pronoun = first_argument in {
                "it",
                "item",
                "object",
                "something",
                "them",
                "thing",
            }
            if object_pronoun and canonical_verb == "move":
                comparison_idx = next(
                    (
                        idx
                        for idx in range(len(local_tokens) - 1)
                        if local_tokens[idx : idx + 2] == ["to", "match"]
                    ),
                    None,
                )
                if comparison_idx is not None:
                    before_reference = local_tokens[:comparison_idx]
                    reference_parts = [
                        BODY_PART_CANONICAL[token]
                        for token in local_tokens[comparison_idx + 2 :]
                        if token in BODY_PART_CANONICAL
                    ]
                    if reference_parts and not any(
                        token in BODY_PART_CANONICAL for token in before_reference
                    ):
                        slots["target_relation"] = "comparison"
                        slots["target"] = reference_parts[0]
                        reference_side = next(
                            (
                                local_tokens[idx - 1]
                                for idx in range(comparison_idx + 2, len(local_tokens))
                                if local_tokens[idx] in BODY_PART_CANONICAL
                                and idx > 0
                                and local_tokens[idx - 1] in {"left", "right"}
                            ),
                            None,
                        )
                        if reference_side is not None:
                            slots["target_side"] = reference_side
                        slots.pop("side", None)
            target_part = (
                str(slots.get("target") or "")
                if slots.get("target_relation")
                else ""
            )
            has_non_target_body_part = any(
                str(part) != target_part for part in slots.get("body_parts", [])
            )
            if object_pronoun and not has_non_target_body_part:
                slots["effector"] = "arms"
                if not events:
                    nearby_start = max(0, trig_idx - 12)
                    for token_idx in range(trig_idx - 1, nearby_start - 1, -1):
                        if tokens[token_idx] in EXPLICIT_RELATION_TOKENS:
                            nearby_start = token_idx + 1
                            break
                    nearby_left = list(tokens[nearby_start:trig_idx])
                    for body_idx in range(len(nearby_left) - 1, -1, -1):
                        if nearby_left[body_idx] not in {"arm", "arms", "hand", "hands"}:
                            continue
                        if body_idx > 0 and nearby_left[body_idx - 1] in {"left", "right"}:
                            slots["side"] = nearby_left[body_idx - 1]
                        break
        if canonical_verb == "jump" and "rope" in local_tokens:
            slots["jump_rope"] = True
        if canonical_verb == "adjust" and "stance" in local_tokens:
            slots["stance_context"] = True
        if events and "side" not in slots and canonical_verb in {
            "bring",
            "drop",
            "extend",
            "hold",
            "lift",
            "lower",
            "move",
            "put",
            "raise",
        }:
            nearby = list(tokens[max(0, trig_idx - 4) : trig_idx])
            mentions_upper_limb = any(
                tok in {"arm", "arms", "hand", "hands"} for tok in nearby
            ) or any(
                part in {"arm", "hand"} for part in slots.get("body_parts", [])
            )
            if mentions_upper_limb:
                current_surface_tail = caption_surfaces[trig_idx + 1 : trig_idx + 5]
                current_plural_upper = any(
                    tok in {"arms", "hands"} for tok in current_surface_tail
                )
                nearby_side = None
                if not current_plural_upper and not any(
                    tok in {"after", "before", "while", "whilst"} for tok in nearby
                ):
                    nearby_side = next(
                        (
                            nearby[j]
                            for j in range(len(nearby) - 1)
                            if nearby[j] in {"left", "right"}
                            and nearby[j + 1] in {"arm", "arms", "hand", "hands"}
                        ),
                        None,
                    )
                if nearby_side is not None:
                    slots["side"] = nearby_side
                    slots.setdefault("effector", "arms")
                same_action = next(
                    (event for event in reversed(events) if event.verb == canonical_verb),
                    None,
                )
                if nearby_side is None and same_action is not None:
                    prior_hands = [
                        part for part in same_action.parts_hint if part in {"lhand", "rhand"}
                    ]
                    if len(prior_hands) == 1:
                        slots["side"] = "left" if prior_hands[0] == "lhand" else "right"
                        slots.setdefault("effector", "arms")
        if canonical_verb == "climb" and any(
            tok in {"step", "steps"} for tok in local_tokens
        ):
            slots["terrain"] = "stairs"
        if "repeat_count" not in slots:
            for local_idx in range(len(local_tokens) - 1):
                count_token = local_tokens[local_idx]
                verb_idx = local_idx + 1
                while (
                    verb_idx < len(local_tokens)
                    and local_tokens[verb_idx] in STEP_UNIT_MODIFIERS | {"more"}
                ):
                    verb_idx += 1
                if verb_idx >= len(local_tokens):
                    continue
                if local_tokens[verb_idx] != canonical_verb:
                    continue
                if count_token.isdigit() and int(count_token) >= 1:
                    slots["repeat_count"] = int(count_token)
                    break
                if count_token in NUMBER_WORD_TO_INT:
                    slots["repeat_count"] = NUMBER_WORD_TO_INT[count_token]
                    break
        repeat_source = "none_detected"
        if extra_slots.get("anaphoric_repeat"):
            repeat_source = "inherited"
        elif "repeat_count" in slots:
            repeat_source = (
                "explicit_repeat_cue"
                if extra_slots.get("repeat_text")
                or any(token in {"again", "once", "thrice", "twice"} for token in local_tokens)
                or "time" in local_tokens
                or "times" in local_tokens
                else "explicit_count"
            )
        parts_hint, parts_source = _parts_hint_and_source_from_event(
            canonical_verb, slots
        )
        complement_verb = str(
            (slots.get("complement_action") or {}).get("verb") or ""
        )
        complement_parts = _canonical_parts_from_verb(complement_verb)
        prior_complement_event = next(
            (
                event
                for event in reversed(events)
                if complement_verb and event.verb == complement_verb
            ),
            None,
        )
        if (
            canonical_verb in TERMINATION_HEAD_CARRIERS
            and prior_complement_event is not None
            and prior_complement_event.parts_hint
        ):
            # ``punches with the right hand ... then stops punching`` keeps the
            # explicitly established side instead of widening back to the
            # complement verb's generic two-hand prior.
            parts_hint = list(prior_complement_event.parts_hint)
            parts_source = "event_inheritance"
        elif canonical_verb in TERMINATION_HEAD_CARRIERS and complement_parts:
            parts_hint = complement_parts
            parts_source = "complement_rule"
        elif events and extra_slots.get("anaphoric_repeat"):
            source_event = next(
                (event for event in reversed(events) if event.verb == canonical_verb),
                events[-1],
            )
            parts_hint = list(source_event.parts_hint)
            parts_source = "event_inheritance"
            if any(tok in {"left", "right"} for tok in local_tokens) and any(
                part in {"lhand", "rhand"} for part in parts_hint
            ):
                requested = "lhand" if "left" in local_tokens else "rhand"
                parts_hint = [
                    part for part in parts_hint if part not in {"lhand", "rhand"}
                ] + [requested]
                parts_source = "event_inheritance_refined"
            elif "other" in local_tokens:
                if parts_hint == ["lhand"]:
                    parts_hint = ["rhand"]
                elif parts_hint == ["rhand"]:
                    parts_hint = ["lhand"]
                parts_source = "event_inheritance_refined"
        elif events and canonical_verb == "stop":
            stopped_verb = None
            if trig_idx + 1 < len(tokens):
                stopped_verb = _heuristic_verb_lemma(tokens[trig_idx + 1])
            source_event = next(
                (
                    event
                    for event in reversed(events)
                    if stopped_verb is not None and event.verb == stopped_verb
                ),
                events[-1],
            )
            if source_event.parts_hint:
                parts_hint = list(source_event.parts_hint)
                parts_source = "event_inheritance"
        elif events and not slots.get("body_parts") and events[-1].verb == canonical_verb:
            parts_hint = list(events[-1].parts_hint)
            parts_source = "event_inheritance"
        elif events and any(tok in {"it", "one", "that", "them"} for tok in local_tokens):
            current_hands = [part for part in parts_hint if part in {"lhand", "rhand"}]
            prior_hands = [part for part in events[-1].parts_hint if part in {"lhand", "rhand"}]
            receiver_side = events[-1].slots.get("target_side")
            if slots.get("target_side") in {"left", "right"}:
                # The current transfer already combines its source effector and
                # explicitly named receiver; do not narrow it back to the source.
                pass
            elif (
                canonical_verb in {"drop", "place", "put", "put_away", "set"}
                and receiver_side in {"left", "right"}
            ):
                receiver_part = "lhand" if receiver_side == "left" else "rhand"
                parts_hint = [
                    part for part in parts_hint if part not in {"lhand", "rhand"}
                ] + [receiver_part]
                parts_source = "event_inheritance_refined"
            elif len(current_hands) == 2 and len(prior_hands) == 1:
                parts_hint = [
                    part for part in parts_hint if part not in {"lhand", "rhand"}
                ] + prior_hands
                slots["side"] = "left" if prior_hands[0] == "lhand" else "right"
                parts_source = "event_inheritance_refined"
            elif "one" in local_tokens and set(events[-1].parts_hint) == {"lower"}:
                parts_hint = ["lower"]
                parts_source = "event_inheritance"
        if (
            canonical_verb == "rock"
            and any(tok in {"it", "them"} for tok in local_tokens)
            and events
        ):
            prior_hands = [
                part for part in events[-1].parts_hint if part in {"lhand", "rhand"}
            ]
            if prior_hands:
                parts_hint = prior_hands
                parts_source = "event_inheritance"
        if (
            events
            and canonical_verb in {"separate", "wave"}
            and not slots.get("body_parts")
        ):
            prior_hands = [
                part for part in events[-1].parts_hint if part in {"lhand", "rhand"}
            ]
            if prior_hands:
                parts_hint = prior_hands
                parts_source = "event_inheritance"
        explicit_side = slots.get("side")
        hand_parts = [part for part in parts_hint if part in {"lhand", "rhand"}]
        if explicit_side in {"left", "right"} and len(hand_parts) == 1:
            requested_hand = "lhand" if explicit_side == "left" else "rhand"
            if hand_parts[0] != requested_hand:
                # Explicit effector side overrides stale same-verb, stop, or
                # anaphoric inheritance only when the inherited hint is the
                # sole opposite hand. Bilateral hints and lower-body direction
                # remain outside this repair.
                parts_hint = [
                    part for part in parts_hint if part not in {"lhand", "rhand"}
                ] + [requested_hand]
                parts_source = (
                    "event_inheritance_refined"
                    if parts_source.startswith("event_inheritance")
                    else "explicit_anatomy"
                )
        events.append(
            MotionEvent(
                verb=canonical_verb,
                trigger_lemma=tokens[trig_idx],
                trigger_idx=int(trig_idx),
                local_text=" ".join(local_tokens),
                modifier_text=" ".join(modifier_tokens),
                parts_hint=parts_hint,
                relation_to_prev=relation_to_prev,
                local_start=int(local_start),
                local_end=int(local_end),
                trigger_local_start=int(trig_local_start),
                trigger_local_end=int(trig_local_end),
                slots=slots,
                verb_source=trig.verb_source,
                parts_source=parts_source,
                relation_source=relation_source,
                repeat_source=repeat_source,
                span_source=(
                    "synthetic_repeat_span"
                    if extra_slots.get("anaphoric_repeat")
                    else "bounded_token_span"
                ),
                modifier_action_sources=modifier_action_sources,
            )
        )
        prev_trigger_idx = trig_idx
        prev_end = end
    return _fold_attached_posture_actions(
        events, tokens, caption_surfaces, record.caption
    )


def parse_motion_text_events(
    raw_line: str,
    *,
    file_id: Optional[str] = None,
    line_idx: Optional[int] = None,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
    use_caption_nlp: bool = False,
    use_optional_nltk: bool = False,
) -> Tuple[ParsedTextLine, List[MotionEvent]]:
    """Parse one text record and extract its motion events.

    Args:
        raw_line: HumanML3D-style text record or caption-only string.
        file_id: Optional source identifier retained in the parsed record.
        line_idx: Optional zero-based source-line index retained in the record.
        allowed_verbs: Optional canonical-verb allow-list. ``None`` allows every
            verb in ``verb2parts``; an empty iterable allows none.
        open_vocab: Accept POS-supported predicates outside ``verb2parts``. An
            explicit ``allowed_verbs`` still takes precedence.
        use_caption_nlp: Reprocess the caption locally instead of trusting a
            provided HumanML3D lemma/POS sequence.
        use_optional_nltk: Opt into installed NLTK POS/WordNet evidence instead
            of the default deterministic local rules for caption processing.

    Returns:
        ``(record, events)`` where ``record`` preserves text/token metadata and
        ``events`` is ordered by trigger token index. No motion-frame conversion is
        performed.
    """

    record = parse_text_line(
        raw_line,
        file_id=file_id,
        line_idx=line_idx,
        use_caption_nlp=use_caption_nlp,
        use_optional_nltk=use_optional_nltk,
    )
    events = extract_motion_events(record, allowed_verbs=allowed_verbs, open_vocab=open_vocab)
    return record, events


def iter_text_lines(
    lines: Iterable[str],
    *,
    file_id: Optional[str] = None,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
    use_caption_nlp: bool = False,
    use_optional_nltk: bool = False,
) -> Iterable[Tuple[ParsedTextLine, List[MotionEvent]]]:
    """Yield parsed records and events for each nonblank source line.

    ``line_idx`` preserves the zero-based index in the original iterable, including
    skipped blank lines. Parsing is lazy and propagates the same ``file_id`` and
    verb allow-list to every yielded record.
    """

    for idx, raw in enumerate(lines):
        if not raw.strip():
            continue
        yield parse_motion_text_events(
            raw,
            file_id=file_id,
            line_idx=idx,
            allowed_verbs=allowed_verbs,
            open_vocab=open_vocab,
            use_caption_nlp=use_caption_nlp,
            use_optional_nltk=use_optional_nltk,
        )
