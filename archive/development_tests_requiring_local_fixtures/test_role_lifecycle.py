"""Final-core lifetime and internal anatomy pairing, not a new public graph."""
import json
import unittest

from newproj.data import extraction_roles as roles, motion_event_parser as parser
from newproj.data.action_concepts import load_posture_concepts
from test_extraction_roles import SPECS, check_control, parse

CONTROLS = json.loads((SPECS / 'role_lifecycle_controls_20261013_v1.json').read_text())['entries']
INTERACTIONS = json.loads((SPECS / 'role_lifecycle_interaction_controls_20261013_v1.json').read_text())['entries']
BOUNDS = json.loads((SPECS / 'role_lifecycle_source_bounds_20261013_v1.json').read_text())['entries']


def plan(caption, cores):
    record = parser.parse_text_line(caption, use_caption_nlp=True)
    surfaces = [m.group().lower() for m in roles.re.finditer(r"[A-Za-z0-9\-']+", caption)]
    candidates = [parser.TriggerCandidate(record.lemma_tokens.index(core), core) for core in cores]
    return roles.RolePlan(record.lemma_tokens, surfaces, caption, candidates, load_posture_concepts(),
                          {}, {}, {}, parser)


class RoleLifecycleTests(unittest.TestCase):
    def test_source_bounds_do_not_swallow_core_carrier(self):
        for row in BOUNDS:
            with self.subTest(row=row['record_id']):
                g = parse(row['caption']).grounded_events[0]
                self.assertEqual([e['source_text'] for e in g.slot_provenance['/slots/manner_state/0']['evidence']],
                                 [row['annotation']['state_source']])
                self.assertEqual([e['source_text'] for e in g.trigger_provenance['core_components']],
                                 [row['annotation']['core_source']])

    def test_no_implicit_reassignment_to_selected_neighbor(self):
        row = CONTROLS[0]
        p = plan(row['caption'], ['move', 'jab'])
        old, new = p.candidates
        p.finalize([new])  # Synthetic removal without the recognizer's receipt.
        self.assertNotIn(old.trigger_idx, p.facts)
        self.assertFalse(p.facts[new.trigger_idx])
        self.assertTrue(p.orphaned)
        self.assertEqual(p.project(new, p.tokens[2:], 2, len(p.tokens)-1), {})

    def test_explicit_replacement_retains_body_head_pairing(self):
        p = plan(CONTROLS[0]['caption'], ['move', 'jab'])
        old, new = p.candidates
        p.finalize([new], {old.trigger_idx: {'replacement': new.trigger_idx,
                   'rule': 'concrete_motion_replaces_generic', 'expression_start': new.trigger_idx - 2}})
        self.assertNotIn(old.trigger_idx, p.facts)
        self.assertEqual(len(p.rebound[new.trigger_idx]), 1)
        f = p.facts[new.trigger_idx][0]
        self.assertEqual(p.tokens[f.head_index], 'arm')
        self.assertEqual(f.value['side'], 'left')
        self.assertNotIn(old.trigger_idx, p.components)

    def test_argument_pairs_share_the_actual_body_head(self):
        p = plan('A person throws something with his left hand and right leg forward.', ['throw'])
        c = p.candidates[0]
        p.finalize([c])
        argument = [f for f in p.facts[c.trigger_idx] if f.role == 'effector']
        self.assertEqual([(f.field, f.value) for f in argument], [('body_parts', 'hand'), ('side', 'left')])
        self.assertEqual(len({f.head_index for f in argument}), 1)
        config = next(f for f in p.facts[c.trigger_idx] if f.field == 'manner_state')
        self.assertEqual(p.tokens[config.head_index], 'leg')
        self.assertNotEqual(config.head_index, argument[0].head_index)

    def test_finalization_is_once_only(self):
        p = plan('A person walks forward.', ['walk'])
        p.finalize(p.candidates)
        with self.assertRaisesRegex(ValueError, 'already_finalized'):
            p.finalize(p.candidates)

    def test_projection_requires_final_core(self):
        p = plan('A person walks forward.', ['walk'])
        c = p.candidates[0]
        with self.assertRaisesRegex(ValueError, 'requires_finalized_core'):
            p.project(c, p.tokens[2:], 2, len(p.tokens)-1)

    def test_unknown_replacement_receipt_is_not_permission(self):
        p = plan(CONTROLS[0]['caption'], ['move', 'jab'])
        old, new = p.candidates
        p.finalize([new], {old.trigger_idx: {'replacement': new.trigger_idx, 'rule': 'nearest_candidate'}})
        self.assertFalse(p.rebound[new.trigger_idx])
        self.assertTrue(p.orphaned)

    def test_explicit_new_actor_blocks_reassignment(self):
        p = plan('A person moves with his left arm bent. Another person jabs.', ['move', 'jab'])
        old, new = p.candidates
        p.finalize([new], {old.trigger_idx: {'replacement': new.trigger_idx,
                                         'rule': 'concrete_motion_replaces_generic'}})
        self.assertFalse(p.rebound[new.trigger_idx])
        self.assertTrue(p.orphaned)

    def test_invalid_body_head_is_not_a_validated_binding(self):
        p = plan('A person walks forward.', ['walk'])
        c = p.candidates[0]
        p.fact(c.trigger_idx, 'body_parts', 'hand', 2, 2, 'effector', head_index=999)
        with self.assertRaisesRegex(ValueError, 'invalid_final_role_binding'):
            p.finalize([c])

    def test_duplicate_core_anchors_are_rejected(self):
        p = plan('A person walks forward.', ['walk'])
        with self.assertRaisesRegex(ValueError, 'duplicate_final_core_anchor'):
            p.finalize([p.candidates[0], p.candidates[0]])

    def test_clipped_source_cannot_keep_external_reference(self):
        p = plan(CONTROLS[0]['caption'], ['move', 'jab'])
        old, new = p.candidates
        p.fact(old.trigger_idx, 'manner_state', {'value': 'bent', 'reference': 'jabbing motion'},
               3, len(p.tokens)-1, 'manner_state')
        p.finalize([new], {old.trigger_idx: {'replacement': new.trigger_idx,
                   'rule': 'concrete_motion_replaces_generic', 'expression_start': new.trigger_idx-2}})
        self.assertTrue(any(isinstance(f.value, dict) and f.value.get('reference') == 'jabbing motion' for f in p.orphaned))
        self.assertFalse(any(isinstance(f.value, dict) and 'reference' in f.value for f in p.rebound[new.trigger_idx]))


def control_test(row):
    def test(self):
        check_control(parse(row['caption']), row['annotation']['expect'])
        if 'state_sources' in row['annotation']:
            g = parse(row['caption']).grounded_events[0]
            self.assertEqual([g.slot_provenance['/slots/manner_state/'+str(i)]['evidence'][0]['source_text']
                              for i in range(len(g.event['slots']['manner_state']))], row['annotation']['state_sources'])
    return test


for row in CONTROLS + INTERACTIONS:
    setattr(RoleLifecycleTests, 'test_control_' + row['record_id'].rsplit(':', 1)[-1], control_test(row))
