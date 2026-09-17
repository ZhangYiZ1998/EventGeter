"""Collect offline spaCy token, lemma, POS, and dependency evidence."""

from __future__ import print_function

import argparse
import json
from pathlib import Path

import spacy


def main():
    """Run a pinned local spaCy pipeline over annotation input captions."""

    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--model", default="en_core_web_sm")
    args = parser.parse_args()
    nlp = spacy.load(args.model)
    records = []
    for input_path in args.inputs:
        for line in input_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
    outputs = []
    for source in records:
        doc = nlp(source["caption"])
        tokens = []
        for token in doc:
            tokens.append(
                {
                    "i": token.i,
                    "text": token.text,
                    "lemma": token.lemma_,
                    "pos": token.pos_,
                    "tag": token.tag_,
                    "dep": token.dep_,
                    "head_i": token.head.i,
                    "head_text": token.head.text,
                }
            )
        outputs.append(
            json.dumps(
                {
                    "record_id": source["record_id"],
                    "caption": source["caption"],
                    "spacy_version": spacy.__version__,
                    "model": args.model,
                    "tokens": tokens,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(outputs) + "\n", encoding="utf-8")
    print("wrote {} records to {}".format(len(outputs), args.output))


if __name__ == "__main__":
    main()
