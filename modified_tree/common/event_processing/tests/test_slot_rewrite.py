"""Strict edits, context checks and natural counterexamples."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from newproj.data.slot_provenance import parse_motion_text_events_traced as parse
from newproj.data.slot_rewrite import rewrite_slot, rewrite_slot_text, _map_span


class SlotRewriteTests(unittest.TestCase):
    def ctx(self, text, **kwargs):
        return parse(text, open_vocab=True, use_caption_nlp=True, **kwargs)

    def edit(self, text, key, new, index=0, **kwargs):
        context = self.ctx(text, **kwargs)
        return rewrite_slot(context, context.grounded_events[index].event_ref, "/slots/"+key, new)

    def test_side_case_and_input_unchanged(self):
        c=self.ctx("The woman waves her LEFT hand.")
        before=c.to_dict()
        r=rewrite_slot(c,c.grounded_events[0].event_ref,"/slots/side","right")
        self.assertEqual(r.status,"success")
        self.assertEqual(r.rewritten_text,"The woman waves her RIGHT hand.")
        self.assertEqual(r.updated_event.event["parts_hint"],["rhand"])
        self.assertEqual(c.to_dict(),before)

    def test_target_side_only(self):
        r=self.edit("The man raises his right arm to the left shoulder.","target_side","right")
        self.assertEqual(r.status,"success")
        self.assertEqual(r.updated_event.event["slots"]["side"],"right")
        self.assertEqual(r.updated_event.event["slots"]["target_side"],"right")

    def test_count_singular_and_unchanged_subsequent_event(self):
        r=self.edit("The man waves his left hand three times and then sits down.","repeat_count",1)
        self.assertEqual(r.status,"success")
        self.assertIn("one time",r.rewritten_text)
        self.assertEqual(len(r.event_map),2)
        self.assertEqual(r.updated_context.grounded_events[1].event["verb"],"sit")

    def test_digits_spaces_and_case_preserved(self):
        for text, phrase in [("The man waves his left hand 3  times.","1  time"),
                             ("The man waves his left hand THREE TIMES.","ONE TIME")]:
            r=self.edit(text,"repeat_count",1)
            self.assertEqual(r.status,"success")
            self.assertIn(phrase,r.rewritten_text)

    def test_second_same_verb_and_unicode_binding(self):
        text="🙂 A person waves the left hand and then waves the right hand."
        r=self.edit(text,"side","left",1)
        self.assertEqual(r.status,"success")
        self.assertEqual(r.rewritten_text,"🙂 A person waves the left hand and then waves the left hand.")
        self.assertEqual(len(r.event_map),2)

    def test_serialization_and_sequential_edit(self):
        c=self.ctx("The man waves his left hand three times.")
        serialized=json.loads(json.dumps(c.to_dict()))
        r=rewrite_slot(serialized,c.grounded_events[0].event_ref,"/slots/side","right")
        self.assertEqual(r.status,"success")
        nxt=rewrite_slot(r.updated_context,r.updated_event.event_ref,"/slots/repeat_count",2)
        self.assertEqual(nxt.status,"success")
        stale=rewrite_slot(r.updated_context,c.grounded_events[0].event_ref,"/slots/repeat_count",2)
        self.assertEqual(stale.status,"unsupported_binding")

    def test_noop_and_bad_value_types(self):
        text="The man waves his left hand three times."
        self.assertEqual(self.edit(text,"repeat_count",3).status,"no_change")
        for val in [True,False,2.0,0,-1,11,None,"two",float("nan"),set([2])]:
            r=self.edit(text,"repeat_count",val)
            self.assertEqual(r.status,"unsupported_replacement")
            self.assertIsNone(r.updated_event)
            json.dumps(r.to_dict(),allow_nan=False)

    def test_context_mutation_and_fake_source(self):
        c=self.ctx("The man waves his left hand.")
        for mutation in ["slot","span","caption"]:
            data=c.to_dict()
            if mutation=="slot": data["grounded_events"][0]["event"]["slots"]["side"]="right"
            elif mutation=="span": data["grounded_events"][0]["slot_provenance"]["/slots/side"]["edit_spans"]=[[0,3]]
            else: data["source_context"]["caption"]="different"
            r=rewrite_slot(data,c.grounded_events[0].event_ref,"/slots/side","right")
            self.assertEqual(r.status,"invalid_source_context")

    def test_filtered_and_closed_profiles(self):
        for c in [self.ctx("The man raises his left hand, holding it above his head.",allowed_verbs=["raise"]),
                  parse("The man waves his left hand.",open_vocab=False,use_caption_nlp=True)]:
            r=rewrite_slot(c,c.grounded_events[0].event_ref,"/slots/side","right")
            self.assertEqual(r.reason_code,"unsupported_validation_profile")

    def test_inherited_parts_and_slot_refused(self):
        r=self.edit("The woman waves her left hand and then does the same motion.","side","right")
        self.assertEqual(r.reason_code,"cross_event_parts_dependency")
        c=self.ctx("The man raises his left hand and then raises it again.")
        if "/slots/side" in c.grounded_events[-1].slot_provenance:
            r=rewrite_slot(c,c.grounded_events[-1].event_ref,"/slots/side","right")
            self.assertNotEqual(r.status,"success")

    def test_direction_shared_and_cycle_not_edited(self):
        r=self.edit("The man walks back.","direction","forward")
        self.assertEqual(r.status,"overlapping_slot_dependencies")
        r=self.edit("The man moves his arm up and down.","direction","up")
        self.assertNotEqual(r.status,"success")

    def test_same_side_same_part_collision(self):
        text="The man moves his left foot to the right foot."
        for key,value in [("side","right"),("target_side","left")]:
            r=self.edit(text,key,value)
            self.assertEqual(r.reason_code,"same_side_same_part_target")

    def test_prior_hit_noun_does_not_authorize_edit(self):
        c=self.ctx("The man bends forward and places a yoga block on the floor with his right hand.")
        event=next(e for e in c.grounded_events if e.event["verb"]=="block")
        r=rewrite_slot(c,event.event_ref,"/slots/side","left")
        self.assertEqual(r.reason_code,"unverified_predicate_binding")

    def test_support_side_and_argument_clause_are_deferred(self):
        c=self.ctx("The man performs a spinning kick, pivoting on his left foot while extending his right leg high.")
        event=next(e for e in c.grounded_events if e.event["verb"]=="pivot")
        r=rewrite_slot(c,event.event_ref,"/slots/target_side","right")
        self.assertEqual(r.reason_code,"unsupported_support_side_context")
        r=self.edit("The man kneels and uses his right hand to guide the dog's head.","side","left")
        self.assertNotEqual(r.status,"success")

    def test_count_alternatives_bounds_and_unsupported_frames(self):
        for phrase in ["two or three times","at least three times","about three times",
                       "three times or so","three additional times","three separate times"]:
            r=self.edit("The man waves his left hand "+phrase+".","repeat_count",2)
            self.assertNotEqual(r.status,"success",phrase)
        r=self.edit("The man waves his left hand twice.","repeat_count",3)
        self.assertEqual(r.status,"no_editable_span")

    def test_list_child_missing_and_invalid_paths(self):
        c=self.ctx("The man waves his hand and arm.")
        ref=c.grounded_events[0].event_ref
        for path in ["/slots/body_parts/0","/slots/body_parts"]:
            self.assertEqual(rewrite_slot(c,ref,path,"foot").status,"unsupported_replacement")
        self.assertEqual(rewrite_slot(c,ref,"/children/0/slots/side","right").status,"unsupported_binding")
        self.assertEqual(rewrite_slot(c,"absent","/slots/side","right").status,"unsupported_binding")
        self.assertEqual(rewrite_slot(c,ref,"slots.side","right").reason_code,"invalid_slot_path")
        self.assertEqual(rewrite_slot(c,ref,"/slots/target_side","right").reason_code,"slot_not_present")

    def test_text_adapter_rejects_lemma_local_and_checks_full_context(self):
        c=self.ctx("The woman waves her left hand.")
        e=c.grounded_events[0]
        bad=rewrite_slot_text(e.event["local_text"],e,"/slots/side","right",context=c)
        self.assertEqual(bad.status,"invalid_source_context")
        r=rewrite_slot_text(e.raw_local_text,e,"/slots/side","right",context=c)
        self.assertEqual(r.status,"success")
        self.assertEqual(r.rewritten_text,"waves her right hand")
        self.assertEqual(r.rewritten_caption,"The woman waves her right hand.")

    def test_parser_exception_does_not_publish_draft(self):
        c=self.ctx("The woman waves her left hand.")
        from newproj.data import slot_rewrite
        real=slot_rewrite._reparse
        def run(ctx,text=None):
            if text is not None: raise RuntimeError("synthetic backend failure")
            return real(ctx,text)
        with patch.object(slot_rewrite,"_reparse",run):
            r=rewrite_slot(c,c.grounded_events[0].event_ref,"/slots/side","right")
        self.assertEqual(r.status,"rewrite_validation_failed")
        self.assertIsNone(r.rewritten_text)
        self.assertIsNone(r.updated_context)

    def test_runtime_change_rejected(self):
        c=self.ctx("The woman waves her left hand.")
        with patch("newproj.data.slot_rewrite.runtime_fingerprint",return_value={"changed":True}):
            r=rewrite_slot(c,c.grounded_events[0].event_ref,"/slots/side","right")
        self.assertEqual(r.reason_code,"runtime_fingerprint_changed")

    def test_coordinate_mapping_multiple_patches(self):
        patches=[{"old_start":2,"old_end":4,"new_text":"abcdef"},
                 {"old_start":8,"old_end":9,"new_text":"xy"}]
        self.assertEqual(_map_span([10,12],patches),[15,17])
        with self.assertRaises(ValueError): _map_span([3,4],patches)


if __name__ == "__main__":
    unittest.main()
