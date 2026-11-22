"""Constructed example, usable after installation or via PYTHONPATH."""
import json
from newproj.data.motion_event_parser import parse_motion_text_events
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot


def main():
    text = 'A person waves slowly using their right hand.'
    options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
                   event_profile='slot_lean_v2', generic_body_motion='modifier')
    _, events = parse_motion_text_events(text, **options)
    ctx = parse_motion_text_events_traced(text, **options)
    event = ctx.grounded_events[0]
    changed = rewrite_slot(ctx, event.event_ref, '/slots/manner/0', 'quickly',
                           policy='manner_literal_v1')
    assert changed.status == 'success'
    assert changed.rewritten_caption == 'A person waves quickly using their right hand.'
    assert ctx.source_context['caption'] == text
    print(json.dumps(dict(events=[e.to_dict() for e in events],
                         rewrite_status=changed.status,
                         rewritten_caption=changed.rewritten_caption),
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
