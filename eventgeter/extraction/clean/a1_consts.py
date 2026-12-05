"""Constants and the clip-extension function shared with the event evaluator, copied from their sources and checked
item by item: MIX / WORDS / OPP come from the event-evaluator negative census, fit from the event clip builder
(source verbatim)."""
import re

MIX = re.compile('back and forth|forth and back|forward and back|backward and forward|left and right|right and left|side to side|up and down|down and up|to and fro|back-and-forth', re.IGNORECASE)
WORDS = {'forward': '\\bforwards?\\b', 'backward': '\\b(backwards?|back)\\b', 'left': '\\bleft\\b', 'right': '\\bright\\b', 'up': '\\b(up|upwards?|upward)\\b', 'down': '\\b(down|downwards?)\\b', 'clockwise': '\\bclockwise\\b', 'counterclockwise': '\\b(counter-?clockwise|anti-?clockwise)\\b'}
OPP = {'forward': 'backward', 'backward': 'forward', 'left': 'right', 'right': 'left', 'up': 'down', 'down': 'up', 'clockwise': 'counterclockwise', 'counterclockwise': 'clockwise'}
MIN, Q = 40, 4


def fit(s, e, T, lo=MIN, q=Q, trim=False):
    """Identical to the original clip builder's fit (with `trim=False`).

    `trim=True` adds one fallback: when the window is close to the whole sequence and extending it to a multiple of 4
    would exceed T, the largest multiple of 4 <= T is taken and centred, i.e. at most 3 frames are trimmed from the two
    ends instead of discarding the clip. (The earlier clip set lost only 15 clips this way; whole-sequence events of
    the new dataset make it 1,279, so a fallback is worth it.)
    """
    want = max(lo, ((e - s + 1) + q - 1) // q * q)
    if want > T and trim:
        want2 = (T // q) * q
        if want2 >= lo:
            mid = (s + e) / 2
            s2 = int(round(mid - want2 / 2))
            s2 = max(0, min(s2, T - want2))
            return (s2, s2 + want2 - 1)
        return None
    if want > T:
        return None
    need = want - (e - s + 1)
    if need <= 0:
        return (s, e)
    l = need // 2; r = need - l
    s2, e2 = s - l, e + r
    if s2 < 0:
        e2 += -s2; s2 = 0
    if e2 > T - 1:
        s2 -= (e2 - (T - 1)); e2 = T - 1
    s2 = max(0, s2)
    return (s2, e2) if (e2 - s2 + 1) == want else None
