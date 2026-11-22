"""Check a wheel installed with pip --target, without importing the source tree.

Usage: python -I -S tools/check_installed_package.py /path/to/installed_target
"""
import json
from pathlib import Path
import sys


def main():
    target = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(target))
    import newproj.data.motion_event_parser as module
    from newproj.data.slot_provenance import parse_motion_text_events_traced
    from newproj.data.slot_rewrite import rewrite_slot
    origin = Path(module.__file__).resolve()
    assert origin.is_relative_to(target), origin
    assert not any(name in sys.modules for name in ('numpy', 'torch', 'nltk'))
    configs = origin.parents[1] / 'configs'
    for name in ('action_names_v1.json', 'posture_concepts_v1.json',
                 'lexical_forms_v1.json', 'manner_edit_edges_v1.json'):
        assert isinstance(json.loads((configs / name).read_text()), dict)
    opts = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
                event_profile='slot_lean_v2', generic_body_motion='modifier')
    expectations = (
        ('A person throws a punch with the right hand.', ['punch']),
        ('A person stands up.', ['stand_up']),
        ('A person stands still.', ['stand_still']),
        ('A person walks forward and describes a clockwise turn.', ['walk']),
    )
    for text, expected in expectations:
        _, events = module.parse_motion_text_events(text, **opts)
        assert [e.verb for e in events] == expected, (text, [e.verb for e in events])
    text = 'A person waves slowly using their right hand.'
    ctx = parse_motion_text_events_traced(text, **opts)
    before = ctx.to_dict()
    event = ctx.grounded_events[0]
    for entry in event.slot_provenance.values():
        for evidence in entry['evidence']:
            if evidence.get('caption_span') is not None:
                assert text[slice(*evidence['caption_span'])] == evidence['source_text']
    speed = rewrite_slot(ctx, event.event_ref, '/slots/manner/0', 'quickly',
                         policy='manner_literal_v1')
    assert speed.status == 'success'
    assert speed.rewritten_caption == 'A person waves quickly using their right hand.'
    hand = rewrite_slot(ctx, event.event_ref, '/slots/body_parts/0', 'left_hand',
                        policy='compact_side_v2', scope='event_local')
    assert hand.status == 'success'
    assert hand.rewritten_local_text == 'waves slowly using their left hand'
    refused = rewrite_slot(ctx, event.event_ref, '/slots/body_parts/0', 'left_hand',
                           policy='compact_side_v2')
    assert refused.status != 'success' and refused.rewritten_caption is None
    turn = parse_motion_text_events_traced('A person turns left then waves the right hand.', **opts)
    event = next(g for g in turn.grounded_events if g.event['verb'] == 'turn')
    direction = rewrite_slot(turn, event.event_ref, '/slots/direction', 'right',
                             policy='semantic_direction_lr_v1')
    assert direction.status == 'success'
    assert direction.rewritten_caption == 'A person turns right then waves the right hand.'
    assert ctx.to_dict() == before
    print(json.dumps(dict(passed=True, origin=str(origin), installed_configs=4,
                          constructed_parse_cases=len(expectations),
                          provenance=True, manner_edit=True, local_side_edit=True,
                          caption_guard=True, direction_edit=True,
                          source_context_unchanged=True, third_party_imports=False)))


if __name__ == '__main__':
    main()
