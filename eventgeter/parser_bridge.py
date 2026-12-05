"""Access to the semantic event parser of this repository (modified_tree/).

The parser keeps its original import layout: the package name `newproj` is provided by the symlink
modified_tree/datasets/newproj -> ../common/event_processing, and its helpers live in modified_tree/common/data_utils.
This module puts both on sys.path and checks that the modules really come from this repository, so that an unrelated
package of the same name cannot be picked up silently.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
import sys
from pathlib import Path

from eventgeter import paths as _paths

# The parser switches by itself to NLTK part-of-speech tagging + WordNet lemmatization whenever `nltk` is importable,
# and otherwise uses its built-in heuristics. Every event set in the paper was parsed without NLTK (the export manifests
# record backend local_heuristics, nltk_version None), so the parser is always loaded here with NLTK hidden.
_NLTK_MODULES = ('nltk', 'nltk.stem')
_MISSING = object()


@contextmanager
def _nltk_hidden():
    """Make `import nltk` fail while the parser binds it, then restore whatever was there before."""
    saved = {k: sys.modules.get(k, _MISSING) for k in _NLTK_MODULES}
    for k in _NLTK_MODULES:
        sys.modules[k] = None   # an entry of None makes the import raise ImportError
    try:
        yield
    finally:
        for k, v in saved.items():
            if v is _MISSING:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def parser_root() -> Path:
    """The parser is part of this repository (modified_tree/, tools/, CANDIDATE_VERSION.json)."""
    return _paths.REPO_ROOT


def _git_head(root: Path) -> str | None:
    """Commit of the checkout's HEAD, read from .git without running git (None for an exported copy)."""
    g = root / '.git'
    if g.is_file():                                   # worktree / submodule: ".git" holds "gitdir: <path>"
        text = g.read_text().strip()
        if not text.startswith('gitdir:'):
            return None
        g = (root / text.split(':', 1)[1].strip()).resolve()
    if not (g / 'HEAD').is_file():
        return None
    head = (g / 'HEAD').read_text().strip()
    if not head.startswith('ref:'):
        return head
    ref = head.split(None, 1)[1]
    if (g / ref).is_file():
        return (g / ref).read_text().strip()
    packed = g / 'packed-refs'
    if packed.is_file():
        for line in packed.read_text().splitlines():
            if line.endswith(' ' + ref):
                return line.split()[0]
    return None


def parser_version() -> str:
    """'<commit> <version>' of the parser checkout in use (git HEAD and CANDIDATE_VERSION.json); a part that is
    unavailable is left out, and 'unknown' is returned when neither is. Recorded with every parser-derived output."""
    root = parser_root().resolve()
    parts = []
    commit = _git_head(root)
    if commit:
        parts.append(commit[:7])
    cv = root / 'CANDIDATE_VERSION.json'
    if cv.is_file():
        import json
        version = json.loads(cv.read_text()).get('version')
        if version:
            parts.append(str(version))
    return ' '.join(parts) or 'unknown'


def _setup() -> Path:
    root = parser_root().resolve()
    datasets, data_utils = root / 'modified_tree/datasets', root / 'modified_tree/common/data_utils'
    if not (datasets / 'newproj').exists():
        raise FileNotFoundError(f'semantic event parser not found at {root} (expected modified_tree/datasets/newproj); '
                                'the repository checkout is incomplete')
    for p in (str(datasets), str(data_utils)):
        if p not in sys.path:
            sys.path.insert(0, p)
    return root


def load_rewriter_api():
    """Return (motion_event_parser module, parse_motion_text_events_traced, plan_semantic_edit, execute_semantic_edit)."""
    root = _setup()
    with _nltk_hidden():
        from newproj.data import motion_event_parser as MEP
        from newproj.data.slot_provenance import parse_motion_text_events_traced
        from newproj.data.semantic_rewrite import plan_semantic_edit, execute_semantic_edit
    if not Path(MEP.__file__).resolve().is_relative_to(root):
        raise RuntimeError(f'parser module {MEP.__file__} does not come from this repository ({root})')
    if getattr(MEP, 'nltk', None) is not None or getattr(MEP, 'WordNetLemmatizer', None) is not None:
        raise RuntimeError('the parser was already imported with NLTK enabled before eventgeter.parser_bridge loaded it; '
                           'the paper parsed all events without NLTK, so load the parser only through this module')
    return MEP, parse_motion_text_events_traced, plan_semantic_edit, execute_semantic_edit
