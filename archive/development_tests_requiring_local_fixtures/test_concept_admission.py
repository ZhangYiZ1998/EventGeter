"""Complete concepts share qualified scope and semantic-tail boundaries."""
import unittest
from check_concept_admission import review_groups
from test_common_nominal_heads import inspect

SPECS,GROUPS,REFERENCE=review_groups()
SPEC=SPECS[0]
EXTRA_SPECS=[*SPECS[1:],REFERENCE/'references.json']
ROWS=[(group,row) for group,rows in GROUPS.items() for row in rows]
# C2b2 now satisfies the original object/purpose goals without changing gold.
# The original riding-posture identity residual still requires C2c.
DEFERRED_KEYS={('natural','CA:N01')}
DEFERRED=[row for group,row in ROWS if (group,row['record_id']) in DEFERRED_KEYS]
CONTROLS=[row for group,row in ROWS if (group,row['record_id']) not in DEFERRED_KEYS]


def check(row,profile='slot_lean_v2',mode='modifier'):
    ctx,goals=inspect(row,profile,mode)
    assert goals and all(g['outcome']=='met' for g in goals),(row['record_id'],profile,mode,goals)
    return ctx


class ConceptAdmissionTests(unittest.TestCase):
    def test_critical_scopes_across_layouts_and_body_modes(self):
        ids={'CA:C01','CA:C05','CA:C15','CA:C17','CA:C20','CA:N04','CA:R02','CA:R05',
             'CAD:C03','CAD:C04','CAD:C06','CAD:C09'}
        for row in CONTROLS:
            if row['record_id'] not in ids:continue
            for profile in ('slot_lean_v2','slot_lean_v1','role_bound_v1'):
                for mode in ('modifier','separate_event'):
                    if (profile,mode)==('slot_lean_v2','modifier'):continue
                    with self.subTest(record=row['record_id'],profile=profile,mode=mode):check(row,profile,mode)

    def test_nonquantified_repetition_does_not_create_editable_count(self):
        from newproj.data.slot_rewrite import rewrite_slot
        row=next(r for r in CONTROLS if r['record_id']=='CAD:C07');ctx=check(row)
        g=next(g for g in ctx.grounded_events if g.event['verb']=='kick')
        self.assertNotIn('repeat_count',g.event['slots'])
        result=rewrite_slot(ctx,g.event_ref,'/slots/repeat_count',2)
        self.assertNotEqual(result.status,'success');self.assertFalse(result.replacements)

    def test_qualified_subject_and_preparation_keep_different_np_evidence(self):
        from study_lexical_use import observe
        for rid,expected in [('CA:C17','action'),('CA:C15','unlicensed_nominal')]:
            row=next(r for r in CONTROLS if r['record_id']==rid)
            ctx,state=observe(row['caption'])
            frames=[f for f in state['plan'].nominal_frames.values() if f.get('name_span')]
            self.assertEqual(len(frames),1);self.assertEqual(frames[0]['kind'],expected)
            if expected=='unlicensed_nominal':
                self.assertTrue(frames[0]['scope_guarded'])
                self.assertFalse(any(g.event['verb']=='tap_dance' for g in ctx.grounded_events))


def case(row):
    def test(self):check(row)
    return test


for group,row in ROWS:
    test=case(row)
    if (group,row['record_id']) in DEFERRED_KEYS:test=unittest.expectedFailure(test)
    setattr(ConceptAdmissionTests,'test_'+group+'_'+row['record_id'].replace(':','_'),test)
