# Shard B review

- A subsequent cross-wave consistency adjudication changed `humanml3d:v1:003739:l000`
  from generic `move` to the concrete `jab` expressed by `jabbing motion`. It
  retained semantic `circle`, omitted framing `ending`, and retained `reach` as
  the following event.
- `humanml3d:v1:003739:l000`: changed the `head` role in `reaching above the head` from `target` to `posture_reference`; the head supplies a spatial reference rather than the endpoint of contact.
- `humanml3d:v1:000259:l000`: changed the walk-to-knock relation from `seq` to `null`. The caption gives no textual sequencing cue at that boundary, while `then` supports only the following turn relative to the knock. The final plain `and` also remains relation-neutral.
- The other three records were retained. Hand participation in `eating food` is not textually determined, so the existing `ambiguous_active_parts` flag remains appropriate.
