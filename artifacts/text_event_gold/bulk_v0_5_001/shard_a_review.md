# Shard A adjudication review

Material changes from the submitted annotation:

- `humanml3d:v1:004773:l002`: marked `lead` as parallel with the forward `shuffle` and added parallel group `pg1`; the participial cue `leading` describes the lead-foot action as concurrent with the shuffle.
- `humanml3d:v1:011880:l002`: resolved `that hand` to the previously named right hand for `brush` and `pet`, removed the redundant active-part ambiguity flags, and added `ambiguous_local_text` to `brush` because its minimal contiguous argument span necessarily includes the alternative predicate `pet`.
- `humanml3d:v1:M005772:l002`: changed `sip` from the spine channel to side-unknown hand coverage (`left_hand`, `right_hand`) and flagged the active-part choice because the caption does not say how the cup is supported.

Unresolved caption-level ambiguities:

- `humanml3d:v1:004773:l002`: `sliding or jumping` is a disjunction, so the realized predicate and its parallel attachment cannot be made unique. The annotation conservatively groups `twist` with the first alternative and retains eventhood/relation and complex-scope flags.
- `humanml3d:v1:003040:l000`: `while dragging` can scope over the coordinated `hops and skips` phrase without proving that hopping and skipping overlap each other. The conservative `skip`–`drag` group and complex-scope flag are retained.
- `humanml3d:v1:011880:l002`: `brush or pet` is disjunctive, and the malformed sequence `while his left hand as his right hand keeps it stationary` leaves body-part and parallel scope uncertain. The annotation retains both alternatives with ambiguity flags and conservatively groups the immediately preceding `pet` event with `keep`.
- `humanml3d:v1:003245:l002`: `raised` in `when raised` may be an anaphoric/result-state predicate rather than a new raising occurrence. It is retained as an event with `ambiguous_eventhood` and complex-scope flags.
- `humanml3d:v1:013986:l000`: `entering a squatting position` supports `squat` as the semantic lemma, but the light-motion wording leaves lemma choice mildly ambiguous.
