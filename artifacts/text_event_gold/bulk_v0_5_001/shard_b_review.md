# Shard B adjudication review

Material changes:

- `humanml3d:v1:010763:l000`: Added the second textual `wave` predicate (`waving to the crowd`) because the main clause independently establishes that waving is visibly performed. It remains flagged `ambiguous_eventhood` because the “as if” clause may be read as a co-referential description rather than a distinct event. Reindexed `stop` to `e2` and removed its `ambiguous_active_parts` flag because stopping most naturally ends the explicitly right-handed wave.
- `humanml3d:v1:000240:l000`: Resolved `does it again` provisionally to `swing`, changing its active parts to both hand channels. The antecedent remains non-unique, so `ambiguous_lemma` is retained.

Unresolved ambiguities:

- `humanml3d:v1:M014555:l000`: Both object-manipulation events are retained under `looks as if`, with eventhood flagged.
- `humanml3d:v1:011240:l001`: `touch` is omitted because contact is not asserted; the omitted as-if candidate is flagged at record level.
- `humanml3d:v1:009363:l001`: `throw` is omitted because the caption only presents a preparatory appearance; this is flagged at record level. The leg lift is treated as overlapping the lean.
- `humanml3d:v1:007614:l002`: The temporal relation of `hanging` to `pointing` is not established by plain coordination. The final repeated action is provisionally recovered as `turn`, but may denote the larger turn/point/hang complex; the lemma and complex scope remain flagged.
- `humanml3d:v1:M006603:l001`: `hesitate` is retained as a potentially observable interruption, but its eventhood and active parts remain uncertain. Plain `and` does not establish the final stop’s relation to it.

All other submitted records were retained without material change.
