"""Builds the target-noun lexicon of the held-out parser check from Open English WordNet 2025 (CC-BY-4.0,
https://github.com/globalwordnet/english-wordnet, release file english-wordnet-2025.xml.gz). Single-word noun lemmas and
their explicit inflected forms only; no caption is read. The source file must have the sha256 below (another release
gives another lexicon and other numbers).
usage: python -m experiments.parser_heldout.build_lexicon --oewn english-wordnet-2025.xml.gz --out target_lemma_lexicon.json
"""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET


EXPECTED_SHA256='9ca6d1dcb75f822fdd66617f7d9da48142ace38dd544d6ad5e2feca1674ad3fe'


def main():
    ap=argparse.ArgumentParser(description=__doc__.split(chr(10)*2)[0])
    ap.add_argument('--oewn',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    data=args.oewn.read_bytes();nouns=set();forms={}
    if hashlib.sha256(data).hexdigest()!=EXPECTED_SHA256:raise SystemExit(f'{args.oewn}: sha256 differs from Open English WordNet 2025')
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        for _,entry in ET.iterparse(stream,events=['end']):
            tag=entry.tag.rsplit('}',1)[-1]
            if tag=='LexicalEntry':
                lemma=entry.find('Lemma')
                if lemma is not None and lemma.get('partOfSpeech')=='n':
                    word=lemma.get('writtenForm','').lower()
                    if word and ' ' not in word:
                        nouns.add(word)
                        for form in entry.findall('Form'):
                            spelling=form.get('writtenForm','').lower()
                            if spelling and ' ' not in spelling:forms.setdefault(spelling,set()).add(word)
                entry.clear()
            elif tag=='Synset':entry.clear()
    result=dict(source=args.oewn.name,version='Open English WordNet 2025',license='CC-BY-4.0',
                source_sha256=hashlib.sha256(data).hexdigest(),source_bytes=len(data),
                purpose='noun morphology for target text comparison only; never supplied to annotators',
                no_caption_inputs=True,nouns=sorted(nouns),forms={k:sorted(v) for k,v in sorted(forms.items())})
    with args.out.open('x') as out:json.dump(result,out,ensure_ascii=False,separators=(',',':'));out.write('\n')
    print(json.dumps(dict(nouns=len(nouns),explicit_forms=len(forms),source_bytes=len(data),caption_inputs=0)))


if __name__=='__main__':main()
