"""Source mapping and tracing/legacy equivalence contracts."""
import unittest

from newproj.data.motion_event_parser import parse_motion_text_events
from newproj.data.slot_provenance import parse_motion_text_events_traced


class SourceContextTests(unittest.TestCase):
    def test_legacy_projection_and_original_local_text(self):
        text = "A person walks backward while waving the left hand."
        _, old = parse_motion_text_events(text, open_vocab=True, use_caption_nlp=True)
        trace = parse_motion_text_events_traced(text, open_vocab=True, use_caption_nlp=True)
        self.assertEqual([e.to_dict() for e in old], [e.event for e in trace.grounded_events])
        self.assertEqual(trace.grounded_events[0].raw_local_text, "walks backward")
        self.assertEqual(trace.grounded_events[0].event["local_text"], "walk backward")

    def test_unicode_and_raw_line_offsets(self):
        text = "  🙂 The woman waves her LEFT hand.  \r\n"
        trace = parse_motion_text_events_traced(text, open_vocab=True, use_caption_nlp=True)
        source = trace.source_context
        start, end = source["caption_raw_line_span"]
        self.assertEqual(text[start:end], source["caption"])
        for e in trace.grounded_events:
            a, b = e.raw_local_caption_span
            self.assertEqual(e.raw_local_text, source["caption"][a:b])

    def test_tagged_alignment_is_not_length_only(self):
        trace = parse_motion_text_events_traced("she waves left#he/PRON wave/VERB left/ADV#0#0", open_vocab=True)
        self.assertEqual(trace.source_context["alignment_status"], "unaligned")
        self.assertTrue(all(e.raw_local_text is None for e in trace.grounded_events))

    def test_empty_allowlist_and_identity(self):
        text = "she waves her left hand."
        trace = parse_motion_text_events_traced(text, open_vocab=True, allowed_verbs=[])
        self.assertEqual(trace.grounded_events, ())
        a = parse_motion_text_events_traced(text, source_id="a", open_vocab=True)
        b = parse_motion_text_events_traced(text, source_id="b", open_vocab=True)
        self.assertNotEqual(a.grounded_events[0].event_ref, b.grounded_events[0].event_ref)

    def test_snapshots_are_detached(self):
        trace = parse_motion_text_events_traced("she waves her left hand.", open_vocab=True)
        exported = trace.to_dict()
        exported["grounded_events"][0]["event"]["slots"].clear()
        self.assertTrue(trace.grounded_events[0].event["slots"])


class SlotWriterTraceTests(unittest.TestCase):
    def parse(self, text, **kwargs):
        return parse_motion_text_events_traced(text, open_vocab=True, use_caption_nlp=True, **kwargs)

    def test_side_and_target_are_distinct_occurrences(self):
        context = self.parse("The man raises his right arm to the left shoulder.")
        slots = context.grounded_events[0].slot_provenance
        self.assertEqual(slots["/slots/side"]["evidence"][0]["source_text"], "right")
        self.assertEqual(slots["/slots/target_side"]["evidence"][0]["source_text"], "left")
        self.assertEqual(slots["/slots/side"]["capability"], "candidate")

    def test_normalized_direction_and_shared_manner(self):
        slots = self.parse("The man walks back.").grounded_events[0].slot_provenance
        self.assertEqual(slots["/slots/direction"]["normalized_value"], "backward")
        self.assertEqual(slots["/slots/direction"]["evidence"][0]["source_text"], "back")
        self.assertIn("/slots/manner/0", slots["/slots/direction"]["shared_with"])

    def test_direction_overwrites_retained_in_history(self):
        event = self.parse("The man moves his arm up and down.").grounded_events[0]
        candidates = [x["value"] for x in event.history if x.get("key") == "direction" and x["operation"]=="recognize"]
        self.assertEqual(candidates, ["up","down"])
        self.assertEqual(event.slot_provenance["/slots/direction"]["evidence"][0]["source_text"], "down")

    def test_duplicate_body_parts_all_sources_and_manner_occurrences(self):
        event = self.parse("The man waves his hand and hand slowly slowly.").grounded_events[0]
        self.assertEqual(len(event.slot_provenance["/slots/body_parts/0"]["evidence"]), 2)
        a=event.slot_provenance["/slots/manner/0"]["evidence"][0]["caption_span"]
        b=event.slot_provenance["/slots/manner/1"]["evidence"][0]["caption_span"]
        self.assertNotEqual(a,b)

    def test_derived_side_not_a_fabricated_both_literal(self):
        slots=self.parse("The man waves his left hand and right hand.").grounded_events[0].slot_provenance
        self.assertEqual(slots["/slots/side"]["origin"], "derived")
        self.assertEqual(slots["/slots/side"]["capability"], "blocked")

    def test_count_unit_evidence_and_inherited_parts(self):
        event=self.parse("The man waves his left hand three times.").grounded_events[0]
        self.assertEqual(event.slot_provenance["/slots/repeat_count"]["evidence"][0]["source_text"], "three times")
        context=self.parse("The woman waves her left hand and then does the same motion.")
        field=context.grounded_events[1].field_provenance["/parts_hint"]
        self.assertEqual(field["origin"], "inherited")
        self.assertEqual(field["depends_on"][0]["event_ref"], context.grounded_events[0].event_ref)

    def test_actual_preprocessing_with_default_flag(self):
        trace=parse_motion_text_events_traced("she waves her left hand.", open_vocab=True)
        self.assertEqual(trace.source_context["actual_nlp"]["input"], "actual_caption_nlp")


if __name__ == "__main__":
    unittest.main()
