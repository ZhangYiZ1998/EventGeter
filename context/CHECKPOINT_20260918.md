# Controlled parser checkpoint — 2026-09-18

This is the nearest safe pause point after the controlled training-label improvements. All work is
caption-only. No motion arrays, frames, poses, durations, or motion-derived overlap were read.

## Completed

- Added optional parser-evidence provenance for verb, parts, relation, repetition, spans, and
  nested modifier actions. Default semantic serialization remains unchanged.
- Added `slots.modifier_actions` for bounded `in/with/as in a V-ing motion` constructions. The
  nested action is not a standalone event and receives no duration, relation, parts, or parallel
  membership.
- Added the same nested representation for counted gait units such as “walks taking two strides”.
  Four enriched-audit duplicate families now match their reviewed event inventories.
- Added exact, allow-listed repairs for `outstretche(d)`, `excersising`, `scrathing`, and
  `forwsrd(s)`. No general spelling distance is used.
- Added carrier-guarded action nouns for split, catwalk, high-five, airkick, and sidekick. Generic
  noun promotion remains disabled.
- Added a caption-free automatic quality sidecar with categorical provenance, evidence levels,
  strict Boolean field masks, review flags, semantic row/event hashes, an export manifest, and a
  streaming validator. Numeric confidence is explicitly `not_calibrated`.

## Validation

- Parser regression suite: 98/98 passed.
- Quality-sidecar suite: 4/4 passed.
- Python compile check: passed.
- Frozen 218-record replay: 206 exact verb sequences; 488 aligned events; 462 exact relation
  labels; 480 exact projected part sets; 487 exact repetition labels.
- The one new mismatch is `humanml3d:v1:003739:l000`: old gold uses core `jab`; the controlled
  policy uses core `move` with nested modifier `jab`. This policy conflict must be re-adjudicated
  rather than hidden by a record-specific exception.
- Enriched 100-record training audit: exact verb sequences improved from 65 to 69 in this batch;
  ambiguity-mask-eligible exact sequences improved from 60 to 64.
- Full-corpus candidate export and paired sidecar validated successfully: 87,386 records, 186,257
  events, 992 no-event records. The semantic candidate SHA-256 was
  `e4bcab4175040327e3f9d9ea78ad8d83fab2dbda7d1e830a11bb59de80b0170a`; the sidecar SHA-256 was
  `70ad8f8d37865235b5c9b6e5c3000464b2a3f3b931040ca210a053a544272ef4`.

The full candidate files were validation outputs and are not committed. The frozen v1 export under
`artifacts/humanml3d_text_events_v1/` was deliberately not overwritten.

## Resume point

Do not add more parser rules immediately. First review a stratified sample of the 434-event delta
between the frozen export (186,691 events) and this candidate (186,257), especially owner attachment
for modifier actions and gait-unit merges. If the policy is accepted, create a versioned v2 export
instead of overwriting the frozen v1 artifact, re-adjudicate the single conflicting fixed-gold row,
and then integrate the sidecar masks into the training loader. Keep broad typo repair, warm-up
activities, `preform`, and general action-noun promotion deferred.
