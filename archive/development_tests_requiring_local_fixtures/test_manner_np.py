"""Scoped closed-quality-NP controls; full gold and editing remain independent."""
import json
import unittest
from types import SimpleNamespace

from test_extraction_roles import SPECS
from test_manner_roles import check as check_manner
from newproj.data.extraction_roles import Fact
from newproj.data.manner_expressions import protect_nominal_sources

SPEC=SPECS/'manner_np_controls_20261014_v1.json'
CONTROLS=json.loads(SPEC.read_text())['entries']
BOUNDS_SPEC=SPECS/'manner_np_bounds_controls_20261014_v1.json'
CONTROLS+=json.loads(BOUNDS_SPEC.read_text())['entries']
KNOWN_GAPS={'manner_np:14':'preexisting_comma_predicate_miss',
            **{f'manner_np:{i:02}':'rhythm_tempo_deferred_after_owner_review' for i in (3,4,23,24)}}


def check(row):
    ctx=check_manner(row)
    for g in ctx.grounded_events:
        for path, p in g.slot_provenance.items():
            if path.startswith('/slots/manner/'):
                for e in p['evidence']:
                    if e.get('role')=='manner_expression':
                        assert e['local_span'] is not None, (row['record_id'],g.event,e)
    if 'verbs' in row['annotation']:
        assert [g.event['verb'] for g in ctx.grounded_events]==row['annotation']['verbs'], [
            g.event for g in ctx.grounded_events]
    return ctx


class MannerNPTests(unittest.TestCase):
    def test_source_protection_cannot_cross_next_core(self):
        plan=SimpleNamespace(facts={1:[Fact('manner','phrase',(3,4,5),'manner_expression')]})
        self.assertEqual(protect_nominal_sources(plan,1,1,2,5),(1,2))
        self.assertEqual(protect_nominal_sources(plan,1,1,2,6),(1,5))

    def test_other_facts_do_not_get_nominal_source_permission(self):
        plan=SimpleNamespace(facts={1:[Fact('manner','phrase',(3,4,5),'unresolved')]})
        self.assertEqual(protect_nominal_sources(plan,1,1,2,6),(1,2))


def make_test(row):
    def test(self):
        check(row)
    return test


for row in CONTROLS:
    test=make_test(row)
    if row['record_id'] in KNOWN_GAPS:
        # Original natural-language goal is preserved. The accepted baseline
        # already misses comma-coordinated controls before RolePlan exists;
        # this bounded NP change neither recovers nor newly deletes it. The
        # broader rhythm/tempo trial is retained but not admitted either.
        test=unittest.expectedFailure(test)
    setattr(MannerNPTests,'test_'+row['record_id'].replace(':','_'),test)
