"""Reviewed adverb admission reuses shared structure, never editor permission."""
import json
import unittest

from test_extraction_roles import SPECS
from test_manner_roles import check as check_manner

SPEC=SPECS/'manner_vocab_controls_20261014_v1.json'
CONTROLS=json.loads(SPEC.read_text())['entries']
BOUNDS_SPEC=SPECS/'manner_vocab_bounds_controls_20261014_v1.json'
CONTROLS+=json.loads(BOUNDS_SPEC.read_text())['entries']
SCOPE_SPEC=SPECS/'manner_vocab_scope_controls_20261014_v1.json'
CONTROLS+=json.loads(SCOPE_SPEC.read_text())['entries']
WRAPPER_SPEC=SPECS/'manner_vocab_wrappers_controls_20261014_v1.json'
CONTROLS+=json.loads(WRAPPER_SPEC.read_text())['entries']
KNOWN_GAPS={}


def check(row):
    ctx=check_manner(row)
    if 'verbs' in row['annotation']:
        assert [g.event['verb'] for g in ctx.grounded_events]==row['annotation']['verbs'],[
            g.event for g in ctx.grounded_events]
    forbidden=set(row['annotation'].get('forbid_all_manner',[]))
    for g in ctx.grounded_events:
        assert not forbidden.intersection(g.event['slots'].get('manner',[])),g.event
        for j,value in enumerate(g.event['slots'].get('manner',[])):
            if value in {'briskly','cautiously'}:
                p=g.slot_provenance[f'/slots/manner/{j}']
                # MANNER-DIRECTED-01 separately admitted cautiously endpoints;
                # old extraction annotations stay immutable. Candidate != edit.
                from newproj.data.compact_slots import manner_edit_source
                expected='candidate' if manner_edit_source(p) is not None else 'blocked'
                assert p['grounding_status']=='located' and p['capability']==expected,p
                assert all(e['local_span'] is not None for e in p['evidence']),p
    return ctx


class MannerVocabTests(unittest.TestCase):
    def test_no_new_edit_group(self):
        from newproj.data.compact_slots import MANNER_EDIT_GROUPS
        self.assertFalse({'briskly','cautiously'} & set().union(*MANNER_EDIT_GROUPS.values()))

    def test_recovered_chain_is_not_new_speed_edit_authority(self):
        from newproj.data.slot_rewrite import rewrite_slot
        ctx=check(CONTROLS[9]); before=ctx.to_dict()
        g=ctx.grounded_events[0]
        j=g.event['slots']['manner'].index('slowly')
        r=rewrite_slot(ctx,g.event_ref,f'/slots/manner/{j}','quickly',policy='manner_literal_v1')
        self.assertNotEqual(r.status,'success')
        self.assertIsNone(r.rewritten_caption)
        self.assertEqual(ctx.to_dict(),before)


def make_test(row):
    def test(self):
        check(row)
    return test


for row in CONTROLS:
    setattr(MannerVocabTests,'test_'+row['record_id'].replace(':','_'),make_test(row))
