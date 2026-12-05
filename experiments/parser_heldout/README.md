# Held-out parser check

Caption-level agreement between the event parser and a reference annotation on held-out captions (appendix of the EventWeaver paper).
The reference was built from two blind LLM annotations with LLM adjudication. It is not human ground truth, and it is
**not distributed** because it contains captions. The parser is `modified_tree/` of this repository.

1. **Lexicon** of target nouns from Open English WordNet 2025 (CC BY 4.0; release file `english-wordnet-2025.xml.gz`,
   hash checked; no caption is read):

       python -m experiments.parser_heldout.build_lexicon --oewn english-wordnet-2025.xml.gz --out target_lemma_lexicon.json

2. **Agreement**: main scope = records whose whole normalized action sequence matches, events aligned in order;
   secondary scope = ordered LCS over all records. Fields compared: relation, part set, repetition, side, direction,
   manner, target, local-text IoU. Bootstrap over records, 2000 resamples, seed 0.

       python -m experiments.parser_heldout.compare --reference ref.jsonl --parser parser.jsonl \
           --lexicon target_lemma_lexicon.json --normalization experiments/parser_heldout/verb_normalization.json --out heldout.json

3. **Attribute fill readings** (filled precision, agreement when both filled, fill ratio) for the held-out set, the
   development set and annotation A vs B, with built-in controls (the reference against itself gives 1; shuffled parser
   values must lower filled precision by at least 0.2):

       python -m experiments.parser_heldout.fill_precision --reference .. --parser .. --dev-reference .. --dev-parser .. \
           --annotation-a .. --annotation-b .. --lexicon target_lemma_lexicon.json --out fill_precision.json

EventWeaver_new's `experiments/human_study/make_tables.py` turns `heldout.json` and `fill_precision.json` into the appendix text.

## Provenance

On the original annotation files, the release scripts reproduce the research outputs value for value: the lexicon, the
three comparisons including per-record details, and the fill readings. Removing the verb normalization changes the
result in 105 places.
