#!/usr/bin/env python3
"""Scope of the `direction` slot, classified per verb in advance (lexical prior knowledge, not word-order heuristics).

The value of a `direction` slot can describe three different things, each needing a different rule:
  * `WHOLE`  -- whole body: root displacement or body heading. Rule = the displacement / turning branches of
               `direction_rule` (validated). Contains only locomotion verbs (WHOLE_LOCO) and heading verbs
               (WHOLE_ORIENT), so that the definition stays uniform.
  * `POSTURE`-- posture: the direction is where the torso leans or the weight sinks (lean / bend / sit ...); the root
               neither translates nor turns, so it is not "root displacement or body heading" and the whole-body
               rule cannot measure it. Never evaluable.
  * `LIMB`   -- limb: displacement of an end effector (wrist / ankle / knee) relative to the body (limb branch).
  * `GAZE`   -- head / gaze heading (look / glance / stare / watch / scan). Neither rule applies. Never evaluable.
  * `AMBIG`  -- both readings are common for the same verb; attachment must be decided per event (parser
               provenance). Not evaluable until then.
  * Verbs not listed -> `UNKNOWN`, never evaluable (no guessing).

v2.3 (2026-10-15): 64 previously unknown verbs and the new macro verbs from the updated parser export were assigned.
The classification follows the lexical semantics of each verb (what the direction word modifies), not data
statistics, so it does not change with the dataset version. Every group states its reason; borderline verbs carry
a comment explaining why they are AMBIG rather than forced into a class.

LIMB directions are suspended from checking and evaluation (`LIMB_DIRECTION_SUSPENDED`): the direction slots of
these verbs currently contain many parser artefacts (the particle in pick_up:up 1,085 times, the locative phrase
`in front of` 520, the word form `back` 346, ...), so the slot itself is unreliable. Until the parser is fixed:
  * `route()` returns `'none'` for LIMB (neither the limb rule nor cleaning);
  * every evaluation that organises test units by direction (recorded opposite-attribute pairs, qualification
    tables, counterfactual evaluation) must pass `assert_direction_eval_scope()`, which raises if any non-WHOLE
    verb is present.

This module only answers "which rule applies to this direction". It does not fix parser slot-attachment errors
(P9): when the slot of a whole-body verb is taken by a limb phrase (`walk forward with arms down` -> slot = down),
the verb class says WHOLE while the value comes from a limb, which needs a separate mask: see `is_masked_p9()`.
"""
from __future__ import annotations

import re
from typing import Literal

Scope = Literal['WHOLE', 'POSTURE', 'LIMB', 'GAZE', 'AMBIG', 'UNKNOWN']

# LIMB direction slots are unreliable (parser issues): suspended from checking and evaluation. Set back to False
# and re-evaluate once the parser is fixed.
LIMB_DIRECTION_SUSPENDED = True

# ---------------------------------------------------------------- WHOLE (direction = root displacement or body heading)
#   (a) locomotion: direction = where the root goes;
#   (b) heading: direction = which way the body turns.
# v2.2: the former group (c) "whole-body posture" was moved out of WHOLE -- its direction is a torso lean / weight
#   shift, not root displacement or heading, which made WHOLE non-uniform (measured: 113 horizontal posture
#   directions in the evaluation pool, 0.628 of them indeterminate on recorded motion).
#   For stumble / trip / fall the direction is where the body actually goes (the root does move) -> locomotion.
WHOLE_LOCO = {
    'walk', 'step', 'run', 'jog', 'pace', 'march', 'stride', 'strut', 'sprint', 'stroll', 'creep', 'sneak',
    'crawl', 'skip', 'hop', 'leap', 'jump', 'slide', 'shuffle', 'dart', 'rush', 'wander', 'veer', 'zag',
    'swim', 'waltz', 'dance', 'come', 'go', 'climb', 'descend', 'drift', 'reverse', 'dodge', 'paddle',
    'stumble', 'trip', 'fall',      # v2.2, moved from posture: the direction is where the body goes
    # v2.3: all are ways of moving; the root really is displaced
    'lunge', 'sidestep', 'side-step', 'stagger', 'limp', 'cartwheel', 'strafe', 'saunter', 'hurry', 'proceed',
    'spring', 'trot', 'tiptoe', 'waddle', 'moonwalk', 'dash', 'skate', 'shimmy', 'dribble', 'lumber', 'arc',
}
WHOLE_ORIENT = {'turn', 'pivot', 'spin', 'swivel', 'face', 'twist', 'circle', 'curve',
                'twirl'}   # v2.3: turning in place, same class as spin
WHOLE = WHOLE_LOCO | WHOLE_ORIENT

# ---------------------------------------------------------------- POSTURE (not WHOLE, not evaluable)
# Direction = where the torso leans / the weight sinks (the root neither translates nor turns); the whole-body rule
# cannot measure it.
POSTURE = {
    'sit', 'stand_up', 'stand', 'squat', 'crouch', 'kneel', 'duck', 'lay', 'lie', 'rise', 'bend', 'lean',
    'bow', 'tilt', 'arch', 'dip', 'rock', 'sway', 'bob', 'balance', 'brace', 'recover', 'relax', 'rest',
    'stay', 'stop', 'pose', 'land', 'struggle', 'flip', 'roll_body',
    'bounce',   # `bounce up and down` = whole-body bouncing
    'tip',      # `tip forward / tip over` = whole-body forward lean / tipping over
    # v2.3: macro verbs of the updated parser (postures and posture changes, same class as sit/squat/kneel/crouch/stand)
    'stand_still', 'sit_down', 'squat_down', 'kneel_down', 'crouch_down', 'sit_still', 'crouch_still', 'maintain_pose',
    # v2.3: get down / get back up = posture change; straighten up / hunch / slouch / stoop = torso; wobble ~ sway
    'get', 'get_up', 'straighten', 'hunch', 'slouch', 'stoop', 'wobble',
}

# ---------------------------------------------------------------- scope of vertical directions
# Vertical (up/down) is evaluated only for locomotion with a height change: up/down of walk/step/climb/run ...
# (stairs, climbing). Not evaluated when the verb itself carries the vertical meaning:
#   * jumps jump/hop/leap/skip -- a jump always goes up then down, so the up of `jump up` belongs to the verb;
#     measured: 0.703 of 145 jump:up events are jumps in place (median peak 0.31 m, net -0.02 m), and only 10 of
#     2,010 jump/hop/leap events in the whole dataset mention a landing place (a step, a box, ...);
#   * postures (POSTURE, not WHOLE since v2.2) -- sit means down and stand up means up, and windows often contain
#     both sitting down and getting up; an extremum test would work but adds nothing for these verbs;
#   * descend / fall -- the meaning is fixed to down (fall is locomotion since v2.2, its vertical stays unevaluated);
#   * heading verbs -- up/down is unrelated to turning.
JUMP_LIKE = {'jump', 'hop', 'leap', 'skip', 'spring'}   # v2.3 adds spring (`springs forward` = leaps)
VERTICAL_EVAL_VERBS = WHOLE_LOCO - JUMP_LIKE - {'descend', 'fall', 'cartwheel'}   # v2.3: a cartwheel's up/down is intrinsic
VERTICAL_VALUES = ('up', 'down')

# ---------------------------------------------------------------- LIMB
# Reason: the direction modifies the motion of an end effector (hand / arm / leg / foot) relative to the body; the
# root may not move at all.
LIMB = {
    # raise / lower / extend (vertical and horizontal)
    'raise', 'lift', 'lower', 'extend', 'reach', 'drop', 'hold', 'carry', 'cradle', 'prop', 'spread', 'curl',
    # pick and place (the hand picks something up / puts it down)
    'pick_up', 'pick', 'put', 'place', 'pour', 'scoop', 'collect', 'open', 'tie', 'press',
    # swings and strikes
    'swing', 'wave', 'punch', 'jab', 'strike', 'hit', 'slap', 'swat', 'swipe', 'sweep', 'thrust', 'chop',
    'kick', 'stomp', 'knock', 'pound', 'slam', 'bat', 'block', 'attack', 'fight', 'karate', 'flap', 'flex',
    # throwing and catching
    'throw', 'toss', 'pitch', 'catch', 'launch', 'propel',
    # grasping and contact
    'grab', 'clutch', 'touch', 'tap', 'poke', 'pet', 'stroke', 'rub', 'scrub', 'brush', 'wash', 'wipe',
    'clean', 'stir', 'write', 'draw', 'strum', 'cut', 'jerk', 'wiggle', 'shake', 'cross', 'point',
    'gesture', 'show', 'bring', 'help', 'build', 'use', 'scan_hand',
    'hang',     # `arms hang down` = the arms hang down
    'clap',     # two-handed action
    # v2.3: the direction modifies a hand / foot or a held object (`return hand down`, `sets item to the left`, `lets it down`)
    'return', 'set', 'let', 'drink', 'release', 'stamp', 'scratch', 'stick', 'check',
}

# ---------------------------------------------------------------- GAZE
# Reason: the direction is a head / gaze heading -- neither root displacement nor end-effector displacement, so
# neither rule applies.
GAZE = {'look', 'glance', 'stare', 'watch', 'scan', 'face_gaze',
        'nod'}   # v2.3: `nod his head forward` = head motion

# ---------------------------------------------------------------- AMBIG
# Reason: both readings are common for the same verb, so attachment must be decided per event. A forced split would
# err systematically, so these are never evaluable.
AMBIG = {
    'move',      # `move forward` (whole body) vs `move his right arm forward` (limb): tens to hundreds of each in the data
    'push',      # `push forward` (whole body / pushing an object) vs `push their hands forward`
    'pull',      # `pull backward` (whole body) vs `pull the arm back`
    'stretch',   # `stretch upward` (whole-body stretch) vs `stretch their arm forward`
    'roll',      # `roll forward` (whole-body roll) vs `roll their arms forward`
    'take',      # `take a step backward` (whole body) vs `take it up` (hand)
    'pass',      # `pass to the left` (moving the body / handing over an object)
    'change', 'switch', 'exercise', 'swing_body',
    'drag',     # `drag backward` (dragging backwards) vs `drag their hand down`
    # v2.3: rotate (whole body vs upper body / arm), shift (side step vs weight shift), continue (the direction
    #       belongs to an omitted action), box (punch vs footwork), shove (as push), work (undetermined), pop
    #       (whole-body pop vs a foot popping up)
    'rotate', 'shift', 'continue', 'box', 'shove', 'work', 'pop',
}
# v2.3: the direction word is really the verb's particle and does not express a direction (`backs up` means moving
#       backwards while the slot says up), so these are deliberately left UNKNOWN.
#       Used only for documentation and assertions; scope_of does not read it.
PARTICLE_ONLY = {'back', 'warm', 'slow', 'loosen', 'limber'}
_ALL_SCOPED = (WHOLE_LOCO, WHOLE_ORIENT, POSTURE, LIMB, GAZE, AMBIG)
assert not any(a & b for i, a in enumerate(_ALL_SCOPED) for b in _ALL_SCOPED[i + 1:]), 'the verb lists of the scopes must be disjoint'
assert not PARTICLE_ONLY & set().union(*_ALL_SCOPED), 'PARTICLE_ONLY verbs must not appear in any scope'

_LIMB_WORD = re.compile(
    r'\b(hand|hands|arm|arms|elbow|elbows|forearm|forearms|shoulder|shoulders|wrist|wrists|'
    r'leg|legs|foot|feet|knee|knees|ankle|ankles|finger|fingers|palm|palms)\b', re.I)
_DIR_PAT = {'forward': r'forwards?', 'backward': r'backwards?|back', 'left': r'left', 'right': r'right',
            'up': r'up|upwards?|upward', 'down': r'down|downwards?'}


def scope_of(verb: str) -> Scope:
    """Verb -> scope of its direction slot. Unlisted verbs are UNKNOWN (no guessing)."""
    v = (verb or '').lower()
    if v in WHOLE:
        return 'WHOLE'
    if v in POSTURE:
        return 'POSTURE'
    if v in LIMB:
        return 'LIMB'
    if v in GAZE:
        return 'GAZE'
    if v in AMBIG:
        return 'AMBIG'
    return 'UNKNOWN'


def is_masked_p9(verb: str, value: str, text: str) -> bool:
    """Temporary mask for parser slot-attachment errors (P9): a whole-body verb whose slot word directly follows a
    limb word (`walk forward with arms down` -> slot = down taken from `arms down`) is untrusted and marked
    not evaluable.

    Measured size (all three splits of the clip set, one convention): 129 of 15,815 whole-body verbs with a
    direction value (0.0082) are hit, 16 of them with hard evidence (the verb's own front/back direction word is
    still in the text but not in the slot; walk 14 / bend 1 / stand 1).
    This is a parser problem: it is masked here and should be fixed at the source.
    This is an approximation based on word adjacency. If the parser exposed the source span of the direction,
    checking whether that span lies inside a limb phrase would be more precise.
    """
    if scope_of(verb) != 'WHOLE' or value not in _DIR_PAT:
        return False
    toks = (text or '').lower().replace(',', ' ').split()
    dm = [k for k, w in enumerate(toks) if re.fullmatch(_DIR_PAT[value], w.strip('.'))]
    lm = [k for k, w in enumerate(toks) if _LIMB_WORD.fullmatch(w.strip('.'))]
    return bool(dm and lm and any(0 < dm[0] - k <= 2 for k in lm))


def route(verb: str, value: str, text: str = '') -> tuple[str, str]:
    """Return (which rule to use, reason). `'none'` means not evaluable."""
    sc = scope_of(verb)
    if sc == 'WHOLE':
        if is_masked_p9(verb, value, text):
            return 'none', 'P9 mask: whole-body verb but the slot value comes from a limb phrase (parser slot-attachment error)'
        if value in VERTICAL_VALUES and (verb or '').lower() not in VERTICAL_EVAL_VERBS:
            return 'none', 'vertical not checked: the verb itself implies up/down (jumps, postures, descend) or is unrelated to vertical motion'
        return 'whole', 'whole-body direction verb'
    if sc == 'LIMB':
        if LIMB_DIRECTION_SUSPENDED:
            return 'none', 'limb direction suspended: direction slots of limb verbs are unreliable (parser issues); not checked or evaluated'
        return 'limb', 'limb direction verb'
    if sc == 'POSTURE':
        return 'none', 'posture verb: the direction is a torso lean or weight shift, not root displacement or body heading'
    if sc == 'GAZE':
        return 'none', 'head or gaze direction: neither rule applies'
    if sc == 'AMBIG':
        return 'none', 'ambiguous verb: whole-body and limb readings are both common; needs parser attachment information'
    return 'none', f'verb not classified ({verb})'


class DirectionScopeError(ValueError):
    """An evaluation unit contains a verb whose direction may not be evaluated."""


def direction_eval_allowed(verb: str, value: str | None = None) -> bool:
    """Whether a direction may enter evaluation.
    * Only WHOLE verbs: LIMB is suspended (`LIMB_DIRECTION_SUSPENDED`); AMBIG / GAZE / UNKNOWN are never evaluable
      (AMBIG cannot tell whole body from limb, i.e. it may be LIMB).
    * For up/down values the verb must also be in `VERTICAL_EVAL_VERBS`. `value=None` checks the verb level only."""
    sc = scope_of(verb)
    ok = sc == 'WHOLE' or (sc == 'LIMB' and not LIMB_DIRECTION_SUSPENDED)
    if ok and value in VERTICAL_VALUES and sc == 'WHOLE':
        ok = (verb or '').lower() in VERTICAL_EVAL_VERBS
    return ok


def assert_direction_eval_scope(units) -> None:
    """Hard gate on the evaluation side: every test unit organised by direction must be `direction_eval_allowed`.
    Elements of `units` are verb strings or `(verb, value)` pairs (value may be an 'a|b' pair, each checked).
    Disallowed units raise with the full list -- nothing is filtered silently; filtering is the caller's job."""
    bad = set()
    for u in units:
        if isinstance(u, str):
            if not direction_eval_allowed(u):
                bad.add(u)
            continue
        verb, value = u
        vals = [None] if value in (None, '*') else str(value).split('|')
        for v in vals:
            if not direction_eval_allowed(verb, v):
                bad.add(f'{verb}:{v}' if v else verb)
    if bad:
        raise DirectionScopeError(
            f'direction evaluation units contain disallowed units {sorted(bad)}: LIMB directions are suspended, '
            f'POSTURE/AMBIG/GAZE/UNKNOWN are not evaluable, and vertical is evaluated only for locomotion with a height change (VERTICAL_EVAL_VERBS). Filter with direction_eval_allowed first.')
