# Pilot 001 adjudication plan

## Record-level adjudication

The sequences below are in predicate-trigger order. “A”, “B”, and “mixed” refer only to the disputed fields named here; undisputed fields remain unchanged.

1. `humanml3d:v1:010878:l001` — **mixed**; final verbs `run > stop > bend > look > step > run`. Use A's e0 `local_text="running"` (the auxiliary is unnecessary), but B's e4 `trigger_text="steps"` because `takes small steps` is a light-carrier construction whose action-bearing word is `steps`.
2. `humanml3d:v1:012186:l000` — no material A/B disagreement; retain `run`.
3. `humanml3d:v1:004396:l000` — no material A/B disagreement; retain `stand > lift > move` and the record-level `complex_relation_scope` flag.
4. `humanml3d:v1:012981:l002` — **B** on the disputed anatomy role; retain `wave`, and label `his head` as `target`, not `posture_reference`.
5. `humanml3d:v1:004985:l000` — **B**; final verbs `stand > sit > rest`. For e1 use `verb="sit"`, `trigger_text="seated"`, and update the parallel group's core verb to `sit`.
6. `humanml3d:v1:002140:l000` — **B** on both disputed fields; final verbs `fall > rest > stretch`. In e1, `their back` is the `effector`. In e2, use the shortest relation cue, `then`.
7. `humanml3d:v1:007867:l002` — **mixed**; final verbs `raise > bow > idle`. Use A's `spine` for the head-bow articulation and A's null relation from raise to bow: punctuation alone does not prove sequence. Use B's `ambiguous_eventhood` on `idle`, because “idling” may denote an observable still state but is close to the excluded non-observable status class. Retain e2 `relation_to_prev="after"`, cue `before`.
8. `humanml3d:v1:012079:l001` — **mixed**; final verb `squat`. Use B's `verb="squat"` and `trigger_text="squatting"`, with A's smaller `local_text="doing a squatting motion"` (exclude auxiliary `is`).
9. `humanml3d:v1:010028:l000` — **A** on active parts; final verbs `hop > alternate`. Retain `trajectory` for `hop`, since hopping entails whole-body displacement and the caption does not say `in place` or `still`.
10. `humanml3d:v1:009865:l002` — **mostly B**; final verbs `lift > clasp > bring > rest`. Label `chest` as `target`; use null relation cues on the two `seq` relations introduced by infinitival `to`, because `to` marks purpose/result rather than an explicit temporal relation cue; use `then`, not `and then`, for e2.
11. `humanml3d:v1:014605:l001` — **mixed**; final verbs `stand > raise > put`. Keep A's ordinary lexical lemma `put`, B's shortest cue `then`, and A's record-level `complex_relation_scope` flag because the standing background plausibly continues across both arm actions while those actions are sequential.
12. `humanml3d:v1:002747:l001` — **B**; final verbs `squat > move`. Do not create a parallel group merely from the supplementary participle. Keep e1 relation null and add `ambiguous_relation`, since overlap with the squat remains plausible.
13. `humanml3d:v1:006048:l000` — **B**; final verb `hold`. Use action-bearing `trigger_text="together"`, label `both his hands` as `posture_reference`, and retain `ambiguous_lemma` because `hold`, `touch`, and `clasp` are not uniquely distinguished by the stative wording.
14. `humanml3d:v1:014356:l001` — **A** for the disputed final relation; final verbs `step > shake > step > shake`. Keep e3 relation null: `and` alone does not establish sequence between the forward step and the repeated shake.
15. `humanml3d:v1:002409:l002` — no material A/B disagreement; retain `strike`.
16. `humanml3d:v1:004549:l000` — no material A/B disagreement; retain parallel `walk > crouch`.
17. `humanml3d:v1:013127:l000` — no material A/B disagreement; retain `walk`.
18. `humanml3d:v1:004841:l001` — **mixed**; final verbs `raise > bend > punch > punch`. Use B's `punch` lemma and `punching` trigger for e2, recover `punch` for elliptical e3, and update the group core verb. Use A's shortest parallel cue/group cue `with`, B's shortest subsequent cue `then`, and retain `complex_relation_scope`.
19. `humanml3d:v1:009728:l002` — **B**; retain `lean` but add `ambiguous_lemma`. The damaged transitive wording makes a placement/movement reading plausible in addition to the most likely correction “leaned”; do not add `ambiguous_eventhood` because a physical hand configuration is still asserted.
20. `humanml3d:v1:002614:l000` — **corrected mix**; final verbs `step > pivot > thrust > return`. Use B's conservative null relations/no parallel group for the supplementary `pivoting` and `thrusting`, with `ambiguous_relation` on e1 and e2. Use A's e3 `verb="return"`, `trigger_text="returns"`, and active parts `["spine","left_hand","right_hand","left_leg","right_leg"]`; the stance is the goal state, not a replacement predicate `stand`.
21. `humanml3d:v1:003326:l001` — **mixed**; final verbs `put > move`. Keep A's ordinary lexical lemma `put`, but use B's `target` role for `his head`.
22. `humanml3d:v1:008134:l001` — no material A/B disagreement; retain `bend`.
23. `humanml3d:v1:007721:l002` — **B**; final verbs `separate > clash`. The light `had` carrier plus the misspelled state `a part` supplies `separate`; use `trigger_text="a part"`, label `his hans` as `posture_reference`, and use shortest cue `then`. The intended “apart” reading is unique enough not to require `ambiguous_lemma`.
24. `humanml3d:v1:013517:l001` — no material A/B disagreement; retain parallel `walk > swing`; `large steps` remains gait manner, not a second event.

## Relation and active-part flags

- Keep record-level `complex_relation_scope` on `004396`, `014605`, and `004841`: each has a background posture whose overlap may extend beyond the single flat parallel group.
- Keep/add event-level `ambiguous_relation` on `002747` e1 and on `002614` e1/e2. Do not create flat parallel groups in these two supplementary-participle cases.
- Keep `ambiguous_eventhood` on `007867` e2 (`idle`).
- Keep `ambiguous_lemma` on `006048` e0 and `009728` e0.
- The adjudicated part choices are: `012981` head = target; `002140` back = effector; `007867` bow = spine, not orientation; `010028` hop includes trajectory; `009865` chest = target; `006048` hands = posture reference; `002614` fighting stance uses spine plus both hand and both leg channels; `003326` head = target; `007721` hands = posture reference. These choices do not need ambiguity flags beyond those already named.
- For explicit subsequent cues, store the shortest supporting substring (`then`, not `and then`). Infinitival `to` in purpose/result constructions does not itself populate `relation_cue`.

## Stable lexical policy

Semantic promotion from a complement applies only when the surface carrier is genuinely light and contributes no independent physical manner or transition: `doing a squatting motion -> squat`, `making a punching motion -> punch`, `takes a seated position -> sit`, and `had hands a part -> separate`. The action-bearing complement supplies the trigger.

Ordinary content verbs are not paraphrase-normalized merely because their complement or direction suggests a more specific result:

- `put them back down` -> `put`, trigger `put`; keep `back down` in `local_text`. Do **not** rewrite it as `lower`.
- `puts his hands above his head` -> `put`, trigger `puts`; keep the destination in `local_text`. Do **not** rewrite it as `raise`.
- `returns to a fighting stance` -> `return`, trigger `returns`; the stance is a goal/result state. Do **not** rewrite it as `stand`.

Thus, promote a complement only when removing the carrier would lose essentially no physical semantics; retain a content verb when it expresses placement, path, manner, or transition. Directional/result language remains evidence in `local_text`, not a replacement lemma.

## Scale decision

**v0.2 is not ready to scale.** Seventeen of 24 records contain at least one A/B difference, including three systematic lexical splits (`put/lower`, `put/raise`, `return/stand`), unresolved supplementary-participle relations, relation-cue normalization, and recurring anatomy-role/active-part differences. Before scaling, incorporate the lexical policy and relation-cue rule above, add short definitions/examples distinguishing `target`, `effector`, and `posture_reference`, and rerun a fresh double-annotation pilot. Scale only after the systematic content-verb disagreements disappear and the remaining differences are isolated flag-worthy ambiguities.
