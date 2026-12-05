"""One literal side facet of a compact root body member, no free rewrite.

No extra public event structure. Expected business slots, routing, bindings,
normalized text and token projections are frozen before the one-token patch.
The source preflight signal is NOT assertion/actor proof or edit permission.
"""
from copy import deepcopy
from dataclasses import dataclass, field
import re

from .compact_slots import (PROFILE, PROFILES, SIDE_POLICY, ROLE_SIDE_POLICY, decode_body,
                            side_edit_source, side_edit_layout, slot_value)
from .extraction_roles import RolePlan
from .semantic_roles import assertion_frame_guard, predicate_binding, unsupported_support_side_context
from .slot_provenance_types import digest
from .slot_rewrite import (RewriteResult, SourceContextError, _context, _verified_context,
                           _reparse, _same, _overlap, _map_span, _case)
from .caption_frames import NOUN_DETERMINERS
from .extraction_roles import CONFIG_RELATIONS, RELATION_OPENERS

RENDERER = 'compact_root_side.v1'
ROLE_RENDERER = 'compact_body_side.v2'


@dataclass(frozen=True)
class LocalRewriteResult:
    """A local artifact cannot masquerade as a reparsed caption context."""
    status: str
    reason_code: str
    original_local_text: str
    rewritten_local_text: object = None
    local_event: object = None
    replacements: tuple = ()
    diagnostics: tuple = ()
    log: object = field(default_factory=dict)

    @property
    def rewritten_caption(self): return None

    @property
    def updated_context(self): return None

    def to_dict(self):
        return {'schema':'motion.local_slot_rewrite.v1','scope':'event_local',
            'validation_scope':'selected_event_and_frozen_lateral_projections' if self.status=='success' else 'not_validated',
            'status':self.status,'reason_code':self.reason_code,
            'original_local_text':self.original_local_text,'rewritten_local_text':self.rewritten_local_text,
            'local_event':deepcopy(self.local_event),'replacements':deepcopy(list(self.replacements)),
            'diagnostics':deepcopy(list(self.diagnostics)),'log':deepcopy(self.log)}


def _same_head_projection_closure(target, slot_path, layout, selected, old_parts, policy):
    """Authenticate same head + same lateral attribute, not generic overlap."""
    closure={slot_path:layout};parents=set()
    span=selected['side']['caption_span'];head=selected['part']['body_head_index']
    for path,entry in target.slot_provenance.items():
        if path==slot_path or entry.get('composition_kind')!='body_part_binding': continue
        if not any(_overlap(span,e['caption_span']) for e in entry['evidence']): continue
        other=side_edit_layout(path,policy=ROLE_SIDE_POLICY)
        source=side_edit_source(entry,policy=ROLE_SIDE_POLICY,
            scope='event_local' if layout['kind']=='root' else 'caption',
            _configuration_projection=layout['kind']=='root')
        if (layout['kind']=='target' or other is None or other['kind'] not in {'root','state'}
                or source is None or entry['components']!=old_parts
                or source['part']['body_head_index']!=head
                or source['part']['caption_span']!=selected['part']['caption_span']
                or source['side']['caption_span']!=span):
            return None
        if other['parent']:
            parent=_registered_parent(target,other,source,old_parts)
            if parent is None: return None
            parents.add(parent)
        closure[path]=other
    return closure,parents


def _set_slot(event, path, value):
    parent, word = path.rsplit('/', 1)
    dest = slot_value(event, parent)
    dest[int(word) if isinstance(dest, list) else word] = value


def _registered_parent(target, layout, selected, old_parts):
    """Validate the one text/value projection BEFORE permitting an overlap."""
    path = layout['parent']
    parent = target.slot_provenance.get(path)
    if (parent is None or parent['origin'] != 'explicit' or parent['grounding_status'] != 'located'
            or parent.get('depends_on') or len(parent['evidence']) != 1):
        return None
    e = parent['evidence'][0]
    side = selected['side']
    if (e.get('body_head_index') != side['body_head_index'] or e['local_span'] is None
            or not e['caption_span'][0] <= side['caption_span'][0] < side['caption_span'][1] <= e['caption_span'][1]):
        return None
    if layout['kind'] == 'state':
        record = slot_value(target.event, path)
        semantic = e['semantics'].get('semantic_value')
        if (e.get('role') != 'manner_state' or e['semantics']['kind'] != 'configuration_state'
                or not isinstance(semantic, dict) or semantic.get('side') != old_parts['side']
                or old_parts['part'] not in semantic.get('body_parts', [])
                or semantic.get('value') != record.get('value')):
            return None
    elif layout['kind'] == 'target':
        role = target.event['slots'].get('target_role')
        if (role not in {'contact', 'goal', 'reference', 'location'}
                or e.get('role') != role or e['semantics'].get('semantic_value') != role
                or selected['part'].get('role') != role):
            return None
    return path


def _dependencies(event):
    for entry in list(event.slot_provenance.values()) + list(event.field_provenance.values()):
        yield from entry.get('depends_on', [])


def _body_binding_snapshot(event):
    field = event.field_provenance['/parts_hint']
    return {k: deepcopy(field.get(k)) for k in
            ('origin', 'body_bindings', 'prior_core', 'prior_parts', 'core_support_parts')}


def _source_signature(entry, patch=None):
    """Compare actual component ownership, not unstable operation/context refs."""
    result = {'origin': entry['origin'], 'components': deepcopy(entry.get('components')),
              'composition_kind': entry.get('composition_kind'), 'evidence': []}
    for e in entry['evidence']:
        item = {k: deepcopy(e.get(k)) for k in
                ('caption_span', 'token_indices', 'body_head_index', 'component', 'role', 'semantics', 'source_text')}
        if patch:
            item['caption_span'] = _map_span(item['caption_span'], [patch])
            a, b = e['caption_span']
            if a <= patch['old_start'] < patch['old_end'] <= b:
                item['source_text'] = (e['source_text'][:patch['old_start'] - a] + patch['new_text']
                                       + e['source_text'][patch['old_end'] - a:])
                if e.get('component') == 'side':
                    item['semantics']['semantic_value'] = patch['new_text'].lower()
                    result['components']['side'] = patch['new_text'].lower()
                elif item['semantics']['kind'] == 'configuration_state':
                    item['semantics']['semantic_value']['side'] = patch['new_text'].lower()
        result['evidence'].append(item)
    return result


def _unverified_lateral_references(target, source, new_side):
    """Protect bounded raw relational mentions, even when no slot owns them.

    This is an abstention gate, not a new body/ellipsis extractor. A direction
    actually owned by the existing writer and an explicit different body head
    do not become counterpart references just because their side words match.
    Only the selected event's window participates, including for local edits.
    """
    from . import motion_event_parser as parser
    tokens, caption = source['tokens'], source['caption']
    lo, hi = target.event['local_start'], target.event['local_end']
    relations = CONFIG_RELATIONS | {'across', 'near', 'to', 'toward', 'towards', 'with', 'from'}
    directions = {
        i for entry in target.slot_provenance.values()
        if entry['origin'] == 'explicit' and entry['grounding_status'] == 'located'
        for e in entry['evidence']
        if e.get('semantics', {}).get('kind') == 'path_direction'
        and e.get('role') == 'motion_direction'
        and e['semantics'].get('semantic_value') == new_side
        and len(e['token_indices']) == 1
        for i in e['token_indices']
    }
    # Use the existing target head and the *same* PP's role receipt. A broad
    # span or a bare normalized target value alone cannot certify a referent.
    target_entry = target.slot_provenance.get('/slots/target', {})
    role_entry = target.slot_provenance.get('/slots/target_role', {})
    spatial_sources = []
    proforms = {'one', 'ones', 'it', 'them', 'this', 'that', 'these', 'those'}
    if all(e.get('origin') == 'explicit' and e.get('grounding_status') == 'located'
           and not e.get('depends_on') for e in (target_entry, role_entry)):
        for relation in role_entry['evidence']:
            if (relation.get('semantics', {}).get('kind') != 'spatial_relation'
                    or relation.get('role') not in {'contact', 'goal', 'reference', 'location'}):
                continue
            for head in target_entry['evidence']:
                if (head.get('semantics', {}).get('kind') == 'spatial_relation'
                        and head['token_indices']
                        and tokens[max(head['token_indices'])]['lemma'] not in proforms
                        and set(head['token_indices']) <= set(relation['token_indices'])):
                    spatial_sources.append((set(relation['token_indices']), max(head['token_indices'])))
    unresolved = []
    for i in range(lo, hi + 1):
        if tokens[i]['lemma'] != new_side or i in directions:
            continue
        j = i - 1
        while j >= max(lo, i - 2) and tokens[j]['lemma'] in NOUN_DETERMINERS:
            j -= 1
        if j < lo or tokens[j]['lemma'] not in relations:
            continue
        if any(i in indices and i < head <= hi for indices, head in spatial_sources):
            continue
        start, end = tokens[j]['caption_span'][0], tokens[i]['caption_span'][1]
        if re.search(r'[.!?;,]', caption[start:end]):
            continue
        if (i < hi and tokens[i + 1]['lemma'] in parser.BODY_PART_CANONICAL
                and not re.search(r'[.!?;,]', caption[end:tokens[i + 1]['caption_span'][0]])):
            continue  # Existing explicit same-part collision guard runs first.
        unresolved.append({'reason_code': 'unverified_lateral_reference',
            'caption_span': [start, end], 'source_text': caption[start:end],
            'side_token_index': i, 'inferred_body_part': None,
            'scope': 'selected_event_raw_window'})
    return unresolved


def _new_local_body_guard(target, source, selected):
    """Certify a bounded existing receipt, never infer actor/limb from a prior.

    Additional gates apply ONLY to newly admitted root sources. Unknown object
    prefixes abstain rather than trying to solve general possessive attachment.
    """
    from . import motion_event_parser as parser
    from .caption_frames import BODY_OBJECT_PARTICLES
    tokens=source['tokens'];lo=target.event['local_start'];hi=target.event['local_end']
    head=selected['part']['body_head_index'];part=selected['part']['source_text'].lower()
    if tokens[hi]['raw'].lower() in NOUN_DETERMINERS|RELATION_OPENERS|{'and','or'}:
        return 'unverified_local_body_attachment'  # Clipped/unclosed NP is not a certificate.
    family=lambda p: ('upper' if p in {'hand','arm','forearm','elbow','shoulder'} else
                     'lower' if p in {'hip','leg','knee','foot','ankle'} else p)
    if any(i!=head and family(parser.BODY_PART_CANONICAL[tokens[i]['lemma']])==family(part)
           for i in range(lo,hi+1) if tokens[i]['lemma'] in parser.BODY_PART_CANONICAL):
        return 'unverified_body_role_coupling'
    if any(tokens[i]['lemma'] in parser.PEOPLE_WORDS|{'he','she','they','someone','somebody'}
           for i in range(lo+1,hi+1)):
        return 'unverified_local_body_actor'
    if head<hi and tokens[head+1]['lemma'] in {'of','for','whose'}:
        return 'unverified_body_possessor'
    rules={e['rule_id'] for e in selected.values()}
    if len(rules)!=1: return 'unverified_local_body_attachment'
    rule=next(iter(rules));start=head-1
    if start>lo and tokens[start-1]['raw'].lower() in NOUN_DETERMINERS: start-=1
    expression=target.trigger_provenance.get('expression_span')
    if not expression: return 'unverified_local_body_attachment'
    core_end=max(i for i,t in enumerate(tokens) if t['caption_span'][1]<=expression[1])
    if start<=core_end: return 'unverified_local_body_attachment'
    marker=start-1;raw=lambda i:tokens[i]['raw'].lower()
    if rule=='role_bound_body_frame_particle':
        prefix=[raw(i) for i in range(core_end+1,start)]
        if not (1<=len(prefix)<=2 and set(prefix)<=BODY_OBJECT_PARTICLES):
            return 'unverified_local_body_attachment'
        marker=start
    elif rule=='role_bound_body_frame_instrument':
        if raw(marker)!='using': return 'unverified_local_body_attachment'
    elif rule=='role_bound_body_frame_possessive':
        if raw(start)!='its': return 'unverified_body_possessor'
        if start==core_end+1: marker=start
        elif raw(marker)!='with': return 'unverified_local_body_attachment'
    elif rule=='role_bound_support':
        if target.event['verb']!='balance' or raw(marker)!='on':
            return 'unverified_local_body_attachment'
    else: return 'body_source_not_certified_for_scope'
    # A newly recovered actor-posture tail can make a formerly clipped window
    # look syntactically complete. Extraction alone does not certify that this
    # new local body-source policy may edit independently across that state.
    if any(not state.get('body_parts') for field in ('source_state','result_state','manner_state')
           for state in target.event['slots'].get(field,[])):
        return 'unverified_local_body_posture_dependency'
    # Consume only generic object syntax, known particles, or *actually owned*
    # direction/manner evidence. A doll/person/etc is not an approved possessor.
    owned={i for p in target.slot_provenance.values() for e in p['evidence']
        if e.get('role') in {'motion_direction','motion_manner'} for i in e['token_indices']}
    generic={'a','an','the','something','anything','nothing','it','object','item'}
    if any(raw(i) not in generic|BODY_OBJECT_PARTICLES and i not in owned
           for i in range(core_end+1,marker)):
        return ('unverified_body_possessor' if any(raw(i)=='its' for i in range(start,head))
                else 'unverified_local_body_attachment')
    if re.search(r'[,;.!?]',source['caption'][expression[1]:tokens[head]['caption_span'][1]]):
        return 'unverified_local_body_attachment'
    return None


def rewrite_compact_side(context, event_ref, slot_path, new_value, *, policy=SIDE_POLICY, scope='caption'):
    original, proposed = '', None
    local=scope=='event_local';target=None
    log = {'policy': policy, 'renderer_version': RENDERER if policy == SIDE_POLICY else ROLE_RENDERER, 'checks': []}

    def fail(status, reason, *details):
        if proposed is not None and not local:
            log['proposed_text'] = proposed
        log['checks'].append({'pass': False, 'reason_code': reason})
        if local:
            return LocalRewriteResult(status,reason,target.raw_local_text if target else '',
                diagnostics=tuple(deepcopy(details)),log=deepcopy(log))
        return RewriteResult(status, reason, original, diagnostics=tuple(deepcopy(details)), log=deepcopy(log))

    try:
        if scope not in ('caption','event_local'):
            return fail('unsupported_replacement','unsupported_edit_scope')
        if local:
            try: _context(context)
            except (ValueError,KeyError,TypeError):
                return fail('invalid_source_context','invalid_context')
        original = _context(context).source_context['caption']
        baseline = _verified_context(context, accepted_profiles=PROFILES)
        source = baseline.source_context
        if source['alignment_status'] != 'aligned':
            return fail('no_editable_span', 'unaligned_source')
        if type(event_ref) is not str:
            return fail('unsupported_binding', 'invalid_event_ref')
        target = next((g for g in baseline.grounded_events if g.event_ref == event_ref), None)
        if target is None:
            return fail('unsupported_binding', 'event_ref_not_in_context')
        if (type(slot_path) is not str or re.search(r'/(?:0[0-9]+)(?:/|$)', slot_path)
                or (layout := side_edit_layout(slot_path, policy=policy)) is None):
            return fail('unsupported_replacement', 'compact_path_not_supported')
        try:
            old = slot_value(target.event, slot_path)
        except (KeyError, IndexError, TypeError):
            return fail('no_editable_span', 'slot_not_present')
        try:
            old_parts, new_parts = decode_body(old), decode_body(new_value)
        except ValueError:
            return fail('unsupported_replacement', 'invalid_body_label')
        if _same(old, new_value):
            return fail('no_change', 'same_value')
        if (old_parts['part'] != new_parts['part'] or old_parts['region'] != new_parts['region']):
            return fail('unsupported_replacement', 'cross_part_or_region_edit_not_supported')
        if old_parts['side'] not in {'left', 'right'} or new_parts['side'] not in {'left', 'right'}:
            return fail('no_editable_span', 'no_explicit_side_facet')
        entry = target.slot_provenance[slot_path]
        selected = side_edit_source(entry, policy=policy, scope=scope)
        if selected is None:
            return fail('no_editable_span', 'no_unique_explicit_side_component')
        members = slot_value(target.event, layout['container']) if layout['container'] else None
        if members is not None and new_value in members:
            return fail('overlapping_slot_dependencies', 'replacement_collides_with_existing_member')
        side, part = selected['side'], selected['part']
        allowed_source_paths = {slot_path}
        if layout['parent']:
            parent = _registered_parent(target, layout, selected, old_parts)
            if parent is None:
                return fail('ambiguous_grounding', 'unverified_parent_projection')
            allowed_source_paths.add(parent)
        closure={slot_path:layout}
        configuration_projection=(layout['kind']=='root' and any(
            e.get('rule_id')=='role_bound_configuration_component'
            and _overlap(side['caption_span'],e['caption_span'])
            for p in target.slot_provenance.values() for e in p['evidence']))
        if local or configuration_projection:
            shared=_same_head_projection_closure(target,slot_path,layout,selected,old_parts,policy)
            if shared is None:
                return fail('overlapping_slot_dependencies','unverified_lateral_projection_closure')
            closure,parents=shared
            allowed_source_paths.update(closure);allowed_source_paths.update(parents)
            for path,lens in closure.items():
                labels=slot_value(target.event,lens['container']) if lens['container'] else []
                if new_value in labels:
                    return fail('overlapping_slot_dependencies','replacement_collides_with_existing_member')
        a, b = side['caption_span']
        raw = original[a:b]
        head, token_index = part['body_head_index'], side['token_indices'][0]
        if (raw != side['source_text'] or raw.lower() != old_parts['side']
                or part['source_text'].lower() != old_parts['part']
                or source['tokens'][head]['lemma'] != old_parts['part']
                or source['tokens'][token_index]['lemma'] != old_parts['side']
                or not original[b:part['caption_span'][0]].isspace()):
            return fail('ambiguous_grounding', 'unsupported_literal_body_shape')
        if predicate_binding(target, source)['qualification'] != 'qualified':
            return fail('ambiguous_grounding', 'unverified_predicate_binding')
        if local and side_edit_source(entry,policy=policy) is None:
            reason=_new_local_body_guard(target,source,selected)
            if reason: return fail('ambiguous_grounding',reason)
        expression = target.trigger_provenance.get('expression_span')
        if local:
            from types import SimpleNamespace
            from .manner_expressions import quoted_source
            quote_frame=SimpleNamespace(caption=original,matches=list(re.finditer(r"[A-Za-z0-9\-']+",original)))
            if quoted_source(quote_frame,token_index):
                return fail('ambiguous_grounding','unverified_quoted_body_source')
        if layout['kind'] == 'target':
            if unsupported_support_side_context(target.event['slots'], part=old_parts['part']):
                return fail('ambiguous_grounding', 'unsupported_support_side_context')
            parent_source = target.slot_provenance[layout['parent']]['evidence'][0]
            if target.event['slots']['target_role'] != 'contact' and expression:
                prefix = [t['lemma'] for t in source['tokens']
                    if expression[1] <= t['caption_span'][0] < parent_source['caption_span'][0]]
                # Do not certify an embedded relation after an unowned PP or
                # clause. This bounded renderer intentionally misses valid
                # instrumental-before-goal frames, not a full target parser.
                if set(prefix) & {'at','on','in','to','into','onto','from','near','with','using','against',
                    'of','by','under','above','below','behind','toward','towards','for','as','and','or','but',
                    'while','then','if','which','who'}:
                    return fail('ambiguous_grounding', 'unverified_target_attachment')
        if (not expression or not assertion_frame_guard(original, *expression)
                or not assertion_frame_guard(original, a, part['caption_span'][1])):
            return fail('ambiguous_grounding', 'unverified_assertion_scope')
        if re.search(r'\b(?:both|other|same|opposite|either|versus|instead|between|alternate|alternating|rather)\b',
                     target.raw_local_text, re.I):
            return fail('ambiguous_grounding', 'unsupported_semantic_context')
        from .body_grounding import side_edit_conflicts
        conflicts = side_edit_conflicts(baseline, event_ref, new_parts['side']) if layout['kind'] == 'root' and not local else []
        if conflicts:
            return fail('overlapping_slot_dependencies', conflicts[0]['reason'], conflicts)
        # Bounded conservative collision guard across the caption, no ownership
        # or temporal propagation guesses. Different parts are not counterparts.
        tokens = source['tokens']
        owned_core_tokens = {i for g in baseline.grounded_events
                             for i in g.trigger_provenance['core_token_indices']}
        if not local and any(t['lemma'] == target.event['trigger_lemma'] and i not in owned_core_tokens
               and not target.event['local_start'] <= i <= target.event['local_end']
               for i, t in enumerate(tokens)):
            # A lexical re-mention without an independent core/argument owner
            # may depend on the edited action (e.g. stop punching). A mask prior
            # cannot certify independence of that action reference.
            return fail('ambiguous_grounding', 'unverified_repeated_core_scope')
        if any(t['lemma'] == new_parts['side'] and tokens[i + 1]['lemma'] == new_parts['part']
               and (not local or target.event['local_start'] <= i < target.event['local_end'])
               for i, t in enumerate(tokens[:-1])):
            return fail('overlapping_slot_dependencies', 'replacement_conflicts_with_existing_mention')
        unresolved = _unverified_lateral_references(target, source, new_parts['side'])
        if unresolved:
            return fail('ambiguous_grounding', 'unverified_lateral_reference', *unresolved)
        patch = {'old_start': a, 'old_end': b, 'old_text': raw,
                 'new_text': _case(raw, new_parts['side']), 'role': 'body_laterality',
                 'source_ref': side['source_ref'], 'local_span': side['local_span'], 'body_head_index': head}
        for g in baseline.grounded_events:
            if local and g.event_ref!=event_ref: continue
            core = g.trigger_provenance.get('expression_span')
            if core is None or _overlap([a, b], core):
                return fail('overlapping_slot_dependencies', 'protected_trigger_expression')
            if g.event_ref != event_ref:
                if _overlap([a, b], g.raw_local_caption_span):
                    return fail('overlapping_slot_dependencies', 'shared_event_text')
                if any(d.get('event_ref') == event_ref for d in _dependencies(g)):
                    return fail('overlapping_slot_dependencies', 'cross_event_dependency_not_supported')
                field = g.field_provenance['/parts_hint']
                group = RolePlan.effector(old_parts['part'], old_parts['region'])
                routing = {'lhand', 'rhand'} if group in {'hands', 'arms'} else {group}
                bindings = field.get('body_bindings', [])
                if layout['kind'] != 'root' and not bindings:
                    return fail('ambiguous_grounding', 'unverified_cross_event_body_scope')
                unknown_related = any(x.get('side') is None and (
                    RolePlan.effector(x['part'], x.get('region')) == group or
                    group in {'hands', 'arms'} and RolePlan.effector(x['part'], x.get('region')) in {'hands', 'arms'})
                    for x in bindings)
                if layout['kind'] != 'root' and any(x.get('side') in {new_parts['side'], 'both'} and (
                        RolePlan.effector(x['part'], x.get('region')) == group or
                        group in {'hands', 'arms'} and RolePlan.effector(x['part'], x.get('region')) in {'hands', 'arms'})
                        for x in bindings):
                    return fail('overlapping_slot_dependencies', 'cross_event_macro_limb_coupling')
                if unknown_related or not bindings and (
                        not g.event['parts_hint'] or routing.intersection(g.event['parts_hint'])):
                    # A missing edge is not proof of independence. Omitted body
                    # arguments on related cores may refer to the edited limb.
                    return fail('ambiguous_grounding', 'unverified_cross_event_body_scope')
            for path, p in g.slot_provenance.items():
                if g.event_ref == event_ref and path in allowed_source_paths:
                    continue
                if any(_overlap([a, b], e['caption_span']) for e in p['evidence']):
                    return fail('overlapping_slot_dependencies', 'shared_side_component', path)
        binding = _body_binding_snapshot(target)
        expected_binding = deepcopy(binding)
        bound = expected_binding['body_bindings'] or []
        chosen = [x for x in bound if x['head_index'] == head]
        root_projection=any(v['kind']=='root' for v in closure.values())
        projects_parts = root_projection or layout['kind'] == 'state' and bool(chosen)
        if (layout['kind'] == 'target' and chosen or layout['kind'] == 'state' and chosen
                and (target.event['verb'] != 'maintain_pose' or 'body_parts' in target.event['slots'])
                and not (local and root_projection)
                or projects_parts and (len(chosen) != 1 or 'source_event_index' in chosen[0]
                    or chosen[0]['part'] != old_parts['part'] or chosen[0]['side'] != old_parts['side'])):
            return fail('ambiguous_grounding', 'unverified_body_head_binding')
        if projects_parts and any(x['side'] is None and x['head_index'] > head
               and tokens[x['head_index'] - 1]['lemma'] in {'and', 'or'} for x in bound):
            return fail('ambiguous_grounding', 'unverified_coordinated_side_scope')
        if projects_parts and RolePlan.parts_from_bindings(bound, binding['core_support_parts']) != target.event['parts_hint']:
            return fail('ambiguous_grounding', 'unverified_routing_projection')
        if projects_parts:
            chosen[0]['side'] = new_parts['side']
        expected_parts = (RolePlan.parts_from_bindings(bound, binding['core_support_parts'])
                          if projects_parts else target.event['parts_hint'])
        new_members = sorted(new_value if label == old else label for label in members) if members is not None else None
        after_path = layout['container'] + '/' + str(new_members.index(new_value)) if members is not None else slot_path
        containers={lens['container']:sorted(new_value if v==old else v for v in slot_value(target.event,lens['container']))
            for lens in closure.values() if lens['container']}
        def destination(path,p):
            for container,labels in containers.items():
                if re.fullmatch(re.escape(container)+r'/[0-9]+',path):
                    return container+'/'+str(labels.index(new_value if path in closure else p['normalized_value']))
            return path
        expected = []
        for g in baseline.grounded_events:
            if local and g.event_ref!=event_ref: continue
            ev = deepcopy(g.event)
            if g.event_ref == event_ref:
                for container,labels in containers.items(): _set_slot(ev,container,labels)
                if members is None: _set_slot(ev,slot_path,new_value)
                ev['parts_hint'] = expected_parts
                words = ev['local_text'].split()
                local_index = token_index - ev['local_start']
                if not 0 <= local_index < len(words) or words[local_index] != old_parts['side']:
                    return fail('ambiguous_grounding', 'local_projection_not_aligned')
                words[local_index] = new_parts['side']
                ev['local_text'] = ' '.join(words)
                words = ev['modifier_text'].split()
                indices = [i for i, word in enumerate(words) if word == old_parts['side']]
                if len(indices) != 1:
                    return fail('ambiguous_grounding', 'modifier_projection_not_atomic')
                words[indices[0]] = new_parts['side']
                ev['modifier_text'] = ' '.join(words)
            expected.append({'before_event_ref': g.event_ref, 'event': ev,
                'core_anchor': _map_span(g.trigger_provenance['core_anchor'], [patch]),
                'expression_span': _map_span(g.trigger_provenance['expression_span'], [patch]),
                'raw_window': _map_span(g.raw_local_caption_span, [patch])})
        log.update(context_ref=source['context_ref'], before_digest=digest(baseline.to_dict()),
            parser_fingerprint=source['runtime'], original_raw_line=source['raw_line'],
            event_ref=event_ref, slot_path=slot_path, old_value=old, new_value=new_value,
            after_slot_path=after_path, source_component=deepcopy(side),
            frozen_expected_events=deepcopy(expected), frozen_body_binding=expected_binding,
            modified_fields=[slot_path], derived_fields=([layout['container']] if layout['container'] else []) +
                ([layout['parent']] if layout['kind'] == 'state' else []) + ['/local_text', '/modifier_text'] +
                (['/parts_hint'] if expected_parts != target.event['parts_hint'] else []),
            permission_frozen_before_patch=True, propagation_enabled=False,
            permitted_source_projections=sorted(allowed_source_paths),
            scope_guard='bounded_exclusions_not_semantic_proof')
        if configuration_projection:
            log['derived_fields']=sorted(set(log['derived_fields'])|{
                lens['parent'] for lens in closure.values() if lens['parent']})
            log['same_event_configuration_projection_paths']=sorted(closure)
        if local:
            log.update(scope='event_local',lateral_projection_paths=sorted(closure),
                protection_scope='selected_event_only',no_caption_artifact=True)
        proposed = original[:a] + patch['new_text'] + original[b:]
        after = _reparse(baseline, proposed)
        if (after.source_context['actual_nlp'] != source['actual_nlp']
                or after.source_context['alignment_status'] != 'aligned'):
            return fail('rewrite_validation_failed', 'validation_profile_changed')
        if not local and len(after.grounded_events) != len(expected):
            return fail('rewrite_validation_failed', 'event_count_changed')
        mapped, updated = [], None
        triples=list(zip(expected,baseline.grounded_events,after.grounded_events))
        if local:
            matches=[g for g in after.grounded_events if g.trigger_provenance['core_anchor']==expected[0]['core_anchor']]
            if len(matches)!=1: return fail('rewrite_validation_failed','target_binding_missing')
            triples=[(expected[0],target,matches[0])]
        for frozen, before, g in triples:
            if (g.trigger_provenance['core_anchor'] != frozen['core_anchor']
                    or g.trigger_provenance['expression_span'] != frozen['expression_span']
                    or g.raw_local_caption_span != frozen['raw_window']):
                return fail('rewrite_validation_failed', 'event_binding_changed')
            if not _same(g.event, frozen['event']):
                return fail('rewrite_validation_failed', 'outside_frozen_event_projection', before.event_ref)
            wanted_binding = expected_binding if before.event_ref == event_ref else _body_binding_snapshot(before)
            if not _same(_body_binding_snapshot(g), wanted_binding):
                return fail('rewrite_validation_failed', 'body_head_binding_changed')
            # Compare all body component leaves by value, accounting for sorting;
            # other slot values and core/layout have already been compared above.
            for path, p in before.slot_provenance.items():
                if (not local and p.get('composition_kind') != 'body_part_binding'
                        and not (before.event_ref == event_ref and path in allowed_source_paths)):
                    continue
                dest=destination(path,p) if before.event_ref==event_ref else path
                wanted_source = _source_signature(p, patch)
                if dest not in g.slot_provenance or not _same(_source_signature(g.slot_provenance[dest]), wanted_source):
                    return fail('rewrite_validation_failed', 'body_component_ownership_changed', path)
            mapped.append({'before_event_ref': before.event_ref, 'after_event_ref': g.event_ref})
            if before.event_ref == event_ref:
                updated = g
        new_tokens = after.source_context['tokens']
        if len(tokens) != len(new_tokens):
            return fail('rewrite_validation_failed', 'token_count_changed')
        for i, (t, new) in enumerate(zip(tokens, new_tokens)):
            expected_token = deepcopy(t)
            expected_token['caption_span'] = _map_span(t['caption_span'], [patch])
            if i == token_index:
                expected_token.update(raw=patch['new_text'], lemma=new_parts['side'])
            if not _same(new, expected_token):
                return fail('rewrite_validation_failed', 'outside_frozen_token_projection', i)
        if updated is None or slot_value(updated.event, after_path) != new_value:
            return fail('rewrite_validation_failed', 'target_binding_missing')
        if local:
            log['checks'].append({'pass':True,'check':'frozen_local_event_token_source_invariants'})
            return LocalRewriteResult('success','validated_local_compact_side',target.raw_local_text,
                updated.raw_local_text,deepcopy(updated.event),(deepcopy(patch),),(),deepcopy(log))
        log.update(after_digest=digest(after.to_dict()), target_after_event_ref=updated.event_ref,
                   original_raw_line_preserved=True, new_source_format='caption_only')
        log['checks'].append({'pass': True, 'check': 'frozen_event_token_body_binding_invariants'})
        return RewriteResult('success', 'validated_compact_side', original, proposed, proposed,
                             updated, after, (deepcopy(patch),), tuple(mapped), (), deepcopy(log))
    except SourceContextError as error:
        return fail(error.status, error.reason)
    except Exception as error:
        return fail('rewrite_validation_failed', 'compact_request_or_reparse_failed', str(error))
