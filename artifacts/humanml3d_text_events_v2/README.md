# HumanML3D text-event labels — controlled v2 candidate

This directory holds the caption-only v2 **candidate**. It does not read motion arrays or assign
frame boundaries. The frozen v1 export in `../humanml3d_text_events_v1/` remains unchanged.

The JSON schema is still `humanml3d.text_events.v1`: v2 names the **label policy**, not an
incompatible JSON format. Record IDs retain the HumanML3D source version `v1`, so the same caption
can be aligned across exports by `record_id`. Every event still has `duration: null`.

Compared with frozen v1, this candidate adds bounded `slots.modifier_actions` for manner actions
and counted gait units, exact typo normalization, and carrier-guarded atomic action nouns. Nested
modifier actions are not independent events and have no duration, relation, parallel group, or
active-body-part label of their own. A counted gait-unit modifier may carry `unit_count`; it must
not overwrite an unrelated count on the owner event.

`quality.jsonl` is an automatic, caption-free sidecar. It stores parser provenance, categorical
evidence levels, conservative Boolean training masks, review flags, and hashes binding each row and
event to `events.jsonl`. Numeric confidence is **not calibrated**. A nonempty automatically inferred
`modifier_actions` list disables the strict modifier and record-inventory masks until its semantic
role has been human reviewed. The sidecar is weak-label metadata, not adjudicated ground truth.

Validate the paired export from the repository root:

```bash
python tools/validate_text_event_quality_sidecar.py \
  --events artifacts/humanml3d_text_events_v2/events.jsonl \
  --quality artifacts/humanml3d_text_events_v2/quality.jsonl \
  --quality-manifest artifacts/humanml3d_text_events_v2/quality.manifest.json
```

Reproduce it from a local HumanML3D text directory (existing outputs require `--force`):

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir /path/to/HumanML3D/texts \
  --output artifacts/humanml3d_text_events_v2/events.jsonl \
  --quality-output artifacts/humanml3d_text_events_v2/quality.jsonl
```

The two JSONL files use Git LFS. Their manifests record source hashes, corpus fingerprint, counts,
and output hashes. The caption-bearing semantic file is for the owner's private sync workflow;
redistribution requires checking the HumanML3D terms separately.

The v2 candidate is not a declaration that all parser decisions are correct. In particular, the
`in/with a V-ing motion` owner/modifier distinction retains automatically masked edge cases, and
the full-corpus rule delta is documented in `audit_v2.md`. The old human-gold file was not edited;
`artifacts/text_event_gold/policy_v2_overrides.json` states the one explicit policy change used
for checkpoint replay.
