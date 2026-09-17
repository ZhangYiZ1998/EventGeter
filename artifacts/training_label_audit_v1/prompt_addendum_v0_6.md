# Training-label audit prompt addendum v0.6

Read the base prompt and addenda v0.4 and v0.5 first.  This file narrows three
v0.5 boundaries found by a fresh blind calibration replay.  It is the newest
authority when the addenda overlap.

1. **A lexicalized configuration beats an inferred posture lemma.**  If the
   configuration contains an action-bearing participle, use its surface lemma:
   `arms slightly outstretched` -> `outstretch`, not `hold`.  Infer a flagged
   lemma only when no such predicate is present.  For a bare limb-direction
   configuration, use `extend` for `arm(s) out` and `hold` for `arm in the air`
   or `hand(s) at the side(s)`, adding `ambiguous_lemma` because the wording is
   verbless.
2. **Visible behavior is still required under `as if`/`try`.**  Do not emit an
   embedded goal such as `keep balance` merely because a realized gait is
   described `as if trying to keep balance`.  Omit the goal and add top-level
   `ambiguous_eventhood` unless independent wording presents it as observable.
3. **Distinguish a light-carrier assertion from a manner modifier.**
   `leading both hands ... making a scratching motion` independently asserts
   `scratch`; emit it even though the preceding action is realized.  By
   contrast, `swings the arm in a punching motion` uses the motion phrase only
   as manner and does not add `punch`.
4. **A terminal configuration is not automatically concurrent with stopping.**
   In `stops with hands at the sides`, the resulting configuration may be a
   separate flagged posture event, but its relation to `stop` remains null with
   `ambiguous_relation` unless an explicit cue establishes overlap or order.

Do not broaden ordinary `with`, `and`, commas, posture inference, or light
carriers beyond these constructions.  Continue preserving all uncertainty
flags for downstream field masking.
