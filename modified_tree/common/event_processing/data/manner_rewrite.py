"""Bounded one-token manner transactions; no free rewriting or scope guessing."""
from copy import deepcopy
import re

from .compact_slots import UNIFIED_PROFILE,MANNER_POLICY,load_manner_edit_edges,manner_edit_source,slot_value
from .compact_rewrite import _body_binding_snapshot,_dependencies
from .semantic_roles import predicate_binding,assertion_frame_guard
from .slot_provenance_types import digest
from .slot_rewrite import (RewriteResult,SourceContextError,_context,_verified_context,_same,
                           _reparse,_case,_map_span,_overlap)


def rewrite_manner(context,event_ref,slot_path,new_value):
    original='';proposed=None
    log={'policy':MANNER_POLICY,'renderer_version':'literal_manner.v1','checks':[]}
    def fail(status,reason,*details):
        if proposed is not None:
            log['proposed_text']=proposed
        log['checks'].append({'pass':False,'reason_code':reason})
        return RewriteResult(status,reason,original,diagnostics=tuple(deepcopy(details)),log=deepcopy(log))
    try:
        original=_context(context).source_context['caption']
        baseline=_verified_context(context,accepted_profiles=(UNIFIED_PROFILE,))
        source=baseline.source_context
        if source['alignment_status']!='aligned':
            return fail('no_editable_span','unaligned_source')
        if type(event_ref) is not str:
            return fail('unsupported_binding','invalid_event_ref')
        target=next((g for g in baseline.grounded_events if g.event_ref==event_ref),None)
        if target is None:
            return fail('unsupported_binding','event_ref_not_in_context')
        if type(slot_path) is not str or not re.fullmatch(r'/slots/manner/(?:0|[1-9][0-9]*)',slot_path):
            return fail('unsupported_replacement','manner_path_not_supported')
        try:
            old=slot_value(target.event,slot_path)
        except (KeyError,IndexError,TypeError):
            return fail('no_editable_span','slot_not_present')
        registry=load_manner_edit_edges()
        if old==new_value and old in {e['source'] for e in registry['edges']}:
            return fail('no_change','same_value')
        edge=next((e for e in registry['edges'] if type(new_value) is str and (e['source'],e['target'])==(old,new_value)),None)
        if edge is None:
            return fail('unsupported_replacement','manner_group_not_supported')
        entry=target.slot_provenance[slot_path]
        selected=manner_edit_source(entry)
        if selected is None:
            return fail('no_editable_span','no_unique_literal_manner')
        if new_value in target.event['slots']['manner']:
            return fail('overlapping_slot_dependencies','replacement_collides_with_existing_member')
        a,b=selected['caption_span'];token_index=selected['token_indices'][0]
        frame=registry['frames'][edge['frame']]
        if edge['frame']!='legacy_speed':
            if (target.event['verb'] not in frame['cores'] or frame['post_core_only']
                    and token_index<=target.event['trigger_idx']):
                return fail('ambiguous_grounding','unverified_manner_sense_frame')
            dimension=set(registry['conflict_members'][frame['dimension']])
            if any(v!=old and v in dimension for v in target.event['slots']['manner']):
                return fail('overlapping_slot_dependencies','other_manner_in_edit_dimension')
        raw=original[a:b]
        if edge['frame']!='legacy_speed' and re.search(r'\b(?:real|really|pretty)\s*$',original[:a],re.I):
            return fail('ambiguous_grounding','modified_or_quoted_manner_expression')
        if raw!=selected['source_text'] or raw.lower()!=old or source['tokens'][token_index]['lemma']!=old:
            return fail('ambiguous_grounding','unsupported_manner_literal')
        # A phrase change (very/more/as slowly) needs a different semantic edit,
        # and a quoted word is not an asserted movement manner.
        prefix=original[:a];suffix=original[b:]
        if (re.search(r"\b(?:very|quite|too|so|rather|somewhat|slightly|almost|nearly|more|less|most|least|as|not|never|barely|hardly|only|fairly|extremely)\s*$",prefix,re.I)
                or re.match(r'\s+(?:as|enough)\b',suffix,re.I)
                or prefix[-1:] in {'"',"'",'“','‘'} or suffix[:1] in {'"',"'",'”','’'}):
            return fail('ambiguous_grounding','modified_or_quoted_manner_expression')
        expression=target.trigger_provenance.get('expression_span')
        # A missing following core can leave its manner in the previous Event.
        # A valid source span and unchanged reparse do not certify attachment.
        from .extraction_roles import BOUNDARIES
        lo,hi=sorted((token_index,target.event['trigger_idx']))
        path=target.slot_provenance.get('/slots/path_relation',{})
        owned_path=(set(i for e in path.get('evidence',[]) if e.get('role')=='repeated_path'
                        for i in e['token_indices']) if path.get('normalized_value')=='oscillating'
                        and path.get('origin')=='explicit' else set())
        if any(t['lemma'] in BOUNDARIES | {'and','or'} and i not in owned_path
               for i,t in enumerate(source['tokens'][lo+1:hi],lo+1)):
            return fail('ambiguous_grounding','unverified_manner_attachment')
        if predicate_binding(target,source)['qualification']!='qualified':
            return fail('ambiguous_grounding','unverified_predicate_binding')
        if not expression or not assertion_frame_guard(original,*expression) or not assertion_frame_guard(original,a,b):
            return fail('ambiguous_grounding','unverified_assertion_scope')
        for g in baseline.grounded_events:
            core=g.trigger_provenance.get('expression_span')
            if core is None or _overlap([a,b],core):
                return fail('overlapping_slot_dependencies','protected_trigger_expression')
            if g.event_ref!=event_ref:
                if _overlap([a,b],g.raw_local_caption_span):
                    return fail('overlapping_slot_dependencies','shared_event_text')
                if any(d.get('event_ref')==event_ref for d in _dependencies(g)):
                    return fail('overlapping_slot_dependencies','cross_event_dependency_not_supported')
            for path,p in g.slot_provenance.items():
                if g.event_ref==event_ref and path==slot_path:
                    continue
                if any(_overlap([a,b],e['caption_span']) for e in p['evidence']):
                    return fail('overlapping_slot_dependencies','shared_manner_source',path)
        patch={'old_start':a,'old_end':b,'old_text':raw,'new_text':_case(raw,new_value),
            'role':'motion_manner','source_ref':selected['source_ref'],'local_span':selected['local_span']}
        expected=[]
        for g in baseline.grounded_events:
            ev=deepcopy(g.event)
            if g.event_ref==event_ref:
                ev['slots']['manner'][int(slot_path.rsplit('/',1)[1])]=new_value
                words=ev['local_text'].split();idx=token_index-ev['local_start']
                if not 0<=idx<len(words) or words[idx]!=old:
                    return fail('ambiguous_grounding','local_projection_not_aligned')
                words[idx]=new_value;ev['local_text']=' '.join(words)
                words=ev['modifier_text'].split()
                if words.count(old)!=1:
                    return fail('ambiguous_grounding','modifier_projection_not_atomic')
                words[words.index(old)]=new_value;ev['modifier_text']=' '.join(words)
            expected.append({'before_event_ref':g.event_ref,'event':ev,
                'core_anchor':_map_span(g.trigger_provenance['core_anchor'],[patch]),
                'expression_span':_map_span(g.trigger_provenance['expression_span'],[patch]),
                'raw_window':_map_span(g.raw_local_caption_span,[patch]),'body_binding':_body_binding_snapshot(g)})
        log.update(context_ref=source['context_ref'],before_digest=digest(baseline.to_dict()),
            directed_edge=deepcopy(edge),registry_policy=registry['policy'],
            parser_fingerprint=source['runtime'],original_raw_line=source['raw_line'],event_ref=event_ref,
            slot_path=slot_path,after_slot_path=slot_path,old_value=old,new_value=new_value,
            frozen_expected_events=deepcopy(expected),permission_frozen_before_patch=True,
            modified_fields=[slot_path,'/local_text','/modifier_text'],propagation_enabled=False,
            scope_guard='bounded_exclusions_not_semantic_proof')
        proposed=original[:a]+patch['new_text']+original[b:]
        after=_reparse(baseline,proposed)
        if (after.source_context['actual_nlp']!=source['actual_nlp']
                or after.source_context['alignment_status']!='aligned'):
            return fail('rewrite_validation_failed','validation_profile_changed')
        if len(after.grounded_events)!=len(expected):
            return fail('rewrite_validation_failed','event_count_changed')
        mapped=[];updated=None
        for frozen,before,g in zip(expected,baseline.grounded_events,after.grounded_events):
            if (g.trigger_provenance['core_anchor']!=frozen['core_anchor']
                    or g.trigger_provenance['expression_span']!=frozen['expression_span']
                    or g.raw_local_caption_span!=frozen['raw_window']):
                return fail('rewrite_validation_failed','event_binding_changed')
            if not _same(g.event,frozen['event']) or not _same(_body_binding_snapshot(g),frozen['body_binding']):
                return fail('rewrite_validation_failed','outside_frozen_event_projection')
            if set(before.slot_provenance)!=set(g.slot_provenance):
                return fail('rewrite_validation_failed','source_paths_changed')
            for path,p in before.slot_provenance.items():
                wanted=deepcopy(p)
                wanted.pop('value_ref',None);wanted.pop('owner_event_ref',None)
                requested=before.event_ref==event_ref and path==slot_path
                if requested:
                    wanted['normalized_value']=new_value
                wanted['edit_spans']=[_map_span(s,[patch]) for s in wanted['edit_spans']]
                for e in wanted['evidence']:
                    e['caption_span']=_map_span(e['caption_span'],[patch])
                    lo,hi=e['caption_span'];e['source_text']=proposed[lo:hi]
                    if e['local_span'] is not None:
                        e['local_span']=[lo-frozen['raw_window'][0],hi-frozen['raw_window'][0]]
                    if requested:
                        e['semantics']['semantic_value']=new_value
                actual=deepcopy(g.slot_provenance[path])
                actual.pop('value_ref',None);actual.pop('owner_event_ref',None)
                # Event refs in recorded dependencies are versioned identities;
                # compare dependency positions/paths, not the digest itself.
                for obj in (wanted,actual):
                    for dep in obj['depends_on']:
                        dep.pop('event_ref',None)
                if not _same(wanted,actual):
                    return fail('rewrite_validation_failed','slot_ownership_changed',path)
            mapped.append({'before_event_ref':before.event_ref,'after_event_ref':g.event_ref})
            if before.event_ref==event_ref:
                updated=g
        if len(source['tokens'])!=len(after.source_context['tokens']):
            return fail('rewrite_validation_failed','token_count_changed')
        for i,(t,new) in enumerate(zip(source['tokens'],after.source_context['tokens'])):
            wanted=deepcopy(t);wanted['caption_span']=_map_span(t['caption_span'],[patch])
            if i==token_index:
                wanted.update(raw=patch['new_text'],lemma=new_value)
            if not _same(wanted,new):
                return fail('rewrite_validation_failed','outside_frozen_token_projection')
        if updated is None or slot_value(updated.event,slot_path)!=new_value:
            return fail('rewrite_validation_failed','target_binding_missing')
        log.update(after_digest=digest(after.to_dict()),original_raw_line_preserved=True,
            target_after_event_ref=updated.event_ref,new_source_format='caption_only')
        log['checks'].append({'pass':True,'check':'frozen_event_token_source_invariants'})
        return RewriteResult('success','validated_literal_manner',original,proposed,proposed,
            updated,after,(deepcopy(patch),),tuple(mapped),(),deepcopy(log))
    except SourceContextError as e:
        return fail(e.status,e.reason)
    except Exception as e:
        return fail('rewrite_validation_failed','manner_request_or_reparse_failed',str(e))
