"""Executable integration examples; prints only constructed, non-dataset text."""
import json
from pathlib import Path

from newproj.data import motion_event_parser
from newproj.data.motion_event_parser import parse_motion_text_events
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot, rewrite_slot_text
from newproj.data.body_grounding import body_assertions, get_body_state
from newproj.data.body_action_rewrite import rewrite_body_action


def main():
    root = Path(__file__).resolve().parents[1]
    assert Path(motion_event_parser.__file__).resolve().is_relative_to(root)
    caption = "The woman waves her LEFT hand."
    record, events = parse_motion_text_events(caption, open_vocab=True, use_caption_nlp=True)
    ctx = parse_motion_text_events_traced(caption, source_id="example:001",
                                         open_vocab=True, use_caption_nlp=True, allowed_verbs=None)
    assert [e.to_dict() for e in events] == [g.event for g in ctx.grounded_events]
    event = ctx.grounded_events[0]
    side = event.slot_provenance["/slots/side"]
    for evidence in side["evidence"]:
        start, end = evidence["caption_span"]
        assert record.caption[start:end] == evidence["source_text"]
    result = rewrite_slot(ctx, event.event_ref, "/slots/side", "right")
    assert result.status == "success" and result.rewritten_caption == "The woman waves her RIGHT hand."
    assert rewrite_slot(ctx.to_dict(), event.event_ref, "/slots/side", "right").status == "success"
    assert rewrite_slot_text(event.raw_local_text, event, "/slots/side", "right", context=ctx).status == "success"
    body_ctx = parse_motion_text_events_traced(
        "A man waves his left hand while his right hand remains motionless.",
        open_vocab=True, use_caption_nlp=True)
    body = rewrite_body_action(body_ctx, "right_hand", "wave")
    assert body.status == "success"
    assert body.rewritten_caption == "A man waves his left hand while his right hand waves."
    one = parse_motion_text_events_traced("A person waves the left hand.", open_vocab=True, use_caption_nlp=True)
    unknown = get_body_state(one, "right_hand")
    assert unknown["motion_state"] == "unknown"
    assert rewrite_body_action(one, "right_hand", "wave").status == "no_editable_span"
    count_ctx = parse_motion_text_events_traced("A woman claps her hands three times.",
                                              open_vocab=True, use_caption_nlp=True)
    count = rewrite_slot(count_ctx, count_ctx.grounded_events[0].event_ref, "/slots/repeat_count", 1)
    assert count.status == "success" and count.updated_event.event["slots"]["repeat_count"] == 1
    print(json.dumps({"parser_file": str(Path(motion_event_parser.__file__).resolve()),
                     "legacy_events": [e.to_dict() for e in events], "side_provenance": side,
                     "slot_edit": result.to_dict(), "body_assertions": body_assertions(body_ctx),
                     "body_edit": body.to_dict(), "unmentioned_body": unknown,
                     "count_edit": count.to_dict(), "checks": "passed"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
