"""Versioned final projection of the role writer, never a second text parser.

Body labels consume confirmed per-head bindings, not scalar side or mask bits.
Tracing retains selected source components; this module grants no edit permission.
"""
from copy import deepcopy

PROFILE = "slot_lean_v1"
UNIFIED_PROFILE = "slot_lean_v2"
PROFILES = {PROFILE, UNIFIED_PROFILE}
STATE_KEYS = ("source_state", "result_state", "manner_state")
BUSINESS_KEYS = set(STATE_KEYS) | {"body_parts", "direction", "path_relation", "manner", "style",
    "target", "target_relation", "target_role", "repeat_count", "repeat_text", "terrain"}
UNIFIED_BUSINESS_KEYS = BUSINESS_KEYS - {"style"}
MANNER_POLICY = "manner_literal_v1"
# Historical import compatibility only. Permission is an explicit directed edge.
MANNER_EDIT_GROUPS = {"speed": frozenset({"slowly", "quickly"})}
SIDE_POLICY = "compact_side_v1"
ROLE_SIDE_POLICY = "compact_side_v2"
PAIRED_PARTS = {"hand", "arm", "forearm", "elbow", "shoulder", "hip", "leg", "knee", "foot", "ankle"}
LOCAL_BODY_SOURCE_RULES = frozenset({'role_bound_body_frame_instrument',
    'role_bound_body_frame_possessive', 'role_bound_body_frame_particle'})


def side_edit_layout(path, *, policy=SIDE_POLICY):
    """Internal path lens, not a new public Event or ownership graph."""
    import re
    if policy not in {SIDE_POLICY, ROLE_SIDE_POLICY}:
        return None
    if re.fullmatch(r'/slots/body_parts/[0-9]+', path):
        return {'kind': 'root', 'container': '/slots/body_parts', 'parent': None}
    if policy == ROLE_SIDE_POLICY:
        match = re.fullmatch(r'/slots/manner_state/([0-9]+)/body_parts/[0-9]+', path)
        if match:
            parent = '/slots/manner_state/' + match[1]
            return {'kind': 'state', 'container': parent + '/body_parts', 'parent': parent}
        if path == '/slots/target':
            return {'kind': 'target', 'container': None, 'parent': '/slots/target_role'}
    return None


def side_edit_source(entry, *, policy=SIDE_POLICY, scope='caption', _configuration_projection=False):
    """Source-only preflight, NOT predicate/context/edit authorization.

    First renderer: a root member with one explicit singular part and one
    left/right component on the same confirmed head. No shared both or regions.
    """
    if scope not in {'caption','event_local'}: return None
    layout = side_edit_layout(entry['slot_path'], policy=policy)
    if (layout is None
            or entry.get('composition_kind') != 'body_part_binding'
            or entry['origin'] != 'explicit' or entry['grounding_status'] != 'located'
            or entry.get('expression_shape') != 'composed' or entry.get('depends_on')):
        return None
    parts = entry.get('components', {})
    evidence = entry['evidence']
    local_root = scope=='event_local' and layout['kind']=='root'
    if any(e.get('rule_id','').startswith(('role_bound_nominal_effector','role_bound_generic_motion',
                                         'role_bound_maintenance_','role_bound_configuration_process'))
            or e.get('rule_id')=='role_bound_configuration_component'
            and not (_configuration_projection and layout['kind']=='state')
            or e.get('rule_id','').startswith('role_bound_body_frame_')
            and not (local_root and e['rule_id'] in LOCAL_BODY_SOURCE_RULES) for e in evidence):
        return None  # New nominal extraction has not been accepted for editing.
    if (parts.get('part') not in PAIRED_PARTS or parts.get('side') not in {'left', 'right'}
            or parts.get('region') is not None or len(evidence) != 2):
        return None
    sources = {e.get('component'): e for e in evidence}
    if set(sources) != {'part', 'side'}:
        return None
    head = sources['part'].get('body_head_index')
    if head is None or sources['side'].get('body_head_index') != head:
        return None
    roles = ({'effector'}, {'effector'}) if layout['kind'] == 'root' else (
        ({'manner_state'}, {'manner_state'}) if layout['kind'] == 'state' else
        ({'contact', 'goal', 'reference', 'location'}, {'target'}))
    if (local_root and all(e.get('rule_id')=='role_bound_support' and e.get('role')=='support' for e in evidence)):
        roles=({'support'},{'support'})
    if (sources['part'].get('role') not in roles[0] or sources['side'].get('role') not in roles[1]
            or any(e['local_span'] is None or len(e['token_indices']) != 1 for e in evidence)):
        return None
    if sources['part']['token_indices'] != [head] or sources['side']['token_indices'] != [head - 1]:
        return None
    return sources


def side_edit_preflight(entry, *, policy=ROLE_SIDE_POLICY, scope='caption'):
    """Additive scope-aware SOURCE signal. No actor/assertion/edit guarantee."""
    selected=side_edit_source(entry,policy=policy,scope=scope)
    if selected:
        return {'capability':'candidate','edit_policy':policy,
            'edit_spans':[selected['side']['caption_span']],
            'reason_code':'compact_side_request_guards_required'}
    reason=('no_independent_literal_source' if entry.get('origin')!='explicit' or entry.get('depends_on')
        else 'no_located_body_source' if entry.get('grounding_status')!='located'
        else 'body_source_not_certified_for_scope')
    return {'capability':'blocked','edit_spans':[],'reason_code':reason}


def slot_value(event,path):
    value=event
    for word in path.strip('/').split('/'):
        value=value[int(word)] if isinstance(value,list) else value[word]
    return value


def load_manner_edit_edges():
    """Frozen local registry, no optional NLP/WordNet or inferred edge closure."""
    import json
    from pathlib import Path
    from .manner_expressions import ADVERBS
    data=json.loads((Path(__file__).resolve().parent.parent/'configs/manner_edit_edges_v1.json').read_text())
    if data.get('schema')!='motion.manner_edit_edges.v1':
        raise ValueError('invalid_manner_edge_schema')
    frames=data['frames'];seen=set()
    if set(frames)!={'legacy_speed','physical_speed','caution_motion','postural_steadiness'}:
        raise ValueError('invalid_manner_edge_frames')
    for name,frame in frames.items():
        if (frame['dimension'] not in data['conflict_members'] or type(frame['post_core_only']) is not bool
                or name!='legacy_speed' and (not frame['post_core_only'] or not frame['cores'])):
            raise ValueError('invalid_manner_edge_frame')
    for edge in data['edges']:
        pair=(edge['source'],edge['target'])
        if pair in seen or pair[0]==pair[1] or not set(pair)<=ADVERBS or edge['frame'] not in frames or not edge['sense']:
            raise ValueError('invalid_manner_edit_edge')
        if not set(pair)<=set(data['conflict_members'][frames[edge['frame']]['dimension']]):
            raise ValueError('manner_edge_dimension_mismatch')
        seen.add(pair)
    return data


def manner_edit_source(entry):
    """Literal writer preflight, not final scope or predicate authorization."""
    import re
    if (not re.fullmatch(r'/slots/manner/(?:0|[1-9][0-9]*)',entry['slot_path'])
            or entry['origin']!='explicit' or entry['grounding_status']!='located'
            or entry.get('depends_on') or entry.get('expression_shape')!='atomic'
            or entry['normalized_value'] not in {e['source'] for e in load_manner_edit_edges()['edges']}
            or len(entry['evidence'])!=1):
        return None
    e=entry['evidence'][0]
    return e if (e.get('role')=='motion_manner' and e['rule_id']=='role_bound_motion_manner'
        and len(e['token_indices'])==1 and e['local_span'] is not None) else None


def encode_body(part, side=None, region=None):
    from .motion_event_parser import BODY_PART_CANONICAL
    region = {"top":"upper", "bottom":"lower"}.get(region, region)
    if part not in set(BODY_PART_CANONICAL.values()) or side not in {None,"left","right","both"}:
        raise ValueError("invalid_body_label_components")
    if region not in {None,"upper","lower"} or region is not None and part != "body":
        raise ValueError("invalid_body_region")
    sides = ["left","right"] if side == "both" else [side]
    return ["_".join(x for x in (s,region,part) if x) for s in sides]


def decode_body(label):
    """Controlled codec; arbitrary underscore strings are not anatomical labels."""
    if not isinstance(label,str):
        raise ValueError("invalid_body_label")
    words = label.split("_")
    side = words.pop(0) if words and words[0] in {"left","right"} else None
    region = words.pop(0) if words and words[0] in {"upper","lower"} else None
    if len(words)!=1:
        raise ValueError("invalid_body_label")
    part = words[0]
    if encode_body(part,side,region)!=[label]:
        raise ValueError("invalid_body_label")
    return {"part":part,"side":side,"region":region}


def _source(frame, event_index, key, value, indices, role, head, component):
    from .semantic_roles import recognition_semantics
    item = {"operation_id":f"e{event_index}:op{len(frame['history'])}","operation":"recognize",
            "key":key,"value":value,"indices":list(indices),"rule_id":"role_bound_compact_component",
            "role":role,"body_head_index":head,"component":component,
            "semantics":recognition_semantics(key,value,"role_bound_compact_component",role=role)}
    if component=="region":
        item["semantics"].update(kind="body_region")
    elif component=="side" and role in STATE_KEYS:
        item['semantics'].update(kind='body_laterality')
    frame['history'].append(item)
    return item


def _components(frame, event_index, plan, binding, role="effector"):
    head = binding['head_index']
    if 'source_event_index' in binding:
        return []  # Inherited values do not fabricate an in-window literal.
    out=[]
    for key,component in (("body_parts","part"),("side","side")):
        expected=binding['part'] if key=='body_parts' else binding.get('side')
        if expected is None:
            continue
        matches=[m for m in frame['recognitions'].get(key,[]) if m.get('body_head_index')==head
                 and m.get('role')==role and m['value']==expected]
        for m in matches:
            out.append({**deepcopy(m),'component':component})
    if not any(m['component']=='part' for m in out):
        out.append(_source(frame,event_index,'body_parts',binding['part'],[head],role,head,'part'))
    if binding.get('side') and not any(m['component']=='side' for m in out):
        _,item=plan.body_np_start(head,0,configuration=role in STATE_KEYS)
        index=item[1] if item and item[1] is not None else head
        out.append(_source(frame,event_index,'side',binding['side'],[index],role,head,'side'))
    if binding.get('region'):
        index=binding.get('region_index')
        if index is None:
            raise ValueError('body_region_without_source')
        out.append(_source(frame,event_index,'body_parts',binding['region'],[index],role,head,'region'))
    if (plan.candidates[event_index].trigger_idx,head) in plan.generic_motion_state_heads:
        for item in out:
            item['rule_id']='role_bound_generic_motion_component'
    if plan.argument_frames.get((plan.candidates[event_index].trigger_idx,head))=='maintenance_state':
        for item in out:
            item['rule_id']='role_bound_maintenance_state_component'
    if role in STATE_KEYS and (plan.candidates[event_index].trigger_idx,head) in plan.complete_configuration_heads:
        for item in out:
            item['rule_id']='role_bound_configuration_component'
    if any(f['head']==plan.candidates[event_index].trigger_idx and f.get('maintenance_core')
           for f in plan.nominal_frames.values()):
        for item in out:
            item['rule_id']='role_bound_maintenance_nominal_component'
    return out


def _record(value, matches, components=None, origin='explicit', dependencies=()):
    result={'value':deepcopy(value),'matches':deepcopy(matches),'origin':origin,
            'rule_id':'compact_role_projection','depends_on':deepcopy(list(dependencies))}
    if components is not None:
        result.update(composition_kind='body_part_binding',components=deepcopy(components))
    return result


def project_events(events, plan, collector=None, *, profile=PROFILE):
    """Serialize the existing writer once, after inheritance has finished.

    Internal lexical slots are not returned beside compact ones. Legacy profiles
    never call this function. Final parts_hint is a compatibility routing field.
    """
    prepared=[]
    for event in events:
        original=event.slots
        slots={k:deepcopy(v) for k,v in original.items() if k in BUSINESS_KEYS}
        bindings=plan.body_bindings.get(event.trigger_idx,[])
        labels=sorted({x for b in bindings for x in encode_body(b['part'],b.get('side'),b.get('region'))})
        if original.get('body_parts') and not bindings:
            raise ValueError('compact_body_without_confirmed_binding')
        if labels:
            slots['body_parts']=labels
        for key in STATE_KEYS:
            if key not in slots:
                continue
            for record in slots[key]:
                record['body_parts']=sorted({label for p in record.get('body_parts',[]) for label in
                    encode_body(p,record.get('side'),record.get('body_region'))})
                if not record['body_parts']:
                    record.pop('body_parts')
                record.pop('side',None)
                record.pop('body_region',None)
        # An independent maintained configuration already identifies its own
        # body. Do not repeat the exact same body set in a second business slot.
        configured={p for s in slots.get('manner_state',[]) for p in s.get('body_parts',[])}
        body_in_state=bool(labels and event.verb=='maintain_pose' and set(labels)==configured)
        if body_in_state:
            slots.pop('body_parts',None)
        if original.get('target_side'):
            from .motion_event_parser import BODY_PART_CANONICAL
            if original.get('target') not in set(BODY_PART_CANONICAL.values()):
                raise ValueError('compact_target_side_without_anatomy')
            slots['target']=encode_body(original['target'],original['target_side'])[0]
        if original.get('named_t_pose') and event.verb not in {'t-pose','tpose'}:
            current=slots.get('style')
            slots['style']='t-pose' if current is None else current if current=='t-pose' else sorted({current,'t-pose'})
        prepared.append((slots,bindings,body_in_state))

    for i,event in enumerate(events):
        slots,bindings,body_in_state=prepared[i]
        original=event.slots
        if collector is not None:
            frame=collector.frames[i]
            records={}
            for key,value in original.items():
                if key not in BUSINESS_KEYS and key not in {'side','effector','target_side'}:
                    frame['history'].append({'operation_id':f'e{i}:op{len(frame["history"])}',
                        'operation':'diagnostic','key':key,'value':deepcopy(value),
                        'rule_id':'compact_nonbusiness_metadata'})
            for j,label in enumerate(slots.get('body_parts',[])):
                matches=[]; deps=[]; origin='explicit'
                for b in bindings:
                    if label not in encode_body(b['part'],b.get('side'),b.get('region')):
                        continue
                    matches+=_components(frame,i,plan,b,role=b.get('role','effector'))
                    if b.get('side')=='both':
                        origin='derived'
                    if 'source_event_index' in b:
                        origin='inherited'
                        k=b['source_event_index']
                        dest=prepared[k][0]
                        if label in dest.get('body_parts',[]):
                            path='/slots/body_parts/'+str(dest['body_parts'].index(label))
                        else:
                            path='/slots/manner_state'
                        deps.append({'event_index':k,'field_path':path})
                records['/slots/body_parts/'+str(j)]=_record(label,matches,decode_body(label),origin,deps)
            for key in STATE_KEYS:
                if key not in slots:
                    continue
                old=frame['records'].get(key,{})
                for j,record in enumerate(slots[key]):
                    path=f'/slots/{key}/{j}'
                    old_value=original[key][j]
                    matches=[m for m in old.get('matches',[]) if m['value']==old_value]
                    records[path]=_record(record,matches,origin=old.get('origin','unresolved'),
                                          dependencies=old.get('depends_on',[]))
                    for k,label in enumerate(record.get('body_parts',[])):
                        sources=[]
                        for m in matches:
                            head=m.get('body_head_index')
                            if head is None:
                                continue  # Never reverse-search a body in reference text.
                            binding={'part':plan.configuration_body[plan.tokens[head]],
                                'side':old_value.get('side'),'head_index':head,
                                **plan.body_regions.get(head,{})}
                            if label in encode_body(binding['part'],binding['side'],binding.get('region')):
                                sources+=_components(frame,i,plan,binding,role=key)
                        origin='derived' if old_value.get('side')=='both' else 'explicit' if sources else 'unresolved'
                        records[path+'/body_parts/'+str(k)]=_record(label,sources,decode_body(label),origin)
            if original.get('target_side'):
                old=frame['records'].get('target',{})
                heads={m.get('body_head_index') for m in old.get('matches',[])}-{None}
                sources=[]
                for head in sorted(heads):
                    sources += [{**deepcopy(m),'component':'part'} for m in old.get('matches',[])
                                if m.get('body_head_index')==head]
                    sources += [{**deepcopy(m),'component':'side'} for m in frame['recognitions'].get('target_side',[])
                                if m.get('body_head_index')==head]
                records['/slots/target']=_record(slots['target'],sources,decode_body(slots['target']),
                                                'explicit' if sources else 'unresolved')
            if original.get('named_t_pose') and slots.get('style')!=original.get('style'):
                # The actual named-pose recognizer supplied this semantic value,
                # but its literal span is not yet instrumented. Do not invent it.
                values=slots['style'] if isinstance(slots['style'],list) else [slots['style']]
                for j,value in enumerate(values):
                    path='/slots/style'+('/'+str(j) if isinstance(slots['style'],list) else '')
                    records[path]=_record(value,[],origin='unresolved')
            frame['slot_records']=records
            for key in list(frame['records']):
                if key not in slots:
                    del frame['records'][key]
            for key,value in slots.items():
                if key in frame['records']:
                    frame['records'][key]['value']=deepcopy(value)
            field=frame['parts']
            for dep in field.get('depends_on',[]):
                k=dep.get('event_index',i)
                if dep['field_path']=='/slots/body_parts' and prepared[k][2]:
                    dep['field_path']='/slots/manner_state'
            frame['history'].append({'operation_id':f'e{i}:op{len(frame["history"])}',
                'operation':'slot_projection','rule_id':'compact_role_projection',
                'output_paths':list(records),'removed_fields':[k for k in original if k not in slots]})
        event.slots=slots
    if profile == UNIFIED_PROFILE:
        _unify_manner(events,collector)


def _unify_manner(events,collector):
    """Versioned field lens over the same selected facts, not new extraction.

    Keep type labels first and original manner order thereafter, de-duplicating
    values but never sources. Uninstrumented labels remain unresolved.
    """
    for i,event in enumerate(events):
        slots=event.slots
        style=slots.pop('style',[])
        types=style if isinstance(style,list) else [style]
        manners=slots.get('manner',[])
        values=list(dict.fromkeys([*types,*manners]))
        if not values:
            continue
        slots['manner']=values
        if collector is None:
            continue
        frame=collector.frames[i]
        old=deepcopy(frame['records'])
        old_exact=deepcopy(frame['slot_records'])
        for path in list(frame['slot_records']):
            if path.startswith(('/slots/style','/slots/manner/')):
                del frame['slot_records'][path]
        for j,value in enumerate(values):
            sources=[];origins=[];deps=[]
            for field,items in (('style',types),('manner',manners)):
                for k,item in enumerate(items):
                    if item!=value:
                        continue
                    path='/slots/'+field+('/'+str(k) if field=='manner' or isinstance(style,list) else '')
                    record=old_exact.get(path,old.get(field,{}))
                    matches=record.get('matches',[])
                    if field=='manner' and path not in old_exact:
                        matches=matches[k:k+1]
                    else:
                        matches=[m for m in matches if m['value']==value]
                    sources.extend(deepcopy(matches));origins.append(record.get('origin','unresolved') if matches else 'unresolved')
                    deps.extend(record.get('depends_on',[]))
            unique={m['operation_id']:m for m in sources}
            frame['slot_records']['/slots/manner/'+str(j)]=_record(value,list(unique.values()),
                origin='explicit' if origins and all(o=='explicit' for o in origins) else 'unresolved',dependencies=deps)
        frame['records'].pop('style',None)
        frame['records']['manner']={'value':deepcopy(values),'origin':'explicit','matches':[],
            'rule_id':'unified_manner_projection','depends_on':[]}
        frame['unified_manner']=True
        frame['history'].append({'operation_id':f'e{i}:op{len(frame["history"])}','operation':'slot_projection',
            'rule_id':'unified_manner_projection','removed_fields':['style'] if types else [],
            'output_paths':['/slots/manner/'+str(j) for j in range(len(values))]})
