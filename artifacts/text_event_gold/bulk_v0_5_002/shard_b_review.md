# Shard B adjudication review

No annotation changes were required across the 10 records. Identity fields, captions, evidence substrings, schema keys, sequential IDs, active-part ordering, body-part entries, relations, flags, and empty parallel-group structures were all retained after independent derivation.

After review, the coordinator normalized the two separable `pick ... up` predicates
(`007569:l000` and `010573:l002`) from `pick` to `pick_up` and made that convention
explicit in prompt v0.5. Event boundaries, evidence, relations, and parts were unchanged.

Ambiguities retained:

- `013897:l000`: `seems to be grabbing` is emitted as visibly described but keeps `ambiguous_eventhood`.
- `007569:l000`: `appears to` scopes the open/pick/put action chain, so all three events keep `ambiguous_eventhood`; the alternative target `face or mouth` keeps `ambiguous_body_part`.
- `M007180:l002`: `one and a half times` is retained in `repeat_text`, while `repeat_count` remains null because the schema permits only integer counts.
- `014394:l002`: `flexes` has unspecified muscular/limb realization and keeps `ambiguous_active_parts`; the omitted `rigid looking` state remains marked by record-level `ambiguous_eventhood`.
- `004234:l001`: typo `arma` is preserved as exact evidence and normalized to part `arm`, side `both`, with `ambiguous_body_part`.

Relation policy was applied conservatively: plain `and` did not establish sequence or overlap; only purpose `to` in the reach/pick chain and explicit `then` in the stand/reach chain support non-null relations. No caption supports a parallel group.
