"""Parse HumanML3D text records into structured motion events.

Event and span positions are zero-based token indices over the normalized lemma
sequence, not character offsets or motion frames. Global ``local_start`` and
``local_end`` endpoints are inclusive; trigger-local endpoints are inclusive offsets
within ``local_text``. Default verb detection uses the shared ``verb2parts`` map;
callers can opt into POS-supported open-vocabulary discovery.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    import nltk
    from nltk.stem import WordNetLemmatizer
except Exception:
    nltk = None
    WordNetLemmatizer = None

from common.part_assign import verb2parts
from .predicate_structure import ACTION_NOUN_CARRIERS, determined_participle
from .action_concepts import action_name_tables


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

# Compatibility views for old importers; runtime readers refresh by content.
ACTION_PHRASE_ALIASES = action_name_tables()['aliases']
OPEN_VOCAB_ACTION_PHRASES = action_name_tables()['open_aliases']
OPEN_VOCAB_TAKE_ACTION_NOUNS = action_name_tables()['legacy_take']
OPEN_VOCAB_PART_PRIORS = {
    "comb": ["lhand", "rhand"],
    "curtsey": ["spine", "lower"],
    "do": ["lhand", "rhand"],
    "get_up": ["spine", "lower"],
    "give": ["lhand", "rhand"],
    "jumping_jack": ["lhand", "rhand", "lower"],
    "pick_up": ["lhand", "rhand"],
    "position": ["lhand", "rhand"],
    "put_away": ["lhand", "rhand"],
    "t-pose": ["spine", "lhand", "rhand", "lower"],
    "spring": ["spine", "lower"],
    "set": ["lhand", "rhand"],
    "stand_up": ["spine", "lower"],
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
    "holding": "hold",
    "making": "make",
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

OPEN_VOCAB_NON_EVENTS = {
    "across",
    "backward",
    "backwards",
    "downward",
    "downwards",
    "forward",
    "forwards",
    "left",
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
    "spring",
    "sting",
    "swing",
}

# Open-vocabulary lemmatization cannot consult a closed action inventory, so a
# small morphology lexicon preserves common silent-e bases that are otherwise
# truncated by the productive ``-ing`` rule (for example, dangle -> dangling).
OPEN_VOCAB_SILENT_E_BASE_FORMS = {
    "dangle",
    "practice",
    "separate",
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
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            stem = stem[:-1]
        silent_e = stem + "e"
        if silent_e in OPEN_VOCAB_SILENT_E_BASE_FORMS:
            return silent_e
        return stem
    if tok.endswith("ied") and len(tok) > 4:
        return tok[:-3] + "y"
    if tok.endswith("ed") and len(tok) > 3:
        stem = tok[:-2]
        if len(stem) >= 2 and stem[-1] == stem[-2]:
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


def _free_text_nlp_preprocess(caption: str, _trace=None) -> Tuple[List[str], List[str], List[str]]:
    """Create aligned lemma, POS, and surface tokens for caption-only input.

    NLTK tagging and WordNet lemmatization are used when installed with their data;
    missing resources silently fall back to the local motion-verb heuristics. Side
    words are never verb-lemmatized because WordNet can map ``left`` to ``leave``.
    """

    surface_tokens = [tok for tok in re.findall(r"[A-Za-z0-9\-']+", str(caption)) if tok]
    if not surface_tokens:
        return [], [], []

    tagged_tokens: List[str] = []
    pos_tags: List[str] = []
    lemma_tokens: List[str] = []

    pos_pairs = None
    if nltk is not None:
        try:
            pos_pairs = nltk.pos_tag(surface_tokens)
        except Exception:
            pos_pairs = None

    lemmatizer = None
    if WordNetLemmatizer is not None:
        try:
            lemmatizer = WordNetLemmatizer()
            _ = lemmatizer.lemmatize("walking", "v")
        except Exception:
            lemmatizer = None
    if _trace is not None:
        _trace.actual_nlp = {"input": "actual_caption_nlp",
                            "tagger": "nltk" if pos_pairs is not None else "local_heuristics",
                            "lemmatizer": "wordnet" if lemmatizer is not None else "local_heuristics",
                            "wordnet_token_failures": []}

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
                    if _trace is not None:
                        _trace.actual_nlp["wordnet_token_failures"].append(len(lemma_tokens))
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
    effector, and phrase-alias metadata such as style.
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

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TriggerCandidate:
    trigger_idx: int
    canonical_verb: str
    extra_slots: Dict[str, Any] = field(default_factory=dict)
    trigger_span_start: Optional[int] = None
    trigger_span_end: Optional[int] = None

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
    _trace=None,
) -> ParsedTextLine:
    """Parse one HumanML3D text line into caption and aligned token fields.

    Args:
        raw_line: ``caption#lemma/POS ...#from_tag#to_tag`` record. Missing fields
            are allowed; caption-only input is tokenized and lemmatized locally.
        file_id: Optional source identifier retained as provenance.
        line_idx: Optional zero-based source-line index retained as provenance.
        use_caption_nlp: Ignore provided lemma/POS tags and reprocess the caption
            with the locally available NLP backend. Callers should pin the NLP
            package and resources when enabling this option.

    Returns:
        A ``ParsedTextLine``. Malformed or empty time tags become ``None`` rather
        than raising. Provided tagged tokens are split at their final ``/``; when no
        tagged sequence exists, NLTK is attempted and local heuristics provide a
        dependency-tolerant fallback.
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
        lemma_tokens, pos_tags, tagged_tokens = _free_text_nlp_preprocess(caption, _trace=_trace)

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


def _carrier_effector_slots(tokens: Sequence[str], trigger_idx: int, predicate_collector=None, *, _receipt=None) -> Dict[str, Any]:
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
            if predicate_collector is not None:
                predicate_collector.effector_carrier(carrier_idx, trigger_idx, carrier_idx + 1 + body_idx)
            if _receipt is not None:
                _receipt.update(carrier_idx=carrier_idx, body_idx=carrier_idx + 1 + body_idx)
            return slots
        return {}
    return {}


def _body_subject_slots(tokens: Sequence[str], trigger_idx: int, _receipt=None) -> Dict[str, Any]:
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
    if _receipt is not None:
        _receipt.update(body_idx=body_idx)
    return slots


POSTURE_PARTICIPLE_FORMS = {
    "kneeling", "seated", "sitting", "standing", "crouching", "crouched", "squatting", "lying",
}


def _is_determined_participle(tokens: Sequence[str], idx: int, surface: str, *, expanded=False) -> bool:
    from .caption_frames import NOUN_DETERMINERS
    return determined_participle(tokens, idx, surface,
                                determiners=NOUN_DETERMINERS if expanded else None)


def _nominal_light_carrier_idx(tokens: Sequence[str], surfaces: Sequence[str], idx: int) -> Optional[int]:
    """Locate an adjacent light verb, not its execution status."""
    if idx < 1:
        return None
    previous = surfaces[idx - 1]
    left = idx - 1
    if previous in {"a", "an", "the"} | COUNT_WORDS or previous.isdigit():
        left -= 1
    elif (previous == "of" and idx >= 2
          and surfaces[idx - 2] in {"series", "set", "sets", "sequence", "sequences"}):
        left -= 2
        if left >= 0 and surfaces[left] in {"a", "an", "the"}:
            left -= 1
    return left if left >= 0 and _open_vocab_verb_lemma(tokens[left]) in {"do", "perform", "repeat"} else None


def _generic_exercise_cores(
    tokens: Sequence[str], surfaces: Optional[Sequence[str]], caption: Optional[str],
    lexical_hints=None,
) -> Dict[int, Tuple[int, int, str]]:
    """Recognize one realized ing-exercise NP, not generic skill names.

    Return carrier -> (concrete anchor, NP end, existing canonical core).
    A narrow explicit-subject clause protects negation/intention/mention before
    candidate consumption; output allow-lists do not change this semantic role.
    """
    if not caption or surfaces is None or len(tokens) != len(surfaces):
        return {}
    matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
    if len(matches) != len(tokens) or any(
        _normalize_surface_token(m.group()) != s for m, s in zip(matches, surfaces)
    ):
        return {}
    cores = {}
    for idx in range(1, len(tokens) - 1):
        if not surfaces[idx].endswith("ing") or surfaces[idx + 1] not in {"exercise", "exercises"}:
            continue
        hint=(lexical_hints or {}).get(idx,{})
        core = hint.get('canonical_lemma') or _open_vocab_verb_lemma(tokens[idx])
        if (core not in verb2parts and hint.get('status')!='resolved'
                or core == surfaces[idx] or core in BODY_PART_CANONICAL
                or core in NON_PHYSICAL_OPEN_VOCAB_VERBS):
            continue
        carrier = _nominal_light_carrier_idx(tokens, surfaces, idx)
        if carrier is None:
            continue
        subject = carrier - 1
        if subject >= 0 and surfaces[subject] in {"am", "is", "are", "was", "were"}:
            # Only progressive be, not will/can/would/has or a passive carrier.
            if not surfaces[carrier].endswith("ing"):
                continue
            subject -= 1
        if subject < 0 or tokens[subject] not in PEOPLE_WORDS | {"he", "she", "they", "i", "we", "you"}:
            continue
        clause_start = subject
        if subject > 0 and surfaces[subject - 1] in {"a", "an", "the"}:
            clause_start -= 1
        if clause_start > 0:
            gap = caption[matches[clause_start - 1].end():matches[clause_start].start()]
            if not re.search(r"[.!?;,]", gap) and tokens[clause_start - 1] not in {"and", "then", "while"}:
                continue
        end = idx + 1
        if re.search(r"[.!?;,:]", caption[matches[subject].end():matches[end].start()]):
            continue
        if end + 1 < len(tokens):
            gap = caption[matches[end].end():matches[end + 1].start()]
            if not re.search(r"[.!?;,:]", gap) and surfaces[end + 1] not in {
                "and", "then", "while", "whilst", "before", "after", "with", "without",
                "using", "from", "in", "on", "at", "by", "to", "for", "as",
            }:
                # Exercise machine/pose/demonstration: a higher NP head is not
                # evidence that this adjacent action-name phrase was executed.
                continue
        cores[carrier] = (idx, end, core)
    return cores


def _nominal_action_modifier_owners(
    tokens: Sequence[str], surface_tokens: Optional[Sequence[str]], caption: Optional[str],
    lexical_hints=None,
) -> Dict[int, int]:
    """Map an existing nominal action's anchor to its adjacent attribute.

    This identifies local ownership, not execution or a new canonical action.
    Known action heads, a nominal frame and aligned surface boundaries are all
    required. Current/source posture heads stay with their dedicated rules.
    """
    from .caption_frames import COLLECTION_HEAD_FORMS
    action_tables=action_name_tables(only=('aliases','open_aliases'))
    if not caption or surface_tokens is None or len(tokens) != len(surface_tokens):
        return {}
    matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
    if len(matches) != len(tokens) or any(
        _normalize_surface_token(m.group()) != s for m, s in zip(matches, surface_tokens)
    ):
        return {}
    owners = {}
    for idx in range(1, len(tokens) - 1):
        surface = surface_tokens[idx]
        if not surface.endswith(("ing", "ed")):
            continue
        hint=(lexical_hints or {}).get(idx,{})
        modifier_lemma = hint.get('canonical_lemma') or _open_vocab_verb_lemma(tokens[idx])
        posture_attribute = surface in POSTURE_PARTICIPLE_FORMS
        if not posture_attribute and ((modifier_lemma not in verb2parts and hint.get('status')!='resolved') or modifier_lemma == surface):
            # Suffixes alone also match red, hamstring, ring and handled tools.
            continue
        previous = surface_tokens[idx - 1]
        nominal_frame = (
            _is_determined_participle(tokens, idx, surface) and previous in {"a", "an", "the"}
        ) or previous in COUNT_WORDS or previous.isdigit() or (
            _open_vocab_verb_lemma(tokens[idx - 1]) in {"do", "perform", "repeat"}
        ) or (idx >= 2 and previous == "of" and surface_tokens[idx - 2] in COLLECTION_HEAD_FORMS)
        if not nominal_frame:
            continue
        if not posture_attribute:
            # Reclaim already-filtered dynamic attributes only in a realized
            # light-verb nominal frame, not arbitrary objects such as a boxing
            # ring. This retains existing component/umbrella decisions.
            if _nominal_light_carrier_idx(tokens, surface_tokens, idx) is None:
                continue
        head_idx = idx + 1
        if lexical_hints is not None:
            # An anatomy noun may type a realized action: alternating arm raises.
            while head_idx<len(tokens) and (tokens[head_idx] in BODY_PART_CANONICAL
                    or surface_tokens[head_idx] in {'front','side','high','low','reverse'}
                    or (surface_tokens[head_idx].endswith(('ing','ed'))
                        and (lexical_hints.get(head_idx,{}).get('status')=='resolved'
                             or surface_tokens[head_idx] in POSTURE_PARTICIPLE_FORMS))):
                head_idx+=1
            if head_idx>=len(tokens):continue
        head = _open_vocab_verb_lemma(tokens[head_idx])
        head_surface = surface_tokens[head_idx]
        if (head not in verb2parts or head in BODY_PART_CANONICAL
                or head in {"action", "crouch", "kneel", "lie", "motion", "move", "pose",
                            "position", "posture", "sit", "squat", "stand"}
                or head_surface not in {head, head + "s", head + "es"}):
            continue
        if posture_attribute and head in {"activity", "exercise", "practice", "routine", "training"}:
            # In "a squatting exercise" the participle supplies the concrete
            # action; a generic label cannot replace it as the semantic core.
            continue
        anchor = head_idx
        if head_idx + 1 < len(tokens):
            phrase = (head, tokens[head_idx + 1])
            if phrase in action_tables['aliases'] or phrase in action_tables['open_aliases']:
                anchor += 1
        if anchor + 1 < len(tokens) and surface_tokens[anchor + 1] in {
            "pose", "poses", "position", "positions", "posture", "postures", "stance", "stances",
        }:
            # "a seated dance pose" is headed by pose, not by dance. Preserve
            # current/result posture behavior until that whole NP is resolved.
            continue
        if re.search(r"[.!?;,:]", caption[matches[idx - 1].end():matches[anchor].start()]):
            continue
        owners[anchor] = idx
    return owners


def _is_transition_source_posture(
    tokens: Sequence[str],
    idx: int,
    *,
    pos_tags: Optional[Sequence[str]],
    surface_tokens: Optional[Sequence[str]],
    caption: Optional[str],
    word_matches: Sequence[Any],
    _receipt=None,
) -> bool:
    """Recognize a local posture source, not every posture introduced by from.

    The NP is deliberately narrow: from + optional determiner + posture + head.
    Only a realized whole-person posture transition governs suppression. Surface
    evidence also covers lying even when an optional lemmatizer returns ly.
    This runs before span construction and anaphoric recovery, independently of
    the output verb allow-list. Unaligned source text fails closed.
    """
    postures = POSTURE_PARTICIPLE_FORMS
    if (not caption or surface_tokens is None or len(word_matches) != len(tokens)
            or len(surface_tokens) != len(tokens) or idx + 1 >= len(tokens)
            or surface_tokens[idx] not in postures or tokens[idx + 1] not in {"pose", "position", "posture"}):
        return False
    if any(_normalize_surface_token(match.group()) != surface
           for match, surface in zip(word_matches, surface_tokens)):
        return False
    source_idx = idx - 1
    if source_idx >= 0 and tokens[source_idx] in {"a", "an", "the", "his", "her", "their"}:
        source_idx -= 1
    if source_idx < 1 or tokens[source_idx] != "from":
        return False

    governor = source_idx - 1
    modifiers = MANNER_WORDS | {"up", "down", "back", "upright"}
    while governor >= max(0, source_idx - 5) and tokens[governor] in modifiers:
        governor -= 1
    if governor < max(0, source_idx - 5):
        return False
    lemma = _open_vocab_verb_lemma(tokens[governor])
    # A bounded starting-from adjunct may name the source of an executed
    # posture-transition action noun: "performs a standing roll up, starting
    # from ...". Do not search arbitrarily far back for any earlier rise/up.
    source_frame = None
    if (surface_tokens[governor] in {"starting", "beginning"} and governor >= 2
            and tokens[governor - 1] == "up"
            and _open_vocab_verb_lemma(tokens[governor - 2]) in {"get", "sit", "stand", "roll"}):
        source_frame = governor
        governor -= 2
        lemma = _open_vocab_verb_lemma(tokens[governor])
    raw_gap = caption[word_matches[governor].end():word_matches[idx + 1].end()]
    if re.search(r"[.!?;]", raw_gap) or ("," in raw_gap and source_frame is None):
        return False
    between = tokens[governor + 1:source_idx]
    transition = (lemma == "rise" or (lemma in {"get", "sit", "stand"} and "up" in between)
                  or (lemma == "roll" and source_frame is not None))
    if lemma == "transition" and tokens[idx + 2:idx + 3] == ["to"]:
        result_idx = idx + 3
        if result_idx < len(tokens) and tokens[result_idx] in {"a", "an", "the"}:
            result_idx += 1
        transition = (result_idx < len(tokens) and surface_tokens[result_idx] in
                      postures | {"crouch", "kneel", "lie", "sit", "squat", "stand"})
        if transition and re.search(r"[.!?;,]", caption[word_matches[idx + 1].end():word_matches[result_idx].start()]):
            transition = False
    if not transition:
        return False

    # Inspect the same local predicate across bounded manner insertion, rather
    # than trusting an -ing suffix/POS or only the immediately preceding word.
    # This is a qualification view, not a mutation of the caption or its spans.
    predicate_start = governor
    while (predicate_start > max(0, governor - 3)
           and (surface_tokens[predicate_start - 1].endswith("ly")
                or tokens[predicate_start - 1] in {"very", "quite"})):
        predicate_start -= 1
    previous = tokens[predicate_start - 1] if predicate_start else None
    if _body_subject_slots(tokens, predicate_start):
        return False
    if previous in {"a", "an", "the", "his", "her", "their", "about", "of", "for", "without"}:
        return False
    # Do not qualify across punctuation hidden by normalized tokenization.
    left_edge = predicate_start - 1 if predicate_start else predicate_start
    predicate_gap = caption[word_matches[left_edge].end():word_matches[governor].start()]
    if re.search(r"[.!?;]", predicate_gap):
        return False

    # An instrumental use clause realizes its final transition complement;
    # an arbitrary to-infinitive (intend/prepare/mention) does not. Inspect only
    # the local noun phrase plus optional "to help <person>" support link.
    supported_transition = False
    if previous in {"to", "him", "her", "them", "us"}:
        for support_idx in range(max(1, predicate_start - 8), predicate_start):
            if (_open_vocab_verb_lemma(tokens[support_idx]) != "use"
                    or tokens[support_idx - 1] not in PEOPLE_WORDS | AUX_WORDS | {"he", "she", "they"}
                    or _body_subject_slots(tokens, support_idx)):
                continue
            links = [j for j in range(support_idx + 1, predicate_start) if tokens[j] == "to"]
            if len(links) != 1:
                continue
            tail = list(tokens[links[0] + 1:predicate_start])
            if tail and (len(tail) != 2 or tail[0] != "help" or tail[1] not in {"him", "her", "them", "us"}):
                continue
            support_gap = caption[word_matches[support_idx].end():word_matches[governor].start()]
            if (not re.search(r"[.!?;,]", support_gap)
                    and not any(t in EXPLICIT_RELATION_TOKENS | {"not", "never"}
                                for t in tokens[support_idx + 1:predicate_start])):
                supported_transition = True
                break
        if not supported_transition:
            return False
    qualified_tokens = list(tokens[:predicate_start]) + list(tokens[governor:])
    qualified_surfaces = list(surface_tokens[:predicate_start]) + list(surface_tokens[governor:])
    if _should_skip_trigger(qualified_tokens, predicate_start, lemma, surface_tokens=qualified_surfaces):
        return False
    pos = str(pos_tags[governor]).upper() if pos_tags is not None and governor < len(pos_tags) else ""
    predicate_context = (predicate_start == 0 or supported_transition
                         or previous in PEOPLE_WORDS | AUX_WORDS | {"he", "she", "they", "and", "then"}
                         or ("," in predicate_gap and surface_tokens[governor].endswith("ing")))
    if source_frame is not None:
        # Reuse an executed light-verb/action-noun frame as realization evidence,
        # without changing the noun core/umbrella granularity in this batch.
        carrier_idx = governor - 1
        if carrier_idx >= 0 and surface_tokens[carrier_idx] in postures:
            carrier_idx -= 1
        if carrier_idx >= 0 and tokens[carrier_idx] in {"a", "an", "the"}:
            carrier_idx -= 1
        if (carrier_idx >= 1 and _open_vocab_verb_lemma(tokens[carrier_idx]) in {"perform", "do"}
                and tokens[carrier_idx - 1] in PEOPLE_WORDS | AUX_WORDS | {"he", "she", "they"}
                and not re.search(r"[.!?;,]", caption[word_matches[carrier_idx].end():word_matches[governor].start()])):
            predicate_context = True
        if not predicate_context:
            return False
    # A bare participle after another verb may be its mentioned complement
    # ("describes slowly rising"), even when a tagger calls it VBG.
    qualified = (predicate_context if surface_tokens[governor].endswith("ing") else
                 _is_verb_pos(pos) or predicate_context or surface_tokens[governor].endswith(("s", "ed")))
    if qualified and _receipt is not None:
        _receipt.update(governor=governor, start=source_idx, end=idx + 1)
    return qualified


def _detect_trigger_candidates(
    tokens: Sequence[str],
    pos_tags: Optional[Sequence[str]] = None,
    surface_tokens: Optional[Sequence[str]] = None,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
    caption: Optional[str] = None,
    source_posture_indices: Optional[Set[int]] = None,
    nominal_attribute_starts: Optional[Dict[int, int]] = None,
    predicate_collector=None,
    posture_cores=None,
    source_posture_receipts=None,
    lexical_hints=None,
    nominal_frame_receipts=None,
) -> List[TriggerCandidate]:
    """Detect ordered canonical motion-verb triggers in normalized tokens.

    ``allowed_verbs=None`` permits every shared motion verb, while an empty iterable
    permits none. The allow-list is normalized to lowercase and is applied after
    multi-token action aliases are canonicalized. POS and phrase-context rules
    suppress noun-like false positives.
    """

    allowed_set = _normalize_allowed_verbs(allowed_verbs)
    action_tables=action_name_tables(posture_cores,only=('aliases','open_aliases','legacy_take','realized_aliases'))
    out: List[TriggerCandidate] = []
    n = len(tokens)
    alias_consumed_trigger_positions = set()
    word_matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption)) if caption else []
    attribute_owners = _nominal_action_modifier_owners(tokens, surface_tokens, caption,lexical_hints) if open_vocab else {}
    exercise_cores = _generic_exercise_cores(tokens, surface_tokens, caption,lexical_hints) if open_vocab else {}
    frames={}
    if lexical_hints is not None:
        from .caption_frames import nominal_corridor,modifier_only_nominal
    if open_vocab and lexical_hints is not None:
        import sys
        from .extraction_roles import action_nominal_frames
        frames=action_nominal_frames(tokens,surface_tokens,caption,sys.modules[__name__],posture_cores)
        if nominal_frame_receipts is not None:nominal_frame_receipts.update(frames)
    nominal_heads={f['head'] for f in frames.values() if f['kind']=='action'}
    nominal_object_modifiers=({f['head'] for f in frames.values() if f['kind']=='higher_np'}
        |{j for f in frames.values() if f.get('scope_guarded') for j in range(f['carrier'],f['end']+1)}
        |{j for f in frames.values() if f['kind']=='higher_np'
          and f.get('name_span',[f['head'],f['head']])[1]>f.get('name_span',[f['head'],f['head']])[0]
          for j in range(f.get('name_span',[f['head']])[0],f['end']+1)}
        |{j for f in frames.values() if f['kind']=='mention' for j in range(f['carrier']+1,f['end']+1)}
        |{j for f in frames.values() if f.get('modifier_span')
          for j in range(f['modifier_span'][0],f['modifier_span'][1]+1)})
    classified_nominal_tokens={j for f in frames.values() if not modifier_only_nominal(f)
                              for j in range(f['carrier']+1,f['end']+1)}
    for i in range(n):
        if i in alias_consumed_trigger_positions or i in nominal_object_modifiers:
            continue
        if i in frames and frames[i]['kind']=='action':
            frame=frames[i]
            if _verb_allowed(frame['core'],allowed_set):
                out.append(TriggerCandidate(trigger_idx=frame.get('anchor',frame['head']),
                    canonical_verb=frame.get('lexical_core',frame['core']),
                    trigger_span_start=i,trigger_span_end=frame['end']))
            alias_consumed_trigger_positions.update(range(i+1,frame['end']+1))
            continue
        lexical=(lexical_hints or {}).get(i,{})
        if lexical.get('status') in {'ambiguous','unverified_form'}:
            continue  # Never recover a known motion from an unsupported stem.
        surface_i = (
            _normalize_surface_token(surface_tokens[i])
            if surface_tokens is not None and i < len(surface_tokens)
            else tokens[i]
        )
        head_lemma = lexical.get('canonical_lemma') or _open_vocab_verb_lemma(tokens[i])
        if i in exercise_cores:
            anchor, end, core = exercise_cores[i]
            if _verb_allowed(core, allowed_set):
                out.append(TriggerCandidate(
                    trigger_idx=anchor, canonical_verb=core,
                    trigger_span_start=i, trigger_span_end=end,
                ))
            alias_consumed_trigger_positions.update(range(i + 1, end + 1))
            continue
        source_receipt = {} if predicate_collector is not None or source_posture_receipts is not None else None
        if open_vocab and _is_transition_source_posture(
            tokens, i, pos_tags=pos_tags, surface_tokens=surface_tokens,
            caption=caption, word_matches=word_matches, _receipt=source_receipt,
        ):
            if source_posture_indices is not None:
                source_posture_indices.add(i)
            if source_posture_receipts is not None:
                source_posture_receipts[i] = dict(source_receipt)
            if predicate_collector is not None:
                predicate_collector.source(i, head_lemma, source_receipt)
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
                        )
                    )
                alias_consumed_trigger_positions.update(range(i + 1, body_idx + 1))
                continue
        if open_vocab and (lexical_hints is None or i not in frames) and _open_vocab_verb_lemma(tokens[i]) == "take":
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
                canonical = action_tables['legacy_take'].get(noun)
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
                            extra_slots=_carrier_effector_slots(tokens, punch_idx, predicate_collector),
                            trigger_span_start=i,
                            trigger_span_end=punch_idx,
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
            if _verb_allowed("sit", allowed_set):
                out.append(
                    TriggerCandidate(
                        trigger_idx=i,
                        canonical_verb="sit",
                        extra_slots={"posture_complement": True},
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
                    )
                )
            alias_consumed_trigger_positions.update({i + 1, i + 2})
            continue
        if i + 1 < n:
            phrase = (
                (_open_vocab_verb_lemma(tokens[i]) if open_vocab else tokens[i]),
                tokens[i + 1],
            )
            phrase_spec = action_tables['aliases'].get(phrase)
            if phrase_spec is None and open_vocab:
                phrase_spec = action_tables['open_aliases'].get(phrase)
            if phrase_spec is not None and phrase in action_tables['realized_aliases']:
                from .extraction_roles import nominal_realization,FRAME_ADVERBS,BOUNDARIES,RELATION_OPENERS
                from .manner_expressions import ADVERBS,quoted_source
                from types import SimpleNamespace
                tail=BOUNDARIES|RELATION_OPENERS|FRAME_ADVERBS|ADVERBS|MANNER_WORDS|{'and','or'}
                realized=(lexical_hints is not None and not quoted_source(
                    SimpleNamespace(caption=caption,matches=word_matches),i)
                    and nominal_realization(tokens,surface_tokens,caption,word_matches,
                        sys.modules[__name__],i,FRAME_ADVERBS,allow_fragment=True)
                    and nominal_corridor(caption,word_matches,i,i+1)
                    and (i+2==n or not nominal_corridor(caption,word_matches,i+1,i+2)
                         or surface_tokens[i+2] in tail))
                if not realized:phrase_spec=None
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
                    )
                )
                alias_consumed_trigger_positions.add(i + 1)
                continue
        lemma = lexical.get('canonical_lemma') or tokens[i]
        surface = (
            _normalize_surface_token(surface_tokens[i])
            if surface_tokens is not None and i < len(surface_tokens)
            else lemma
        )
        if open_vocab and (lemma in NON_ACTION_ING_PRONOUNS or len(lemma) <= 1):
            continue
        if open_vocab and surface in OPEN_VOCAB_NON_EVENTS:
            continue
        if lexical_hints is not None:
            from .lexical_forms import NON_PREDICATE_SURFACES
            if surface in NON_PREDICATE_SURFACES:continue
        light_action_noun = any(
            _open_vocab_verb_lemma(token) in {"do", "make", "perform", "take"}
            and (lexical_hints is None or nominal_corridor(caption,word_matches,j,i))
            for j,token in enumerate(tokens[max(0, i - 4) : i],max(0,i-4))
        ) and not any(
            token in EXPLICIT_RELATION_TOKENS for token in tokens[max(0, i - 4) : i]
        ) and lemma in verb2parts
        if lexical_hints is not None and i in classified_nominal_tokens:
            light_action_noun=i in nominal_heads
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
        open_predicate = open_vocab and (
            _is_verb_pos(pos)
            or lemma.endswith("ing")
            or lemma.endswith("ed")
            or surface in _IRREGULAR_VERB_FORMS
            or (lemma == "set" and "down" in tokens[i + 1 : i + 5])
            or (surface.endswith("s") and len(surface) > 3 and finite_predicate_context)
            or (lemma in OPEN_VOCAB_SILENT_E_BASE_FORMS and explicit_clause_subject)
            or (lexical.get('status')=='resolved' and surface.endswith(('ing','ed')))
            or (lexical.get('status')=='resolved' and explicit_clause_subject and surface!=lemma
                and i+1<n and tokens[i+1] in {'a','an','the','his','her','their'})
        )
        if open_predicate and lemma not in verb2parts:
            lemma = lexical.get('canonical_lemma') or _open_vocab_verb_lemma(lemma)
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
                        if tokens[j] in {"climb", "jog", "run", "walk"}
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
                prior_locomotion_idx = next(
                    (
                        j
                        for j in range(i - 1, max(-1, i - 7), -1)
                        if tokens[j] in {"climb", "jog", "run", "walk"}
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
            if _should_skip_trigger(tokens, i, lemma, surface_tokens=surface_tokens,
                                    posture_cores=posture_cores,preserve_continuation_complement=lexical_hints is not None):
                if predicate_collector is not None:
                    predicate_collector.skipped_subject_attribute(i, lemma, tokens, surface_tokens)
                continue
            trigger_span_start = i
            candidate_slots = (_carrier_effector_slots(tokens, i, predicate_collector)
                               if open_vocab and source_posture_receipts is None else {})
            if posture_noun or (
                lemma in {"crouch", "kneel", "sit", "squat", "stand"}
                and i >= 2
                and tokens[i - 1] in {"a", "the"}
                and tokens[i - 2] in {"from", "in"}
            ):
                candidate_slots["posture_complement"] = True
            subject_receipt = {} if predicate_collector is not None else None
            subject_slots = _body_subject_slots(tokens, i, _receipt=subject_receipt)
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
                if predicate_collector is not None:
                    predicate_collector.body_subject(i, subject_receipt)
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
                    if lexical_hints is not None:
                        # A weak suffix/POS candidate cannot get a larger
                        # carrier scope than the positive nominal recognizer.
                        # A classified carrier already belongs to its head.
                        receipt=frames.get(light_idx)
                        if receipt is not None and receipt['kind']=='action' and receipt['head']!=i:break
                        if not nominal_corridor(caption,word_matches,light_idx,i):break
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
    if open_vocab and lexical_hints is not None:
        # Resolve semantic use after all existing identity paths, but before
        # attribute ownership, windows, slot writers or anaphoric recovery.
        # The same closed mention receipt retires the carrier and its content;
        # a later actual predicate with the same name is outside that span.
        frames.update(action_nominal_frames(tokens,surface_tokens,caption,sys.modules[__name__],
                                             posture_cores,mention_candidates=dedup))
        mentions=[f for f in frames.values() if f['kind']=='mention']
        dedup=[c for c in dedup if not any(f['carrier']<=c.trigger_span_start<=
                    c.trigger_idx<=c.trigger_span_end<=f['end'] for f in mentions)]
        if nominal_frame_receipts is not None:nominal_frame_receipts.update(frames)
    if attribute_owners:
        if allowed_set is not None:
            # The semantic owner must exist before output filtering. A filtered
            # kick must not make standing into an independent predicate.
            unfiltered_owners: Dict[int, int] = {}
            _detect_trigger_candidates(tokens, pos_tags, surface_tokens, None,
                open_vocab, caption, nominal_attribute_starts=unfiltered_owners)
            attribute_owners = unfiltered_owners
        else:
            anchors = {item.trigger_idx for item in dedup}
            attribute_owners = {head: start for head, start in attribute_owners.items() if head in anchors}
        if nominal_attribute_starts is not None:
            nominal_attribute_starts.update(attribute_owners)
        if predicate_collector is not None:
            for head, start in attribute_owners.items():
                predicate_collector.nominal_attribute(start, _open_vocab_verb_lemma(tokens[start]), head)
                carrier = _nominal_light_carrier_idx(tokens, surface_tokens, start)
                if carrier is not None:
                    predicate_collector.claim(carrier, _open_vocab_verb_lemma(tokens[carrier]),
                        "light_carrier", head, "actual_nominal_light_carrier_frame", carrier, start - 1,
                        semantic_kind="unresolved", semantic_family="action_noun_carrier",
                        specificity="core_supplied_by_complement")
        posture_attributes = {idx for idx in attribute_owners.values()
                              if surface_tokens[idx] in POSTURE_PARTICIPLE_FORMS}
        dedup = [item for item in dedup if item.trigger_idx not in posture_attributes]
    if predicate_collector is not None:
        for item in dedup:
            lo = int(item.trigger_span_start)
            carrier = _open_vocab_verb_lemma(tokens[lo])
            if lo < item.trigger_idx and carrier in ACTION_NOUN_CARRIERS:
                predicate_collector.claim(lo, carrier, "light_carrier", item.trigger_idx,
                    "actual_action_core_expression", lo, item.trigger_idx - 1,
                    semantic_kind="unresolved", semantic_family="action_noun_carrier",
                    specificity="core_supplied_by_complement")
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
        if cue_token == "once":
            extra_slots["repeat_count"] = 1
        trigger_idx = next(
            (j for j in range(clause_start, cue_end + 1) if tokens[j] == "do"),
            cue_idx,
        )
        out.append(
            TriggerCandidate(
                trigger_idx=trigger_idx,
                canonical_verb=referenced.canonical_verb,
                extra_slots=extra_slots,
                trigger_span_start=clause_start,
                trigger_span_end=cue_end,
            )
        )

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


def _prune_contextual_trigger_candidates(
    tokens: Sequence[str],
    triggers: Sequence[TriggerCandidate],
    surface_tokens: Optional[Sequence[str]] = None,
    caption: Optional[str] = None,
    replacement_receipts=None,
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
        A new ordered candidate list. Attached instrument ``use`` predicates,
        redundant boxing/jumping-jack umbrella labels, and redundant
        participial angle-move descriptions are omitted. Inputs are not mutated.
    """
    if not triggers:
        return []

    kept: List[TriggerCandidate] = []
    for idx, item in enumerate(triggers):
        trig_idx = item.trigger_idx
        lemma = item.canonical_verb
        if lemma == "jab" and kept and kept[-1].canonical_verb == "move":
            previous = kept[-1]
            between = list(
                tokens[int(previous.trigger_span_end) + 1 : int(item.trigger_span_start)]
            )
            right = list(
                tokens[int(item.trigger_span_end) + 1 : int(item.trigger_span_end) + 2]
            )
            crosses_sentence = False
            if caption and surface_tokens is not None:
                matches = list(re.finditer(r"[A-Za-z0-9\-']+", caption))
                left_idx = int(previous.trigger_span_end)
                right_idx = int(item.trigger_span_start)
                if left_idx < len(matches) and right_idx < len(matches):
                    raw_between = caption[matches[left_idx].end() : matches[right_idx].start()]
                    crosses_sentence = bool(re.search(r"[.!?;]", raw_between))
            if (
                not crosses_sentence
                and
                "in" in between
                and any(token in {"a", "an"} for token in between)
                and right == ["motion"]
                and not any(token in EXPLICIT_RELATION_TOKENS for token in between)
            ):
                # The concrete manner replaces the generic move umbrella in
                # ``move ... in a jabbing motion``.
                kept.pop()
                if replacement_receipts is not None:
                    replacement_receipts[previous.trigger_idx] = {
                        "replacement": trig_idx,
                        "rule": "concrete_motion_replaces_generic",
                        "expression_start": next((j for j in range(trig_idx - 1,
                            int(previous.trigger_span_end), -1) if tokens[j] == "in"), None),
                    }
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


def _should_skip_trigger(
    tokens: Sequence[str],
    idx: int,
    lemma: str,
    surface_tokens: Optional[Sequence[str]] = None,
    posture_cores=None,
    preserve_continuation_complement=False,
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

    surface = (
        _normalize_surface_token(surface_tokens[idx])
        if surface_tokens is not None and idx < len(surface_tokens)
        else tokens[idx]
    )
    if (
        _is_determined_participle(tokens, idx, surface, expanded=posture_cores is not None)
        and lemma not in {"crouch", "kneel", "lie", "sit", "squat", "stand"} | set(posture_cores or ())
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
    if lemma in {"appear", "intend", "prepare", "proceed", "stop", "try"} and next_raw == "to":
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

    if not preserve_continuation_complement and lemma == "walk" and prev_content in {"continue", "continues", "continuing"}:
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


def _extract_slots(local_tokens: Sequence[str], extra_slots: Optional[Dict[str, Any]] = None, _trace=None) -> Dict[str, Any]:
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
    side_matches = [] if _trace is not None else None
    direction = None
    for i, tok in enumerate(local_tokens):
        if tok == "both":
            side_values.append("both")
            if _trace is not None:
                side_matches.append(_trace.recognize("side", tok, [i], "side_both"))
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
            if _trace is not None:
                side_matches.append(_trace.recognize("side", tok, [i], "side_anatomy", role="effector"))
            continue
        if prev_tok in {"to", "toward", "towards", "face", "facing", "turn"} or next_tok == "side":
            direction = tok
            if _trace is not None:
                _trace.recognize("direction", tok, [i], "direction_spatial")
            continue
        if prev_tok in {"at", "from", "near", "of", "on"} and next_tok not in BODY_PART_CANONICAL:
            continue
        side_values.append(tok)
        if _trace is not None:
            side_matches.append(_trace.recognize("side", tok, [i], "side_unqualified"))
    if side_values and not carrier_side_locked:
        slots["side"] = "both" if "both" in side_values or len(set(side_values)) > 1 else side_values[0]
        if _trace is not None:
            _trace.assign("side", slots["side"], side_matches, "side_aggregate")

    manners = [tok for tok in local_tokens if tok in MANNER_WORDS]
    if manners:
        slots["manner"] = manners
        if _trace is not None:
            matched = [_trace.recognize("manner", t, [i], "manner_word") for i, t in enumerate(local_tokens) if t in MANNER_WORDS]
            _trace.assign("manner", manners, matched, "manner_list")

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
        if _trace is not None:
            matched = [_trace.recognize("body_parts", BODY_PART_CANONICAL[t], [i], "body_part_normalization")
                       for i,t in enumerate(local_tokens) if t in BODY_PART_CANONICAL
                       and not (t in {"hand","hands"} and i+1<len(local_tokens) and local_tokens[i+1] in {"rail","rails"})]
            _trace.assign("body_parts", slots["body_parts"], matched, "body_part_deduplicate_sort")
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
            if _trace is not None: _trace.recognize("direction", direction, [i], "direction_forward")
        if tok in {"backward", "backwards", "back"}:
            direction = "backward"
            if _trace is not None: _trace.recognize("direction", direction, [i], "direction_backward")
        if tok in {"sideways", "sideway", "up", "down"}:
            direction = tok
            if _trace is not None: _trace.recognize("direction", direction, [i], "direction_literal")
        if tok == "front":
            direction = "front"
            if _trace is not None: _trace.recognize("direction", direction, [i], "direction_front")
        if tok == "clockwise" and not (i > 0 and local_tokens[i - 1] == "counter"):
            direction = "clockwise"
            if _trace is not None: _trace.recognize("direction", direction, [i], "direction_clockwise")
        if tok in {"counterclockwise", "counter-clockwise"}:
            direction = "counterclockwise"
            if _trace is not None: _trace.recognize("direction", direction, [i], "direction_counterclockwise")
        if tok == "counter" and i + 1 < len(local_tokens) and local_tokens[i + 1] == "clockwise":
            direction = "counterclockwise"
            if _trace is not None: _trace.recognize("direction", direction, [i,i+1], "direction_counter_clockwise")
    if direction is not None:
        slots["direction"] = direction
        if _trace is not None:
            matched = _trace.frame["recognitions"].get("direction", [])
            _trace.assign("direction", direction, matched[-1:], "direction_last_assignment")
    if any(tok in {"stair", "stairs", "upstairs", "downstairs"} for tok in local_tokens) or (
        any(tok in {"step", "steps"} for tok in local_tokens)
        and any(tok in {"down", "up"} for tok in local_tokens)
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
                        if _trace is not None:
                            match = _trace.recognize("target_side", slots["target_side"], [j-1], "target_side_anatomy", role="target")
                            _trace.assign("target_side", slots["target_side"], [match], "target_side_selected")
                    break
                if re.fullmatch(r"[a-z][a-z\-']*", tok):
                    target = tok
                    break
            slots["target_relation"] = rel_name
            if _trace is not None:
                match = _trace.recognize("target_relation", rel_name, list(range(i,i+plen)), "target_relation_pattern")
                _trace.assign("target_relation", rel_name, [match], "target_relation_selected")
            if target is not None:
                slots["target"] = target
                if _trace is not None:
                    match = _trace.recognize("target", target, [j], "target_word")
                    _trace.assign("target", target, [match], "target_selected")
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
        if _trace is not None and "effector" in slots:
            _trace.assign("effector", slots["effector"], [], "effector_from_body_parts", origin="derived",
                          depends_on=[{"field_path": "/slots/body_parts"}] +
                          ([{"field_path": "/slots/target"}] if "target" in slots else []))

    slots.update(_extract_repeat_slots(local_tokens, _trace=_trace))
    return slots




def _repeat_adverb(tokens: Sequence[str], start: int):
    """An existing repetition expression at exactly start; end is exclusive.

    Shared by the slot writer and bounded argument corridors. This does not
    certify event ownership, actor control, or comparative/scale semantics.
    """
    if not 0 <= start < len(tokens):
        return None
    tok = tokens[start]
    if tok in {"once", "twice", "thrice"}:
        return start + 1, NUMBER_WORD_TO_INT[tok], "count_adverb"
    unit = start + 1
    if unit < len(tokens) and tokens[unit] in {"additional", "distinct", "more", "separate"}:
        unit += 1
    if unit >= len(tokens) or tokens[unit] not in {"time", "times"}:
        return None
    value = int(tok) if tok.isdigit() and int(tok) >= 1 else NUMBER_WORD_TO_INT.get(tok)
    return (unit + 1, value, "count_times") if value is not None else None


def _extract_repeat_slots(local_tokens: Sequence[str], _trace=None, *, ground_steps=False,
                          nominal_count=None) -> Dict[str, Any]:
    """Shared count recognizer; callers supply only their owned token positions."""
    slots: Dict[str, Any] = {}
    if nominal_count is not None:
        start,end,value=nominal_count
        if not ((value is None or type(value) is int and value>0) and 0<=start<end<=len(local_tokens)):
            raise ValueError('invalid_nominal_count_receipt')
        if value is None:
            if _trace is not None:
                _trace.recognize('repeat_count',None,list(range(start,end)),
                    'role_bound_unmodeled_quantity_scope',role='unresolved')
            return slots
        other=[(i,_repeat_adverb(local_tokens,i)) for i in range(len(local_tokens))]
        other=[(i,r) for i,r in other if r is not None]
        if other:
            if _trace is not None:
                indices=sorted(set(range(start,end))|{j for i,r in other for j in range(i,r[0])})
                _trace.recognize('repeat_count',None,indices,'role_bound_ambiguous_repetition',role='unresolved')
            return slots  # Distinct repetition layers cannot share one scalar.
        slots['repeat_count']=value
        if _trace is not None:
            match=_trace.recognize('repeat_count',value,list(range(start,end)),
                                    'role_bound_repetition',role='repetition')
            _trace.assign('repeat_count',value,[match],'role_bound_projection')
        return slots
    for i in range(len(local_tokens)):
        found = _repeat_adverb(local_tokens, i)
        if found is None:
            continue
        end, value, rule = found
        slots["repeat_count"] = value
        if _trace is not None:
            match = _trace.recognize("repeat_count", value, list(range(i, end)), rule)
            _trace.assign("repeat_count", value, [match], rule)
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
                if _trace is not None and ground_steps:
                    match = _trace.recognize("repeat_count", slots["repeat_count"], list(range(i, unit_idx + 1)),
                                             "role_bound_repetition", role="repetition")
                    _trace.assign("repeat_count", slots["repeat_count"], [match], "role_bound_projection")
                break
            if count_token in NUMBER_WORD_TO_INT:
                slots["repeat_count"] = NUMBER_WORD_TO_INT[count_token]
                if _trace is not None and ground_steps:
                    match = _trace.recognize("repeat_count", slots["repeat_count"], list(range(i, unit_idx + 1)),
                                             "role_bound_repetition", role="repetition")
                    _trace.assign("repeat_count", slots["repeat_count"], [match], "role_bound_projection")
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


def extract_motion_events(
    record: ParsedTextLine,
    *,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
    event_profile: str = "legacy_v1",
    generic_body_motion: Optional[str] = None,
    _trace=None,
    _lexical_hints=None,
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

    from .extraction_roles import validate_generic_body_motion
    generic_body_motion = validate_generic_body_motion(generic_body_motion,event_profile)
    posture_concepts = None
    if event_profile != "legacy_v1":
        from .action_concepts import validate_profile, load_posture_concepts
        validate_profile(event_profile, open_vocab=open_vocab, allowed_verbs=allowed_verbs)
        posture_concepts = load_posture_concepts()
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
    lexical_hints=_lexical_hints
    if event_profile in {'role_bound_v1','slot_lean_v1','slot_lean_v2'}:
        from .lexical_forms import normalize
        held={form for spec in posture_concepts.values() for form in spec['held_forms']}
        if lexical_hints is None:
            _,lexical_hints,_=normalize(tokens,caption_surfaces,_IRREGULAR_VERB_FORMS,
                extra_bases=posture_concepts.keys(),excluded=SIDE_WORDS|set(BODY_PART_CANONICAL)|held)
    if posture_concepts is not None:
        from .action_concepts import normalize_posture_forms
        tokens = normalize_posture_forms(tokens, caption_surfaces, posture_concepts)
    source_posture_indices: Set[int] = set()
    role_bound = event_profile in {"role_bound_v1", "slot_lean_v1", "slot_lean_v2"}
    source_posture_receipts = {} if role_bound else None
    nominal_attribute_starts: Dict[int, int] = {}
    nominal_frame_receipts = {} if role_bound else None
    predicate_collector = getattr(_trace, "predicates", None)
    triggers = _detect_trigger_candidates(
        tokens,
        record.pos_tags,
        surface_tokens=caption_surfaces,
        allowed_verbs=allowed_verbs,
        open_vocab=open_vocab,
        caption=record.caption,
        source_posture_indices=source_posture_indices,
        nominal_attribute_starts=nominal_attribute_starts,
        predicate_collector=predicate_collector,
        posture_cores=posture_concepts,
        source_posture_receipts=source_posture_receipts,
        lexical_hints=lexical_hints,
        nominal_frame_receipts=nominal_frame_receipts,
    )
    if not role_bound:
        triggers = _add_static_configuration_candidates(
            tokens, triggers, open_vocab=open_vocab,
        )
    if not role_bound:
        triggers = _add_anaphoric_repeat_candidates(tokens, triggers)
    macro_cores = {}
    if event_profile in {"macro_core_v1", "role_bound_v1", "slot_lean_v1", "slot_lean_v2"}:
        from .action_concepts import prepare_macro_cores
        triggers, macro_cores = prepare_macro_cores(
            triggers, tokens, caption_surfaces, record.caption, manner_words=MANNER_WORDS,
            body_subject=_body_subject_slots, lemma=_open_vocab_verb_lemma, concepts=posture_concepts,
            static_words=frozenset({"still", "motionless", "stationary"}) if role_bound else frozenset({"still", "motionless"}))
    role_plan = None
    if role_bound:
        import sys
        from .extraction_roles import RolePlan
        role_plan = RolePlan(tokens, caption_surfaces, record.caption, triggers, posture_concepts,
                             macro_cores, source_posture_receipts, nominal_attribute_starts,
                             sys.modules[__name__],generic_body_motion,
                             manner_expressions=event_profile == "slot_lean_v2",nominal_frames=nominal_frame_receipts)
        triggers, macro_cores = role_plan.candidates, role_plan.projections
    if predicate_collector is not None:
        predicate_collector.observe(triggers, tokens, caption_surfaces, record.caption,
                                   BODY_PART_CANONICAL, MANNER_WORDS, word_matches=caption_word_matches,
                                   surface_normalizer=_normalize_surface_token)
    replacement_receipts = {} if role_bound else None
    triggers = _prune_contextual_trigger_candidates(
        tokens,
        triggers,
        surface_tokens=caption_surfaces,
        caption=record.caption,
        replacement_receipts=replacement_receipts,
    )
    if role_plan is not None:
        retained = {c.trigger_idx for c in triggers}
        triggers = _add_anaphoric_repeat_candidates(tokens, triggers)
        for c in triggers:
            if c.trigger_idx not in retained:
                source = next((s for s in reversed(triggers) if s.trigger_idx < c.trigger_idx
                               and s.canonical_verb == c.canonical_verb), None)
                if source is not None and source.trigger_idx in macro_cores:
                    macro_cores[c.trigger_idx] = macro_cores[source.trigger_idx]
        role_plan.finalize(triggers, replacement_receipts)
        triggers = role_plan.candidates
    if predicate_collector is not None:
        predicate_collector.finish_candidates(triggers)
    if not triggers:
        return []

    retained_anchors = {item.trigger_idx for item in triggers}
    nominal_attribute_starts = {head: start for head, start in nominal_attribute_starts.items()
                               if head in retained_anchors and start not in retained_anchors}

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
        if trig_ord + 1 < len(triggers):
            next_trigger_idx = min(next_trigger_idx, nominal_attribute_starts.get(
                triggers[trig_ord + 1].trigger_idx, next_trigger_idx))
            if role_plan is not None:
                next_trigger_idx = min(next_trigger_idx, role_plan.prefix_starts.get(
                    triggers[trig_ord + 1].trigger_idx, next_trigger_idx))
        start = _find_left_start(tokens, trig_idx, prev_trigger_idx=max(prev_trigger_idx, prev_end))
        start = min(start, int(trig.trigger_span_start))
        if role_plan is not None:
            start = min(start, role_plan.prefix_starts.get(trig_idx,start))
        attribute_start = nominal_attribute_starts.get(trig_idx)
        if attribute_start is not None:
            start = min(start, attribute_start)
        end = _find_right_end(tokens, trig_idx, next_trigger_idx)
        end = _find_conservative_right_end(tokens, start, end, int(trig.trigger_span_end))
        if role_plan is not None:
            for fact in role_plan.facts[trig_idx]:
                start = min(start, min(fact.indices))
                end = max(end, max(fact.indices))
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
        if role_plan is not None and role_plan.manner_expressions:
            from .manner_expressions import protect_nominal_sources
            start,end = protect_nominal_sources(role_plan,trig_idx,start,end,next_trigger_idx)
        local_tokens, local_start, local_end = _trim_span_with_bounds(tokens, start, end)
        protected_start = int(trig.trigger_span_start)
        if attribute_start is not None:
            protected_start = min(protected_start, attribute_start)
        protected_end = int(trig.trigger_span_end)
        if local_tokens and (local_start > protected_start or local_end < protected_end):
            local_start = min(local_start, protected_start)
            local_end = max(local_end, protected_end)
            local_tokens = list(tokens[local_start : local_end + 1])
        if not local_tokens:
            local_tokens = [canonical_verb]
            local_start = trig_idx
            local_end = trig_idx
        trig_local_start = max(0, int(trig.trigger_span_start) - int(local_start))
        trig_local_end = max(trig_local_start, int(trig.trigger_span_end) - int(local_start))
        trig_local_end = min(trig_local_end, len(local_tokens) - 1)
        modifier_tokens = list(local_tokens)
        if role_plan is not None:
            components = role_plan.components[trig_idx]
            modifier_tokens = [t for j, t in enumerate(local_tokens) if local_start + j not in components]
        else:
            del modifier_tokens[trig_local_start : trig_local_end + 1]
        modifier_tokens = _trim_span(modifier_tokens)
        if (role_plan is None and attribute_start is not None
                and int(trig.trigger_span_start) < attribute_start <= int(trig.trigger_span_end)):
            # Light-verb spans may include the nominal attribute; its semantic
            # modifier evidence must survive deleting the carrier/core span.
            modifier_tokens.insert(0, tokens[attribute_start])
        relation_to_prev = None
        if role_plan is not None:
            if events:
                gap = tokens[prev_trigger_idx + 1:trig_idx]
                relation_to_prev = _relation_from_gap(gap)
                if trig_idx in role_plan.adjunct_motion_anchors:
                    relation_to_prev = "parallel"
                prior_core = macro_cores.get(events[-1].trigger_idx, events[-1].verb)
                if relation_to_prev is None:
                    if "with" in gap and extra_slots.get("body_part_subject"):
                        relation_to_prev = "parallel"
                    elif prior_core.endswith("_still") and "and" not in gap:
                        relation_to_prev = "parallel"
                    elif "and" in gap and (prior_core.endswith(("_up", "_down")) or
                            macro_cores.get(trig_idx, canonical_verb).endswith(("_up", "_down")) or
                            events[-1].verb in {"grab", "pick", "pick_up"} and
                            canonical_verb in {"drop", "place", "put", "set"}):
                        relation_to_prev = "seq"
                explicit_pair = role_plan.explicit_pair_relation(prev_trigger_idx, trig_idx)
                if explicit_pair is not None:
                    relation_to_prev = explicit_pair['relation']
        else:
            if events:
                gap = tokens[prev_trigger_idx + 1 : trig_idx]
                relation_to_prev = _relation_from_gap(gap)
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
                    and events[-1].relation_to_prev == "parallel"
                    and "and" in gap
                ):
                    # ``with arms bent and forearms pointed`` shares one enclosing
                    # reduced-clause overlap scope.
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
        if _trace is not None:
            _trace.begin(local_start, extra_slots)
        if role_plan is not None:
            if _trace is not None:
                _trace.frame["core_token_indices"] = role_plan.components.get(trig_idx, (trig_idx,))
            slots = role_plan.project(trig, local_tokens, local_start, local_end, _trace)
            role_plan.inherit(trig, local_tokens, slots, events, _trace)
            parts_hint = role_plan.parts_hint(trig, slots, _trace)
            base_parts = list(parts_hint) if _trace is not None else None
        else:
            slots = _extract_slots(local_tokens, extra_slots=extra_slots, _trace=_trace)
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
                        if _trace is not None:
                            _trace.post(key, slots[key], "bare_participle_inheritance", len(events)-1)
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
                        if _trace is not None: _trace.delete("side")
                    else:
                        slots["side"] = effector_side
                        if _trace is not None: _trace.post("side", slots["side"], "contact_effector_reassignment")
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
                                if _trace is not None: _trace.post("target_side", reference_side, "comparison_target_side")
                            slots.pop("side", None)
                            if _trace is not None: _trace.delete("side")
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
                                if _trace is not None: _trace.post("side", slots["side"], "object_pronoun_nearby_side")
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
                        if _trace is not None: _trace.post("side", nearby_side, "nearby_side_outside_local")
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
                            if _trace is not None:
                                _trace.post("side", slots["side"], "same_action_side_inheritance",
                                            events.index(same_action), "/parts_hint")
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
            # A proven source-posture span makes this a whole-person transition.
            # Newly attached support anatomy augments, rather than erases, its prior.
            # Keep this evidence internal: no public slot/schema or global limb-rise
            # behavior changes are needed for source-span integration.
            whole_person_transition = canonical_verb in {"rise", "get_up", "sit", "stand_up"} and any(
                local_start <= idx <= local_end for idx in source_posture_indices
            )
            parts_hint = _parts_hint_from_event(canonical_verb, slots)
            base_parts = list(parts_hint) if _trace is not None else None
            if whole_person_transition:
                parts_hint = list(dict.fromkeys(_canonical_parts_from_verb(canonical_verb) + parts_hint))
            if events and extra_slots.get("anaphoric_repeat"):
                source_event = next(
                    (event for event in reversed(events) if event.verb == canonical_verb),
                    events[-1],
                )
                parts_hint = list(source_event.parts_hint)
                if _trace is not None: _trace.parts("inherited", events.index(source_event))
                if any(tok in {"left", "right"} for tok in local_tokens) and any(
                    part in {"lhand", "rhand"} for part in parts_hint
                ):
                    requested = "lhand" if "left" in local_tokens else "rhand"
                    parts_hint = [
                        part for part in parts_hint if part not in {"lhand", "rhand"}
                    ] + [requested]
                elif "other" in local_tokens:
                    if parts_hint == ["lhand"]:
                        parts_hint = ["rhand"]
                    elif parts_hint == ["rhand"]:
                        parts_hint = ["lhand"]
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
                    if _trace is not None: _trace.parts("inherited", events.index(source_event))
            elif events and not slots.get("body_parts") and events[-1].verb == canonical_verb:
                parts_hint = list(events[-1].parts_hint)
                if _trace is not None: _trace.parts("inherited", len(events)-1)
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
                    if _trace is not None: _trace.parts("receiver_inheritance", len(events)-1)
                    receiver_part = "lhand" if receiver_side == "left" else "rhand"
                    parts_hint = [
                        part for part in parts_hint if part not in {"lhand", "rhand"}
                    ] + [receiver_part]
                elif len(current_hands) == 2 and len(prior_hands) == 1:
                    parts_hint = [
                        part for part in parts_hint if part not in {"lhand", "rhand"}
                    ] + prior_hands
                    slots["side"] = "left" if prior_hands[0] == "lhand" else "right"
                    if _trace is not None:
                        _trace.post("side", slots["side"], "side_from_prior_parts", len(events)-1, "/parts_hint")
                        _trace.parts("inherited", len(events)-1)
                elif "one" in local_tokens and set(events[-1].parts_hint) == {"lower"}:
                    parts_hint = ["lower"]
                    if _trace is not None: _trace.parts("inherited", len(events)-1)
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
                    if _trace is not None: _trace.parts("inherited", len(events)-1)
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
                    if _trace is not None: _trace.parts("inherited", len(events)-1)
        if _trace is not None:
            _trace.complete(slots, parts_hint, base_parts)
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
            )
        )
        prev_trigger_idx = trig_idx
        prev_end = end
    # Concept selection happened before pruning/layout. Serialize it only after
    # the common lexical part/slot inference, not through an attached unit graph.
    for event in events:
        if event.trigger_idx in macro_cores:
            event.verb = macro_cores[event.trigger_idx]
    if event_profile in {"slot_lean_v1", "slot_lean_v2"}:
        from .compact_slots import project_events
        project_events(events, role_plan, _trace, profile=event_profile)
    return events


def parse_motion_text_events(
    raw_line: str,
    *,
    file_id: Optional[str] = None,
    line_idx: Optional[int] = None,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
    use_caption_nlp: bool = False,
    event_profile: str = "legacy_v1",
    generic_body_motion: Optional[str] = None,
    _trace=None,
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

    Returns:
        ``(record, events)`` where ``record`` preserves text/token metadata and
        ``events`` is ordered by trigger token index. No motion-frame conversion is
        performed.
    """

    from .extraction_roles import validate_generic_body_motion
    generic_body_motion = validate_generic_body_motion(generic_body_motion,event_profile)
    if event_profile != "legacy_v1":
        from .action_concepts import validate_profile
        validate_profile(event_profile, open_vocab=open_vocab, allowed_verbs=allowed_verbs,
                         use_caption_nlp=use_caption_nlp)
    # Plain and traced profiles must use identical actual-backend evidence.
    lexical_profile=event_profile in {'role_bound_v1','slot_lean_v1','slot_lean_v2'}
    nlp_trace=_trace
    hints=None
    if lexical_profile and nlp_trace is None:
        from types import SimpleNamespace
        nlp_trace=SimpleNamespace(actual_nlp={})
    record = parse_text_line(
        raw_line,
        file_id=file_id,
        line_idx=line_idx,
        use_caption_nlp=use_caption_nlp,
        _trace=nlp_trace,
    )
    if lexical_profile:
        from .lexical_forms import normalize,POLICY
        from .action_concepts import load_posture_concepts
        concepts=load_posture_concepts()
        surfaces=[_normalize_surface_token(m.group()) for m in re.finditer(r'[A-Za-z0-9\-\x27]+',record.caption)]
        actual=nlp_trace.actual_nlp
        trusted=({i for i,(raw,token) in enumerate(zip(surfaces,record.lemma_tokens))
            if i not in actual.get('wordnet_token_failures',[]) and token!=_heuristic_verb_lemma(raw)}
            if actual.get('lemmatizer')=='wordnet' else set())
        held={form for spec in concepts.values() for form in spec['held_forms']}
        _,hints,receipts=normalize(record.lemma_tokens,surfaces,_IRREGULAR_VERB_FORMS,
            extra_bases=concepts.keys(),excluded=SIDE_WORDS|set(BODY_PART_CANONICAL)|held,
            trusted_indices=trusted)
        # Lexical identity informs action candidates, never rewrites the shared
        # stream: "to beginning" must stay a noun phrase, not become "to begin".
        actual.update(lexical_policy=POLICY,lexical_normalizations=receipts)
    if event_profile in {"macro_core_v1", "role_bound_v1", "slot_lean_v1", "slot_lean_v2"}:
        from .action_concepts import load_posture_concepts, normalize_posture_forms
        surfaces = [_normalize_surface_token(m.group()) for m in
                    re.finditer(r"[A-Za-z0-9\-']+", record.caption)]
        if len(surfaces) != len(record.lemma_tokens):
            raise ValueError("macro_core_unaligned_tokens")
        record = replace(record, lemma_tokens=normalize_posture_forms(
            record.lemma_tokens, surfaces, load_posture_concepts()))
    events = extract_motion_events(record, allowed_verbs=allowed_verbs, open_vocab=open_vocab,
                                  event_profile=event_profile,generic_body_motion=generic_body_motion,
                                  _trace=_trace,_lexical_hints=hints)
    return record, events


def iter_text_lines(
    lines: Iterable[str],
    *,
    file_id: Optional[str] = None,
    allowed_verbs: Optional[Iterable[str]] = None,
    open_vocab: bool = False,
    use_caption_nlp: bool = False,
    event_profile: str = "legacy_v1",
    generic_body_motion: Optional[str] = None,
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
            event_profile=event_profile,
            generic_body_motion=generic_body_motion,
        )
