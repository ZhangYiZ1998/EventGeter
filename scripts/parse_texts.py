#!/usr/bin/env python3
"""Parse every HumanML3D caption into semantic events with the semantic event parser (EventGeter), with the settings
used for the paper: event profile slot_lean_v2, generic body motion as a modifier, open vocabulary, captions
re-tokenized by the parser (HumanML3D's own lemma/POS tags are not trusted) and NLTK hidden (eventgeter.parser_bridge).

The parser is loaded through eventgeter.parser_bridge first, so the parser's own export tool (tools/
export_humanml3d_text_events.py) runs on that NLTK-free module. Output: one JSON line per caption
line plus a manifest next to it. The parser keeps being improved; a newer version can split or name a few events
differently from the version used for the paper (see docs/DATA.md).

usage: python scripts/parse_texts.py --texts-dir <HumanML3D>/texts --output <data root>/inputs/text_events/events.jsonl
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from eventgeter import parser_bridge  # noqa: E402

PAPER_SETTINGS = ['--event-profile', 'slot_lean_v2', '--generic-body-motion', 'modifier']


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--texts-dir', type=Path, required=True, help='HumanML3D texts/ directory (one <id>.txt per motion)')
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--limit', type=int, default=None, help='parse only the first N caption lines (smoke test)')
    a = ap.parse_args(argv)
    parser_bridge.load_rewriter_api()                      # binds the parser with NLTK hidden
    tool = parser_bridge.parser_root().resolve() / 'tools' / 'export_humanml3d_text_events.py'
    spec = importlib.util.spec_from_file_location('eventgeter_parser_export', tool)
    export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(export)
    if export.parser_module.nltk is not None:
        raise RuntimeError('the parser export bound NLTK; it must reuse the module loaded by eventgeter.parser_bridge')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    args = ['--texts-dir', str(a.texts_dir), '--output', str(a.output), *PAPER_SETTINGS]
    if a.limit:
        args += ['--limit', str(a.limit)]
    print(f'parser {parser_bridge.parser_version()} at {parser_bridge.parser_root()}', flush=True)
    return export.main(args)


if __name__ == '__main__':
    raise SystemExit(main())
