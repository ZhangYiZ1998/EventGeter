"""Read-only candidate integrity/import/API check; no motion/cache/LLM calls.

Run in a fresh process; this validates the pinned runtime, not arbitrary NLP
backends or semantic correctness of arbitrary captions.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def verify(root,manifest):
    root=root.resolve();meta=json.loads(manifest.read_text())
    if meta['schema']!='motion.parser_candidate.v1':raise ValueError('unsupported_candidate_manifest')
    paths=set()
    for item in meta['files']:
        path=(root/item['path']).resolve()
        if not path.is_relative_to(root) or item['path'] in paths:
            raise ValueError('unsafe_or_duplicate_candidate_path')
        paths.add(item['path'])
        if hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('candidate_hash_mismatch:'+item['path'])
    package=root/'modified_tree/datasets/newproj'
    if package.resolve()!=(root/'modified_tree/common/event_processing').resolve():
        raise ValueError('newproj_namespace_link_mismatch')
    sys.path[:0]=[str(root/p) for p in ('modified_tree/datasets','modified_tree/common/data_utils')]
    from newproj.data.motion_event_parser import parse_motion_text_events
    from newproj.data.slot_provenance import parse_motion_text_events_traced,runtime_fingerprint
    from newproj.data.slot_rewrite import rewrite_slot
    import newproj.data.motion_event_parser as parser
    if Path(parser.__file__).resolve()!=root/'modified_tree/common/event_processing/data/motion_event_parser.py':
        raise ValueError('loaded_parser_origin_mismatch')
    if runtime_fingerprint()!=meta['runtime']:raise ValueError('candidate_runtime_or_backend_mismatch')
    options=meta['recommended_options']
    text='A person waves slowly using their right hand.'
    ctx=parse_motion_text_events_traced(text,**options)
    assert [g.event for g in ctx.grounded_events]==[e.to_dict() for e in parse_motion_text_events(text,**options)[1]]
    g=ctx.grounded_events[0];assert g.event['slots']['manner']==['slowly']
    p=g.slot_provenance['/slots/body_parts/0']
    assert p['capability']=='blocked' and p['scope_capabilities']['event_local']['capability']=='candidate'
    local=rewrite_slot(ctx,g.event_ref,'/slots/body_parts/0','left_hand',policy='compact_side_v2',scope='event_local')
    assert local.status=='success' and local.rewritten_local_text=='waves slowly using their left hand'
    assert local.rewritten_caption is None and local.updated_context is None
    caption=rewrite_slot(ctx,g.event_ref,'/slots/body_parts/0','left_hand',policy='compact_side_v2')
    assert caption.status!='success' and caption.rewritten_caption is None
    manner=rewrite_slot(ctx,g.event_ref,'/slots/manner/0','quickly',policy='manner_literal_v1')
    assert manner.status=='success' and manner.rewritten_caption=='A person waves quickly using their right hand.'
    assert g.event['slots']['body_parts']==['right_hand'] and ctx.source_context['caption']==text
    lr_checked=False
    if meta.get('explicit_direction_lr_policy')=='semantic_direction_lr_v1':
        from newproj.data.semantic_rewrite import plan_semantic_edit,execute_semantic_edit
        direction=parse_motion_text_events_traced('A person turns left then waves the right hand.',**options)
        turn=next(g for g in direction.grounded_events if g.event['verb']=='turn')
        plan=plan_semantic_edit(direction,turn.event_ref,'/slots/direction','right',policy='semantic_direction_lr_v1')
        assert plan.status=='ready'
        edit=execute_semantic_edit(direction,plan)
        assert edit.status=='success' and edit.rewritten_caption=='A person turns right then waves the right hand.'
        bad=parse_motion_text_events_traced('A person turns his head to the left.',**options)
        reject=rewrite_slot(bad,bad.grounded_events[0].event_ref,'/slots/direction','right',policy='semantic_direction_lr_v1')
        assert reject.status!='success' and reject.rewritten_caption is None
        lr_checked=True
    modifier_checked=False
    if meta.get('owned_modifier_corridors'):
        owned=parse_motion_text_events_traced('A person carefully turns left again.',**options)
        g=owned.grounded_events[0]
        edit=rewrite_slot(owned,g.event_ref,'/slots/direction','right',policy='semantic_direction_lr_v1')
        assert edit.status=='success' and edit.rewritten_caption=='A person carefully turns right again.'
        assert edit.log['semantic_edit_plan']['attachment_receipt']['neutral_modifier_sources']
        repeated=parse_motion_text_events_traced('A person turns left then turns left again.',**options)
        g=repeated.grounded_events[-1]
        reject=rewrite_slot(repeated,g.event_ref,'/slots/direction','right',policy='semantic_direction_lr_v1')
        assert reject.reason_code=='unmodeled_repeat_dependency' and reject.rewritten_caption is None
        modifier_checked=True
    object_np_checked=False
    if meta.get('bounded_object_np_lifetime'):
        scene=parse_motion_text_events_traced('A person gestures over a stack of boxes.',**options)
        assert [g.event['verb'] for g in scene.grounded_events]==['gesture']
        action=parse_motion_text_events_traced('A person stacks a cup on a box.',**options)
        assert [g.event['verb'] for g in action.grounded_events]==['stack']
        nominal=parse_motion_text_events_traced('A person goes into a spin.',**options)
        assert any(g.event['verb']=='spin' for g in nominal.grounded_events)
        object_np_checked=True
    nominal_use_checked=False
    if meta.get('nominal_use_classification'):
        objects=parse_motion_text_events_traced('A person stacks boxes.',**options)
        assert [g.event['verb'] for g in objects.grounded_events]==['stack']
        names=parse_motion_text_events_traced('A person walks forward and describes a clockwise turn.',**options)
        assert [g.event['verb'] for g in names.grounded_events]==['walk']
        assert names.grounded_events[0].event['slots']['direction']=='forward'
        real=parse_motion_text_events_traced('A man walking stumbles to the left.',**options)
        assert any(g.event['verb']=='stumble' for g in real.grounded_events)
        nominal_use_checked=True
    instrument_checked=False
    if meta.get('closed_instrument_and_body_purpose'):
        tool=parse_motion_text_events_traced('A person waves slowly using a red stick.',**options)
        assert [g.event['verb'] for g in tool.grounded_events]==['wave']
        assert tool.grounded_events[0].event['slots']['manner']==['slowly']
        purpose=parse_motion_text_events_traced('A person uses both hands to plant a shrub.',**options)
        assert [g.event['verb'] for g in purpose.grounded_events]==['plant']
        assert purpose.grounded_events[0].event['slots']['body_parts']==['left_hand','right_hand']
        finite=parse_motion_text_events_traced('A person is using a red stick.',**options)
        assert any(g.event['verb']=='use' for g in finite.grounded_events)
        noun=parse_motion_text_events_traced('A person moves their hand to the plant.',**options)
        assert all(g.event['verb']!='plant' for g in noun.grounded_events)
        instrument_checked=True
    posture_checked=False
    if meta.get('bounded_body_posture_corridors'):
        pose=parse_motion_text_events_traced('A person stretches their left arm using their right hand from a standing position.',**options)
        assert [g.event['verb'] for g in pose.grounded_events]==['stretch']
        assert pose.grounded_events[0].event['slots']['source_state']==[{'value':'standing'}]
        held=parse_motion_text_events_traced('A person punches with their right hand in a standing position.',**options)
        assert [g.event['verb'] for g in held.grounded_events]==['punch']
        assert held.grounded_events[0].event['slots']['manner_state']==[{'value':'standing'}]
        assert held.grounded_events[0].event['slots']['body_parts']==['right_hand']
        safe=parse_motion_text_events_traced('A person waves slowly using its right hand from a standing position.',**options)
        reject=rewrite_slot(safe,safe.grounded_events[0].event_ref,'/slots/body_parts/0','left_hand',policy='compact_side_v2',scope='event_local')
        assert reject.reason_code=='unverified_local_body_posture_dependency' and reject.rewritten_local_text is None
        posture_checked=True
    maintenance_checked=False
    if meta.get('closed_maintenance_body_states'):
        held=parse_motion_text_events_traced('A person keeps their left hand planted.',**options)
        assert [g.event['verb'] for g in held.grounded_events]==['maintain_pose']
        g=held.grounded_events[0]
        assert g.event['slots']['manner_state']==[{'value':'planted','body_parts':['left_hand']}]
        path='/slots/manner_state/0/body_parts/0'
        assert g.slot_provenance[path]['capability']=='blocked'
        for scope in ('caption','event_local'):
            reject=rewrite_slot(held,g.event_ref,path,'right_hand',policy='compact_side_v2',scope=scope)
            assert reject.status!='success'
        real=parse_motion_text_events_traced('A person planted their left foot on the floor.',**options)
        assert any(g.event['verb']=='plant' for g in real.grounded_events)
        dynamic=parse_motion_text_events_traced('A person keeps their hands moving.',**options)
        assert any(g.event['verb']=='move' for g in dynamic.grounded_events)
        assert all(g.event['verb']!='maintain_pose' for g in dynamic.grounded_events)
        maintenance_checked=True
    nominal_posture_checked=False
    if meta.get('maintained_posture_nominals'):
        pose=parse_motion_text_events_traced('A person keeps a squat.',**options)
        assert [g.event['verb'] for g in pose.grounded_events]==['squat_still']
        assert not pose.grounded_events[0].event['slots']
        explicit=parse_motion_text_events_traced('A person holds a kneeling posture.',**options)
        assert [g.event['verb'] for g in explicit.grounded_events]==['kneel_still']
        object_=parse_motion_text_events_traced('A person holds a stand.',**options)
        assert all(g.event['verb']!='stand_still' for g in object_.grounded_events)
        dynamic=parse_motion_text_events_traced('A person keeps squatting.',**options)
        assert any(g.event['verb']=='squat' for g in dynamic.grounded_events)
        assert all(g.event['verb']!='squat_still' for g in dynamic.grounded_events)
        nominal_posture_checked=True
    configuration_checked=False
    if meta.get('complete_body_surface_configurations'):
        pose=parse_motion_text_events_traced('A person holds their arms out to the sides with palms up.',**options)
        g=pose.grounded_events[0]
        assert g.event['slots']['manner_state']==[
            {'value':'out','body_parts':['left_arm','right_arm'],'relation':'to','reference':'sides'},
            {'value':'palm_facing_up','body_parts':['left_hand','right_hand']}]
        assert 'direction' not in g.event['slots'] and 'target' not in g.event['slots']
        old=parse_motion_text_events_traced('A person is holding their right arm out while kicking with their right leg.',**options)
        g=old.grounded_events[0]
        for scope in ('caption','event_local'):
            edit=rewrite_slot(old,g.event_ref,'/slots/body_parts/0','left_arm',policy='compact_side_v2',scope=scope)
            assert edit.status=='success' and len(edit.replacements)==1
            reject=rewrite_slot(old,g.event_ref,'/slots/manner_state/0/body_parts/0','left_arm',policy='compact_side_v2',scope=scope)
            assert reject.status!='success'
        dynamic=parse_motion_text_events_traced('A person raises their right hand up.',**options)
        assert dynamic.grounded_events[0].event['slots']['direction']=='up'
        ambiguous=parse_motion_text_events_traced('A person walks with palms up and down.',**options)
        assert not ambiguous.grounded_events[0].event['slots'].get('manner_state')
        configuration_checked=True
    nominal_span_checked=False
    if meta.get('bounded_nominal_span_ownership'):
        noun=parse_motion_text_events_traced('A person holds walking sticks.',**options)
        assert [g.event['verb'] for g in noun.grounded_events]==['hold']
        assert 'walking sticks' in noun.grounded_events[0].raw_local_text
        purpose=parse_motion_text_events_traced('A person climbs up using their hands to find holds below the ledge quickly.',**options)
        assert [g.event['verb'] for g in purpose.grounded_events]==['climb']
        assert purpose.grounded_events[0].event['slots']=={'direction':'up'}
        static=parse_motion_text_events_traced('A person remains in a seated position.',**options)
        assert [g.event['verb'] for g in static.grounded_events]==['sit_still']
        ambiguous=parse_motion_text_events_traced('A person turns juggling balls.',**options)
        assert any(g.event['verb']=='juggle' for g in ambiguous.grounded_events)
        actual=parse_motion_text_events_traced('A person holds their right hand up.',**options)
        assert actual.grounded_events[0].event['slots']['body_parts']==['right_hand']
        nominal_span_checked=True
    nominal_boundary_checked=False
    if meta.get('bounded_nominal_head_ownership'):
        named=parse_motion_text_events_traced('A person does a quick, excited victory dance.',**options)
        assert [g.event['verb'] for g in named.grounded_events]==['dance']
        assert named.grounded_events[0].raw_local_text=='does a quick, excited victory dance'
        clauses=parse_motion_text_events_traced('A person does a dance, then hammers a nail.',**options)
        assert [g.event['verb'] for g in clauses.grounded_events]==['dance','hammer']
        nominal_boundary_checked=True
    posture_use_checked=False
    if meta.get('registered_posture_nominal_uses'):
        walking=parse_motion_text_events_traced('A person walks forward in a crouch.',**options)
        assert [g.event['verb'] for g in walking.grounded_events]==['walk']
        assert walking.grounded_events[0].event['slots']=={
            'manner_state':[{'value':'crouching'}],'direction':'forward'}
        static=parse_motion_text_events_traced('A person remains in a squat.',**options)
        assert [g.event['verb'] for g in static.grounded_events]==['squat_still']
        dynamic=parse_motion_text_events_traced('A person crouches down.',**options)
        assert [g.event['verb'] for g in dynamic.grounded_events]==['crouch_down']
        posture_use_checked=True
    entity_np_checked=False
    if meta.get('positive_entity_np_senses'):
        hold=parse_motion_text_events_traced('A person holds a brush.',**options)
        assert [g.event['verb'] for g in hold.grounded_events]==['hold']
        true=parse_motion_text_events_traced('A person brushes their left hand with a brush.',**options)
        assert [g.event['verb'] for g in true.grounded_events].count('brush')==1
        path=parse_motion_text_events_traced('A person climbs up the rock face slowly.',**options)
        assert [g.event['verb'] for g in path.grounded_events]==['climb']
        assert path.grounded_events[0].event['slots']=={'direction':'up','manner':['slowly']}
        guard=parse_motion_text_events_traced('A person kneels and uses a hammer to nail down a sheet.',**options)
        assert 'direction' not in next(g.event['slots'] for g in guard.grounded_events if g.event['verb']=='kneel')
        entity_np_checked=True
    argument_corridor_checked=False
    if meta.get('bounded_argument_count_corridors'):
        phrase='a man throws something twice from a seated position and then rises and throws one more time.'
        act=parse_motion_text_events_traced(phrase,**options)
        assert [g.event['verb'] for g in act.grounded_events]==['throw','rise','throw']
        assert act.grounded_events[0].event['slots']=={'source_state':[{'value':'sitting'}],'repeat_count':2}
        assert act.grounded_events[2].event['slots']=={'repeat_count':1}
        unclear=parse_motion_text_events_traced('A person lifts a doll twice from a seated position.',**options)
        assert 'source_state' not in next(g.event['slots'] for g in unclear.grounded_events if g.event['verb']=='lift')
        argument_corridor_checked=True
    action_use_checked=False
    if meta.get('closed_action_mention_uses'):
        for caption in ('A person describes a lunge.','A person describes jumping jacks.'):
            assert not parse_motion_text_events_traced(caption,**options).grounded_events
        actual=parse_motion_text_events_traced('A person describes jumping jacks while doing jumping jacks.',**options)
        assert [(g.event['verb'],g.event['trigger_idx']) for g in actual.grounded_events]==[('jumping_jack',8)]
        scope=parse_motion_text_events_traced('A person walks forward and describes three lunges.',**options)
        assert scope.grounded_events[0].event['slots']=={'direction':'forward'}
        action_use_checked=True
    collection_np_checked=False
    if meta.get('bounded_collection_action_nps'):
        caption='The girl performs a series of ballet steps.'
        named=parse_motion_text_events_traced(caption,**options)
        assert [g.event['verb'] for g in named.grounded_events]==['step']
        assert named.grounded_events[0].raw_local_text=='performs a series of ballet steps'
        body=parse_motion_text_events_traced('A person repeats a sequence of expressive right hand waves.',**options)
        assert body.grounded_events[0].event['slots']['body_parts']==['right_hand']
        assert not parse_motion_text_events_traced('A person describes a series of kicks.',**options).grounded_events
        collection_np_checked=True
    action_names_checked=False
    if meta.get('unified_action_name_knowledge'):
        from newproj.data.action_concepts import action_name_tables
        tables=action_name_tables()
        assert tables['nominal']['perform']['burpee']=='burpee'
        assert len(tables['legacy_take'])==6
        named=parse_motion_text_events_traced('A person performs a series of burpees.',**options)
        assert [g.event['verb'] for g in named.grounded_events]==['burpee']
        assert named.grounded_events[0].raw_local_text=='performs a series of burpees'
        actual=parse_motion_text_events_traced('A person describes a burpee, then performs a burpee.',**options)
        assert [(g.event['verb'],g.event['trigger_idx']) for g in actual.grounded_events]==[('burpee',8)]
        assert not parse_motion_text_events_traced('A person mentions a burpee.',**options).grounded_events
        action_names_checked=True
    named_forms_checked=False
    if meta.get('bounded_registered_name_forms'):
        named=parse_motion_text_events_traced('A person does two push ups.',**options)
        assert [g.event['verb'] for g in named.grounded_events]==['push_up']
        assert 'direction' not in named.grounded_events[0].event['slots']
        assert 'ups' not in named.grounded_events[0].event['modifier_text'].split()
        assert not parse_motion_text_events_traced('A person describes a push up.',**options).grounded_events
        body=parse_motion_text_events_traced('A person performs a right leg block.',**options)
        assert body.grounded_events[0].event['slots']['body_parts']==['right_leg']
        assert body.grounded_events[0].event['parts_hint']==['lower']
        obj=parse_motion_text_events_traced('A person lies with their head on a block.',**options)
        assert all(g.event['verb']!='block' for g in obj.grounded_events)
        named_forms_checked=True
    activity_checked=False
    if meta.get('positive_activity_arguments'):
        activity=parse_motion_text_events_traced('A person plays a guitar slowly with the left hand.',**options)
        assert [g.event['verb'] for g in activity.grounded_events]==['play_guitar']
        assert activity.grounded_events[0].event['slots']['body_parts']==['left_hand']
        assert activity.grounded_events[0].event['slots']['manner']==['slowly']
        ordinary=parse_motion_text_events_traced('A person holds a tap dance shoe.',**options)
        assert [g.event['verb'] for g in ordinary.grounded_events]==['hold']
        dance=parse_motion_text_events_traced('A person performs a tap dance step.',**options)
        assert [g.event['verb'] for g in dance.grounded_events]==['tap_dance']
        purpose=parse_motion_text_events_traced('A person uses a leash to play tug of war.',**options)
        assert [g.event['verb'] for g in purpose.grounded_events]==['tug_of_war']
        activity_checked=True
    nominal_context_checked=False
    if meta.get('closed_nominal_context_ownership'):
        posture=parse_motion_text_events_traced('A person stands in a lunge.',**options)
        assert [g.event['verb'] for g in posture.grounded_events]==['lunge_still']
        dynamic=parse_motion_text_events_traced('A person lunges forward.',**options)
        assert [g.event['verb'] for g in dynamic.grounded_events]==['lunge']
        obj=parse_motion_text_events_traced('A person sits on an exercise ball.',**options)
        assert [g.event['verb'] for g in obj.grounded_events]==['sit']
        manner=parse_motion_text_events_traced('A person moves with exaggerated gestures.',**options)
        assert not any(g.event['verb'] in {'exaggerat','exaggerate'} for g in manner.grounded_events)
        temporal=parse_motion_text_events_traced('A person plays two guitars at once.',**options)
        assert 'repeat_count' not in temporal.grounded_events[0].event['slots']
        nominal_context_checked=True
    role_arbitration_checked=False
    if meta.get('shared_expression_role_arbitration'):
        purpose=parse_motion_text_events_traced('A person extends his right arm to hand money to someone.',**options)
        assert purpose.grounded_events[0].event['slots']=={'body_parts':['right_arm']}
        location=parse_motion_text_events_traced('A person walks next to a wooden post.',**options)
        assert location.grounded_events[0].event['slots']['target_relation']=='next_to'
        assert location.grounded_events[0].event['slots']['target_role']=='location'
        held=parse_motion_text_events_traced('A person keeps his upper body upright and arms bent.',**options)
        assert [g.event['verb'] for g in held.grounded_events]==['maintain_pose']
        assert len(held.grounded_events[0].event['slots']['manner_state'])==2
        drink=parse_motion_text_events_traced('A person reaches for a bottle to take a drink.',**options)
        assert [g.event['verb'] for g in drink.grounded_events]==['reach','drink']
        role_arbitration_checked=True
    nominal_quantity_checked=False
    if meta.get('certified_nominal_quantities'):
        counted=parse_motion_text_events_traced('A person performs ten mini squats.',**options)
        g=counted.grounded_events[0]
        assert g.event['verb']=='squat' and g.event['slots']['repeat_count']==10
        source=g.slot_provenance['/slots/repeat_count']
        assert source['capability']=='blocked' and source['evidence'][0]['source_text']=='ten mini squats'
        layered=parse_motion_text_events_traced('A person does three squats twice.',**options)
        assert [g.event['verb'] for g in layered.grounded_events]==['squat']
        assert 'repeat_count' not in layered.grounded_events[0].event['slots']
        grouped=parse_motion_text_events_traced('A person performs two sets of three steps.',**options)
        assert all('repeat_count' not in g.event['slots'] for g in grouped.grounded_events)
        objects=parse_motion_text_events_traced('A person performs 3 squats next to two wooden blocks.',**options)
        assert [g.event['verb'] for g in objects.grounded_events]==['squat']
        assert objects.grounded_events[0].event['slots']['repeat_count']==3
        nominal_quantity_checked=True
    semantic_family_checked=False
    if meta.get('reviewed_named_semantic_families'):
        named=parse_motion_text_events_traced('A person performs three pull-ups.',**options)
        g=named.grounded_events[0]
        assert g.event['verb']=='pull_up' and g.event['slots']['repeat_count']==3
        assert g.slot_provenance['/slots/repeat_count']['capability']=='blocked'
        instrument=parse_motion_text_events_traced('A person plays two small hand drums.',**options)
        assert [g.event['verb'] for g in instrument.grounded_events]==['play_drum']
        assert not instrument.grounded_events[0].event['slots']
        qualified=parse_motion_text_events_traced('A person plays a short flute slowly.',**options)
        assert qualified.grounded_events[0].event['slots']=={'manner':['slowly']}
        adverbial=parse_motion_text_events_traced('A person jumps three times in a row.',**options)
        assert [g.event['verb'] for g in adverbial.grounded_events]==['jump']
        assert adverbial.grounded_events[0].event['slots']=={'repeat_count':3}
        semantic_family_checked=True
    eventive_checked=False
    if meta.get('eventive_nominal_roles'):
        action=parse_motion_text_events_traced('A person shoots three layups.',**options).grounded_events[0]
        assert action.event['verb']=='layup' and action.event['slots']['repeat_count']==3
        assert action.slot_provenance['/slots/repeat_count']['capability']=='blocked'
        named=parse_motion_text_events_traced('A person performs two uppercuts.',**options).grounded_events[0]
        assert named.event['verb']=='uppercut' and named.event['slots']['repeat_count']==2
        past=parse_motion_text_events_traced('A person shot two layups.',**options).grounded_events[0]
        assert past.event['verb']=='layup' and past.event['slots']['repeat_count']==2
        obj=parse_motion_text_events_traced('A person holds a shot glass.',**options)
        assert all(g.event['verb']!='shoot' for g in obj.grounded_events)
        anatomy=parse_motion_text_events_traced('A person shoots two handed jump shots.',**options)
        assert anatomy.grounded_events[0].event['verb']=='jump_shot'
        assert 'repeat_count' not in anatomy.grounded_events[0].event['slots']
        eventive_checked=True
    posture_sense_checked=False
    if meta.get('complete_posture_names_and_entity_senses'):
        pose=parse_motion_text_events_traced('A person performs a head stand.',**options)
        assert [g.event['verb'] for g in pose.grounded_events]==['headstand']
        entry=parse_motion_text_events_traced('A person sits up from the floor.',**options)
        assert entry.grounded_events[0].event['verb']=='sit_up'
        result=parse_motion_text_events_traced('A person walks her hands out to a plank.',**options).grounded_events[0]
        assert result.event['slots']['result_state']==[{'value':'planking'}]
        assert 'target' not in result.event['slots']
        assert result.slot_provenance['/slots/result_state/0']['capability']=='blocked'
        obj=parse_motion_text_events_traced('A person places a wig onto a foam head stand.',**options)
        assert all(g.event['verb'] not in {'stand','headstand'} for g in obj.grounded_events)
        assert obj.grounded_events[0].event['slots']['target']=='foam head stand'
        posture_sense_checked=True
    expression_scope_checked=False
    if meta.get('syntax_scope_and_np_tails'):
        scoped=parse_motion_text_events_traced('A person performs a slow, controlled pirouette then waves with her left hand.',**options)
        assert all(g.event['verb']!='control' for g in scoped.grounded_events)
        wave=next(g for g in scoped.grounded_events if g.event['verb']=='wave')
        assert wave.event['slots']['body_parts']==['left_hand'] and 'manner' not in wave.event['slots']
        known=parse_motion_text_events_traced('A person performs a breaststroke kick underwater.',**options)
        assert known.grounded_events[0].event['verb']=='kick'
        roll_text='A person performs a slow, controlled roll underwater.'
        roll=parse_motion_text_events_traced(roll_text,**options).grounded_events[0]
        assert roll.event['verb']=='roll' and roll.raw_local_text=='performs a slow, controlled roll underwater'
        lo,hi=roll.trigger_provenance['expression_span']
        assert roll_text[lo:hi]=='roll' and roll.trigger_provenance['core_anchor']==[lo,hi]
        assert all(g.event['verb']!='box' for g in parse_motion_text_events_traced('A person holds a blue box.',**options).grounded_events)
        expression_scope_checked=True
    state_scope_checked=False
    if meta.get('owned_body_complements'):
        example='A person walks with the right leg elevated on a box and arms extended forward.'
        grounded=parse_motion_text_events_traced(example,**options).grounded_events
        assert [g.event['verb'] for g in grounded]==['walk']
        states=grounded[0].event['slots']['manner_state']
        assert states[0]['value']=='elevated' and states[0]['body_parts']==['right_leg']
        assert states[1]['value']=='extended' and 'direction' not in grounded[0].event['slots']
        passive=parse_motion_text_events_traced('A person walks with his left arm being extended forward.',**options)
        walk,extend=passive.grounded_events
        assert walk.event['verb']=='walk' and 'body_parts' not in walk.event['slots']
        assert extend.event['verb']=='extend' and extend.event['slots']['body_parts']==['left_arm']
        assert extend.slot_provenance['/slots/body_parts/0']['capability']=='blocked'
        state_scope_checked=True
    object_scope_checked=False
    if meta.get('owned_object_complements'):
        text='A person holds a slow rolling ball.'
        grounded=parse_motion_text_events_traced(text,**options).grounded_events
        assert [g.event['verb'] for g in grounded]==['hold']
        assert grounded[0].event['slots']=={} and grounded[0].raw_local_text=='holds a slow rolling ball'
        attached=parse_motion_text_events_traced('A person holds a rope attached to a brown horse.',**options)
        assert [g.event['verb'] for g in attached.grounded_events]==['hold']
        assert attached.grounded_events[0].event['slots']=={}
        band=parse_motion_text_events_traced('A person walks forward with a resistance band looped around his feet.',**options)
        assert [g.event['verb'] for g in band.grounded_events]==['walk']
        assert band.grounded_events[0].event['slots']=={'direction':'forward'}
        bucket=parse_motion_text_events_traced('A person carries a bucket filled with green leaves.',**options)
        assert [g.event['verb'] for g in bucket.grounded_events]==['carry']
        actual=parse_motion_text_events_traced('A person attaches a rope to a hook.',**options)
        assert [g.event['verb'] for g in actual.grounded_events]==['attach']
        object_scope_checked=True
    maintained_activity_checked=False
    if meta.get('maintained_named_activities'):
        text='A person holds a kneeling stretch with the right arm extended forward.'
        ctx=parse_motion_text_events_traced(text,**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['stretch']
        g=ctx.grounded_events[0]
        assert g.event['slots']=={'manner_state':[{'value':'kneeling'}, {'value':'extended','body_parts':['right_arm']}]}
        path='/slots/manner_state/1/body_parts/0'
        assert g.slot_provenance[path]['capability']=='blocked'
        for scope in ('caption','event_local'):
            r=rewrite_slot(ctx,g.event_ref,path,'left_arm',policy='compact_side_v2',scope=scope)
            assert r.status!='success' and not r.replacements
        assert [g.event['verb'] for g in parse_motion_text_events_traced('A person maintains their balance.',**options).grounded_events]==['balance']
        assert [g.event['verb'] for g in parse_motion_text_events_traced('A person holds a stretch board.',**options).grounded_events]==['hold']
        maintained_activity_checked=True
    named_activity_checked=False
    if meta.get('complete_named_realizations'):
        c=parse_motion_text_events_traced('A person executes a high spinning kick with his right leg.',**options)
        assert [g.event['verb'] for g in c.grounded_events]==['kick']
        assert c.grounded_events[0].event['slots']['body_parts']==['right_leg']
        assert set(c.grounded_events[0].event['slots']['manner'])=={'high','spinning'}
        pose=parse_motion_text_events_traced('A person holds a standing split.',**options)
        assert [g.event['verb'] for g in pose.grounded_events]==['maintain_pose']
        assert pose.grounded_events[0].event['slots']['manner']==['standing-split']
        stroke=parse_motion_text_events_traced('A person demonstrates a forward paddling stroke.',**options)
        assert [g.event['verb'] for g in stroke.grounded_events]==['paddle']
        assert stroke.grounded_events[0].event['slots']['direction']=='forward'
        assert [g.event['verb'] for g in parse_motion_text_events_traced('A person holds a spinning kick illustration.',**options).grounded_events]==['hold']
        slow=parse_motion_text_events_traced('A person performs a slow pirouette.',**options)
        g=slow.grounded_events[0];assert g.event['verb']=='pirouette' and g.event['slots']['manner']==['slow']
        assert g.slot_provenance['/slots/manner/0']['capability']=='blocked'
        from newproj.data.compact_slots import MANNER_POLICY
        result=rewrite_slot(slow,g.event_ref,'/slots/manner/0','quick',policy=MANNER_POLICY)
        assert result.status!='success' and not result.replacements
        named_activity_checked=True
    action_np_checked=False
    if meta.get('complete_known_action_nps'):
        for text,core,quality in [
            ('A person performs assisted pull-ups.','pull_up',None),
            ('A person performs a slow neck stretch.','stretch','slow'),
            ('A person makes a fluid wiping motion.','wipe','fluid')]:
            ctx=parse_motion_text_events_traced(text,**options)
            assert len(ctx.grounded_events)==1
            g=ctx.grounded_events[0];assert g.event['verb']==core
            assert g.raw_local_text==text[text.index('performs') if 'performs' in text else text.index('makes'):-1]
            if quality is not None:
                assert g.event['slots']['manner']==[quality]
                assert g.slot_provenance['/slots/manner/0']['capability']=='blocked'
        assert [g.event['verb'] for g in parse_motion_text_events_traced('A person holds a slow neck stretch diagram.',**options).grounded_events]==['hold']
        text='the man performs a single leg deadlift, balancing on his left leg while holding a dumbbell in his right hand.'
        ctx=parse_motion_text_events_traced(text,**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['deadlift','balance','hold']
        g=ctx.grounded_events[-1]
        result=rewrite_slot(ctx,g.event_ref,'/slots/body_parts/0','left_hand',policy='compact_side_v2')
        assert (result.status,result.reason_code)==('ambiguous_grounding','unverified_cross_event_body_scope')
        assert not result.replacements and result.rewritten_caption is None
        local=rewrite_slot(ctx,g.event_ref,'/slots/body_parts/0','left_hand',policy='compact_side_v2',scope='event_local')
        assert local.status=='success' and local.rewritten_caption is None
        assert local.rewritten_local_text=='holding a dumbbell in his left hand'
        action_np_checked=True
    posture_np_checked=False
    if meta.get('owned_posture_np_chains'):
        ctx=parse_motion_text_events_traced('A person moves from a kneeling position to a standing position.',**options)
        assert len(ctx.grounded_events)==1
        g=ctx.grounded_events[0]
        assert g.event['verb']=='move'
        assert g.event['slots']['source_state']==[{'value':'kneeling'}]
        assert g.event['slots']['result_state']==[{'value':'standing'}]
        assert g.slot_provenance['/slots/result_state/0']['capability']=='blocked'
        ctx=parse_motion_text_events_traced('A person lifts it up to a standing position.',**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['lift']
        assert 'result_state' not in ctx.grounded_events[0].event['slots']
        ctx=parse_motion_text_events_traced('A person shifts to a hands and knees stance.',**options)
        assert len(ctx.grounded_events)==1 and ctx.grounded_events[0].event['slots']=={}
        posture_np_checked=True
    nominal_scope_checked=False
    if meta.get('guarded_known_nominal_scopes'):
        ctx=parse_motion_text_events_traced('A person does not perform a quick controlled curl.',**options)
        assert not ctx.grounded_events
        ctx=parse_motion_text_events_traced('A person walks forward and does not perform a curl with the left arm.',**options)
        assert len(ctx.grounded_events)==1
        g=ctx.grounded_events[0];assert g.event['verb']=='walk'
        assert g.event['slots']=={'direction':'forward'}
        ctx=parse_motion_text_events_traced('A person does not perform a quick curl but curls the left arm.',**options)
        assert len(ctx.grounded_events)==1
        assert ctx.grounded_events[0].event['verb']=='curl'
        assert ctx.grounded_events[0].event['slots']['body_parts']==['left_arm']
        nominal_scope_checked=True
    qualifier_knowledge_checked=False
    if meta.get('reviewed_qualifier_nominal_knowledge'):
        ctx=parse_motion_text_events_traced('A person performs barbell squats.',**options)
        assert len(ctx.grounded_events)==1
        g=ctx.grounded_events[0]
        assert g.event['verb']=='squat' and g.event['slots']['manner']==['barbell']
        assert g.slot_provenance['/slots/manner/0']['capability']=='blocked'
        ctx=parse_motion_text_events_traced('A person takes a selfie.',**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['take_selfie']
        ctx=parse_motion_text_events_traced('A person performs chest compressions.',**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['compression']
        assert 'body_parts' not in ctx.grounded_events[0].event['slots']
        ctx=parse_motion_text_events_traced('Another person performs barbell squats.',**options)
        assert ctx.grounded_events[0].event['slots']['manner']==['barbell']
        assert not parse_motion_text_events_traced('Another person does not perform barbell squats.',**options).grounded_events
        ctx=parse_motion_text_events_traced('A person takes a selfie poster.',**options)
        assert 'take_selfie' not in [g.event['verb'] for g in ctx.grounded_events]
        qualifier_knowledge_checked=True
    shared_entity_head_checked=False
    if meta.get('shared_entity_head_evidence'):
        cases={
            'A person carries a quick curl diagram and lifts the left arm.':['carry','lift'],
            'A person carries a curl diagram and a tap dance poster.':['carry'],
            'A person walks to a rock.':['walk'],
            'A person rocks the baby.':['rock'],
            'A person performs a quick curl.':['curl'],
            'A person holds a kick drum.':['hold'],
            'A person holds a foam stretch board.':['hold'],
            'A person drums with the left hand.':['drum'],
            'A person waves using a jump rope.':['wave'],
            'the person jumped with the kick spin.':['jump','kick','spin'],
        }
        for text,expected in cases.items():
            ctx=parse_motion_text_events_traced(text,**options)
            assert [g.event['verb'] for g in ctx.grounded_events]==expected,(text,ctx.to_dict())
        ctx=parse_motion_text_events_traced('A person stands in a dance studio that hosts classes.',**options)
        cores=[g.event['verb'] for g in ctx.grounded_events]
        assert 'stand' in cores and 'dance' not in cores
        ctx=parse_motion_text_events_traced('A person throws a rock with the right hand.',**options)
        assert len(ctx.grounded_events)==1 and ctx.grounded_events[0].event['verb']=='throw'
        assert ctx.grounded_events[0].event['slots']['body_parts']==['right_hand']
        shared_entity_head_checked=True
    concept_admission_checked=False
    if meta.get('complete_concept_admission'):
        for text,expected in (
            ('A person demonstrates a tap dance repeatedly.',['tap_dance']),
            ('The prepared person demonstrates a tap dance.',['tap_dance']),
            ('A person prepared a meal and demonstrates a tap dance.',['prepare','tap_dance'])):
            ctx=parse_motion_text_events_traced(text,**options)
            assert [g.event['verb'] for g in ctx.grounded_events]==expected
            assert all('repeat_count' not in g.event['slots'] for g in ctx.grounded_events)
        assert not parse_motion_text_events_traced('A person is preparing to demonstrate a tap dance.',**options).grounded_events
        ctx=parse_motion_text_events_traced('A person plans to dance and perform a kick.',**options)
        assert 'kick' not in [g.event['verb'] for g in ctx.grounded_events]
        ctx=parse_motion_text_events_traced('A person demonstrates three kicks.',**options)
        assert len(ctx.grounded_events)==1 and ctx.grounded_events[0].event['slots']['repeat_count']==3
        concept_admission_checked=True
    purpose_arguments_checked=False
    if meta.get('complete_purpose_arguments'):
        for text,core,body in (
            ('A person uses the right hand to arrange leafy greens.','arrange',['right_hand']),
            ('A person uses a brush to arrange flowers.','arrange',[]),
            ('A person uses both hands to sort three blocks.','sort',['left_hand','right_hand'])):
            ctx=parse_motion_text_events_traced(text,**options)
            assert len(ctx.grounded_events)==1
            event=ctx.grounded_events[0].event
            assert event['verb']==core and event['slots'].get('body_parts',[])==body
            assert 'repeat_count' not in event['slots']
        ctx=parse_motion_text_events_traced('A person pushes a swing.',**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['push']
        ctx=parse_motion_text_events_traced('A person throws a punch with the right hand.',**options)
        assert [g.event['verb'] for g in ctx.grounded_events]==['punch']
        ctx=parse_motion_text_events_traced('A person sits down to talk.',**options)
        assert all(g.event['slots'].get('target')!='talk' for g in ctx.grounded_events)
        ctx=parse_motion_text_events_traced('A person is preparing to raise the left arm.',**options)
        assert 'raise' not in [g.event['verb'] for g in ctx.grounded_events]
        purpose_arguments_checked=True
    source_text_checked=False
    component=meta.get('component_release')
    if component is not None:
        if component['name']!='source_text_export' or component['version']!='SOURCE-TEXT-EXPORT-01.v1':
            raise ValueError('unsupported_export_component')
        if component['runtime_version']!=meta['version'] or component['default_enabled'] is not False:
            raise ValueError('export_component_runtime_or_default_mismatch')
        import importlib.util
        import tempfile
        spec=importlib.util.spec_from_file_location('verified_candidate_exporter',root/'tools/export_humanml3d_text_events.py')
        exporter=importlib.util.module_from_spec(spec);spec.loader.exec_module(exporter)
        assert exporter.SOURCE_TEXT_SCHEMA==component['schema']
        assert exporter.SOURCE_TEXT_EXPORT_VERSION==component['version']
        with tempfile.TemporaryDirectory(prefix='verify-source-text-') as temp:
            directory=Path(temp);texts=directory/'texts';texts.mkdir()
            (texts/'000001.txt').write_text('A person holds walking sticks.\n')
            rows={}
            for enabled in (False,True):
                out=directory/(str(enabled)+'.jsonl')
                exported=exporter.export_dataset(texts_dir=texts,output_path=out,manifest_path=out.with_suffix('.json'),
                    open_vocab=True,use_caption_nlp=True,dataset_version='verify',limit=1,force=False,
                    event_profile='slot_lean_v2',generic_body_motion='modifier',include_source_text=enabled)
                rows[enabled]=json.loads(out.read_text())
                if enabled:
                    assert exported['source_text']['schema']==component['schema']
            old,new=rows[False],rows[True]
            assert 'source_text_alignment' not in old
            assert new['source_text_alignment']['status']=='aligned'
            assert new['events'][0]['raw_local_text']=='holds walking sticks'
            a,b=new['events'][0]['raw_local_caption_span']
            assert new['caption'][a:b]==new['events'][0]['raw_local_text']
            new['schema_version']=old['schema_version'];new.pop('source_text_alignment')
            for event in new['events']:
                event.pop('raw_local_text');event.pop('raw_local_caption_span')
            assert old==new
        source_text_checked=True
    return {'version':meta['version'],'files_verified':len(paths),'runtime_match':True,'parser_origin_verified':True,
        'ordinary_traced_equal':True,'local_side_success':True,'caption_permission_not_expanded':True,
        'literal_manner_success':True,'original_context_unchanged':True,'motion_data_read':False,
        'direction_lr_success_and_head_refusal_checked':lr_checked,'owned_modifier_corridors_checked':modifier_checked,
        'bounded_object_np_lifetime_checked':object_np_checked,'nominal_use_classification_checked':nominal_use_checked,
        'closed_instrument_and_body_purpose_checked':instrument_checked,
        'bounded_body_posture_corridors_checked':posture_checked,
        'closed_maintenance_body_states_checked':maintenance_checked,
        'maintained_posture_nominals_checked':nominal_posture_checked,
        'complete_body_surface_configurations_checked':configuration_checked,
        'bounded_nominal_span_ownership_checked':nominal_span_checked,
        'bounded_nominal_head_ownership_checked':nominal_boundary_checked,
        'registered_posture_nominal_uses_checked':posture_use_checked,
        'positive_entity_np_senses_checked':entity_np_checked,
        'bounded_argument_count_corridors_checked':argument_corridor_checked,
        'closed_action_mention_uses_checked':action_use_checked,
        'bounded_collection_action_nps_checked':collection_np_checked,
        'unified_action_name_knowledge_checked':action_names_checked,
        'bounded_registered_name_forms_checked':named_forms_checked,
        'positive_activity_arguments_checked':activity_checked,
        'closed_nominal_context_ownership_checked':nominal_context_checked,
        'shared_expression_role_arbitration_checked':role_arbitration_checked,
        'certified_nominal_quantities_checked':nominal_quantity_checked,
        'reviewed_named_semantic_families_checked':semantic_family_checked,
        'eventive_nominal_roles_checked':eventive_checked,
        'complete_posture_names_and_entity_senses_checked':posture_sense_checked,
        'syntax_scope_and_np_tails_checked':expression_scope_checked,
        'owned_body_complements_checked':state_scope_checked,
        'owned_object_complements_checked':object_scope_checked,
        'maintained_named_activities_checked':maintained_activity_checked,
        'complete_named_realizations_checked':named_activity_checked,
        'complete_known_action_nps_checked':action_np_checked,
        'owned_posture_np_chains_checked':posture_np_checked,
        'guarded_known_nominal_scopes_checked':nominal_scope_checked,
        'reviewed_qualifier_nominal_knowledge_checked':qualifier_knowledge_checked,
        'shared_entity_head_evidence_checked':shared_entity_head_checked,
        'complete_concept_admission_checked':concept_admission_checked,
        'complete_purpose_arguments_checked':purpose_arguments_checked,
        'source_text_export_checked':source_text_checked,
        'export_component_version':component['version'] if component else None}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--manifest',type=Path)
    args=ap.parse_args()
    try:
        result=verify(args.root,args.manifest or args.root/'CANDIDATE_VERSION.json')
    except (AssertionError,ValueError,KeyError,ImportError,OSError) as e:
        print(json.dumps({'verified':False,'reason':str(e)},ensure_ascii=False));raise SystemExit(1)
    print(json.dumps({'verified':True,**result}))


if __name__=='__main__':main()
