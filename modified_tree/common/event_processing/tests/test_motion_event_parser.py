"""Text-only regression tests for motion event parsing rules."""

from __future__ import annotations

import unittest

from newproj.data.motion_event_parser import _open_vocab_verb_lemma, parse_motion_text_events
from newproj.active_parts import event_to_active_parts_mask4


def parse_tagged(caption: str, tags: str, **kwargs):
    """Parse a deterministic tagged caption without optional NLP dependencies."""

    _, events = parse_motion_text_events(f"{caption}#{tags}#0.0#0.0", **kwargs)
    return events


class MotionEventParserRulesTest(unittest.TestCase):
    """Cover semantic rules mined from the text-event pilot annotations."""

    def test_infix_before_after_relations_are_semantic(self):
        events = parse_tagged(
            "a person kicks before standing",
            "a/DET person/NOUN kick/VERB before/ADP stand/VERB",
        )
        self.assertEqual([event.verb for event in events], ["kick", "stand"])
        self.assertEqual(events[1].relation_to_prev, "after")

        events = parse_tagged(
            "a person turns after sitting",
            "a/DET person/NOUN turn/VERB after/ADP sit/VERB",
        )
        self.assertEqual([event.verb for event in events], ["turn", "sit"])
        self.assertEqual(events[1].relation_to_prev, "before")

    def test_plain_and_is_relation_neutral(self):
        events = parse_tagged(
            "a person punches and kicks",
            "a/DET person/NOUN punch/VERB and/CCONJ kick/VERB",
        )
        self.assertEqual([event.relation_to_prev for event in events], [None, None])

        events = parse_tagged(
            "a person walks whilst bouncing a ball",
            "a/DET person/NOUN walk/VERB whilst/SCONJ bounce/VERB a/DET ball/NOUN",
        )
        self.assertEqual(events[1].relation_to_prev, "parallel")

    def test_discourse_after_is_not_inverted_like_infix_after(self):
        events = parse_tagged(
            "they pump a fist. after that they shoot a bow",
            "they/PRON pump/VERB a/DET fist/NOUN after/ADP that/DET they/PRON shoot/VERB a/DET bow/NOUN",
        )
        self.assertEqual([event.verb for event in events], ["pump", "shoot"])
        self.assertEqual(events[1].relation_to_prev, "after")

    def test_direct_repeat_count_is_a_slot(self):
        events = parse_tagged(
            "a person punches three times while walking forward",
            "a/DET person/NOUN punch/VERB three/NUM time/NOUN while/SCONJ walk/VERB forward/ADV",
        )
        self.assertEqual([event.verb for event in events], ["punch", "walk"])
        self.assertEqual(events[0].slots.get("repeat_count"), 3)
        self.assertEqual(events[1].relation_to_prev, "parallel")

    def test_counter_clockwise_is_not_overwritten(self):
        events = parse_tagged(
            "a person turns counter clockwise",
            "a/DET person/NOUN turn/VERB counter/ADV clockwise/NOUN",
        )
        self.assertEqual(events[0].slots.get("direction"), "counterclockwise")

    def test_contextual_noun_and_control_false_triggers_are_suppressed(self):
        cases = [
            (
                "the person is waiting for his ride",
                "the/DET person/NOUN is/AUX wait/VERB for/ADP his/DET ride/NOUN",
                [],
            ),
            (
                "following this they raise an arm",
                "follow/VERB this/DET they/PRON raise/VERB an/DET arm/NOUN",
                ["raise"],
            ),
            (
                "they proceed to put it down",
                "they/PRON proceed/VERB to/PART put/VERB it/PRON down/ADV",
                ["put"],
            ),
            (
                "they draw an open circular motion",
                "they/PRON draw/VERB an/DET open/ADJ circular/ADJ motion/NOUN",
                ["draw"],
            ),
            (
                "they pick up the intensity then jog",
                "they/PRON pick/VERB up/ADP the/DET intensity/NOUN then/ADV jog/VERB",
                ["jog"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                self.assertEqual([event.verb for event in parse_tagged(caption, tags)], expected)

    def test_asserted_action_nouns_and_participles_are_retained(self):
        cases = [
            (
                "a person begins a walking motion",
                "a/DET person/NOUN begin/VERB a/DET walk/NOUN motion/NOUN",
                "walk",
            ),
            (
                "a person makes a drinking motion",
                "a/DET person/NOUN make/VERB a/DET drinking/NOUN motion/NOUN",
                "drink",
            ),
            (
                "a standing figure waves",
                "a/DET stand/VERB figure/NOUN wave/VERB",
                "stand",
            ),
            (
                "a person is steadying their body",
                "a/DET person/NOUN is/AUX steady/VERB their/DET body/NOUN",
                "steady",
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                self.assertIn(expected, [event.verb for event in parse_tagged(caption, tags)])

    def test_open_vocab_discovery_is_separate_from_parts_dictionary(self):
        cases = [
            (
                "a person is combing their hair",
                "a/DET person/NOUN is/AUX comb/VERB their/DET hair/NOUN",
                ["comb"],
            ),
            (
                "a person tries to curtsey and stands",
                "a/DET person/NOUN try/VERB to/PART curtsey/VERB and/CCONJ stand/VERB",
                ["curtsey", "stand"],
            ),
            (
                "they spring upward then get up",
                "they/PRON spring/VERB upward/ADV then/ADV get/VERB up/ADV",
                ["spring", "get_up"],
            ),
            (
                "they sing while swinging",
                "they/PRON sing/VERB while/SCONJ swing/VERB",
                ["sing", "swing"],
            ),
            (
                "they are springing upwards",
                "they/PRON be/AUX springing/NOUN upwards/ADV",
                ["spring"],
            ),
            (
                "the right arm reaches down to support the body",
                "the/DET right/ADJ arm/NOUN reach/VERB down/ADV to/PART support/VERB the/DET body/NOUN",
                ["reach", "support"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], expected)

        events = parse_tagged(
            "the person is waiting for his ride",
            "the/DET person/NOUN is/AUX wait/VERB for/ADP his/DET ride/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events, [])

        events = parse_tagged(
            "they begin to walk and move rightward",
            "they/PRON begin/VERB to/PART walk/VERB and/CCONJ move/VERB rightward/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "move"])

        events = parse_tagged(
            "they grab something while combing their hair",
            "they/PRON grab/VERB something/NOUN while/SCONJ comb/VERB their/DET hair/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["grab", "comb"])

        events = parse_tagged(
            "they say something and think",
            "they/PRON say/VERB something/NOUN and/CCONJ think/VERB",
            open_vocab=True,
        )
        self.assertEqual(events, [])

        events = parse_tagged(
            "they look like they are going to drink something",
            "they/PRON look/VERB like/SCONJ they/PRON be/AUX go/VERB to/PART drink/VERB something/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events, [])

        events = parse_tagged(
            "they look like they are going to drink something",
            "they/PRON look/VERB like/SCONJ they/PRON is/AUX go/VERB to/PART drink/VERB something/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events, [])

        events = parse_tagged(
            "the person appears to walk upstairs",
            "the/DET person/NOUN appears/NOUN to/PART walk/NOUN upstairs/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])
        self.assertEqual(events[0].parts_hint, ["lower"])
        self.assertNotIn("body_parts", events[0].slots)
        self.assertEqual(
            event_to_active_parts_mask4(events[0].to_dict()),
            [False, False, False, True],
        )

    def test_take_counted_steps_yields_step_not_take(self):
        events = parse_tagged(
            "a person takes two steps back",
            "a/DET person/NOUN take/VERB two/NUM step/NOUN back/ADV",
        )
        self.assertEqual([event.verb for event in events], ["step"])
        self.assertEqual(events[0].slots.get("repeat_count"), 2)

        events = parse_tagged(
            "they run in place before taking two steps back",
            "they/PRON run/VERB in/ADP place/NOUN before/ADP take/VERB two/NUM step/NOUN back/ADV",
        )
        self.assertEqual([event.verb for event in events], ["run", "step"])
        self.assertEqual(events[1].slots.get("repeat_count"), 2)

        events = parse_tagged(
            "they climb four steps",
            "they/PRON climb/VERB four/NUM step/VB_HEUR",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["climb"])

    def test_counted_step_noun_after_back_up_does_not_split_event(self):
        caption = (
            "a person casually walks forwards, turns around, walks back, "
            "turns to the left, and backs up a few steps while raising both "
            "forearms level with the floor."
        )
        _, events = parse_motion_text_events(
            caption, open_vocab=True, use_caption_nlp=True
        )
        self.assertEqual(
            [event.verb for event in events],
            ["walk", "turn", "walk", "turn", "back", "raise"],
        )
        self.assertEqual(events[4].relation_to_prev, "seq")
        self.assertEqual(events[4].parts_hint, ["lower"])
        self.assertEqual(events[4].slots.get("direction"), "backward")
        self.assertNotIn("terrain", events[4].slots)
        self.assertEqual(events[5].relation_to_prev, "parallel")

        events = parse_tagged(
            "the person backs up three steps",
            "the/DET person/NOUN back/VERB up/ADP three/NUM step/VB_HEUR",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["back"])
        self.assertEqual(events[0].parts_hint, ["lower"])

    def test_back_and_step_keep_distinct_grammatical_roles(self):
        cases = [
            ("a person walks back then stands up", ["walk", "stand_up"]),
            ("a person backs up while raising both arms", ["back", "raise"]),
            ("a person steps back then walks forward", ["step", "walk"]),
            ("a person takes two steps back", ["step"]),
            (
                "a person is sitting, stands up, steps out, turns around, step back and sits down",
                ["sit", "stand_up", "step", "turn", "step", "sit"],
            ),
            ("the person bends down and then back up", ["bend"]),
            ("a person points at the back of their head", ["point"]),
            ("a person stands with their back to the camera", ["stand"]),
        ]
        for caption, expected in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption, open_vocab=True, use_caption_nlp=True
                )
                self.assertEqual([event.verb for event in events], expected)

        for caption in (
            "a person points at the back of their head",
            "a person stands with their back to the camera",
        ):
            _, events = parse_motion_text_events(
                caption, open_vocab=True, use_caption_nlp=True
            )
            self.assertNotIn("direction", events[0].slots)
            self.assertNotIn("back", events[0].slots.get("manner", []))

        _, events = parse_motion_text_events(
            "a person walks back then stands up",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[0].slots.get("direction"), "backward")

        _, events = parse_motion_text_events(
            "a person skips several steps to the right, several steps to the left",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["skip", "step"])

    def test_locomotion_step_units_are_not_duplicate_events(self):
        events = parse_tagged(
            "they climb up four steps then walk down the steps",
            "they/PRON climb/VERB up/ADV four/NUM step/VB_HEUR then/ADV walk/VERB down/ADV the/DET step/VB_HEUR",
        )
        self.assertEqual([event.verb for event in events], ["climb", "walk"])
        self.assertEqual(events[0].slots.get("repeat_count"), 4)
        self.assertEqual(events[0].parts_hint, ["lower"])

        events = parse_tagged(
            "they step on it and step over it then repeat one more step",
            "they/PRON step/NOUN on/ADP it/PRON and/CCONJ step/NOUN over/ADP it/PRON then/ADV repeat/VERB one/NUM more/ADJ step/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["step", "step", "step"])
        self.assertEqual(events[2].slots.get("repeat_count"), 1)

    def test_anaphoric_repetition_recovers_prior_action_conservatively(self):
        events = parse_tagged(
            "they put their arms out then pump a fist then do the arms-out thing again and then the fist once more",
            "they/PRON put/VERB their/DET arm/NOUN out/ADV then/ADV pump/VERB a/DET fist/NOUN then/ADV do/VERB the/DET arms-out/NOUN thing/NOUN again/ADV and/CCONJ then/ADV the/DET fist/NOUN once/ADV more/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["put", "pump", "put", "pump"])
        self.assertEqual(events[2].slots.get("repeat_text"), "again")
        self.assertIsNone(events[2].slots.get("repeat_count"))
        self.assertEqual(events[3].slots.get("repeat_text"), "once more")
        self.assertEqual(events[3].slots.get("repeat_count"), 1)
        self.assertTrue(events[2].local_text.startswith("do"))

        events = parse_tagged(
            "they wave then wave again",
            "they/PRON wave/VERB then/ADV wave/VERB again/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["wave", "wave"])

        events = parse_tagged(
            "a person claps then does it again",
            "a/DET person/NOUN clap/VERB then/ADV does/VBZ it/PRON again/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["clap", "clap"])

    def test_same_phrase_with_again_emits_one_repeat_and_preserves_source_span(self):
        record, events = parse_motion_text_events(
            "a person swings their right hand, then does the same thing again",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["swing", "swing"])
        self.assertEqual(events[1].slots.get("repeat_text"), "again")
        self.assertTrue(events[1].slots.get("anaphoric_repeat"))
        self.assertEqual(events[1].local_text, "does the same thing again")
        for event in events:
            self.assertEqual(
                event.local_text,
                " ".join(record.lemma_tokens[event.local_start : event.local_end + 1]),
            )

        _, events = parse_motion_text_events(
            "a person runs then does the same thing",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["run", "run"])

        _, events = parse_motion_text_events(
            "a person waves then waves again",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["wave", "wave"])

    def test_empty_local_span_fallback_uses_source_tokens_not_canonical_label(self):
        record, events = parse_motion_text_events(
            "a person reaches in front, then to the side and makes circle motions with each hand",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["reach", "make", "circle"])
        self.assertEqual(events[1].local_text, "makes")
        for event in events:
            self.assertEqual(
                event.local_text,
                " ".join(record.lemma_tokens[event.local_start : event.local_end + 1]),
            )

    def test_closed_class_direction_and_color_surfaces_are_not_predicates(self):
        cases = [
            ("the red arm moves", ["move"]),
            ("a person raises both arms outwards", ["raise"]),
            ("a person walks during the conversation", ["walk"]),
            ("a person turns inwards", ["turn"]),
            ("this person walks", ["walk"]),
            ("perhaps a person jumps", ["jump"]),
            ("a person sits and afterwards walks back", ["sit", "walk"]),
            ("the blue colored leg bends", ["bend"]),
            ("the blue color hand moves", ["move"]),
        ]
        for caption, expected in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], expected)

        _, events = parse_motion_text_events(
            "a person colors a page",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["color"])

        _, events = parse_motion_text_events(
            "jump",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["jump"])

    def test_guarded_open_vocab_morphology_preserves_lexical_bases(self):
        expected = {
            "alternating": "alternate",
            "continued": "continue",
            "driving": "drive",
            "losing": "lose",
            "completed": "complete",
            "lying": "lie",
            "tying": "tie",
            "calling": "call",
            "called": "call",
            "adding": "add",
            "telling": "tell",
            "missing": "miss",
            "expressed": "express",
            "mimicking": "mimic",
            "increasing": "increase",
            "created": "create",
            "causing": "cause",
            "angling": "angle",
            "exaggerated": "exaggerate",
            "organizing": "organize",
            "skating": "skate",
            "surprised": "surprise",
            "excited": "excite",
            "arguing": "argue",
            "including": "include",
            "demonstrating": "demonstrate",
            "sneezing": "sneeze",
            "celebrating": "celebrate",
            "simulating": "simulate",
            "indicating": "indicate",
            "engaging": "engage",
            "nudging": "nudge",
            "examining": "examine",
            "replacing": "replace",
            "choking": "choke",
            "reclining": "recline",
            "locating": "locate",
            "trembling": "tremble",
            "comparing": "compare",
            "wrestling": "wrestle",
        }
        for surface, lemma in expected.items():
            with self.subTest(surface=surface):
                self.assertEqual(_open_vocab_verb_lemma(surface), lemma)

        counterexamples = {
            "mixing": "mix",
            "fixing": "fix",
            "walking": "walk",
            "talking": "talk",
            "searching": "search",
            "running": "run",
            "sitting": "sit",
            "patting": "pat",
            "hopping": "hop",
            "flying": "fly",
            "crying": "cry",
            "trying": "try",
            "drying": "dry",
            "applying": "apply",
            "preparing": "prepar",
        }
        for surface, lemma in counterexamples.items():
            with self.subTest(surface=surface):
                self.assertEqual(_open_vocab_verb_lemma(surface), lemma)

    def test_attached_aspect_and_modality_carriers_collapse_to_complements(self):
        cases = [
            ("a person continues to walk", ["walk"], "aspect", "continue"),
            ("a person continues walking", ["walk"], "aspect", "continue"),
            ("a person begins walking", ["walk"], "aspect", "begin"),
            ("a person starts jumping", ["jump"], "aspect", "start"),
            ("a person keeps walking", ["walk"], "aspect", "keep"),
            ("a person resumes walking", ["walk"], "aspect", "resume"),
            ("a person attempts to push", ["push"], "modality", "attempt"),
            ("a person tries waving", ["wave"], "modality", "try"),
        ]
        for caption, expected, slot, value in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], expected)
                self.assertEqual(events[0].slots.get(slot), value)

        counterexamples = {
            "a person continues forward": ["continue"],
            "a person attempts a jump": ["attempt", "jump"],
            "a person helps another person stand": ["help", "stand"],
            "a person continues, then they walk": ["continue", "walk"],
        }
        for caption, expected in counterexamples.items():
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], expected)

    def test_simulation_and_evidential_carriers_promote_concrete_complements(self):
        cases = [
            ("a person pretends to fly", "fly", "simulation", "pretend"),
            ("a person pretends flying", "fly", "simulation", "pretend"),
            ("a person simulates punching", "punch", "simulation", "simulate"),
            ("a person practices throwing", "throw", "simulation", "practice"),
            ("a person appears to walk", "walk", "evidential", "appear"),
            ("a person intends to kick", "kick", "modality", "intend"),
        ]
        for caption, verb, slot, value in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], [verb])
                self.assertEqual(events[0].slots.get(slot), value)

        _, events = parse_motion_text_events(
            "a person pretends, then throws something",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["pretend", "throw"])
        self.assertNotIn("simulation", events[1].slots)

        _, events = parse_motion_text_events(
            "a person seems to be practicing kicking",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["kick"])
        self.assertEqual(events[0].slots.get("evidential"), "seem")
        self.assertEqual(events[0].slots.get("simulation"), "practice")

        _, events = parse_motion_text_events(
            "a person continues to start jumping",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["jump"])
        self.assertEqual(events[0].slots.get("aspect"), "start")
        self.assertEqual(
            events[0].slots.get("aspect_chain"), ["continue", "start"]
        )

    def test_body_part_purpose_carrier_becomes_modifier_of_concrete_action(self):
        cases = [
            ("a person moves the legs to kick", "kick", "move", "lower"),
            ("a person lifts a leg to kick", "kick", "lift", "lower"),
            ("a person raises both arms to wave", "wave", "raise", "arms"),
            ("a person moves the right hand to touch the head", "touch", "move", "hands"),
        ]
        for caption, core, carrier, effector in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], [core])
                self.assertEqual(events[0].slots.get("effector"), effector)
                modifier = events[0].slots["modifier_actions"][0]
                self.assertEqual(modifier["verb"], carrier)
                self.assertEqual(
                    modifier["construction"], "body_part_purpose_carrier"
                )

        counterexamples = {
            "a person moves forward to kick a ball": ["move", "kick"],
            "a person moves the legs then kicks": ["move", "kick"],
            "a person moves the legs, then kicks": ["move", "kick"],
        }
        for caption, expected in counterexamples.items():
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], expected)

    def test_termination_carrier_keeps_core_and_records_affected_action(self):
        cases = [
            ("a person stops punching", "stop", "punch", ["lhand", "rhand"]),
            ("a person finishes walking", "finish", "walk", ["lower"]),
            ("a person ceases walking", "cease", "walk", ["lower"]),
            ("a person quits walking", "quit", "walk", ["lower"]),
        ]
        for caption, core, complement, parts in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], [core])
                self.assertEqual(
                    events[0].slots["complement_action"]["verb"], complement
                )
                self.assertEqual(events[0].parts_hint, parts)

        _, events = parse_motion_text_events(
            "a person stops to wave",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["stop", "wave"])
        self.assertEqual(events[1].relation_to_prev, "seq")

        _, events = parse_motion_text_events(
            "a person punches with the right hand, then stops punching",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["punch", "stop"])
        self.assertEqual(events[1].parts_hint, ["rhand"])

    def test_asserted_atomic_action_nouns_are_bounded_and_canonicalized(self):
        cases = [
            ("a person does a handstand", "handstand"),
            ("a person did a cart wheel", "cartwheel"),
            ("the person does multiple push-ups", "push_up"),
            ("person is doing situps", "sit_up"),
            ("the person is trying to do a handstand", "handstand"),
        ]
        for caption, expected in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], [expected])
                self.assertTrue(events[0].slots.get("asserted_action_noun"))

        deferred_or_negative = [
            "a person is doing yoga",
            "a person is doing parkour",
            "a person does not do a handstand",
            "a person fails to do a handstand",
            "a person attempts to do a handstand",
            "a person readies to do a handstand and fails",
            "a person pushes up like doing a push-up",
            "half moon walk in an anticlockwise direction",
        ]
        for caption in deferred_or_negative:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertNotIn(
                    "handstand",
                    [event.verb for event in events],
                )
                self.assertNotIn(
                    "cartwheel",
                    [event.verb for event in events],
                )
                self.assertNotIn(
                    "push_up",
                    [event.verb for event in events],
                )
                self.assertNotIn(
                    "sit_up",
                    [event.verb for event in events],
                )

    def test_explicit_hand_side_repairs_only_an_opposite_single_hand_hint(self):
        _, events = parse_motion_text_events(
            "a person waves with their right hand, then waves with their left",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["wave", "wave"])
        self.assertEqual(events[0].parts_hint, ["rhand"])
        self.assertEqual(events[1].slots.get("side"), "left")
        self.assertEqual(events[1].parts_hint, ["lhand"])

        _, events = parse_motion_text_events(
            "a person waves with their right hand, then waves again",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[1].parts_hint, ["rhand"])

        _, events = parse_motion_text_events(
            "a person raises both hands and moves them to the left",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(
            {part for part in events[-1].parts_hint if part in {"lhand", "rhand"}},
            {"lhand", "rhand"},
        )

        _, events = parse_motion_text_events(
            "a person picks something up with their left hand, then picks "
            "something up with their right and pours it",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["pick_up", "pick_up", "pour"])
        self.assertEqual(events[1].parts_hint, ["rhand"])
        self.assertEqual(events[2].parts_hint, ["rhand"])
        self.assertEqual(events[2].slots.get("side"), "right")

    def test_light_take_is_subsumed_only_by_audited_action_nouns(self):
        positive_cases = {
            "a person takes a drink with one hand": "drink",
            "a person takes a sharp turn left": "turn",
            "a person takes a long stride forward": "stride",
            "a person takes a sitting pose": "sit",
            "a person takes hold of a handrail": "hold",
            "a person is taken off balance": "balance",
        }
        for caption, action in positive_cases.items():
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertNotIn("take", [event.verb for event in events])
                event = next(event for event in events if event.verb == action)
                self.assertTrue(event.local_text.startswith("take"))

        negative_cases = [
            "the person takes their turn and jumps",
            "the person takes a shower turning the water on",
            "she takes a call, holding the phone",
            "a person takes a dart and throws it",
        ]
        for caption in negative_cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertIn("take", [event.verb for event in events])

    def test_light_verb_nominal_action_owns_its_local_span(self):
        events = parse_tagged(
            "they stop before making a 180 degree turn",
            "they/PRON stop/VERB before/ADP make/VERB a/DET 180/NUM degree/NOUN turn/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stop", "turn"])
        self.assertEqual(events[0].local_text, "stop")
        self.assertEqual(events[1].local_text, "make a 180 degree turn")

    def test_negated_predicate_is_not_emitted(self):
        events = parse_tagged(
            "they do not walk but wave",
            "they/PRON do/AUX not/PART walk/VERB but/CCONJ wave/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["wave"])

    def test_open_vocab_part_priors_and_posture_parts(self):
        events = parse_tagged(
            "they kneel and unravel something",
            "they/PRON kneel/VERB and/CCONJ unravel/VERB something/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["spine", "lower"])
        self.assertEqual(events[1].parts_hint, ["lhand", "rhand"])

        events = parse_tagged(
            "they hold a baby and rock them",
            "they/PRON hold/VERB a/DET baby/NOUN and/CCONJ rock/VERB them/PRON",
        )
        self.assertEqual(events[1].parts_hint, ["lhand", "rhand"])

    def test_detailed_pose_uses_realized_component_predicates(self):
        events = parse_tagged(
            "they pose with the right arm extended and left hand held forward",
            "they/PRON pose/VERB with/ADP the/DET right/ADJ arm/NOUN extend/VERB and/CCONJ left/ADJ hand/NOUN hold/VERB forward/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["extend", "hold"])

        events = parse_tagged(
            "they stop and pose",
            "they/PRON stop/VERB and/CCONJ pose/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stop", "pose"])

    def test_posture_nouns_do_not_fire_from_adjective_tags(self):
        events = parse_tagged(
            "they crouch into a squat position near the lower torso",
            "they/PRON crouch/VERB into/ADP a/DET squat/ADJ position/NOUN near/ADP the/DET lower/ADJ torso/NOUN",
        )
        self.assertEqual([event.verb for event in events], ["crouch"])

    def test_look_to_direction_is_an_event_but_look_like_is_not(self):
        events = parse_tagged(
            "they look to their right",
            "they/PRON look/VERB to/ADP their/DET right/NOUN",
        )
        self.assertEqual([event.verb for event in events], ["look"])
        events = parse_tagged(
            "they look like a statue",
            "they/PRON look/VERB like/SCONJ a/DET statue/NOUN",
        )
        self.assertEqual(events, [])

    def test_explicit_effector_refines_parts_hint(self):
        cases = [
            (
                "a person punches with the right arm",
                "a/DET person/NOUN punch/VERB with/ADP the/DET right/ADJ arm/NOUN",
                ["rhand"],
            ),
            (
                "a person puts their right foot forward",
                "a/DET person/NOUN put/VERB their/DET right/ADJ foot/NOUN forward/ADV",
                ["lower"],
            ),
            (
                "a person raises one knee",
                "a/DET person/NOUN raise/VERB one/NUM knee/NOUN",
                ["lower"],
            ),
            (
                "a person crawls using the right hand",
                "a/DET person/NOUN crawl/VERB use/VERB the/DET right/ADJ hand/NOUN",
                ["lower", "rhand"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags)
                self.assertEqual(events[0].parts_hint, expected)

    def test_object_location_does_not_set_body_side(self):
        events = parse_tagged(
            "they pour over the object on the left",
            "they/PRON pour/VERB over/ADP the/DET object/NOUN on/ADP the/DET left/NOUN",
        )
        self.assertNotIn("side", events[0].slots)

    def test_pos_is_soft_evidence_for_predicate_walks_and_body_part_nouns(self):
        events = parse_tagged(
            "a person walks forward, stops, walks forward again",
            "a/DET person/NOUN walk/NNS forward/ADV stop/ADJ walk/NNS forward/ADV again/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "stop", "walk"])

        events = parse_tagged(
            "they move an arm to shoulder length and regain footing",
            "they/PRON move/VERB an/DET arm/NOUN to/ADP shoulder/VERB length/NOUN and/CCONJ regain/NNS foot/VBG",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "regain"])

        events = parse_tagged(
            "they shoulder a bag",
            "they/PRON shoulder/VERB a/DET bag/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["shoulder"])

    def test_semantic_phrasal_predicates_are_canonicalized_in_open_vocab_mode(self):
        cases = [
            (
                "they pick an object up and put it away",
                "they/PRON pick/VERB an/DET object/NOUN up/ADV and/CCONJ put/VERB it/PRON away/ADV",
                ["pick_up", "put_away"],
            ),
            (
                "they stand up",
                "they/PRON stand/VERB up/ADV",
                ["stand_up"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_tagged(caption, tags, open_vocab=True)],
                    expected,
                )

    def test_light_action_frames_and_stop_complements_do_not_duplicate_events(self):
        events = parse_tagged(
            "they enter a squatting position then stand up and stop punching",
            "they/PRON enter/VERB a/DET squat/VBG position/NOUN then/ADV stand/VERB up/ADV and/CCONJ stop/VERB punch/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["squat", "stand_up", "stop"])

        events = parse_tagged(
            "they lean while taking a sip from a cup",
            "they/PRON lean/VERB while/SCONJ take/VBG a/DET sip/NOUN from/ADP a/DET cup/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["lean", "sip"])

        events = parse_tagged(
            "they makes a shallow bow before standing",
            "they/PRON makes/NOUN a/DET shallow/ADJ bow/NOUN before/ADP stand/VBG",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["bow", "stand"])

    def test_as_if_infinitive_is_hypothetical_but_finite_actions_are_retained(self):
        events = parse_tagged(
            "they lean as if to throw, lifting a leg",
            "they/PRON lean/VERB as/SCONJ if/SCONJ to/PART throw/VERB lift/VBG a/DET leg/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["lean", "lift"])

        events = parse_tagged(
            "they look as if they picked up an object and put it away",
            "they/PRON look/VERB as/SCONJ if/SCONJ they/PRON pick/VBD up/ADV an/DET object/NOUN and/CCONJ put/VBD it/PRON away/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["pick_up", "put_away"])

        events = parse_tagged(
            "they appear to open something",
            "they/PRON appear/NOUN to/PART open/NOUN something/PRON",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["open"])

        events = parse_tagged(
            "a rigid looking person flexes",
            "a/DET rigid/ADJ look/VBG person/NOUN flex/VBZ",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["flex"])

    def test_result_modifiers_and_postposed_parallel_cues_are_not_extra_sequences(self):
        events = parse_tagged(
            "they jump three times going higher each time",
            "they/PRON jump/VERB three/NUM time/NOUN go/VBG high/ADJ each/DET time/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["jump"])

        events = parse_tagged(
            "they sway while elevating their arms and swinging them at the same time",
            "they/PRON sway/VERB while/SCONJ elevate/VBG their/DET arm/NOUN and/CCONJ swing/VBG them/PRON at/ADP the/DET same/ADJ time/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.relation_to_prev for event in events], [None, "parallel", "parallel"])

        events = parse_tagged(
            "they took a bunch of steps walking forward",
            "they/PRON take/VERB a/DET bunch/NOUN of/ADP step/NOUN walk/VBG forward/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])

        events = parse_tagged(
            "they run in place starting slow then going faster",
            "they/PRON run/VERB in/ADP place/NOUN start/VERB slow/ADJ then/ADV go/VERB faster/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["run"])

    def test_action_carrier_verbs_do_not_duplicate_their_realized_action(self):
        events = parse_tagged(
            "they perform kicks while moving sideways",
            "they/PRON perform/VERB kick/NOUN while/SCONJ move/VERB sideways/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["kick", "move"])

        events = parse_tagged(
            "they use their left leg to make a large step",
            "they/PRON use/VERB their/DET left/ADJ leg/NOUN to/PART make/VERB a/DET large/ADJ step/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["step"])

    def test_generic_physical_do_and_irregular_bring_are_retained(self):
        events = parse_tagged(
            "they brought them down and did something with the left hand",
            "they/PRON brought/VERB them/PRON down/ADV and/CCONJ did/VERB something/PRON with/ADP the/DET left/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["bring", "do"])
        self.assertEqual(events[1].parts_hint, ["lhand"])

    def test_target_side_does_not_widen_explicit_effector_side(self):
        events = parse_tagged(
            "they raise their right arm to their left shoulder",
            "they/PRON raise/VERB their/DET right/ADJ arm/NOUN to/ADP their/DET left/ADJ shoulder/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["rhand"])

    def test_locomotion_and_kick_priors_exclude_passive_upper_body(self):
        for verb in ("kick", "move", "run"):
            events = parse_tagged(
                f"they {verb}",
                f"they/PRON {verb}/VERB",
                open_vocab=True,
            )
            self.assertEqual(events[0].parts_hint, ["lower"])

        events = parse_tagged(
            "they move their left hand",
            "they/PRON move/VERB their/DET left/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["lhand"])

    def test_unlexicalized_straight_limb_configuration_is_an_event(self):
        events = parse_tagged(
            "they stand with their arms straight out then lower them",
            "they/PRON stand/VERB with/ADP their/DET arms/NOUN straight/ADV out/ADV then/ADV lower/VERB them/PRON",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stand", "extend", "lower"])
        self.assertEqual(events[1].relation_to_prev, "parallel")
        self.assertEqual(set(events[1].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they spread with arms straight out",
            "they/PRON spread/VERB with/ADP arms/NOUN straight/ADV out/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["spread"])

    def test_action_noun_posture_and_separated_stand_up_are_retained(self):
        events = parse_tagged(
            "they perform a squat while lifting both arms",
            "they/PRON perform/VERB a/DET squat/NOUN while/SCONJ lift/VERB both/DET arms/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["squat", "lift"])
        self.assertEqual(events[1].relation_to_prev, "parallel")

        events = parse_tagged(
            "they stand straight up",
            "they/PRON stand/VERB straight/ADV up/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stand_up"])

    def test_same_action_proform_recovers_verb_relation_and_side(self):
        events = parse_tagged(
            "they move their right hand then do the same with their left",
            "they/PRON move/VERB their/DET right/ADJ hand/NOUN then/ADV do/VERB the/DET same/ADJ with/ADP their/DET left/ADJ",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "move"])
        self.assertEqual(events[1].relation_to_prev, "then")
        self.assertEqual(events[1].slots.get("repeat_text"), "the same")
        self.assertEqual(events[1].parts_hint, ["lhand"])

        events = parse_tagged(
            "they wiggle the right leg then shift left and do the same motion",
            "they/PRON wiggle/VERB the/DET right/ADJ leg/NOUN then/ADV shift/VERB left/ADV and/CCONJ do/VERB the/DET same/ADJ motion/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["wiggle", "shift", "wiggle"])
        self.assertEqual(events[2].relation_to_prev, "seq")

    def test_use_carrier_supplies_effector_to_concrete_action(self):
        events = parse_tagged(
            "they use their right hand to rub something",
            "they/PRON use/VERB their/DET right/ADJ hand/NOUN to/PART rub/VERB something/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["rub"])
        self.assertEqual(events[0].parts_hint, ["rhand"])

        events = parse_tagged(
            "they use their right hand to tap the left wrist",
            "they/PRON use/VERB their/DET right/ADJ hand/NOUN to/PART tap/VERB the/DET left/ADJ wrist/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["tap"])
        self.assertEqual(events[0].parts_hint, ["rhand"])

        events = parse_tagged(
            "they use their left hand to stretch their left leg",
            "they/PRON use/VERB their/DET left/ADJ hand/NOUN to/PART stretch/VERB their/DET left/ADJ leg/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"lhand", "lower"})

        events = parse_tagged(
            "they shift to the left leg",
            "they/PRON shift/VERB to/ADP the/DET left/ADJ leg/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["spine", "lower"])

    def test_action_objects_and_defensive_targets_are_not_events(self):
        events = parse_tagged(
            "they protect their head from punches with a closed fist",
            "they/PRON protect/VERB their/DET head/NOUN from/ADP punch/VERB with/ADP a/DET close/ADJ fist/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["protect"])

        events = parse_tagged(
            "they move a hand in large circles then repeat it",
            "they/PRON move/VERB a/DET hand/NOUN in/ADP large/ADJ circle/VERB then/ADV repeat/VERB it/PRON",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "repeat"])

        events = parse_tagged(
            "they use both hands to pick it up then set it down",
            "they/PRON use/VERB both/DET hands/NOUN to/PART pick/VERB it/PRON up/ADV then/ADV set/VERB it/PRON down/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["pick_up", "set"])

    def test_causative_clause_and_then_after_support_sequence(self):
        events = parse_tagged(
            "they stand with arms straight out, lets the left arm fall",
            "they/PRON stand/VERB with/ADP arms/NOUN straight/ADV out/ADV let/VERB the/DET left/ADJ arm/NOUN fall/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stand", "extend", "fall"])
        self.assertEqual(events[2].relation_to_prev, "seq")

        events = parse_tagged(
            "their arms are straight out, then after a bit they raise them",
            "their/DET arms/NOUN be/AUX straight/ADV out/ADV then/ADV after/ADP a/DET bit/NOUN they/PRON raise/VERB them/PRON",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["extend", "raise"])
        self.assertEqual(events[1].relation_to_prev, "then")

    def test_lead_foot_participle_is_retained_as_an_action(self):
        events = parse_tagged(
            "they shuffle forward leading with the left foot",
            "they/PRON shuffle/VERB forward/ADV lead/VBG with/ADP the/DET left/ADJ foot/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["shuffle", "lead"])
        self.assertEqual(events[1].relation_to_prev, "parallel")

    def test_punctuation_and_control_cues_supply_conservative_relations(self):
        events = parse_tagged(
            "they walk forward, stop, then proceed to wave",
            "they/PRON walk/VERB forward/ADV stop/VERB then/ADV proceed/VERB to/PART wave/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "stop", "wave"])
        self.assertEqual([event.relation_to_prev for event in events], [None, "seq", "then"])

        events = parse_tagged(
            "they lean back, lifting one leg in the process",
            "they/PRON lean/VERB back/ADV lift/VBG one/NUM leg/NOUN in/ADP the/DET process/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "parallel")

        events = parse_tagged(
            "they stand, the fingers are touching",
            "they/PRON stand/VERB the/DET finger/NOUN be/AUX touch/VBG",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)
        self.assertEqual(events[0].local_text, "stand")

        events = parse_tagged(
            "they sat and after get up",
            "they/PRON sit/VERB and/CCONJ after/ADV get/VERB up/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "after")

        events = parse_tagged(
            "they squat, move both hands",
            "they/PRON squat/VERB move/VERB both/DET hand/NOUN",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)

        events = parse_tagged(
            "they move their hands from being held up",
            "they/PRON move/VERB their/DET hand/NOUN from/ADP be/AUX hold/VBN up/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "before")

        events = parse_tagged(
            "they reach down to pick something up",
            "they/PRON reach/VERB down/ADV to/PART pick/VERB something/PRON up/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "seq")

    def test_explicit_anatomy_narrows_broad_part_priors(self):
        cases = [
            (
                "they move both elbows",
                "they/PRON move/VERB both/DET elbow/NOUN",
                {"lhand", "rhand"},
            ),
            (
                "they shake their waist",
                "they/PRON shake/VERB their/DET waist/NOUN",
                {"spine"},
            ),
            (
                "they bend both knees",
                "they/PRON bend/VERB both/DET knee/NOUN",
                {"lower"},
            ),
            (
                "they twist the upper torso",
                "they/PRON twist/VERB the/DET upper/ADJ torso/NOUN",
                {"spine", "lower"},
            ),
            (
                "they swim using both hands",
                "they/PRON swim/VERB use/VBG both/DET hand/NOUN",
                {"lhand", "rhand", "lower"},
            ),
            (
                "they bring both hands to their chest",
                "they/PRON bring/VERB both/DET hand/NOUN to/ADP their/DET chest/NOUN",
                {"lhand", "rhand"},
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual(set(events[0].parts_hint), expected)

        events = parse_tagged(
            "they hold their hands up to their knees",
            "they/PRON hold/VERB their/DET hand/NOUN up/ADV to/ADP their/DET knee/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

    def test_repeated_and_pronominal_actions_inherit_narrow_hand_side(self):
        events = parse_tagged(
            "they move the right arm then bring it down",
            "they/PRON move/VERB the/DET right/ADJ arm/NOUN then/ADV bring/VERB it/PRON down/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["rhand"])
        self.assertEqual(events[1].parts_hint, ["rhand"])

        events = parse_tagged(
            "they wave the right hand as if waving to a crowd then stop",
            "they/PRON wave/VERB the/DET right/ADJ hand/NOUN as/SCONJ if/SCONJ wave/VBG to/ADP a/DET crowd/NOUN then/ADV stop/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.parts_hint for event in events], [["rhand"], ["rhand"], ["rhand"]])

        events = parse_tagged(
            "they skip on the left foot while dragging the right one",
            "they/PRON skip/VERB on/ADP the/DET left/ADJ foot/NOUN while/SCONJ drag/VBG the/DET right/ADJ one/PRON",
            open_vocab=True,
        )
        self.assertEqual(events[1].parts_hint, ["lower"])

    def test_attributive_participles_and_progressive_actions_are_distinguished(self):
        events = parse_tagged(
            "they picked up a mixing bowl and put it down",
            "they/PRON pick/VERB up/ADV a/DET mixing/VERB bowl/NOUN and/CCONJ put/VERB it/PRON down/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["pick_up", "put"])
        self.assertEqual(events[1].relation_to_prev, "seq")

        events = parse_tagged(
            "they are throwing something with the right hand",
            "they/PRON be/AUX throw/VERB something/PRON with/ADP the/DET right/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["throw"])
        self.assertEqual(events[0].parts_hint, ["rhand"])

    def test_action_noun_compounds_and_carriers_use_semantic_verbs(self):
        events = parse_tagged(
            "they throw punches as if practicing fighting",
            "they/PRON throw/VERB punch/NOUN as/SCONJ if/SCONJ practicing/VERB fighting/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["punch"])

        events = parse_tagged(
            "they are doing jumping jacks",
            "they/PRON be/AUX doing/VERB jump/VERB jack/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["jumping_jack"])
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand", "lower"})

    def test_umbrella_actions_yield_to_concrete_realizations(self):
        events = parse_tagged(
            "they are moving and walking while dangling both arms",
            "they/PRON be/AUX move/VERB and/CCONJ walk/VERB while/SCONJ dangling/VERB both/DET arm/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "dangle"])

        events = parse_tagged(
            "they are warming up arms doing arm circles",
            "they/PRON be/AUX warming/VERB up/ADV arm/NOUN doing/VERB arm/NOUN circle/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["circle"])
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

    def test_small_clause_configurations_are_parallel_events(self):
        events = parse_tagged(
            "they stretch an arm out with hand at shoulder level and arms straight",
            "they/PRON stretch/VERB an/DET arm/NOUN out/ADV with/ADP hand/NOUN at/ADP shoulder/NOUN level/NOUN and/CCONJ arms/NOUN straight/ADJ",
            open_vocab=True,
        )
        self.assertEqual(
            [event.verb for event in events],
            ["stretch", "position", "straighten"],
        )
        self.assertEqual(
            [event.relation_to_prev for event in events],
            [None, "parallel", "parallel"],
        )
        self.assertEqual(set(events[2].parts_hint), {"lhand", "rhand"})

    def test_passive_limb_posture_does_not_replace_locomotion_parts(self):
        events = parse_tagged(
            "they walk forward with hands by their sides",
            "they/PRON walk/VERB forward/ADV with/ADP hand/NOUN by/ADP their/DET side/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["lower"])

        events = parse_tagged(
            "they move both hands down by their sides",
            "they/PRON move/VERB both/DET hand/NOUN down/ADV by/ADP their/DET side/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they make three lunges while moving the right hand",
            "they/PRON make/VERB three/NUM lunge/NOUN while/SCONJ move/VERB the/DET right/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["lower"])

    def test_reduced_participles_and_semantic_transitions_refine_relations(self):
        events = parse_tagged(
            "they walk right looking down",
            "they/PRON walk/VERB right/ADV looking/VERB down/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "parallel")

        events = parse_tagged(
            "they move down some step holding a rail",
            "they/PRON move/VERB down/ADV some/DET step/NOUN holding/VERB a/DET rail/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "hold"])
        self.assertEqual(events[1].relation_to_prev, "parallel")

        events = parse_tagged(
            "they turn around and run forward",
            "they/PRON turn/VERB around/ADV and/CCONJ run/VERB forward/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "seq")

        events = parse_tagged(
            "they are spinning and sometimes walking",
            "they/PRON be/AUX spinning/VERB and/CCONJ sometimes/ADV walking/VERB",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)

    def test_conservative_subsumption_keeps_explicit_actions(self):
        events = parse_tagged(
            "they practice punching",
            "they/PRON practice/VERB punching/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["punch"])

        events = parse_tagged(
            "they move both hands while walking and turning",
            "they/PRON move/VERB both/DET hand/NOUN while/SCONJ walking/VERB and/CCONJ turning/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "walk", "turn"])
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they step forward as if sneaking",
            "they/PRON step/VERB forward/ADV as/SCONJ if/SCONJ sneaking/VERB",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)

    def test_step_units_are_not_unconditionally_stair_terrain(self):
        events = parse_tagged(
            "they make three steps in a clockwise circle",
            "they/PRON make/VERB three/NUM step/NOUN in/ADP a/DET clockwise/ADJ circle/NOUN",
            open_vocab=True,
        )
        self.assertNotIn("terrain", events[0].slots)

        events = parse_tagged(
            "they climb four steps",
            "they/PRON climb/VERB four/NUM step/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].slots.get("terrain"), "stairs")

    def test_take_and_throw_action_nouns_collapse_to_semantic_events(self):
        cases = [
            (
                "they take a big jump forward",
                "they/PRON take/VERB a/DET big/ADJ jump/NOUN forward/ADV",
                ["jump"],
            ),
            (
                "they take a seat",
                "they/PRON take/VERB a/DET seat/NOUN",
                ["sit"],
            ),
            (
                "they are in a seated position",
                "they/PRON be/AUX in/ADP a/DET seat/ADJ position/NOUN",
                ["sit"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], expected)

        events = parse_tagged(
            "they use the left hand to throw a punch",
            "they/PRON use/VERB the/DET left/ADJ hand/NOUN to/PART throw/VERB a/DET punch/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["punch"])
        self.assertEqual(events[0].parts_hint, ["lhand"])

        events = parse_tagged(
            "they take a jump rope and start jumping rope",
            "they/PRON take/VERB a/DET jump/NOUN rope/NOUN and/CCONJ start/VERB jumping/VERB rope/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["take", "jump"])

    def test_boundary_nouns_and_directional_prepositions_are_not_events(self):
        events = parse_tagged(
            "they walk and jump back to the beginning",
            "they/PRON walk/VERB and/CCONJ jump/VERB back/ADV to/ADP begin/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "jump"])

        events = parse_tagged(
            "kicking foot with arms towards chest",
            "kick/VERB foot/NOUN with/ADP arm/NOUN towards/VERB chest/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["kick"])
        self.assertEqual(events[0].parts_hint, ["lower"])

        events = parse_tagged(
            "their hands are separating then separated",
            "their/DET hand/NOUN be/AUX separating/VERB then/ADV separated/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["separate", "separate"])

        events = parse_tagged(
            "they jump three separate times",
            "they/PRON jump/VERB three/NUM separate/ADJ time/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["jump"])

    def test_named_t_pose_expands_standing_active_parts(self):
        events = parse_tagged(
            "they stand in a t pose",
            "they/PRON stand/VERB in/ADP a/DET t/NOUN pose/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"spine", "lhand", "rhand", "lower"})

        events = parse_tagged(
            "they raise both arms to a t pose",
            "they/PRON raise/VERB both/DET arm/NOUN to/ADP a/DET t/NOUN pose/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

    def test_semantic_transitions_and_carried_action_nouns_refine_relations(self):
        events = parse_tagged(
            "they face forward and turn around",
            "they/PRON face/VERB forward/ADV and/CCONJ turn/VERB around/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "seq")

        events = parse_tagged(
            "they take two steps, then pivot and take 2 more steps",
            "they/PRON take/VERB two/NUM step/NOUN then/ADV pivot/VERB and/CCONJ take/VERB 2/NUM more/ADJ step/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["step", "pivot", "step"])
        self.assertEqual([event.relation_to_prev for event in events], [None, "then", "seq"])
        self.assertEqual(events[2].slots.get("repeat_count"), 2)

        events = parse_tagged(
            "they stand with arms straight out from their sides, drop their hands",
            "they/PRON stand/VERB with/ADP arm/NOUN straight/ADJ out/ADV from/ADP their/DET side/NOUN drop/VERB their/DET hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[2].relation_to_prev, "seq")

        events = parse_tagged(
            "they turn and take several steps",
            "they/PRON turn/VERB and/CCONJ take/VERB several/ADJ step/NOUN",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)

        events = parse_tagged(
            "they raise their arms, make rowing motions",
            "they/PRON raise/VERB their/DET arm/NOUN make/VERB row/VBG motion/NOUN",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)

        events = parse_tagged(
            "they raise their arms, making rowing motions",
            "they/PRON raise/VERB their/DET arm/NOUN making/VERB row/VBG motion/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[1].relation_to_prev, "parallel")

    def test_role_and_coreference_context_refine_active_parts(self):
        cases = [
            (
                "they rotate their upper body from the hips",
                "they/PRON rotate/VERB their/DET upper/ADJ body/NOUN from/ADP the/DET hip/NOUN",
                {"spine", "lower"},
            ),
            (
                "they shake their body with one arm raised",
                "they/PRON shake/VERB their/DET body/NOUN with/ADP one/NUM arm/NOUN raise/VERB",
                {"spine", "lhand", "rhand", "lower"},
            ),
            (
                "they check something on their hand",
                "they/PRON check/VERB something/PRON on/ADP their/DET hand/NOUN",
                {"lower"},
            ),
            (
                "they turn their whole body around",
                "they/PRON turn/VERB their/DET whole/ADJ body/NOUN around/ADV",
                {"lower"},
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual(set(events[0].parts_hint), expected)

        events = parse_tagged(
            "they put the right hand out then put the arm down",
            "they/PRON put/VERB the/DET right/ADJ hand/NOUN out/ADV then/ADV put/VERB the/DET arm/NOUN down/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].parts_hint, ["rhand"])

        events = parse_tagged(
            "they rest their hands on their thighs",
            "they/PRON rest/VERB their/DET hand/NOUN on/ADP their/DET thigh/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they rest with both arms down",
            "they/PRON rest/VERB with/ADP both/DET arm/NOUN down/ADV",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"spine", "lhand", "rhand", "lower"})

    def test_inflected_carriers_and_phrasal_heads_are_normalized_first(self):
        events = parse_tagged(
            "they lift a hand, making a curling motion",
            "they/PRON lift/VERB a/DET hand/NOUN making/VERB a/DET curl/VERB motion/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["lift", "curl"])

        for head in ("gets/VERB", "got/VERB", "getting/VERB"):
            with self.subTest(head=head):
                events = parse_tagged(
                    "they get up",
                    f"they/PRON {head} up/ADV",
                    open_vocab=True,
                )
                self.assertEqual([event.verb for event in events], ["get_up"])

    def test_prospective_and_transition_source_postures_are_suppressed(self):
        events = parse_tagged(
            "they prepare to seat themselves then sit",
            "they/PRON prepare/VERB to/PART seat/VERB themselves/PRON then/ADV sit/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["sit"])

        events = parse_tagged(
            "they get up from a seated position and sit down",
            "they/PRON get/VERB up/ADV from/ADP a/DET seated/ADJ position/NOUN and/CCONJ sit/VERB down/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["get_up", "sit"])

    def test_posture_complements_overlap_unrelated_actions(self):
        events = parse_tagged(
            "they throw twice from a seated position then rise",
            "they/PRON throw/VERB twice/ADV from/ADP a/DET seated/ADJ position/NOUN then/ADV rise/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["throw", "sit", "rise"])
        self.assertEqual(events[1].relation_to_prev, "parallel")

        events = parse_tagged(
            "they walk forward in a crouch then stand up",
            "they/PRON walk/VERB forward/ADV in/ADP a/DET crouch/NOUN then/ADV stand/VERB up/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "crouch", "stand_up"])
        self.assertEqual(events[1].relation_to_prev, "parallel")

    def test_optional_repeat_modifiers_are_counted(self):
        cases = [
            ("they bend three separate times", "three/NUM separate/ADJ time/NOUN", 3),
            ("they throw one more time", "one/NUM more/ADJ time/NOUN", 1),
        ]
        for caption, tail, expected in cases:
            with self.subTest(caption=caption):
                verb = "bend" if "bend" in caption else "throw"
                events = parse_tagged(
                    caption,
                    f"they/PRON {verb}/VERB {tail}",
                    open_vocab=True,
                )
                self.assertEqual(events[0].slots.get("repeat_count"), expected)

    def test_gaze_targets_do_not_replace_orientation_parts(self):
        for caption, tail in (
            ("they look at their left arm", "their/DET left/ADJ arm/NOUN"),
            ("they look at something on the right hand", "something/PRON on/ADP the/DET right/ADJ hand/NOUN"),
        ):
            with self.subTest(caption=caption):
                events = parse_tagged(
                    caption,
                    f"they/PRON look/VERB at/ADP {tail}",
                    open_vocab=True,
                )
                self.assertEqual(events[0].parts_hint, ["lower"])

    def test_adjacent_upper_limb_context_propagates_a_unique_side(self):
        events = parse_tagged(
            "they raise the left hand and wave",
            "they/PRON raise/VERB the/DET left/ADJ hand/NOUN and/CCONJ wave/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.parts_hint for event in events], [["lhand"], ["lhand"]])

        events = parse_tagged(
            "they scratch with the right hand and then lower the arm",
            "they/PRON scratch/VERB with/ADP the/DET right/ADJ hand/NOUN and/CCONJ then/ADV lower/VERB the/DET arm/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.parts_hint for event in events], [["rhand"], ["rhand"]])

    def test_phrase_specific_parts_and_posture_support_are_additive(self):
        events = parse_tagged(
            "they start jumping rope",
            "they/PRON start/VERB jumping/VERB rope/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["lhand", "rhand", "lower"])

        events = parse_tagged(
            "they sit using both hands as support",
            "they/PRON sit/VERB use/VERB both/DET hand/NOUN as/ADP support/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[0].parts_hint), {"spine", "lhand", "rhand", "lower"})

    def test_named_pose_and_compound_turn_depend_on_carrier_context(self):
        cases = [
            (
                "they raise both arms to do a t-pose",
                "they/PRON raise/VERB both/DET arm/NOUN to/PART do/VERB a/DET t-pose/NOUN",
                ["raise", "pose"],
            ),
            (
                "they end in a t-pose",
                "they/PRON end/VERB in/ADP a/DET t-pose/NOUN",
                ["t-pose"],
            ),
            (
                "they stand in a t pose",
                "they/PRON stand/VERB in/ADP a/DET t/NOUN pose/NOUN",
                ["stand"],
            ),
            (
                "they make a half-turn then walk",
                "they/PRON make/VERB a/DET half-turn/NOUN then/ADV walk/VERB",
                ["turn", "walk"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], expected)

    def test_visible_shape_carrier_and_finite_separate_are_events(self):
        events = parse_tagged(
            "they make a figure eight with their hands held together",
            "they/PRON make/VERB a/DET figure/NOUN eight/NUM with/ADP their/DET hand/NOUN held/VERB together/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["make", "hold"])

        events = parse_tagged(
            "they raise their hands as they separate",
            "they/PRON raise/VERB their/DET hand/NOUN as/SCONJ they/PRON separate/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["raise", "separate"])
        self.assertEqual(events[1].relation_to_prev, "parallel")

        events = parse_tagged(
            "they stand as in an exercise routine",
            "they/PRON stand/VERB as/ADP in/ADP an/DET exercise/NOUN routine/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stand"])

    def test_malformed_togethers_is_not_an_open_vocab_predicate(self):
        events = parse_tagged(
            "they clasp hand togethers then walk",
            "they/PRON clasp/VERB hand/NOUN togethers/NOUN then/ADV walk/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["clasp", "walk"])

        for caption, tags, expected in (
            (
                "they gather together",
                "they/PRON gather/VERB together/ADV",
                ["gather"],
            ),
            (
                "they move hands together",
                "they/PRON move/VERB hand/NOUN together/ADV",
                ["move"],
            ),
        ):
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_tagged(caption, tags, open_vocab=True)],
                    expected,
                )

    def test_guarded_circle_carrier_is_a_visible_hand_action(self):
        events = parse_tagged(
            "a person makes a circle in front with their left hand",
            "a/DET person/NOUN makes/VERB a/DET circle/NOUN in/ADP front/NOUN with/ADP their/DET left/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["circle"])
        self.assertEqual(events[0].parts_hint, ["lhand"])

        for caption, tags, expected in (
            (
                "they make a drinking motion",
                "they/PRON make/VERB a/DET drinking/VERB motion/NOUN",
                ["drink"],
            ),
            (
                "they make a large step",
                "they/PRON make/VERB a/DET large/ADJ step/NOUN",
                ["step"],
            ),
            (
                "they walk in a circle",
                "they/PRON walk/VERB in/ADP a/DET circle/NOUN",
                ["walk"],
            ),
            (
                "they make a circle around a table with hands in pockets",
                "they/PRON make/VERB a/DET circle/NOUN around/ADP a/DET table/NOUN with/ADP hand/NOUN in/ADP pocket/NOUN",
                [],
            ),
        ):
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_tagged(caption, tags, open_vocab=True)],
                    expected,
                )

    def test_concrete_jumping_jack_decomposition_replaces_umbrella(self):
        events = parse_tagged(
            "they perform one jumping jack hopping out to spread legs with arms sweeping up then hopping back",
            "they/PRON perform/VERB one/NUM jump/VERB jack/NOUN hopping/VERB out/ADV to/PART spread/VERB leg/NOUN with/ADP arms/NOUN sweeping/VERB up/ADV then/ADV hopping/VERB back/ADV",
            open_vocab=True,
        )
        self.assertEqual(
            [event.verb for event in events],
            ["hop", "spread", "sweep", "hop"],
        )
        self.assertEqual(events[1].parts_hint, ["lower"])
        self.assertEqual(set(events[2].parts_hint), {"lhand", "rhand"})
        self.assertEqual(events[2].relation_to_prev, "parallel")

        for caption, tags, expected in (
            (
                "they do jumping jacks then run",
                "they/PRON do/VERB jump/VERB jacks/NOUN then/ADV run/VERB",
                ["jumping_jack", "run"],
            ),
            (
                "they do a jumping jack while waving",
                "they/PRON do/VERB a/DET jump/VERB jack/NOUN while/SCONJ wave/VERB",
                ["jumping_jack", "wave"],
            ),
        ):
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_tagged(caption, tags, open_vocab=True)],
                    expected,
                )

    def test_participial_angle_move_only_refines_locomotion(self):
        events = parse_tagged(
            "they walk quickly forward moving at a slight angle right",
            "they/PRON walk/VERB quickly/ADV forward/ADV move/VERB at/ADP a/DET slight/ADJ angle/NOUN right/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])

        for caption, tags in (
            (
                "they walk while moving the right hand",
                "they/PRON walk/VERB while/SCONJ move/VERB the/DET right/ADJ hand/NOUN",
            ),
            (
                "they walk then move right",
                "they/PRON walk/VERB then/ADV move/VERB right/ADV",
            ),
            (
                "they walk and move an object",
                "they/PRON walk/VERB and/CCONJ move/VERB an/DET object/NOUN",
            ),
        ):
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_tagged(caption, tags, open_vocab=True)],
                    ["walk", "move"],
                )

    def test_object_manipulation_move_uses_hand_parts(self):
        cases = (
            (
                "their left hand is moving it around",
                "their/DET left/ADJ hand/NOUN is/AUX move/VERB it/PRON around/ADV",
                {"lhand"},
            ),
            (
                "they pick something up and move it aside",
                "they/PRON pick/VERB something/PRON up/ADV and/CCONJ move/VERB it/PRON aside/ADV",
                {"lhand", "rhand"},
            ),
            (
                "they are moving something around",
                "they/PRON are/AUX move/VERB something/PRON around/ADV",
                {"lhand", "rhand"},
            ),
        )
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual(set(events[-1].parts_hint), expected)

        events = parse_tagged(
            "they move across the room",
            "they/PRON move/VERB across/ADP the/DET room/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["lower"])

        events = parse_tagged(
            "they wave the left hand then walk and move an object",
            "they/PRON wave/VERB the/DET left/ADJ hand/NOUN then/ADV walk/VERB and/CCONJ move/VERB an/DET object/NOUN",
            open_vocab=True,
        )
        self.assertEqual(set(events[-1].parts_hint), {"lhand", "rhand"})

    def test_modified_step_unit_retains_its_count(self):
        events = parse_tagged(
            "they take one diagonal step forward",
            "they/PRON take/VERB one/NUM diagonal/ADJ step/NOUN forward/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["step"])
        self.assertEqual(events[0].slots.get("repeat_count"), 1)

        events = parse_tagged(
            "they take one small diagonal step forward",
            "they/PRON take/VERB one/NUM small/ADJ diagonal/ADJ step/NOUN forward/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[0].slots.get("repeat_count"), 1)

    def test_bare_finite_predicate_list_is_sequential(self):
        events = parse_tagged(
            "they walks over an object turns right twice steps over another object",
            "they/PRON walks/VERB over/ADP an/DET object/NOUN turns/VERB right/ADV twice/ADV steps/VERB over/ADP another/DET object/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "turn", "step"])
        self.assertEqual(
            [event.relation_to_prev for event in events],
            [None, "seq", "seq"],
        )

        events = parse_tagged(
            "a person walks forward, raises a hand and waves",
            "a/DET person/NOUN walk/VERB forward/ADV raise/VERB a/DET hand/NOUN and/CCONJ wave/VERB",
            open_vocab=True,
        )
        self.assertIsNone(events[1].relation_to_prev)

    def test_reduced_body_part_clause_owns_its_anatomy(self):
        events = parse_tagged(
            "they hop back with arms relaxed by the side",
            "they/PRON hop/VERB back/ADV with/ADP arms/NOUN relax/VERB by/ADP the/DET side/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["hop", "relax"])
        self.assertEqual(events[0].parts_hint, ["lower"])
        self.assertEqual(set(events[1].parts_hint), {"lhand", "rhand"})
        self.assertEqual(events[1].relation_to_prev, "parallel")

    def test_anatomy_after_off_is_a_manipulation_target(self):
        events = parse_tagged(
            "they brush something off the left knee",
            "they/PRON brush/VERB something/PRON off/ADP the/DET left/ADJ knee/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["brush"])
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})
        self.assertEqual(
            event_to_active_parts_mask4(events[0].to_dict()),
            [False, True, True, False],
        )

        events = parse_tagged(
            "they brush with the right hand off the left knee",
            "they/PRON brush/VERB with/ADP the/DET right/ADJ hand/NOUN off/ADP the/DET left/ADJ knee/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["rhand"])
        self.assertEqual(
            event_to_active_parts_mask4(events[0].to_dict()),
            [False, False, True, False],
        )

    def test_source_state_participle_is_not_a_new_event(self):
        events = parse_tagged(
            "they lower their raised arms then wave",
            "they/PRON lower/VERB their/DET raised/VERB arms/NOUN then/ADV wave/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["lower", "wave"])

        events = parse_tagged(
            "their arms raised overhead",
            "their/DET arms/NOUN raised/VERB overhead/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["raise"])

    def test_light_circle_and_seat_carriers_use_semantic_verbs(self):
        events = parse_tagged(
            "they make a forward circle with both arms",
            "they/PRON make/VERB a/DET forward/ADJ circle/NOUN with/ADP both/DET arms/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["circle"])
        self.assertEqual(set(events[0].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they pace and have a seat",
            "they/PRON pace/VERB and/CCONJ have/VERB a/DET seat/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["pace", "sit"])
        self.assertEqual(events[0].parts_hint, ["lower"])

    def test_motion_manner_is_a_modifier_action_not_an_event(self):
        events = parse_tagged(
            "the arms move toward the head in a jabbing motion then make a forward circle with both arms ending with reaching up",
            "the/DET arms/NOUN move/VERB toward/ADP the/DET head/NOUN in/ADP a/DET jabbing/VERB motion/NOUN then/ADV make/VERB a/DET forward/ADJ circle/NOUN with/ADP both/DET arms/NOUN ending/VERB with/ADP reaching/VERB up/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "circle", "reach"])
        self.assertEqual(
            [event.relation_to_prev for event in events],
            [None, "then", "seq"],
        )
        self.assertEqual(
            events[0].slots.get("modifier_actions"),
            [
                {
                    "verb": "jab",
                    "trigger_text": "jabbing",
                    "trigger_start": 8,
                    "trigger_end": 8,
                    "phrase_start": 6,
                    "phrase_end": 9,
                    "construction": "in_motion",
                }
            ],
        )

        events = parse_tagged(
            "they move around then end with a t-pose",
            "they/PRON move/VERB around/ADV then/ADV end/VERB with/ADP a/DET t-pose/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "t-pose"])
        self.assertEqual(events[1].relation_to_prev, "then")

    def test_motion_modifier_actions_are_bounded_and_open_vocabulary(self):
        cases = [
            (
                "they swing the right arm in a punching motion",
                "they/PRON swing/VERB the/DET right/ADJ arm/NOUN in/ADP a/DET punching/VERB motion/NOUN",
                "swing",
                "punch",
                "in_motion",
            ),
            (
                "they thrust the right foot with a kicking motion",
                "they/PRON thrust/VERB the/DET right/ADJ foot/NOUN with/ADP a/DET kicking/VERB motion/NOUN",
                "thrust",
                "kick",
                "with_motion",
            ),
            (
                "they rotate a hand as in a stirring movement",
                "they/PRON rotate/VERB a/DET hand/NOUN as/ADP in/ADP a/DET stirring/VERB movement/NOUN",
                "rotate",
                "stir",
                "as_in_motion",
            ),
        ]
        for caption, tags, owner, modifier, construction in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], [owner])
                action = events[0].slots["modifier_actions"][0]
                self.assertEqual(action["verb"], modifier)
                self.assertEqual(action["construction"], construction)

    def test_motion_modifier_guards_keep_true_events_and_carriers(self):
        cases = [
            (
                "they make a punching motion",
                "they/PRON make/VERB a/DET punching/VERB motion/NOUN",
                ["punch"],
            ),
            (
                "they raise an arm, making a punching motion",
                "they/PRON raise/VERB an/DET arm/NOUN making/VERB a/DET punching/VERB motion/NOUN",
                ["raise", "punch"],
            ),
            (
                "they move the arms while punching",
                "they/PRON move/VERB the/DET arms/NOUN while/SCONJ punching/VERB",
                ["move", "punch"],
            ),
            (
                "they move the arms and punch",
                "they/PRON move/VERB the/DET arms/NOUN and/CCONJ punch/VERB",
                ["move", "punch"],
            ),
            (
                "they walk in a circular motion",
                "they/PRON walk/VERB in/ADP a/DET circular/ADJ motion/NOUN",
                ["walk"],
            ),
            (
                "they walk in a walking motion",
                "they/PRON walk/VERB in/ADP a/DET walking/VERB motion/NOUN",
                ["walk"],
            ),
            (
                "they turn right and use a hand in a polishing motion",
                "they/PRON turn/VERB right/ADV and/CCONJ use/VERB a/DET hand/NOUN in/ADP a/DET polishing/VERB motion/NOUN",
                ["turn", "polish"],
            ),
            (
                "they circle while in a running motion",
                "they/PRON circle/VERB while/SCONJ in/ADP a/DET running/VERB motion/NOUN",
                ["circle", "run"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], expected)
                if len(events) == 1:
                    self.assertNotIn("modifier_actions", events[0].slots)

        _, events = parse_motion_text_events(
            "a person pulls the right arm back in a sling motion",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[0].slots["modifier_actions"][0]["verb"], "sling")
        _, events = parse_motion_text_events(
            "a person fires left to right in a sweeping motion",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[0].verb, "fire")
        self.assertEqual(events[0].slots["modifier_actions"][0]["verb"], "sweep")

    def test_while_posture_on_same_lower_body_is_a_modifier_action(self):
        events = parse_tagged(
            "they walk forward while squatting, then stand up",
            "they/PRON walk/VERB forward/ADV while/SCONJ squat/VBG then/ADV stand/VERB up/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk", "stand_up"])
        self.assertEqual(events[0].local_text, "walk forward while squat")
        self.assertEqual(events[0].parts_hint, ["spine", "lower"])
        self.assertEqual(
            events[0].slots.get("modifier_actions"),
            [{
                "verb": "squat",
                "trigger_text": "squatting",
                "trigger_start": 4,
                "trigger_end": 4,
                "phrase_start": 3,
                "phrase_end": 4,
                "construction": "while_posture",
            }],
        )
        self.assertEqual(events[1].relation_to_prev, "then")

        events = parse_tagged(
            "they walk while crouched",
            "they/PRON walk/VERB while/SCONJ crouch/VBN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])
        self.assertEqual(events[0].slots["modifier_actions"][0]["verb"], "crouch")

    def test_while_posture_modifier_keeps_independent_same_part_actions(self):
        cases = [
            (
                "they walk while kicking",
                "they/PRON walk/VERB while/SCONJ kick/VBG",
                ["walk", "kick"],
            ),
            (
                "they walk while they squat",
                "they/PRON walk/VERB while/SCONJ they/PRON squat/VERB",
                ["walk", "squat"],
            ),
            (
                "they walk then squat",
                "they/PRON walk/VERB then/ADV squat/VERB",
                ["walk", "squat"],
            ),
            (
                "they walk while raising both arms",
                "they/PRON walk/VERB while/SCONJ raise/VBG both/DET arm/NOUN",
                ["walk", "raise"],
            ),
        ]
        for caption, tags, expected in cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], expected)
                self.assertNotIn("modifier_actions", events[0].slots)

    def test_slide15_walk_while_squatting_keeps_order_without_extra_chunk(self):
        caption = "a person stands up from the ground, walks backwards, squats down, walks forward while squatting, and then stands up."
        events = parse_tagged(
            caption,
            "a/DET person/NOUN stand/VERB up/ADV from/ADP the/DET ground/NOUN walk/VERB backward/ADV squat/VERB down/ADV walk/VERB forward/ADV while/SCONJ squat/VBG and/CCONJ then/ADV stand/VERB up/ADV",
            open_vocab=True,
        )
        self.assertEqual(
            [event.verb for event in events],
            ["stand_up", "walk", "squat", "walk", "stand_up"],
        )
        self.assertEqual(events[3].slots["modifier_actions"][0]["verb"], "squat")
        self.assertEqual(events[3].slots["modifier_actions"][0]["construction"], "while_posture")
        self.assertEqual(events[4].relation_to_prev, "then")

        _, raw_events = parse_motion_text_events(
            caption, open_vocab=True, use_caption_nlp=True
        )
        self.assertEqual([event.verb for event in raw_events], [event.verb for event in events])
        self.assertEqual(raw_events[3].slots["modifier_actions"][0]["verb"], "squat")

    def test_exact_typos_and_forearm_ellipsis_are_guarded(self):
        events = parse_tagged(
            "person standind gestruring moving an object",
            "person/NOUN standind/VERB gestruring/VERB move/VERB an/DET object/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["stand", "gesture", "move"])

        events = parse_tagged(
            "they stand with arms bent and forearms pointed then the right arm drops followed by the left arm",
            "they/PRON stand/VERB with/ADP arms/NOUN bent/VERB and/CCONJ forearms/NOUN pointed/VERB then/ADV the/DET right/ADJ arm/NOUN drops/VERB followed/VERB by/ADP the/DET left/ADJ arm/NOUN",
            open_vocab=True,
        )
        self.assertEqual(
            [event.verb for event in events],
            ["stand", "bend", "point", "drop", "drop"],
        )
        self.assertEqual(events[-1].relation_to_prev, "after")
        self.assertEqual(events[-1].parts_hint, ["lhand"])

    def test_audited_exact_misspellings_are_repaired_without_edit_distance(self):
        cases = {
            "arms slightly outstretched": ["outstretch"],
            "a person excersising his arms and legs": ["exercise"],
            "a person is making a scrathing motion": ["scratch"],
            "a person lifts both arms forwsrds": ["lift"],
        }
        for caption, expected in cases.items():
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], expected)
        _, forward_events = parse_motion_text_events(
            "a person lifts both arms forwsrds",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(forward_events[0].slots.get("direction"), "forward")

        for caption in (
            "a person lowers outstretched arms",
            "an outstretched hand waves",
        ):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertNotIn("outstretch", [event.verb for event in events])

        for caption in (
            "a person stands with outstretched arms",
            "a person crouches slightly with outstretched arms",
            "a person tilts right with outstretched arms",
        ):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertIn("outstretch", [event.verb for event in events])

    def test_bounded_light_carrier_action_nouns(self):
        cases = [
            ("a person does a split once", "split", 1, None, ["lower"]),
            ("a person is doing catwalk", "catwalk", None, None, ["lower"]),
            (
                "a person gives someone a high-five with the right hand",
                "high_five",
                None,
                None,
                ["rhand"],
            ),
            ("a person does an airkick", "kick", None, "air", ["lower"]),
            ("a person performs a side kick", "kick", None, "side", ["lower"]),
        ]
        for caption, verb, count, style, parts in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], [verb])
                self.assertTrue(events[0].slots.get("asserted_action_noun"))
                self.assertEqual(events[0].slots.get("repeat_count"), count)
                self.assertEqual(events[0].slots.get("style"), style)
                self.assertEqual(events[0].parts_hint, parts)

        negative_cases = [
            (
                "the cat walks",
                "the/DET cat/NOUN walk/VERB",
                ["walk"],
            ),
            (
                "legs split apart",
                "legs/NOUN split/NOUN apart/ADV",
                [],
            ),
            (
                "a person raises a hand like a high five",
                "a/DET person/NOUN raise/VERB a/DET hand/NOUN like/ADP a/DET high/ADJ five/NOUN",
                ["raise"],
            ),
            (
                "a person gives an object",
                "a/DET person/NOUN give/VERB an/DET object/NOUN",
                ["give"],
            ),
            (
                "a person takes a jump rope",
                "a/DET person/NOUN take/VERB a/DET jump/NOUN rope/NOUN",
                ["take"],
            ),
        ]
        for caption, tags, expected in negative_cases:
            with self.subTest(caption=caption):
                events = parse_tagged(caption, tags, open_vocab=True)
                self.assertEqual([event.verb for event in events], expected)

    def test_counted_gait_units_are_modifier_actions_not_duplicate_events(self):
        cases = [
            (
                "a person walks forward taking longer strides with his left leg",
                ["walk"],
                ["stride"],
            ),
            (
                "a person walks down a path taking 3 meaningful steps",
                ["walk"],
                ["step"],
            ),
            (
                "a person walks forward taking small steps",
                ["walk"],
                ["step"],
            ),
            (
                "a person who is running takes two strides, stops, resumes "
                "running and takes another stride",
                ["run", "stop", "run"],
                ["stride", "stride"],
            ),
        ]
        for caption, expected_verbs, expected_units in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertEqual([event.verb for event in events], expected_verbs)
                units = [
                    action["verb"]
                    for event in events
                    for action in event.slots.get("modifier_actions", [])
                    if action.get("construction") == "counted_gait_unit"
                ]
                self.assertEqual(units, expected_units)
        _, events = parse_motion_text_events(
            "a person walks down a path taking 3 meaningful steps",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[0].slots.get("repeat_count"), 3)
        self.assertEqual(
            events[0].slots["modifier_actions"][0].get("unit_count"), 3
        )

        _, events = parse_motion_text_events(
            "a person runs sideways seven full times taking two steps each time",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[0].slots.get("repeat_count"), 7)
        self.assertEqual(
            events[0].slots["modifier_actions"][0].get("unit_count"), 2
        )

    def test_counted_gait_unit_merge_rejects_salient_or_separate_steps(self):
        cases = [
            "a person walks, then takes a large step over an obstacle",
            "a person walks, stops, and takes two steps back",
            "a person steps over an obstacle while walking",
            "a person walks in a complete circle and takes a few added steps",
            "a person walks six steps and takes a bigger step on the second step",
            "someone walking and taking one large step",
        ]
        for caption in cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                self.assertTrue(any(event.verb in {"step", "take"} for event in events))
                self.assertFalse(
                    any(
                        action.get("construction") == "counted_gait_unit"
                        for event in events
                        for action in event.slots.get("modifier_actions", [])
                    )
                )

    def test_anatomy_subject_and_hand_transfer_refine_parts(self):
        events = parse_tagged(
            "the upper body is moving right, their right hand and arm pointing down rotating counter clockwise",
            "the/DET upper/ADJ body/NOUN is/AUX move/VERB right/ADV their/DET right/ADJ hand/NOUN and/CCONJ arm/NOUN point/VERB down/ADV rotate/VERB counter/ADV clockwise/ADV",
            open_vocab=True,
        )
        self.assertEqual(
            [event.parts_hint for event in events],
            [["spine"], ["rhand"], ["rhand"]],
        )

        events = parse_tagged(
            "they pick it up with the left hand then move it to the right hand and set it down",
            "they/PRON pick/VERB it/PRON up/ADV with/ADP the/DET left/ADJ hand/NOUN then/ADV move/VERB it/PRON to/ADP the/DET right/ADJ hand/NOUN and/CCONJ set/VERB it/PRON down/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].parts_hint, ["lhand", "rhand"])
        self.assertEqual(events[2].parts_hint, ["rhand"])
        self.assertEqual(
            event_to_active_parts_mask4(events[1].to_dict()),
            [False, True, True, False],
        )

        for caption, tags in (
            (
                "they walk back",
                "they/PRON walk/VERB back/ADV",
            ),
            (
                "they reach above the head",
                "they/PRON reach/VERB above/ADP the/DET head/NOUN",
            ),
            (
                "they hold an object on the head",
                "they/PRON hold/VERB an/DET object/NOUN on/ADP the/DET head/NOUN",
            ),
        ):
            with self.subTest(caption=caption):
                event = parse_tagged(caption, tags, open_vocab=True)[0]
                self.assertFalse(event_to_active_parts_mask4(event.to_dict())[0])

    def test_initial_participial_background_is_parallel(self):
        events = parse_tagged(
            "holding their arms still, a person kicks left",
            "holding/VERB their/DET arms/NOUN still/ADV a/DET person/NOUN kicks/VERB left/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.relation_to_prev for event in events], [None, "parallel"])

    def test_fused_then_is_not_stolen_by_a_participial_path_carrier(self):
        events = parse_tagged(
            "they run making a half circlethen turns and runs back",
            "they/PRON run/VERB making/VERB a/DET half/ADJ circlethen/NOUN turns/VERB and/CCONJ runs/VERB back/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["run", "turn", "run"])
        self.assertEqual(events[1].relation_to_prev, "then")

    def test_explicit_then_survives_only_at_an_event_boundary(self):
        _, events = parse_motion_text_events(
            "person swings arms back whilst bending slightly at the knee and "
            "then leaps forward with both feet at the same time",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual([event.verb for event in events], ["swing", "bend", "leap"])
        self.assertEqual(events[-1].relation_to_prev, "then")

        _, events = parse_motion_text_events(
            "a person dances while waving, then poses with legs splayed and "
            "arms outstretched",
            open_vocab=True,
            use_caption_nlp=True,
        )
        self.assertEqual(events[-2].relation_to_prev, "then")
        self.assertEqual(events[-1].relation_to_prev, "parallel")

        negative_cases = [
            (
                "a person walking forward and then back with hands pressed "
                "together in a nervous motion",
                "press",
            ),
            (
                "a person reaching and grabbing with right then left hand. "
                "wiping motion with right hand",
                "wipe",
            ),
            ("a person walks then simultaneously waves", "wave"),
        ]
        for caption, final_verb in negative_cases:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(
                    caption,
                    open_vocab=True,
                    use_caption_nlp=True,
                )
                event = next(event for event in events if event.verb == final_verb)
                self.assertEqual(event.relation_to_prev, "parallel")

    def test_wave9_heuristics_stop_at_competing_cues_and_clause_boundaries(self):
        for cue, expected in (("before", "after"), ("after", "before"), ("while", "parallel")):
            with self.subTest(cue=cue):
                events = parse_tagged(
                    f"they walk {cue} finishing with reaching up",
                    f"they/PRON walk/VERB {cue}/ADP finish/VERB with/ADP reach/VERB up/ADV",
                    open_vocab=True,
                )
                self.assertEqual([event.verb for event in events], ["walk", "reach"])
                self.assertEqual(events[1].relation_to_prev, expected)

        events = parse_tagged(
            "they move the arms. in a jabbing motion they step",
            "they/PRON move/VERB the/DET arms/NOUN in/ADP a/DET jab/VERB motion/NOUN they/PRON step/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "jab", "step"])

        events = parse_tagged(
            "they have a seat belt and walk",
            "they/PRON have/VERB a/DET seat/NOUN belt/NOUN and/CCONJ walk/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])

        events = parse_tagged(
            "they have a seat cover and walk",
            "they/PRON have/VERB a/DET seat/NOUN cover/NOUN and/CCONJ walk/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])

        events = parse_tagged(
            "they have a seat. cover it and walk",
            "they/PRON have/VERB a/DET seat/NOUN cover/VERB it/PRON and/CCONJ walk/VERB",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["sit", "cover", "walk"])

    def test_circle_effector_and_body_side_do_not_cross_other_predicates(self):
        events = parse_tagged(
            "they make a circle walking around the room with both arms raised",
            "they/PRON make/VERB a/DET circle/NOUN walk/VERB around/ADP the/DET room/NOUN with/ADP both/DET arms/NOUN raise/VERB",
            open_vocab=True,
        )
        self.assertNotIn("circle", [event.verb for event in events])

        events = parse_tagged(
            "they move left, the arm rotating",
            "they/PRON move/VERB left/ADV the/DET arm/NOUN rotate/VERB",
            open_vocab=True,
        )
        self.assertEqual(set(events[-1].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they walk with the left hand raised and the torso rotating",
            "they/PRON walk/VERB with/ADP the/DET left/ADJ hand/NOUN raise/VERB and/CCONJ the/DET torso/NOUN rotate/VERB",
            open_vocab=True,
        )
        self.assertNotEqual(events[-1].slots.get("side"), "left")

        events = parse_tagged(
            "they brush something off the left knee with the right hand",
            "they/PRON brush/VERB something/PRON off/ADP the/DET left/ADJ knee/NOUN with/ADP the/DET right/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["rhand"])

    def test_support_phrase_does_not_create_help_or_rail_events(self):
        events = parse_tagged(
            "a person walking with the help of hand rails",
            "a/DET person/NOUN walking/VERB with/ADP the/DET help/NOUN of/ADP hand/NOUN rails/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["walk"])

        events = parse_tagged(
            "they help a person and rail against a wall",
            "they/PRON help/VERB a/DET person/NOUN and/CCONJ rail/VERB against/ADP a/DET wall/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["help", "rail"])

    def test_explicit_later_move_back_and_forth_is_retained(self):
        events = parse_tagged(
            "they hold their arms up and move them back and forth",
            "they/PRON hold/VERB their/DET arms/NOUN up/ADV and/CCONJ move/VERB them/PRON back/ADV and/CCONJ forth/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["hold", "move"])
        self.assertEqual(set(events[1].parts_hint), {"lhand", "rhand"})

        events = parse_tagged(
            "they hold their arms above their head and move them back in forth to match their legs",
            "they/PRON hold/VERB their/DET arms/NOUN above/ADP their/DET head/NOUN and/CCONJ move/VERB them/PRON back/ADV in/ADP forth/ADV to/PART match/NOUN their/DET legs/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["hold", "move"])
        self.assertEqual(set(events[1].parts_hint), {"lhand", "rhand"})
        self.assertEqual(
            event_to_active_parts_mask4(events[1].to_dict()),
            [False, True, True, False],
        )

    def test_hesitant_modifier_preserves_counted_step_unit(self):
        events = parse_tagged(
            "they take six hesitant steps forward",
            "they/PRON take/VERB six/NUM hesitant/ADJ step/NOUN forward/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["step"])
        self.assertEqual(events[0].slots.get("repeat_count"), 6)

    def test_pronominal_bring_inherits_limb_not_anatomy_target(self):
        events = parse_tagged(
            "they raise the right hand to head level and bring it back down to hip level",
            "they/PRON raise/VERB the/DET right/ADJ hand/NOUN to/ADP head/NOUN level/NOUN and/CCONJ bring/VERB it/PRON back/ADV down/ADV to/ADP hip/NOUN level/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["raise", "bring"])
        self.assertEqual(events[1].parts_hint, ["rhand"])
        self.assertEqual(
            event_to_active_parts_mask4(events[1].to_dict()),
            [False, False, True, False],
        )

        events = parse_tagged(
            "they raise the right hand then bring the left leg up",
            "they/PRON raise/VERB the/DET right/ADJ hand/NOUN then/ADV bring/VERB the/DET left/ADJ leg/NOUN up/ADV",
            open_vocab=True,
        )
        self.assertEqual(events[1].parts_hint, ["lower"])

    def test_target_role_keeps_same_anatomy_source_and_reference_side(self):
        events = parse_tagged(
            "they move the left hand to the right hand",
            "they/PRON move/VERB the/DET left/ADJ hand/NOUN to/ADP the/DET right/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertEqual(events[0].parts_hint, ["lhand", "rhand"])
        self.assertEqual(events[0].slots.get("side"), "left")
        self.assertEqual(events[0].slots.get("target_side"), "right")

        events = parse_tagged(
            "they hold both arms up and move them to match the left leg",
            "they/PRON hold/VERB both/DET arms/NOUN up/ADV and/CCONJ move/VERB them/PRON to/PART match/NOUN the/DET left/ADJ leg/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["hold", "move"])
        self.assertEqual(set(events[1].parts_hint), {"lhand", "rhand"})
        self.assertEqual(events[1].slots.get("target_side"), "left")
        self.assertNotIn("side", events[1].slots)

        events = parse_tagged(
            "they look from the left hand to the right hand",
            "they/PRON look/VERB from/ADP the/DET left/ADJ hand/NOUN to/ADP the/DET right/ADJ hand/NOUN",
            open_vocab=True,
        )
        self.assertNotIn("effector", events[0].slots)
        self.assertEqual(events[0].parts_hint, ["lower"])

    def test_polyfunctional_object_and_locative_nouns_are_not_actions(self):
        cases = [
            ("a person pours a drink into a glass", ["pour"]),
            ("a person holds a drink and walks forward", ["hold", "walk"]),
            ("a person jogs in one place", ["jog"]),
            ("a person stands on the place", ["stand"]),
            ("a person moves objects from one place to another", ["move"]),
            ("a person waves their arms all over the place", ["wave"]),
            ("a person jumps twice in a row", ["jump"]),
            ("a person walks in circles", ["walk"]),
            ("a person holds the railing while climbing stairs", ["hold", "climb"]),
        ]
        for caption, expected in cases:
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_motion_text_events(caption, open_vocab=True)[1]],
                    expected,
                )

    def test_polyfunctional_words_keep_asserted_actions(self):
        self.assertEqual(_open_vocab_verb_lemma("having"), "have")
        cases = [
            ("a person takes a drink of water", ["drink"]),
            ("a person is having a drink", ["drink"]),
            ("a person walks while having their hands up", ["walk"]),
            ("a person is having a conversation", []),
            ("a person drinks from a cup", ["drink"]),
            ("a person makes a drinking motion", ["drink"]),
            ("a person places their hand on the table", ["place"]),
            ("a person walks forward to place an object on the table", ["walk", "place"]),
            ("a person rows a boat while standing", ["row", "stand"]),
            ("a person circles around a chair", ["circle"]),
            ("a person is railing against an unfair rule", ["rail"]),
        ]
        for caption, expected in cases:
            with self.subTest(caption=caption):
                self.assertEqual(
                    [event.verb for event in parse_motion_text_events(caption, open_vocab=True)[1]],
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
