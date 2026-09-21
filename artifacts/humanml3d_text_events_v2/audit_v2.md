# Controlled v2 candidate audit — 2026-09-21

This audit compares the frozen caption-only v1 export with the controlled v2 candidate by exact
`record_id` and event sequence. Mirrored HumanML3D records are included in full counts but excluded
from the independent-case review counts. Neither export reads motion arrays, frames, or poses.

## Full-corpus delta

| Measure | Frozen v1 | V2 candidate |
|---|---:|---:|
| Nonblank records | 87,386 | 87,386 |
| Events | 186,691 | 186,327 |
| No-event records | 1,012 | 992 |

816 records changed, representing 408 non-mirror cases. The net event difference is -364, but this
is not itself a quality metric. Among changed records, 372 contain at least one nested modifier
action (382 nested actions total): 292 `in_motion`, 14 `with_motion`, 2 `as_in_motion`, and 74
`counted_gait_unit` occurrences, including mirrors. Another 32 changed records have an event-count
difference without a nested modifier. The remaining changes are mainly exact canonical-verb repairs
or other field changes.

The review deliberately covered all 37 non-mirror counted-gait-unit cases; all seven non-mirror
`with_motion` cases; the one non-mirror `as_in_motion` case; a fixed-seed sample of 12 non-mirror
`in_motion` cases; low-frequency modifier owners; and every non-mirror non-modifier event-count
change. This was a targeted delta audit, not a claim of complete human adjudication of 87,386 rows.

Findings and bounded corrections:

- Finite “walks **and takes** a bigger/added step” had been merged too aggressively. The rule now
  keeps those potentially independent steps, while retaining participial “walking, taking steps”
  and tightly scoped progressive-subject gait units.
- Counted gait units now store their own `unit_count`. An owner count such as “seven full times” is
  preserved instead of being replaced by the unit count “two steps each time”.
- “Lowers outstretched arms” is treated as an attributive source state, but “stands **with**
  outstretched arms” remains an asserted configuration. The latter had been incorrectly suppressed.
- Explicit `while` or a new subject between an owner and a `V-ing motion` phrase prevents modifier
  attachment, preserving separate parallel events.
- Existing open-vocabulary morphology was extended only for the audited `sling` base form and
  `firing → fire`, avoiding malformed modifier/core lemmas `sl` and `fir`.

One known residual is `humanml3d:v1:005990:l002`: the misspelled carrier `perceds` can still be
misidentified as the owner of a throwing-motion modifier. This is a sparse ambiguous typo and was
not given a one-record parser exception. Its modifier/inventory losses are automatically masked for
strict training; the semantic row remains available for review.

## Evaluation gates

- Parser regression tests: 98 passed; sidecar/export tests: 5 passed.
- With the explicit v2 policy overlay, the 218-record saved-gold replay is 207/218 exact core-verb
  sequences, 465/491 relation labels, 483/491 projected part sets, and 490/491 repetition labels.
  The old adjudicated shard was not modified; the overlay changes only record
  `humanml3d:v1:003739:l000` from core `jab` to core `move` with nested modifier `jab`, following the
  requested modifier-action convention. Without the overlay, the old-policy comparison is 206/218.
- The enriched 100-record training audit is 69/100 exact verb sequences and 64/75 on its existing
  ambiguity-mask-eligible subset. This audit is deliberately enriched for errors and is not a
  corpus-wide accuracy estimate.
- The full paired export passed streaming validation of record identity/order, every semantic
  row/event hash, and the manifest file/count bindings.

Automatic quality metadata marks 372 records as having an unreviewed modifier-action role. The
strict inventory mask is true for 85,100/87,386 records. At event level, the strict modifier-action
mask is false for all 382 events carrying a nonempty automatically inferred modifier list. This
protects training from treating the unreviewed owner/modifier distinction as ground truth. The
sidecar is deterministic provenance, not calibrated confidence.

## Artifact fingerprints and next gate

- Source-corpus SHA-256: `652be6c76c96a037a0a4c87e89071ef9c8e5c319d6745910af593417987b4f7f`
- `events.jsonl` SHA-256: `20f2d445c4e11a23b3a7eba1a64ff157fcc135fabd69e4f7acfd984958375214`
- `quality.jsonl` SHA-256: `7aa4b72041c60ae8ab3aaf3ffcf15e5dbd3a81013e41b1e9cdd7df3c119c12cd`

The next step is a small human review of the remaining modifier-action risk strata (especially
ambiguous umbrella verbs), followed by loader-side use of field masks and a no-mask ablation. Do
not promote this candidate to motion-ground-truth labels or add generic typo/noun rules from sparse
residuals. The frozen v1 export stays intact.
