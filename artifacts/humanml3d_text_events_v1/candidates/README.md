# Intermediate full-corpus candidates

This directory records manifests for the independently validated optimization
batches. In the working snapshot, each manifest may have a matching
`batchN.events.jsonl`; those full-corpus intermediates are reproducible and are
excluded from the distributable `.tar.gz` to avoid shipping eight redundant
copies of the dataset captions.

The accepted final output is the adjacent `../events.jsonl`, which is byte-for-
byte identical to the validated Batch 8 candidate. Batch decisions, exact
deltas, and candidate SHA-256 digests are documented in
`../audit_full_corpus_v1/batch*_validation.md`.

To reproduce a candidate from the corresponding parser checkpoint, run the
export command documented in the snapshot root `README.md` and write to a new
path. The current parser reproduces Batch 8, not earlier parser states.
