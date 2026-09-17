# Batch 3b validation: remaining non-semantic morphology repairs

## Accepted changes

Normalize 27 additional evidenced form families through exact irregular handling
for `mimic` and the bounded silent-e lexicon: `mimic`, `increase`, `create`,
`cause`, `angle`, `exaggerate`, `organize`, `skate`, `surprise`, `excite`,
`argue`, `include`, `demonstrate`, `sneeze`, `celebrate`, `simulate`, `indicate`,
`engage`, `nudge`, `examine`, `replace`, `choke`, `recline`, `locate`, `tremble`,
`compare`, and `wrestle`.

`describe`, `have`, and `prepare` remain deferred because their normalized labels
activate existing semantic non-event/carrier rules. They require the later
framing/carrier review rather than a morphology-only patch.

## Validation

- Parser tests: 87/87 pass.
- Saved gold replay exactly preserves every frozen metric.
- Relative to Batch 3a, 324 full / 162 mirror-deduplicated records change.
- Every change is a one-for-one canonical label repair. Event count, local spans,
  and record count are unchanged; no family outside the 27 listed above changes.
- Source-span realization and bounds invariants remain clean.

Candidate artifacts:

- `candidates/batch3b.events.jsonl` SHA-256:
  `e45e3bd5e1e556bc141d2c2c793776f6ece6729477b0a16721900102ba726d00`
- `candidates/batch3b.manifest.json` SHA-256:
  `89e56576d516a9bc981f8ea6905010357e1e436b0bc8090c30e5a61fdf9ae73d`
- Parser SHA-256 after Batch 3b:
  `3a928e2115a86826b6739b147447e3a9d0050ed805b1794de913c618437f601d`
