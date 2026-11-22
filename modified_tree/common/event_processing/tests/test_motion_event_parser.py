"""Text-only regression tests for motion event parsing rules."""

from __future__ import annotations

import unittest

from newproj.data.motion_event_parser import parse_motion_text_events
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

    def test_transition_sources_share_posture_roles_and_preserve_text(self):
        for posture in ("kneeling", "seated", "sitting", "standing", "crouching", "crouched", "squatting", "lying"):
            for article in ("", "a ", "the "):
                caption = f"he rises from {article}{posture} position"
                with self.subTest(caption=caption):
                    record, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                    self.assertEqual([e.verb for e in events], ["rise"])
                    self.assertEqual(events[0].local_end, len(record.lemma_tokens) - 1)
                    self.assertIn("from", events[0].local_text)
                    self.assertTrue(events[0].local_text.endswith("position"))

    def test_up_transition_sources_and_manner_are_retained(self):
        for caption in ("he gets up from a kneeling position", "he stands slowly up from a seated position",
                        "he sits up from a lying position"):
            with self.subTest(caption=caption):
                record, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0].local_end, len(record.lemma_tokens)-1)

    def test_explicit_transition_to_posture_keeps_result(self):
        record, events = parse_motion_text_events(
            "he transitions from a seated position to lying down", open_vocab=True, use_caption_nlp=True)
        self.assertNotIn("sit", [e.verb for e in events])
        self.assertEqual(events[0].verb, "transition")
        self.assertEqual(len(events), 2)  # Preserve the existing result representation, including morphology.
        self.assertIn("sit position", events[0].local_text)

    def test_source_does_not_remove_later_real_posture(self):
        _, events = parse_motion_text_events("he rises from a kneeling position and kneels again",
                                             open_vocab=True, use_caption_nlp=True)
        self.assertEqual([e.verb for e in events], ["rise", "kneel"])
        self.assertIn("kneel position", events[0].local_text)

    def test_source_posture_is_not_a_repeat_prototype(self):
        _, events = parse_motion_text_events("he rises from a kneeling position and does it again",
                                             open_vocab=True, use_caption_nlp=True)
        self.assertEqual([e.verb for e in events], ["rise", "rise"])
        self.assertEqual(events[1].slots.get("repeat_text"), "again")

    def test_source_role_is_independent_of_allowed_output_verbs(self):
        _, events = parse_motion_text_events("he rises from a kneeling position", allowed_verbs={"kneel"},
                                             open_vocab=True, use_caption_nlp=True)
        self.assertEqual(events, [])

    def test_from_under_unrelated_action_preserves_posture(self):
        for posture, verb in (("kneeling", "kneel"), ("seated", "sit")):
            with self.subTest(posture=posture):
                _, events = parse_motion_text_events(f"he throws twice from a {posture} position then rises",
                                                     open_vocab=True, use_caption_nlp=True)
                self.assertIn(verb, [e.verb for e in events])
                self.assertEqual(next(e for e in events if e.verb==verb).relation_to_prev, "parallel")

    def test_current_result_temporal_and_named_postures_not_sources(self):
        for caption in ("he remains in a kneeling position", "he moves into a kneeling position",
                        "after kneeling he stands up"):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertIn("kneel", [e.verb for e in events])
        # M1's guard was about source classification, not a settled granularity
        # policy for named actions. M2 now owns the nominal attribute separately.
        from newproj.data.motion_event_parser import _detect_trigger_candidates
        import re
        caption = "he performs a kneeling lunge"
        record, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
        source_indices = set()
        _detect_trigger_candidates(record.lemma_tokens, record.pos_tags,
            surface_tokens=re.findall(r"[A-Za-z0-9\-']+", caption), caption=caption,
            open_vocab=True, source_posture_indices=source_indices)
        self.assertEqual(source_indices, set())
        self.assertEqual([e.verb for e in events], ["lunge"])
        self.assertIn("kneel", events[0].modifier_text.split())

    def test_source_requires_local_governing_transition(self):
        for caption in ("he rises. she throws from a kneeling position", "he rises and throws from a kneeling position",
                        "he rises; from a seated position she throws", "he rises, from a seated position she throws"):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                posture = "sit" if "seated" in caption else "kneel"
                self.assertIn(posture, [e.verb for e in events])

    def test_body_motion_and_nonrealized_transition_do_not_suppress_posture(self):
        for caption in ("he raises his arms from a kneeling position", "his arms rise from a kneeling position",
                        "he does not rise from a kneeling position", "he prepares to rise from a kneeling position",
                        "he talks about rising from a kneeling position"):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertIn("kneel", [e.verb for e in events])

    def test_source_alignment_fails_closed_and_closed_vocab_is_unchanged(self):
        from newproj.data.motion_event_parser import _detect_trigger_candidates
        tokens=["he","rise","from","a","kneel","position"]
        events=_detect_trigger_candidates(tokens, ["", "VB", "", "", "VB", ""],
                    surface_tokens=["he","rises","from","a","kneeling","position"],
                    open_vocab=True, caption="misaligned caption")
        self.assertIn("kneel", [e.canonical_verb for e in events])
        events=parse_tagged("he rises from a kneeling position",
                           "he/PRON rise/VERB from/ADP a/DET kneel/VERB position/NOUN", open_vocab=False)
        self.assertIn("kneel", [e.verb for e in events])

    def test_source_governor_qualification_looks_through_local_manner(self):
        # Manner cannot turn a mentioned, unrealized or limb predicate into a
        # realized whole-person transition. Do not test a global speech policy.
        captions = (
            "he talks about slowly rising from a kneeling position",
            "he talks about very slowly rising from a kneeling position",
            "he describes slowly rising from a kneeling position",
            "his arms slowly rise from a kneeling position",
            "his arms slowly rises from a kneeling position",
            "his arms are slowly rising from a kneeling position",
            "his hand rapidly rises from a kneeling position",
            "his arm gently rises from a kneeling position",
            "he prepares to slowly rise from a kneeling position",
            "he intends to slowly rise from a kneeling position",
            "he tries to slowly get up from a kneeling position",
            "he does not very slowly rise from a kneeling position",
            "he never slowly rises from a kneeling position",
        )
        for caption in captions:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertIn("kneel", [e.verb for e in events])

    def test_source_qualification_still_accepts_realized_manner_and_ellipsis(self):
        captions = (
            "he slowly rises from a kneeling position",
            "he is slowly rising from a kneeling position",
            "she very slowly rises from a kneeling position",
            "rising from a kneeling position",
            "he waves and slowly rises from a kneeling position",
        )
        for caption in captions:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertNotIn("kneel", [e.verb for e in events])
                self.assertIn("kneel position", next(e for e in events if e.verb == "rise").local_text)

    def test_source_same_length_surface_mismatch_fails_closed(self):
        from newproj.data.motion_event_parser import _detect_trigger_candidates
        events = _detect_trigger_candidates(
            ["he", "rise", "from", "a", "kneel", "position"],
            ["", "VB", "", "", "VB", ""],
            surface_tokens=["he", "rises", "from", "a", "kneeling", "position"],
            open_vocab=True, caption="he talks about the kneeling position")
        self.assertIn("kneel", [e.canonical_verb for e in events])

    def test_realized_supplement_and_instrumental_transition_sources(self):
        for caption in (
            "he performs a chair stand, rising from a seated position",
            "he performs a get up movement, transitioning from a seated position to standing",
            "he uses a cane to help him stand up from a seated position",
            "he uses crutches to slowly stand up from a seated position",
            "he performs a standing roll up, starting from a seated position",
            "he performs a sitting roll up, starting from a kneeling position",
        ):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                source = "sit" if "seated" in caption else "kneel"
                # The sitting attribute in the last case is unrelated to the
                # target source kneel. Named-action decomposition is unchanged.
                self.assertNotIn(source, [e.verb for e in events])

    def test_support_and_start_frames_do_not_license_mention_intent_or_limb_sources(self):
        captions = (
            "he prepares to use crutches to stand up from a kneeling position",
            "he talks about using crutches to stand up from a kneeling position",
            "his hand uses support to rise from a kneeling position",
            "he throws from a kneeling position and then rises",
            "he performs a standing roll up. she starts from a seated position",
            "he talks about a standing roll up, starting from a kneeling position",
        )
        for caption in captions:
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertIn("sit" if "seated" in caption else "kneel", [e.verb for e in events])

    def test_source_span_support_keeps_constitutive_whole_person_parts(self):
        for caption, hands in (
            ("he rises from a kneeling position, using his arms for support", {"lhand", "rhand"}),
            ("he rises from a crouched position, using his left hand for support", {"lhand"}),
            ("he rises from a kneeling position, using his legs for balance", set()),
        ):
            with self.subTest(caption=caption):
                _, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertEqual([e.verb for e in events], ["rise"])
                self.assertEqual(set(events[0].parts_hint), {"spine", "lower"} | hands)
                self.assertFalse(any(key.startswith("_source") for key in events[0].slots))
        _, events = parse_motion_text_events("his right hand rises from a kneeling position",
                                             open_vocab=True, use_caption_nlp=True)
        self.assertEqual(next(e for e in events if e.verb == "rise").parts_hint, ["rhand"])
        _, events = parse_motion_text_events(
            "he stands up from a kneeling position and performs a hip switch to the side",
            open_vocab=True, use_caption_nlp=True)
        self.assertTrue({"spine", "lower"} <= set(events[0].parts_hint))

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

    def test_concrete_motion_and_result_frames_replace_umbrellas(self):
        events = parse_tagged(
            "the arms move toward the head in a jabbing motion then make a forward circle with both arms ending with reaching up",
            "the/DET arms/NOUN move/VERB toward/ADP the/DET head/NOUN in/ADP a/DET jabbing/VERB motion/NOUN then/ADV make/VERB a/DET forward/ADJ circle/NOUN with/ADP both/DET arms/NOUN ending/VERB with/ADP reaching/VERB up/ADV",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["jab", "circle", "reach"])
        self.assertEqual(
            [event.relation_to_prev for event in events],
            [None, "then", "seq"],
        )

        events = parse_tagged(
            "they move around then end with a t-pose",
            "they/PRON move/VERB around/ADV then/ADV end/VERB with/ADP a/DET t-pose/NOUN",
            open_vocab=True,
        )
        self.assertEqual([event.verb for event in events], ["move", "t-pose"])
        self.assertEqual(events[1].relation_to_prev, "then")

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


class NominalActionAttributeTest(unittest.TestCase):
    """A modifier's local evidence belongs to its existing nominal action head."""

    def parse(self, caption, **kwargs):
        return parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True, **kwargs)[1]

    def test_posture_attributes_across_existing_action_cores(self):
        for phrase, verb, forbidden, attribute in [
            ("a standing kick", "kick", "stand", "stand"),
            ("a seated row", "row", "sit", "sit"),
            ("a seated twist", "twist", "sit", "sit"),
            ("a standing jump jack", "jumping_jack", "stand", "stand"),
        ]:
            with self.subTest(phrase=phrase):
                events = self.parse("the woman performs " + phrase + ".")
                self.assertEqual([e.verb for e in events], [verb])
                self.assertNotIn(forbidden, [e.verb for e in events])
                self.assertIn(attribute, events[0].modifier_text.split())
                self.assertLess(events[0].local_start, events[0].trigger_idx)

    def test_existing_skipped_dynamic_attribute_keeps_its_evidence(self):
        events = self.parse("the man performs a walking lunge.")
        self.assertEqual([e.verb for e in events], ["lunge"])
        self.assertIn("walk", events[0].modifier_text.split())

    def test_finite_postures_and_current_posture_survive(self):
        for caption, expected in [
            ("the woman is standing and kicks the ball.", {"stand", "kick"}),
            ("the man is seated while he rows the boat.", {"sit", "row"}),
            ("the man remains in a seated position.", {"sit"}),
        ]:
            with self.subTest(caption=caption):
                self.assertTrue(expected <= {e.verb for e in self.parse(caption)})

    def test_later_true_posture_is_not_suppressed_with_attribute(self):
        events = self.parse("the woman performs a seated row and then sits down.")
        self.assertEqual([e.verb for e in events], ["row", "sit"])
        self.assertEqual(events[1].relation_to_prev, "then")
        self.assertLess(events[0].local_end, events[1].local_start)

    def test_count_series_and_bare_carrier_nominal_frames(self):
        for caption, verb in [
            ("the woman performs three standing kicks.", "kick"),
            ("the man performs a series of seated rows.", "row"),
            ("the man performs seated rows.", "row"),
        ]:
            with self.subTest(caption=caption):
                events = self.parse(caption)
                self.assertEqual([e.verb for e in events], [verb])
                self.assertTrue(events[0].modifier_text)

    def test_allow_list_does_not_make_attribute_into_predicate(self):
        for allowed, expected in [(["stand"], []), (["kick"], ["kick"]), ([], [])]:
            with self.subTest(allowed=allowed):
                self.assertEqual([e.verb for e in self.parse("the woman performs a standing kick.",
                                                           allowed_verbs=allowed)], expected)

    def test_alias_style_and_trigger_still_belong_to_core(self):
        events = self.parse("the man performs a flying kick.")
        self.assertEqual([e.verb for e in events], ["kick"])
        self.assertEqual(events[0].slots.get("style"), "flying")
        self.assertFalse(any(k.startswith("nominal_") for k in events[0].slots))

    def test_result_state_requires_an_actual_owner_before_suppression(self):
        caption = "the woman slowly rises from a deep squat to a standing balance on one leg."
        self.assertIn("stand", [e.verb for e in self.parse(caption)])
        caption = "the man performs kneeling toe squats by lifting his hips and lowering them back down repeatedly."
        self.assertIn("kneel", [e.verb for e in self.parse(caption)])

    def test_non_participles_and_instrument_nouns_do_not_get_new_ownership(self):
        from newproj.data.motion_event_parser import _nominal_action_modifier_owners
        import re
        for caption in ("the man uses a red brush.", "the woman stands in a boxing ring.",
                        "the man performs a hamstring stretch."):
            with self.subTest(caption=caption):
                record, _ = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
                self.assertEqual(_nominal_action_modifier_owners(record.lemma_tokens,
                    re.findall(r"[A-Za-z0-9\-']+", caption), caption), {})

    def test_generic_activity_head_does_not_erase_concrete_action(self):
        caption = "the woman performs a squatting exercise using a chair for support, bending her knees and lowering her hips."
        self.assertIn("squat", [e.verb for e in self.parse(caption)])

    def test_higher_pose_head_preserves_current_posture(self):
        caption = "the woman holds a seated dance pose, then extends her right arm upward and lowers her head."
        self.assertIn("sit", [e.verb for e in self.parse(caption)])


class GenericExerciseCoreTest(unittest.TestCase):
    def parse(self, caption, **kwargs):
        return parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True, **kwargs)[1]

    def test_concrete_core_and_full_phrase(self):
        for form, core in [("rowing", "row"), ("twisting", "twist"),
                           ("marching", "march"), ("squatting", "squat")]:
            events = self.parse(f"the man performs a {form} exercise.")
            self.assertEqual([e.verb for e in events], [core])
            self.assertIn("exercise", events[0].local_text)
            self.assertEqual(events[0].trigger_idx, 4)

    def test_count_series_and_current_auxiliary(self):
        for text in ["the woman does three twisting exercises.",
                     "the woman performs a series of twisting exercises.",
                     "the woman is performing a twisting exercise."]:
            self.assertEqual([e.verb for e in self.parse(text)], ["twist"])

    def test_nonrealized_frames_do_not_recover(self):
        for text in ["the man does not perform a rowing exercise.",
                     "the woman prepares to perform a rowing exercise.",
                     "the woman talks about performing a rowing exercise.",
                     "the woman will perform a rowing exercise.",
                     "the man carries a rowing exercise machine."]:
            self.assertNotIn("row", [e.verb for e in self.parse(text)])

    def test_higher_head_and_ed_are_not_recovered(self):
        from newproj.data import motion_event_parser as parser
        for text in ["the man performs a rowing exercise demonstration.",
                     "the woman performs an assisted exercise."]:
            record, _ = parser.parse_motion_text_events(text, open_vocab=True, use_caption_nlp=True)
            surfaces = [m.group().lower() for m in parser.re.finditer(r"[A-Za-z0-9\-']+", text)]
            self.assertEqual(parser._generic_exercise_cores(record.lemma_tokens, surfaces, text), {})

    def test_independent_predicate_and_old_attribute(self):
        self.assertEqual([e.verb for e in self.parse("the man rows and then exercises.")], ["row", "exercise"])
        self.assertEqual([e.verb for e in self.parse("the woman performs a seated row.")], ["row"])

    def test_filter_does_not_resurrect_generic_head(self):
        text = "the man performs a rowing exercise."
        self.assertEqual([e.verb for e in self.parse(text, allowed_verbs=["row"])], ["row"])
        self.assertEqual(self.parse(text, allowed_verbs=["exercise"]), [])
        self.assertEqual(self.parse(text, allowed_verbs=[]), [])

    def test_negative_clause_does_not_cross_sentence(self):
        events = self.parse("the man does not jump. he performs a rowing exercise.")
        self.assertIn("row", [e.verb for e in events])
        self.assertNotIn("exercise", [e.verb for e in events])


if __name__ == "__main__":
    unittest.main()
