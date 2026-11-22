"""Run self-contained tests without requiring the local research corpus."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'modified_tree/datasets'),
               str(ROOT / 'modified_tree/common/data_utils')]
TESTS = ROOT / 'modified_tree/common/event_processing/tests'
MODULES = (
    'test_motion_event_parser', 'test_slot_provenance', 'test_slot_rewrite',
)


def main():
    sys.path.insert(0, str(TESTS))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite(loader.loadTestsFromName(name) for name in MODULES)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
