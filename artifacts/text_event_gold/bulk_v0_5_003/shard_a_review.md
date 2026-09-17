# Shard A review

## Changes (2)

- `humanml3d:v1:M009873:l002` / `e0` / `local_text`: `running in place starting slow` → `running in place starting slow then going faster`. The slow-to-faster wording modifies the speed profile of the single asserted running event.
- `humanml3d:v1:M009873:l002` / old `e1`: `accelerate` event → omitted. `starting` is framing and `going faster` is a speed modifier, not an additional embodied-action predicate occurrence; its `ambiguous_lemma` flag is therefore also removed.

## Retained ambiguities (2)

- `humanml3d:v1:M005626:l001` / `e1`: retained `ambiguous_lemma`; the static phrase `arms straight out` asserts an observable arm configuration, but `extend` is an inferred state lemma rather than a lexical verb in the caption.
- `humanml3d:v1:M005626:l001` / `e3`: retained `ambiguous_lemma`; `did something with his left hand` asserts a physical action without enough content to choose a more specific lemma than `do`.
