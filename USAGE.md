> Repository package 2026.11.22: use README, CHANGELOG and releases/parser-20261122 for current installation and checks. This guide retains historical increments; test counts, deployment paths and “current” refer to their original stages. Runtime is the accepted 30f1350b, excluding the later candidate.

# Parser integration and controlled editing

[中文](USAGE_zh.md) · PURPOSE-ARGUMENT-01.v1 · 2026-10-29

This guide describes the working copy; the deployed sibling remains SLOT-EDIT-02.v1.
See `context/CURRENT_PARSER_VERSION.json`, [scope/results](context/PURPOSE_ARGUMENT_STATUS.md)
and [handoff/migration](context/PURPOSE_ARGUMENT_HANDOFF.md). Recent changes cover expression
ownership (§52), action-name quantities (§53), reviewed semantic families (§54), eventive nominal
roles (§55), complete posture names (§56), modifier/NP boundaries (§57), complete body complements (§58), object phrase ownership (§59), maintained named activities (§60), and complete named realizations (§61).
For new integrations explicitly select `event_profile="slot_lean_v2"` and
`generic_body_motion="modifier"`: 13 sparse business slots and flat Events. The default remains legacy_v1.

| Use | Profile / explicit edit policy | Boundary |
|---|---|---|
| Extraction / filtered pseudo-labels | slot_lean_v2 | Unified manner; sided body_parts; incomplete semantic coverage |
| Body-side components | slot_lean_v1/v2 + compact_side_v1/v2 | Caption permissions unchanged; v2 adds bounded state/target-side paths |
| Event-local side | Compact policies + scope="event_local" | Local text/Event only; same-head lateral closure; no caption certification |
| Literal manner | slot_lean_v2 + manner_literal_v1 | 11 explicit directed edges with sense/core guards (§23); not group interchange |
| Explicit simultaneity | role_bound_v1 / slot_lean_v1/v2 | Closed two-core cue, existing parallel relation (§24); not generic and/comma inference |
| Pseudo-core protection | role_bound_v1 / slot_lean_v1/v2 | Lexical identity plus owned nominal/body-state frames (§25); bounded, not general POS parsing |
| Action-name cores/internal modifiers | role_bound_v1 / slot_lean_v1/v2 | Reviewed carrier/name frames (§27); bounded v2 internal turn-direction editing in §31 |
| Strong posture roles | role_bound_v1 / slot_lean_v1/v2 | Shared closed source/result/maintenance frames (§28); bare forms remain bounded |
| Legacy side/target-side/count | legacy_v1 + strict_fields_v1 | Existing full-caption protection |
| Front/back direction | legacy_v1 + semantic_atomic_v1 | Bounded forward↔backward only; not migrated to new profiles |
| Left/right direction | slot_lean_v2 + semantic_direction_lr_v1 | Whole-motion literal left↔right, owned modifier corridors (§31–32); not body side or position |

New body-frame sources remain blocked for caption rewriting; a bounded root subset is certified for event_local (§29).
Event-local side editing is explicitly available (§22); inheritance propagation and arbitrary body-part replacement remain disabled. Candidate is not
authorization. Sections 2–6 describe the legacy API; later sections add explicit profile/policy
capabilities. Reparse and restart workers after version changes, isolate caches/refs, and copy
matching modules/configs together rather than replacing motion_event_parser.py alone.

## 1. Environment and compatibility

Python ≥3.10. Core parsing and the new APIs have no mandatory third-party dependencies; full tests
and mask utilities require PyTorch. Acceptance used Python 3.10.13, local_heuristics and no NLTK.
Other NLP backends have not been validated as equivalent; adding NLTK/resources can change outputs
and source fingerprints. Pin the runtime for reproducibility.

Run from the library root:

```bash
export PYTHONPATH="$PWD/modified_tree/datasets:$PWD/modified_tree/common/data_utils${PYTHONPATH:+:$PYTHONPATH}"
python tools/parser_features_demo.py
python -m unittest discover -s modified_tree/common/event_processing/tests -p 'test_*.py'
```

Other projects should add those two absolute directories to PYTHONPATH or sys.path. Preserve
`modified_tree/datasets/newproj -> ../common/event_processing`. Check
`newproj.data.motion_event_parser.__file__` when multiple copies provide newproj. Restart workers
and notebook kernels after updates; already imported modules do not automatically reload.

The legacy API, return types and Event fields remain compatible; new features are opt-in.
Compatibility does not mean identical September outputs: source-posture modifiers, action-name
protection and explicit exercise-core extraction were improved generally, not just for RoMo.
Historical annotations/exports/patches are not regenerated. Current acceptance runs1,667 tests:
1,654 pass, with13 expected failures (one old goal recovered; three pre-existing goals newly registered).
62 nominal-use hard controls pass; three original goals remain unmet. No fresh independent sample this increment.
Sections8–33 record earlier increments; §34 and the
current matrix take precedence. Historical
SLOT-EDIT-02 acceptance had 178 parser/trace/editor tests, 302 total tests and 35 E2E cases;
its unchanged 8,988 old outputs do not establish equality for today's new profiles or semantic accuracy.

## 2. Legacy parsing and Event structure

```python
from newproj.data.motion_event_parser import parse_motion_text_events

record, events = parse_motion_text_events(
    "A person raises the right hand, then walks forward.",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None)
rows = [event.to_dict() for event in events]
```

Inputs are a plain caption or `caption#lemma/POS ...#from_tag#to_tag`. Caption-NLP recomputes token
evidence while retaining the original input/time tags. Pass RoMo L1 text without motion arrays.
Events form a flat sequence in textual trigger order, not a child-action tree. Fields include verb,
trigger_lemma, trigger_idx, local_text, modifier_text, parts_hint, relation_to_prev, local_start/end,
trigger_local_start/end and slots. Legacy token indices are zero based and inclusive; normalized
local_text is not necessarily an editable literal slice. See README for the full legacy contract.

Slots are sparse: side, direction, manner, body_parts, effector, target_relation, target/target_side,
repeat_count/repeat_text and phrase/name metadata can appear. Some values are normalized
(back→backward), others preserve phrases. body_parts typically contains hand with left/right in
side, not a legacy left_hand value. parts_hint/mask are coarse semantic hints; missing or zero
does not establish inactivity of an unmentioned body part.

## 3. Optional source provenance

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

ctx = parse_motion_text_events_traced(
    "The woman waves her LEFT hand.", source_id="example:001",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None)
event = ctx.grounded_events[0]
side = event.slot_provenance["/slots/side"]
for evidence in side["evidence"]:
    start, end = evidence["caption_span"]
    assert ctx.source_context["caption"][start:end] == evidence["source_text"]
saved = ctx.to_dict()
```

Schema `motion.slot_provenance.v1` is a sidecar, not an alteration of Event:

| Field | Meaning |
|---|---|
| source_context | Original line/caption, source_id, digests, options, NLP/source fingerprint, token mapping |
| grounded_events[].event | Legacy Event dictionary |
| event_ref/context_ref | Content/runtime-bound references; renew after edits |
| raw_local_text/raw_local_caption_span | Literal source window, unlike legacy local_text |
| trigger_provenance | Core and expression anchors |
| slot_provenance | Individual values under `/slots/key` or `/slots/key/index` |
| field_provenance/history | parts_hint dependencies and actual writer operations |

Values include normalized_value, origin, grounding_status, evidence, edit_spans, depends_on,
capability and reason_code. Multiple spans/shared sources/inherited chains are possible; unresolved
or unaligned evidence is explicit and inference never gets invented literal positions.
**capability=candidate is not authorization**; the requested new value still needs guards.
New character positions are Python Unicode code points, half-open `[start,end)`, not bytes/tokens.
caption_span is caption-relative; local_span is raw_local_text-relative or null if outside.

## 4. Edit a selected Event slot

```python
from newproj.data.slot_rewrite import rewrite_slot, rewrite_slot_text

result = rewrite_slot(ctx, event.event_ref, "/slots/side", "right")
if result.status == "success":
    assert result.rewritten_caption == "The woman waves her RIGHT hand."
    new_ctx, new_event = result.updated_context, result.updated_event
    local = rewrite_slot_text(event.raw_local_text, event, "/slots/side", "right", context=ctx)
```

Supported: one explicit left/right paired-anatomy side or target_side, and explicit time(s)
repeat_count with a new integer 1–10 (not bool). Case/number style and time/times agreement are
preserved. Direction, manner, body_parts, target, verb, arbitrary lists and child paths have no
renderer. Multiplicative comparisons such as "three times as fast/high" remain deferred known
limitations: do not submit them as repetition edits or assume they are safe.
Editing requires actual caption-NLP, open_vocab=True, allowed_verbs=None and the complete context
object or serialized dict. A lemma local_text or legacy Event alone cannot protect other events.
Inputs are not mutated; altered, stale or different-runtime contexts are rejected.

## 5. Edit an explicit body-bound action/state

```python
from newproj.data.body_grounding import body_assertions, get_body_state
from newproj.data.body_action_rewrite import rewrite_body_action

ctx = parse_motion_text_events_traced(
    "A man waves his left hand while his right hand remains motionless.",
    open_vocab=True, use_caption_nlp=True)
r = rewrite_body_action(ctx, "right_hand", "wave")
assert r.status == "success"
assert r.rewritten_caption == "A man waves his left hand while his right hand waves."

ctx_one = parse_motion_text_events_traced(
    "A person waves the left hand.", open_vocab=True, use_caption_nlp=True)
assert get_body_state(ctx_one, "right_hand")["motion_state"] == "unknown"
assert rewrite_body_action(ctx_one, "right_hand", "wave").status == "no_editable_span"
```

Only the right predicate changes; the left action stays. Do not swap states or use a left Event
side edit to simulate a right-body request. Unmentioned targets are not inserted.
Supported selectors: singular left/right × hand/arm/foot/leg; actions wave/move/shake/rotate/swing
and explicit still/motionless/stationary frames. Wave is restricted to hands/arms. Only implemented
subject/direct-object frames are covered; complex modifiers, complements, shared arguments and
unclear conditional/negative scope may be refused.

`body_assertions(ctx)` returns `motion.body_assertions.v1` with assertions and mentions. Entries
contain assertion_ref, body_part, actor_ref, kind/value, frame, assertion_status and literal
body/verb/predicate spans. Explicit states omitted by legacy parsing may have event_ref=null.
For multiple same-body assertions, supply assertion_ref; never infer actor/time just from a name.
`get_body_state(..., assertion_ref=...)` scopes to selected evidence; multiple aggregate assertions
return unknown. Unknown indicates insufficient evidence in this bounded query, not absence of
motion described by other verbs or constructions.
Body results use `motion.body_action_rewrite.v1`, adding body_part, updated_body_state and
assertion_map. State applies to the selected assertion only. The target verb/parts hints may change;
an Event may be added for an originally omitted explicit state, with a necessary first-event
relation change from explicit connectives logged. Unrequested events/assertions remain protected;
this operation does not promise unchanged target verb/event count.

## 6. Results, logs and validation

Success returns rewritten_caption/rewritten_text, updated_event, updated_context, replacements,
event_map, diagnostics/log. Save result.to_dict(); use fresh context/references for later edits.
Tagged inputs produce a caption only: **never reuse old lemma/POS tags as updated annotations**.
Write output records to new files, retaining raw data.

| Status | Consumer handling |
|---|---|
| success | Use new text subject to independent semantic review |
| no_change | No edit; a fresh context may not be returned |
| no_editable_span | No independent source/unknown target; no free-rewrite fallback |
| ambiguous_grounding | Unclear binding or scope; skip or review |
| overlapping_slot_dependencies | Shared source, event/body dependency or stationary conflict |
| rewrite_validation_failed | Draft failed protection/reparsing; do not publish |
| invalid_source_context | Stale/mutated context, runtime or reference; trace again |
| unsupported_replacement/unsupported_binding | Unsupported path, value, renderer/profile or child |

Failures have null new text/context; log.proposed_text is diagnostic only. Logs retain source,
fingerprints, before/after digests, requests, exact patches, checks and mappings. Dataset text in
logs remains subject to data permissions; do not upload it automatically.
Checks cover source replay, exact patching, full reparsing, target values and protected Event/slot/
parts invariants. Slot editing preserves core/count/relations; body editing permits only the
target changes described above. Coreference, negation/condition and time are bounded heuristics:
**parser consistency does not prove natural-language correctness**. No free LLM/template fallback
or final Human Validation Protocol is included. Real body-edit coverage is narrow: general group
25 requests/2 authorized/1 successful, mechanism group 256/15/13. Groups may overlap, so these are
not random corpus accuracy and conditional success rates alone are misleading.

## 7. Deployment and rollback

DEPLOYED_VERSION.json identifies source Git version, hashes and backup location; deployment
evidence remains in the working repository. Historical annotations/exports/head_originals/September
patch remain unchanged; new human judgments accumulate in the working copy. Do not partially
replace live modules. Restart consumers, validate backups separately before rollback, and restore
approved code/docs without deleting later review/exposure/source data.

## 8. Working-copy shared interpretation view

The new entry parses once to return legacy Events and sidecar slot_metadata; old to_dict is unchanged:

```python
from newproj.data.semantic_contract import parse_motion_text_events_semantic, semantic_contract

view = parse_motion_text_events_semantic(
    "The man slowly walks forward.", open_vocab=True, use_caption_nlp=True,
    allowed_verbs=None, include_trace=True)
e = view["events"][0]
assert e["slot_metadata"]["/slots/direction"]["attribute_refs"] == e["slot_metadata"]["/slots/manner/1"]["attribute_refs"]
ctx = view["traced_context"]  # Existing editor input; no second trace is needed
```

Schema motion.semantic_contract.v1 has events with event/slot_metadata/binding/anchor; attributes
with kinds, semantic values, source spans/literals, writer claims and projections; and fields/edges
for containers, attribute projections, derivation, inheritance and shared text. Existing contexts
can be passed directly to semantic_contract(ctx). Metadata exposes semantic_kind, attribute_refs,
origin, grounding_status, source_scope, source_spans, depends_on, unresolved and candidate/blocked;
the latter still does not authorize editing.

Directional manner and direction are grouped only under registered rules with the same type/role/
semantic value/source. Slowly stays independent, up inside pick up is action_core_component, and
unqualified lateral words remain unresolved_lateral. This is a partial view of actual writer records,
not proof of correct body binding; legacy side values are not yet changed. Actor and asserted/simulated/
mentioned scope remain unmodeled. Graph completeness is always false; valid endpoints do not prove
semantic dependence. Anchors do not guarantee cross-version identity. No direction renderer or
inheritance propagation is enabled; strict editing behavior is preserved.

Acceptance: 198 parser/contract +60 foundation +64 tool tests =322 pass, with 12 local contract and
35 old edit controls; 1,218 outputs/scores byte-identical and 5,941 E1 matching/status/success texts
unchanged. Motion validity was not recomputed. This foundation has not been deployed to the original
library; see context/SEMANTIC_CONTRACT_STATUS.md for scope and next steps.

## 9. Working-copy atomic semantic direction transactions

Default strict_fields_v1 is unchanged. Explicit semantic_atomic_v1 supports canonical
forward↔backward with literal forward/backward/forwards/backwards in a bounded post-predicate
adverb frame, synchronizing the same attribute's directional manner projection.

```python
from newproj.data.slot_rewrite import rewrite_slot
from newproj.data.semantic_rewrite import plan_semantic_edit, execute_semantic_edit

ctx = parse_motion_text_events_traced(
    "The man slowly walks forward.", open_vocab=True, use_caption_nlp=True,
    allowed_verbs=None)
ref = ctx.grounded_events[0].event_ref
plan = plan_semantic_edit(ctx, ref, "/slots/direction", "backward")
assert plan.status == "ready"
result = execute_semantic_edit(ctx, plan)
assert result.rewritten_caption == "The man slowly walks backward."
assert result.updated_event.event["slots"]["manner"] == ["slowly", "backward"]

# Convenience API uses the same planner/executor, not separate authorization
same = rewrite_slot(ctx, ref, "/slots/direction", "backward", policy="semantic_atomic_v1")
```

The traced_context returned with include_trace=True in §8 is also accepted. Schema
motion.semantic_edit_plan.v1 stores exact patches, allowed fields, expected Events, source/runtime
digests and plan_digest. Ready does not mean rewrite success. Execution rederives and compares
the plan; mutating nested dicts or recomputing a digest cannot expand permissions.
Results remain motion.slot_rewrite.v1 with the frozen plan in the log. Use new text/context only
on success. Unlisted fields, other Events, parts, core/relations and unedited words stay unchanged;
exactly one word changes, preserving case and -s style. The graph, actors and full natural-language
meaning remain incomplete: success is not semantic ground truth.

Labels, companion poses, goal complements, comparisons, negation/conditions/quotes, composite or
repeated directions, unresolved lateral roles, cross-event dependencies, literal back, up/down,
rotation, body_parts and propagation are unsupported. Legitimate wider sentences may be refused.
Retrace stale contexts and use fresh references after edits. Original tagged lines remain in logs;
do not reuse obsolete tags as updated annotations.

Acceptance: 344 tests, 26 effective scope controls (including a recorded human scope revision),
35 old edit controls and 8 real local-review replays pass. 1,218 old outputs/scores are byte-identical
and 5,941 E1 side results unchanged. Direction success over all requests is 44/253 and 594/1,919;
these are neither all direction candidates nor semantic accuracy, and conditional 100% alone is
misleading. No deployment was performed; see context/SEMANTIC_TRANSACTION_STATUS.md.

## 10. Legacy predicate roles and unit view (compatibility only)

This experimental view is no longer the target representation. It remains available for
compatibility; do not expand consumer dependencies on its owner chains. The ordinary-Event
macro profile in §11 begins its replacement, but direct state-slot migration is not complete.

The candidate-stage interpretation keeps original expressions before contextual pruning, records
actual source-posture/nominal/carrier decisions, and projects them into a separate unit view.
Default parsing, MotionEvent dictionaries and editing policies remain unchanged.

```python
from newproj.data.predicate_structure import parse_motion_text_units

view = parse_motion_text_units("A person turns to face left.", include_trace=True)
assert [(u["canonical_core"], u["semantic_kind"]) for u in view["units"]] == [
    ("turn", "transition")]
result = next(p for p in view["predicate_structure"]["predicates"]
              if p["canonical_core"] == "face")
assert result["discourse_role"] == "result_state"
assert result["source_text"] == "face left"
```

This entry uses open_vocab=True, use_caption_nlp=True and allowed_verbs=None. It also accepts
source_id/file_id/line_idx. Schema motion.predicate_units.v1 includes:

- predicate_structure (motion.predicate_structure.v1): predicates with semantic_kind, semantic_family,
  specificity, alternatives, discourse_role, owner_predicate_ref, attachment_status, rule_id,
  original source_text/expression_span, arguments and legacy emission information.
- units: independent action, transition, state or unresolved roots, with attached_predicate_refs and
  legacy_event_ref. action_unit_refs, state_unit_refs and unresolved_unit_refs index these roots.
- legacy_contract: unchanged Event values and existing slot metadata; no new-unit slot rebinding.
- unresolved_attachment_refs and coverage: explicit limits; optionally traced_context.

Spans use Unicode code points, half-open. Subject/action attributes, source states and bounded
turn-to-face results retain their own expressions and owner references instead of becoming extra
independent time events. Sole standing/holding states are retained. Registered static_configuration
evidence takes priority over lexical extend/straighten. move may have both a body argument and a
direction; go/come/exercise stay generic. object_candidate is not verified entity knowledge.

The lower-level traced API accepts include_predicates=True only with the complete caption profile;
filtered verbs, closed vocabulary or external-tag profiles are explicitly refused. The semantic
API in §8 exposes predicate_structure when that option is enabled. Default contexts have neither
the extra inventory nor the extra option.

This is a bounded interpretation, not assertion truth or a complete actor/temporal graph. Modal,
relative-clause, new-subject or punctuation gaps can leave an owner unresolved. General initial/
result/concurrent-state attachment, nominal skills and named-pose typing are not complete.
Not appearing in action_unit_refs does NOT prove an action absent: it may be retained as an
attribute, a state or an unresolved expression. Never build exhaustive negatives from this view.

Units do not replace planner-ready Events: new-unit slot/temporal binding is incomplete, and old
slot_projection values are references, not newly certified roles. Neither the view nor its unit_ref
is editor input or permission. If editing, use traced_context and its fresh legacy event_ref under
the existing guards; enabling roles does not authorize additional edits. References cannot be
reused across profiles/versions. Runtime fingerprints changed: retrace serialized old contexts.

Acceptance: 396 tests; 32 scoped constructed controls; 22 existing diagnostic probes; 1,218
old outputs/scores byte-identical; 35 old editing and 26 transaction controls unchanged; 5,941
E1 side outcomes/texts unchanged. No new blind accuracy claim, consumer changes or deployment.

## 11. Macro posture cores with an extensible family collection

Explicitly enable `event_profile="macro_core_v1"` with open_vocab=True,
use_caption_nlp=True and allowed_verbs=None. The default remains legacy_v1. The return type is
the same `(record, List[MotionEvent])`, with the same dictionary fields: no new predicate graph.

```python
from newproj.data.motion_event_parser import parse_motion_text_events

_, events = parse_motion_text_events(
    "The standing person holds a cup.", open_vocab=True, use_caption_nlp=True,
    event_profile="macro_core_v1")
assert [event.verb for event in events] == ["stand_still", "hold"]

_, events = parse_motion_text_events(
    "A person kneels down, then remains kneeling.", open_vocab=True,
    use_caption_nlp=True, event_profile="macro_core_v1")
assert [event.verb for event in events] == ["kneel_down", "kneel_still"]
```

The versioned collection is `modified_tree/common/event_processing/configs/posture_concepts_v1.json`.
Its initial six families are stand, kneel, sit, lie, crouch and squat. Each registers static_core,
held_forms and entry_particles (particle→entry core). Explicit maintenance and entry frames share
one mechanism; nouns, exercises, source attributes and unresolved senses are not forced into it.
Static names include stand_still/sit_still/lie_still/kneel_still/crouch_still/squat_still;
registered entry names include stand_up and the corresponding *_down names.

To add a family, add its validated member definition and same-frame positive/counterexample
controls, review changes and record a new version. Existing supported frames do not need a new
decision function. Two simulated lean registrations verify this path; lean is not in the default
collection. Addition is controlled versioned work, not automatic unreviewed vocabulary mutation.

`*_still` means maintaining that posture, not immobilizing every joint or an unmentioned limb.
parts_hint remains a coarse event-relevance hint, not an inactivity mask. Bare stand/kneel and
ambiguous progressive forms retain generic cores; a particle alone does not prove an entry.
For example, `is lying down` is not forced into lie_down. Senses, actors, assertion scope and
exact time intervals are not fully resolved; do not build exhaustive negatives from these cores.

The traced/semantic APIs accept the same profile, recording exact source options and runtime
hashes including the registry. Raw text/character offsets stay intact; normalized core names are
not inserted into the original sentence. include_predicates cannot be combined with this profile.
Filtered/closed/external-tag profiles are refused. Existing consumers, generator vocabularies and
Judge labels are not automatically upgraded. Retrace old serialized contexts after runtime changes.

New-profile slot/body/semantic edits explicitly return unsupported_macro_edit_profile; no renderer
or permission is added. Existing legacy-profile edits remain supported under their old guards.
Source/result/manner-state slots and static body-configuration migration are the next stage,
**not implemented by this first batch**. See context/MACRO_CORE_CONTRACT.md for the frozen boundaries.

## 12. Role-bound ordinary Events and direct state slots

Enable `event_profile="role_bound_v1"` with the complete caption profile. This adds optional slot
fields to ordinary Events, not an attached-predicate graph. The default legacy_v1 and previous
macro_core_v1 profiles remain compatible. Old default direction/body extraction limitations are
not silently repaired: consumers must explicitly select this new profile for the new behavior.

```python
from newproj.data.motion_event_parser import parse_motion_text_events
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="role_bound_v1")
caption = "A person walks forward with his left hand down."
_, events = parse_motion_text_events(caption, **options)
assert events[0].slots == {
    "direction": "forward",
    "manner_state": [{"value": "down", "body_parts": ["hand"], "side": "left"}]}
assert events[0].parts_hint == ["lower"]
ctx = parse_motion_text_events_traced(caption, **options)
p = ctx.grounded_events[0].slot_provenance["/slots/manner_state/0"]
assert p["evidence"][0]["source_text"] == "with his left hand down"
assert p["evidence"][0]["caption_span"] == [23, 46]
```

source_state/result_state/manner_state are flat record lists with value and optional body_parts,
side, relation/reference, qualifier or degree. Examples: rise from kneeling → source_state;
turn to face left → result_state; hand down / hand on hip → companion manner_state.
Explicit keeping a body configuration may emit maintain_pose as a normal static core; hold
retains its own meaning. Registered posture entry/maintenance cores remain available, including
stationary as explicit maintenance evidence in this profile. Bare ambiguous posture is not forced.

direction is a core-bound motion direction, not in front of (spatial reference), back to the
starting position (path_relation=return), side to side (oscillating), front kick (style), or a
companion limb configuration. target_role adds goal/contact/location/reference typing alongside
target_relation/target. body_parts and side describe bound core arguments, not every body mention;
target_side and configuration-side remain separate. manner remains a list of words.

Actual source/core components are traced before projection; separable particles do not swallow
the intervening object/count/type. Character spans refer to retained raw source, not normalized
event.local_text. State parent-record grounding does not imply independently editable leaf spans.
No opposite-hand inactivity is inferred. Coarse parts_hint is not ground-truth joint activity.

All new-profile editing is explicitly refused with unsupported_macro_edit_profile. Existing
legacy-profile guarded editing is unchanged; no new renderer, editing permission or free rewrite
fallback is introduced. Retrace old contexts after runtime changes; event_ref is profile/version
specific. Predicate inventories cannot be combined with this profile.

Coverage is bounded: only one spatial relation is currently projected; bare posture, general
state/result frames, complex NP ownership, actor/assertion/gaze and object/action noun senses are
incomplete. Missing slots are not negative facts. Initial v1 acceptance: 507 tests, 36 scoped controls and 37 initial
cross-slot conditions pass; 1,218 default outputs/scores and 5,941 old E1 side outcomes are unchanged.
The five-text independent v3 check exposed gaps; final v4 checks on those texts are seen replay,
not new blind accuracy. See context/ROLE_BOUND_CONTRACT.md and ROLE_BOUND_STATUS.md for evidence,
remaining failures, review corrections and migration boundaries. No deployment is implied.

ROLE-BOUND-01.v2 additionally handles mixed argument/configuration coordination in this profile:

```python
from newproj.data.motion_event_parser import parse_motion_text_events

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="role_bound_v1")
_, events = parse_motion_text_events(
    "throw something with his left hand and right leg forward", **options)
assert events[0].slots == {
    "body_parts": ["hand"], "side": "left", "effector": "hands",
    "manner_state": [{"value": "forward", "body_parts": ["leg"], "side": "right"}]}
assert events[0].parts_hint == ["lhand"]
```

This is a bounded nearest-head reading, not proof that all shared-tail ambiguity is resolved.
With same-anatomy coordinated heads or insufficient executor evidence, the preceding NP can stay
unresolved in traced history; no other limb state is invented. Actual move predicates, explicit
both hands and true core directions remain. A scene PP such as knees in a living room must not
be reclassified solely by adjacency; spatial mixed-coordinate configurations need body-local
reference evidence. General external-reference frames remain limited.

Acceptance: 538 tests; 53 constructed controls plus 9 reused diagnostic cases; 1,218 default
outputs/scores and 5,941 legacy E1 side outcomes unchanged. The first candidate's real juggling
regression is preserved and rejected; final v2 has zero Event-value changes against v1 on the
fixed 1,218-record role-profile pool. This is compatibility evidence, not corpus accuracy or a
new blind test. See context/MIXED_BODY_ROLE_FIX_STATUS.md. Only role_bound_v1 is changed; default
legacy parsing and the deployed sibling library are not switched. Editing remains disabled.

ROLE-LIFECYCLE-01.v1 adds final-core ownership validation in the same profile. A discarded
candidate does not automatically donate its modifiers to a neighboring Event. When the actual
recognizer explicitly replaces a generic core with a concrete motion, its bounded configuration
evidence is retained, without consuming the new core's carrier phrase:

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

caption = "A person moves with his left arm bent in a jabbing motion."
ctx = parse_motion_text_events_traced(caption, **options)
g = ctx.grounded_events[0]
assert g.event["verb"] == "jab"
assert g.event["slots"]["manner_state"] == [
    {"value": "bent", "body_parts": ["arm"], "side": "left"}]
assert g.slot_provenance["/slots/manner_state/0"]["evidence"][0]["source_text"] == "with his left arm bent"
assert [e["source_text"] for e in g.trigger_provenance["core_components"]] == ["jabbing"]
```

Internal part/side facts retain their actual body-head token; no new public graph or slot is
added. This first lifecycle batch does not yet fix mixed-effector scalar projection (such as a
left hand plus a right leg), general anatomy ownership, or arbitrary core replacement. New-profile
editing remains disabled; reparse old traced contexts after the runtime change. Acceptance:
557 tests, 61 constructed controls and two source-bound controls; default fixed replay and old
edits are unchanged. These are scoped regression checks, not unseen semantic accuracy.
See context/ROLE_LIFECYCLE_STATUS.md. No deployment is implied.

BODY-PROJECTION-01.v1 implements bounded per-body projection in the same opt-in profile:

```python
caption = "A person raises his left hand and right leg."
ctx = parse_motion_text_events_traced(caption, **options)
g = ctx.grounded_events[0]
assert g.event["slots"] == {"body_parts": ["hand", "leg"]}
assert g.event["parts_hint"] == ["lhand", "lower"]
p = g.field_provenance["/parts_hint"]
assert p["origin"] == "explicit_body_bindings"
assert [(b["part"], b["side"]) for b in p["body_bindings"]] == [
    ("hand", "left"), ("leg", "right")]
```

Mixed sides on different parts are not collapsed into side=both. Scalar side/effector is omitted
when confirmed bindings cannot be jointly summarized; body_parts remains a list. parts_hint maps
each binding independently; lower cannot express leg laterality. Unknown-side hands can retain
both upper-side candidate hints without asserting side=both or both hands moving. No opposite-limb
inactivity is inferred. The raise prior table is unchanged; bare raise may retain core_prior hints,
but a prior supplies neither literal body slots nor an inheritance root.

Optional traced body_head_index/head_index/region_index refer to original caption token indices,
not character offsets. parts field provenance may expose prior_core, prior_parts,
core_support_parts, and per-binding region/source_event_index. This describes recognition and
derivation, not proof of actor ownership or editing permission. Recreate old traced contexts.
Explicit body-region state records may add body_region (top/bottom normalize to upper/lower).
walks with his upper body still adds a companion manner_state with body_region=upper;
keeping his upper body still may instead be an independent maintain_pose core.

593 tests and 32 new constructed controls pass; default fixed outputs/scores and old editing
remain unchanged. The opt-in pool has 212 changed records, not 212 certified improvements.
Nominal body-action/complex NP coverage remains incomplete; missing slots are not negative facts.
No new unseen accuracy claim or deployment is made; new-profile editing remains disabled.
Evidence and limits: context/BODY_PROJECTION_STATUS.md.

## 13. Compact generation slots and side edits (SLOT-LEAN-EDIT-02.v1, opt-in)

Enable `event_profile="slot_lean_v1"` with full caption processing. The ordinary Event remains
flat, but this explicitly versioned profile replaces separate body_parts/side/effector business
fields with qualified body labels. Old profiles and the deployed sibling library are unchanged.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

ctx = parse_motion_text_events_traced(
    "A person raises his left hand and right leg.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
g = ctx.grounded_events[0]
assert g.event["slots"] == {"body_parts": ["left_hand", "right_leg"]}
p = g.slot_provenance["/slots/body_parts/0"]
assert {e["component"]: e["source_text"] for e in p["evidence"]} == {
    "part": "hand", "side": "left"}
assert p["capability"] == "candidate" and p["edit_policy"] == "compact_side_v1"
```

Unspecified laterality stays hand/leg; explicit both hands maps to left_hand/right_hand with
shared evidence, not independent editable spans. State records use the same body labels, e.g.
`{"value":"forward","body_parts":["right_leg"]}`. A qualified anatomical target can be
target=left_shoulder without a second target_side. Relation/reference semantics stay separate;
different roles are not collapsed. No opposite limb is assumed inactive. New-profile parts_hint
is still a coarse compatibility/routing hint, not a generation fact or a dense activity mask.

Auxiliary parser flags move to optional traced history diagnostics. A named T-pose keeps its
semantic core or style; uninstrumented style sources are unresolved, never guessed. Provenance
adds component sources for labels and nested state-body paths, such as
`/slots/manner_state/0/body_parts/0`. Caption spans retain the usual raw Unicode coordinates.
Inheritance keeps dependencies instead of inventing local literals; actor/assertion scope is
still incomplete. Old contexts and slot paths must not be reused across profiles/runtime versions.

L1/L2 extraction/provenance cleanup and the first L3 root-side renderer are complete. A source-only
candidate is policy-specific, not edit permission. Explicitly select the new policy:

```python
from newproj.data.slot_rewrite import rewrite_slot

result = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_hand",
                      policy="compact_side_v1")
assert result.status == "success"
assert result.rewritten_caption == "A person raises his right hand and right leg."
assert result.updated_event.event["slots"]["body_parts"] == ["right_hand", "right_leg"]
```

Only `/slots/body_parts/i`, identical part/region, explicit singular left↔right are supported.
The editor changes one side token, preserving case and all other caption characters. It freezes
expected slots, normalized text, routing, body-head ownership and event/token anchors before the
patch, then validates the complete reparse. Sorting can move the member: use
`result.log["after_slot_path"]` and the new event_ref/context for subsequent edits, not the old index.
Serialized contexts and rewrite_slot_text with this explicit policy are supported. Raw # metadata
stays in the log; rewritten text is caption-only. Reparse checks are not natural-language proof.

Unknown/both/shared/multiple mentions, member collisions, inheritance/propagation, state/target
paths, cross-part changes and uncertain assertion/body scopes remain refused. In particular,
missing dependencies do not prove another action independent; unknown related arguments, unknown
routing, or unowned references to the same core can block editing. A counterpart elsewhere is
conservatively refused, not automatically declared contradictory. No other limb is changed to
compensate. Default strict_fields_v1, old legacy editors and other profiles are not expanded.
No free rewriting fallback, deployment or model changes are implied.

The exporter supports `--event-profile slot_lean_v1`, with
`humanml3d.text_events.slot_lean.v1` schema and profile/runtime metadata. Use new output paths;
nonlegacy exports reject --force. Cache signatures can use an explicit profile namespace, but
the existing motion-cache builder remains legacy-only; do not overwrite/reuse old caches.

626 tests, 20 new structural controls and a source-type check pass; fixed default outputs/scores,
old role-profile Event values and 5,941 legacy side outcomes are unchanged. Compact slot entries
fall from 5,091 to 3,700 on the fixed development pool: this is size reduction, not accuracy.
Five initial independent L1 texts pass 11 partial conditions; after a source-only correction,
their final results are seen replay, not new blind accuracy. Details: context/SLOT_LEAN_STATUS.md.

L3 first-batch verification: 663 tests and 28 bounded controls pass; default/role/compact ordinary
Event values and 5,941 legacy side outcomes stay unchanged. On the already-seen fixed 1,218-text
pool, root-body grounding is 1,138/1,154 (98.6%); 195/1,046 side requests are source candidates,
58 succeed (5.5% of requests, 29.7% of candidates). The denominator includes 836 shared/derived
both members and 15 inherited values. Seven post-output local checks match six desired outcomes;
one natural edit is refused due to an unrecognized companion core (`smil`) and unknown routing.
This coverage loss and original judgments are preserved, not counted as correct semantics.
No new blind review or final Human Validation Protocol was defined. See context/SLOT_LEAN_EDIT_STATUS.md.

### 13.1 State-body and anatomical-target side components

Explicit `policy="compact_side_v2"` reuses the same editor for root body members,
`/slots/manner_state/i/body_parts/j`, and qualified anatomical `/slots/target`.
The old v1 policy remains root-only, and the default remains strict_fields_v1.
Only an explicit singular left↔right component of the same part is replaced:

```python
ctx2 = parse_motion_text_events_traced(
    "A person walks forward with his left hand down.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
e2 = ctx2.grounded_events[0]
r2 = rewrite_slot(ctx2, e2.event_ref, "/slots/manner_state/0/body_parts/0",
                  "right_hand", policy="compact_side_v2")
assert r2.status == "success"
assert r2.rewritten_caption == "A person walks forward with his right hand down."
assert r2.updated_event.event["slots"]["direction"] == "forward"
assert r2.updated_event.event["slots"]["manner_state"] == [
    {"value": "down", "body_parts": ["right_hand"]}]
```

A state leaf updates only its body's side and that parent record's corresponding projection;
state value, reference, other records and core routing stay fixed. Independent maintain_pose
can update its own authenticated same-head routing. A target edit preserves executor and routing;
its same-head target_role evidence text may change, but the target_role value must not change.
The writer now records the existing anatomical head on target_role receipts. The editor verifies
these narrow source overlaps before patching, not by allowing all overlapping slots.

Source/result state-body paths, complete parent/state-value edits, unknown/both/inherited/shared
attributes, cross-part changes and propagation remain closed. Other cores' unknown or same-side
macro-limb coupling can block editing even when arm/hand names differ. Existing on+lower-body
support exclusions are shared with the legacy editor. Unowned prepositional prefixes before a
target can block nested references; valid instrumental-before-goal cases can also be missed.
These are bounded safety exclusions, not a complete actor/attachment classifier.

701 tests and 28 v2 runtime controls pass (12 successful one-token edits). The original 18 desired
constructed cases match 17; the near-target coverage gap is saved separately, not erased.
Fixed ordinary Event bytes and all 1,046 v1 root outcomes are unchanged. Of 93 state-side requests,
3 are source candidates; of 13 target-side requests, 13 are candidates. None of these 106 requests
is authorized in the fixed already-seen pool. Initial two target successes were withdrawn after
local review identified support/nested-reference uncertainty. Six post-output local reviews are
saved; no new blind accuracy or final human protocol is claimed. See context/SLOT_LEAN_ROLE_EDIT_STATUS.md.

### 13.2 Direct body support and nested on-phrase ownership

BODY-SUPPORT-01.v1 changes extraction only in `role_bound_v1` and `slot_lean_v1`;
the default `legacy_v1` and business slot schema stay unchanged. Confirmed direct
`balance on + body NP` now uses existing body_parts, not target:

```python
support = parse_motion_text_events_traced(
    "A person balances on his left leg.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
sg = support.grounded_events[0]
assert sg.event["slots"]["body_parts"] == ["left_leg"]
assert "target" not in sg.event["slots"]
assert sg.slot_provenance["/slots/body_parts/0"]["capability"] == "blocked"
```

New support evidence has `role="support"` (also optionally on traced body_bindings),
but does not authorize editing or automatic argument inheritance. Existing validated
support/side editors remain compatible. `balance a ball on his left leg` is not a
self-support frame; `look at something on his right hand` has unresolved nested
ownership rather than a certified direct body target. Anatomy-shaped object nouns
such as `leg of a chair` do not establish human anatomy. These checks are bounded,
not a full actor/NP parser. No movement/inactivity of unmentioned limbs is inferred.

Reparse old contexts and isolate runtime/cache signatures: opt-in slots/routing
can change even though the schema is unchanged. This is not a blanket earlier-PP
veto; normal source→goal and non-on spatial extraction stay on their existing paths.
726 tests and 24 local controls pass. Default 1,218 outputs/scores and 5,941 legacy
side outcomes stay unchanged; four opt-in pool changes were locally reviewed.
Five fresh random L1 texts pass 13/14 partial checks; `drilling→dril` remains a
recorded pre-existing normalization gap, not a revised passing label. Details:
[BODY_SUPPORT_STATUS](context/BODY_SUPPORT_STATUS.md). No deployment is implied.

### 13.3 Candidate-only lexical core forms

CORE-FORMS-01.v1 enables an independent, bounded lexical-form inventory in
`role_bound_v1`/`slot_lean_v1`; default legacy and macro profiles are unchanged.
Recognizing a word does not establish a predicate, body argument or editing permission.
The shared token stream, caption and local text are not rewritten by this policy:
`beginning` in `back to beginning` must remain a destination, not become `begin`.

```python
ctx = parse_motion_text_events_traced(
    "A person is drilling a board.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
g = ctx.grounded_events[0]
assert g.event["verb"] == "drill"
assert g.event["local_text"] == "drilling a board"
assert g.event["parts_hint"] == []  # No body inference from word identity.
forms = ctx.source_context["actual_nlp"]["lexical_normalizations"]
assert any(r["surface"] == "drilling" and r["canonical_lemma"] == "drill"
           and r["token_index"] == 3 for r in forms)
```

Each lexical receipt has surface, input_lemma, canonical_lemma, token_index,
candidates, status, rule_id and basis. `tokens[i].lemma` and Event.trigger_lemma
retain preprocessing evidence; they need not equal Event.verb. These receipts
are diagnostic word-form evidence, not slot provenance or authorization.
Unknown words keep the previous open-vocabulary path without lexical certification;
ambiguous/unverified registered forms are not forcibly selected. Real retained
WordNet evidence is distinguished from heuristic fallback. The direct extract
interface cannot recreate an unavailable backend receipt.

The 369-base inventory retains historical seed knowledge; it is not a fully
reviewed English dictionary. A new registered base needs spelling, noun/attribute
and predicate counterexamples. Module and registry content enter the runtime
fingerprint: reparse old contexts and isolate caches. `holds a drill` stays hold;
realized `performs a drilling exercise` uses drill, without inventing body slots.
Current unknown smile/drill routing still blocks some cross-event edits.

755 tests/22 controls pass; default 1218 records remain byte-identical and old
E1 5941 side outcomes are unchanged. Five opt-in changes are only smil→smile;
1151 compact editing requests retain their prior outcomes. Five fresh random L1
texts pass 14/14 partial checks; the prior drill failure now passes a seen replay,
not a new blind check. Two engineering-green candidates were rejected after real
regression review. See [CORE_FORMS_STATUS](context/CORE_FORMS_STATUS.md) for scope
and retained residuals. This is not full semantic accuracy or deployment.

### 13.4 Body phrases inside existing action names

NOMINAL-BODY-01.v1 only changes `role_bound_v1`/`slot_lean_v1`. It binds anatomy
inside an already detected concrete action-name phrase, before projecting slots
and local windows; it adds no Event, business slot or public graph.

```python
ctx = parse_motion_text_events_traced(
    "A person performs left knee lifts.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
g = ctx.grounded_events[0]
assert g.event["verb"] == "lift"
assert g.event["slots"]["body_parts"] == ["left_knee"]
assert g.event["parts_hint"] == ["lower"]
p = g.slot_provenance["/slots/body_parts/0"]
assert p["grounding_status"] == "located" and p["capability"] == "blocked"
```

The existing per-head binding keeps `left hand and right leg circles` distinct;
it does not turn mixed parts into both hands or constrain lift/raise to arms.
Singular category `hand` stays unsided; explicit plural `arms` uses the existing
left/right projection. Broad parts_hint routing is not dense activity truth.

Ten reviewed action-name heads share the mechanism, with bounded carrier/name
compatibility: do/perform/repeat support the class; make supports circle/gesture/
nod/wave, use initially gesture, and accompanying with initially gesture/nod/wave.
For example, `uses hand taps to cut threads` must not certify a bodily tap,
whereas `performs left hand taps` does. Tools, higher noun heads, mentions,
negation, intention and unverified actors are conservatively excluded from new
binding; this is not complete assertion/actor parsing. Generic movement/motion
granularity is not resolved by adding a move alias.

New receipts keep role=effector with rule_id=role_bound_nominal_effector. Located
sources remain editing-blocked and are not new pronoun-inheritance roots. Generic
editor refusal codes can still fold this policy restriction into
no_unique_explicit_side_component; consult evidence/grounding/capability rather
than inferring missing text. Existing use-body-to-verb extraction and refusal
are retained. The original natural-edit success goal for `uses his left hand to
wave` remains unmet, not relabeled as delivered functionality.

788 tests/31 scoped controls pass, including ordinary negative contractions.
The 20 fixed-pool changes (18 unique texts)
retain cores/anchors and pass 38 partial checks; these are not whole-caption gold.
Default 1218 outputs and old E1 outcomes remain unchanged; 1151 old edit requests
are preserved, 2 new requests are blocked, and successes stay 59. No new blind
sample or deployment in this batch. Reparse contexts and isolate runtime caches:
opt-in windows, body values and routing can change without a schema change.
See [NOMINAL_BODY_STATUS](context/NOMINAL_BODY_STATUS.md) for retained failures,
counterexamples, the rejected initial candidate and current limits.

## 14. Generic body-motion output policy (GENERIC-MOTION-01.v1)

Working copy only; the deployed library and default `legacy_v1` are unchanged.
`role_bound_v1` and `slot_lean_v1` accept `generic_body_motion="modifier"`
(their default) or `"separate_event"`. Other profiles reject an explicit mode.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

text = "A person walks with rhythmic arm movements."
ctx = parse_motion_text_events_traced(
    text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v1", generic_body_motion="modifier",
)
# walk.slots.manner_state:
# [{"value": "moving", "body_parts": ["arm"], "qualifier": "rhythmic"}]
# No arm executor or arm direction is assigned to walk.

separate = parse_motion_text_events_traced(
    text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v1", generic_body_motion="separate_event",
)
# walk + move; move.slots = {"body_parts": ["arm"], "manner": ["rhythmic"]}
# move.relation_to_prev = "parallel"; no duplicate manner_state on walk.
```

Both modes share bounded NP recognition and ownership. Main `makes arm movements`
and independent `while making arm movements` can retain move in either mode;
concrete `hand gestures` keep their existing action path. Only directly qualified
body directions are consumed by this phrase, not the parent's motion direction.
This is not a new temporal graph or proof of identical action intervals.

The option also works with `parse_motion_text_events` and `iter_text_lines`.
Text export accepts `--generic-body-motion modifier|separate_event` with a role
profile and new output paths; the effective option is recorded in its manifest.
Traced options/context refs preserve the choice during reparse and validation.
Cache namespaces must include runtime/version, profile **and effective mode**;
the explicit cache-signature option supports it, but motion-cache building remains
legacy-only. Do not match event refs across modes/versions or reuse old contexts.

No new public slot/graph, editing permission or pronoun-inheritance authority is
introduced. New generic body sources remain editing-blocked even when located.
Negation/intention/mention, external ownership and higher NPs are conservative;
unknown qualities and coordination are not a complete English scope parser.

844 tests and 46 two-mode controls pass; default 1218/E1 remain unchanged.
All 17 changed fixed records (16 texts) received local review; two still lack a
structured body-motion modifier. Old 1153 edit requests retain status/reason/text
and actual patches; one successful updated Event additionally retains rhythmic
manner. No new blind sample or deployment. Finite `motions` coverage, general
move-to-specific deduplication and `in … manner` spatial ambiguity remain pending.
See [GENERIC_MOTION_STATUS](context/GENERIC_MOTION_STATUS.md).

## 15. Unified modifiers and literal manner editing (MANNER-EDIT-01.v1)

For new work, explicitly choose `event_profile="slot_lean_v2"`. It uses the same
parser, body/state layout and generic-motion policy as v1. Its business output
has 13 optional fields: `style` is folded into the existing `manner` string list.
Type/name labels such as front, twisting and t-pose are retained, not discarded
or used to silently rename the core. Source roles remain available in tracing.
`manner_state`, source/result states and direction remain distinct. Old profiles,
including `slot_lean_v1`, are unchanged; there is no automatic default migration.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

ctx = parse_motion_text_events_traced(
    "A person slowly walks forward.", open_vocab=True, use_caption_nlp=True,
    allowed_verbs=None, event_profile="slot_lean_v2",
    generic_body_motion="modifier",
)
g = ctx.grounded_events[0]
r = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quickly",
                 policy="manner_literal_v1")
assert r.status == "success"
assert r.rewritten_caption == "A person quickly walks forward."
assert r.updated_event.event["slots"]["manner"] == ["quickly"]
```

The first reviewed group is **slowly ↔ quickly**, not arbitrary manner rewriting.
Selected writer evidence, literal spans, predicate/assertion/attachment checks and
independent-source guards are required. Degree/comparison, quoted words, repeated
or shared sources, collisions and unknown ownership can be refused. A confirmed
non-clausal path such as up and down does not become a clause boundary. Most
other manner values, name/type labels, slow→quickly grammatical conversion,
whole states and verbs are not editable under this policy. Candidate capability
is only a source preflight; it is not edit authorization.

Before the one-token patch the editor freezes all Event/slot/token/body/source
projections; reparse must match that snapshot except the requested manner and
its local/modifier word, with mapped character offsets. Other actions and slots
are retained. Inputs remain unchanged; failures do not return a consumable new
caption/context. Do not use diagnostic `proposed_text` as generated data. Serialized
contexts, sequential edits and the checked local/caption adapter are supported.
The existing `compact_side_v1/v2` policies also accept v2 without broader side
permissions; old profiles do not acquire the new manner policy.

Text export accepts `--event-profile slot_lean_v2` and writes schema
`humanml3d.text_events.slot_lean.v2` to new paths. Include version/runtime/profile/
generic mode/backend in data and cache provenance; reparse old contexts. Old
normalizer and motion-cache builders still use legacy entry paths and do **not**
automatically migrate. No model, evaluator or deployed-library change is included.

881 tests and 27 scoped controls pass. On the seen fixed pool, 171/172 manner
values are located, 60 match the source preflight, and 23/60 speed-edit requests
succeed; the other 37 are conservatively refused. This is coverage/program
validation, not semantic accuracy. Two initially wrong-owner successes and an
intermediate path-operator over-refusal are preserved and corrected. Old 1218
outputs/E1 and 1153 side-request outcomes per compact profile remain unchanged.
No new blind review or final Human Validation Protocol is claimed.

The parser can be used now for analysis and screened pseudo-label pilots, not as
certified human gold or a formal evaluator. Freeze the data version and review
the task-relevant concepts/fields before scaling training. Missing slots are
unknown, not negative labels; text-edit success does not prove a motion negative.
See [MANNER_EDIT_STATUS](context/MANNER_EDIT_STATUS.md) and
[DOWNSTREAM_READINESS](context/DOWNSTREAM_READINESS.md).

## 16. Manner expressions and attachment (MANNER-ROLE-01.v1)

The same explicit `slot_lean_v2` now selects bounded expressions and checks their
core attachment before windows/slots, replacing the residual manner-word scan.
The business schema still has 13 optional slots. Lexical families supply semantic
evidence, not automatic slot assignment; there is no arbitrary `-ly`/POS fallback.
Legacy/default/role/lean_v1 remain unchanged. Version/runtime/profile/backend must
be recorded; reparse rather than reuse old contexts or event references.

- `carefully`, `gently`, `rhythmically`, `rapidly`, `smoothly` require local ownership.
- `with force`, `in a controlled manner`, `at a steady pace` are whole phrase values.
- `very slowly` keeps the existing center value `slowly`, with the full qualified
  expression in provenance/raw text. The center alone does not imply no degree;
  the qualified source has no atomic edit permission.
- `with fluid arm movements` is body-scoped `manner_state` with a qualifier, not
  a duplicated whole-action manner.
- Object attributes in `force sensor`, `fast car`, `high chair` do not become
  action manners merely because of lexical matches.

```python
ctx = parse_motion_text_events_traced(
    "A person carefully raises his right hand.",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v2",
)
assert ctx.grounded_events[0].event["slots"]["manner"] == ["carefully"]
```

Extraction does not expand editing: `manner_literal_v1` still only authorizes
qualified standalone `slowly`/`quickly` swaps under all existing request guards.
New phrases/families, qualified or multiple sources cannot be forcibly replaced.
Coverage remains bounded: `slow circle`, coordinated qualities and spurious
`controlled` cores can still lose structured information. Retain local text and
unknowns; missing slots are not negative labels.

926 tests, 41 constructed controls and one reused real regression passed. In the
fixed 1,218 records, manner values grew 172→224 and distinct values 17→33; this is
not an accuracy gain estimate. All 23 old successful speed rewrites and both
profiles' 1,153 side-edit outcomes are preserved. 119 changed records include 28
window and five other-slot changes. The 38 local real judgments are not full gold
for all 119 records. No deployment occurred. See
[MANNER_ROLE_STATUS](context/MANNER_ROLE_STATUS.md); §15 metrics describe the prior
accepted batch.

## 17. Offline vocabulary and antonym research (LEXICAL-KNOWLEDGE-01.v1)

This optional tool does not change the Parser, its slots or editing permissions.
It uses a local, explicitly SHA-pinned OEWN2025 resource, with no runtime WordNet,
NLTK, download or installation. The resource specification and derived artifacts
retain [Open English Wordnet](https://en-word.net/) attribution and its
[CC-BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). The complete
dictionary is not bundled. Pass your local XML gzip path explicitly.

```bash
# From the working-copy root; output must be a NEW artifacts directory.
PYTHONPATH=tools python tools/build_wordnet_knowledge.py build \
  --wordnet <local-oewn2025.xml.gz> \
  --reviews tools/wordnet_lexical_reviews_20261014_v1.json \
  --output artifacts/<new-run>

PYTHONPATH=tools python tools/build_wordnet_knowledge.py query \
  --library artifacts/wordnet_knowledge_20261014_build_v1 \
  --word slowly --dimension motion_speed
```

Build reads only the accepted fixed, already-seen 1,218-caption development run,
not a new dataset split. Artifacts separate unreviewed extraction candidates,
raw sense-antonym edges, lexical-use reviews, reviewed oppositions and deferred
relations. Counts distinguish tokens, caption records/unique captions, event
windows and exact/phrase/body-qualified slot co-occurrence. A word with an adverb
sense is not necessarily an adverb or manner in the observed text; out-of-list
counts are not missing-slot counts or recall.

```python
from wordnet_knowledge import query_antonyms  # with tools on PYTHONPATH
relations = query_antonyms(
    "artifacts/wordnet_knowledge_20261014_build_v1", "slowly",
    dimension="motion_speed", sense_id="oewn-slowly__4.02.02..",
)
assert relations[0]["target"]["lemma"] == "quickly"
assert relations[0]["edit_authorized"] is False
```

Each relation preserves both sense/synset IDs, definitions, actual sense-level
edges, role, dimension and review constraints. Query returns all matching reviewed
senses, never a guessed first sense. Unknown/unreviewed senses return an empty
list; this does not prove an opposition is absent from language. Synonyms or
similarity paths do not manufacture antonyms. In particular, the registered
lightly/heavily temperance opposition must not be reused as a force opposition.

The initial artifacts contain 154 candidate types, 36 raw sense pairs, 10 lexical
use reviews, six reviewed pairs across five research dimensions and four deferred
records. Reviews include explicit resource seeds and are not caption gold.
Every pair still requires occurrence-sense validation and independent Parser edit
authorization, and does not guarantee a motion negative. Existing
`manner_literal_v1` remains slowly↔quickly only; this library does not add writers.
Vocabulary admission needs a separate structural/attachment and regression trial.
960 tests passed, including 34 new lexical-tool tests; repeated builds reproduced
seven data artifacts byte-for-byte. Parser/runtime/deployment remain unchanged.
See [WORDNET_KNOWLEDGE_STATUS](context/WORDNET_KNOWLEDGE_STATUS.md).

## 18. Closed manner noun phrases and complete sources (MANNER-NP-01.v1)

Explicit `slot_lean_v2` now shares one closed-phrase recognizer before candidate
role assignment and after final core selection. In `at a slow, controlled pace`,
controlled is a pace modifier, not an independent control event. Existing
`in ... manner/way`, `at ... pace/speed` and `with` quality-noun frames use this
same path. The bounded addition `with high/low energy` is a whole manner phrase,
not an isolated direction or a new global adverb rule. The 13-slot schema stays
unchanged; no runtime WordNet, new adverb inventory or editor permission is added.

```python
ctx = parse_motion_text_events_traced(
    "A person walks at a slow, controlled pace.",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v2",
)
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
g = ctx.grounded_events[0]
assert g.event["slots"]["manner"] == ["at a slow controlled pace"]
evidence = g.slot_provenance["/slots/manner/0"]["evidence"][0]
assert evidence["source_text"] == "at a slow, controlled pace"
assert evidence["local_span"] is not None
```

Phrase values remain lower-case token expressions; raw provenance preserves
punctuation and full character spans. Final window cuts cannot split an owned
phrase or steal the next core. A located phrase still has no automatic rewrite
permission: `manner_literal_v1` remains solely the existing guarded one-token
slowly↔quickly operation. Compound objects such as energy drinks/force sensors,
independent controls/paces and body-scoped qualities are bounded counterexamples.

The broad rhythm/tempo trial was not admitted: pre-existing object-name cores
and uncertain attachment can receive incorrect new manners. Its four original
constructed goals remain deferred; a fifth retained goal is an existing missed
comma-coordinated controls predicate. Of 995 tests run, 990 pass and five are
explicit expected failures with the original semantic goals preserved. This is
not 995 fully solved cases or a corpus accuracy estimate.

Only five seen development records change, locally reviewed; two pseudo-control
events disappear and four windows change. Other slots on retained cores remain
unchanged. Legacy/default and old role/lean_v1 fixed outputs, 5,941 E1 outcomes,
all 57 speed-request outcomes and both profiles' 1,153 side-edit behaviors are
preserved. Two v2 request ordinal IDs shift after pseudo-event removal: reparse
contexts and identify the requested event afresh; do not reuse ordinal IDs/refs
or assume complete JSON equality across versions. No deployment or new blind
validation occurred. See [MANNER_NP_STATUS](context/MANNER_NP_STATUS.md).

## 19. Reviewed adverb admission (MANNER-VOCAB-01.v1)

Explicit `slot_lean_v2` adds briskly and cautiously as their original manner
values, not normalized to quickly/carefully. Admission uses reviewed offline
WordNet sense relations, without runtime WordNet/NLTK or automatic adjective/
synonym expansion. Existing frame joins share the same lexical inventory;
coordinated prefix modifiers can bind one core together:

```python
ctx = parse_motion_text_events_traced(
    "A person slowly and cautiously walks forward.",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v2",
)
g = ctx.grounded_events[0]
assert g.event["slots"]["manner"] == ["slowly", "cautiously"]
assert g.event["slots"]["direction"] == "forward"
p = g.slot_provenance["/slots/manner/1"]
assert p["grounding_status"] == "located"
assert p["capability"] == "blocked"
```

Located is not editable: neither new word gains writer permission.
`manner_literal_v1` remains guarded slowly↔quickly only; recovering this prefix
chain does not expand speed-edit authorization. A dictionary relation does not
prove occurrence sense or a motion negative. Inner quoted mentions such as
`sign says "briskly"` do not directly assert manner. The established decorative
whole-caption quote convention remains accepted, including the old successful
speed edit for `“A person slowly walks forward.”`. This source guard does not
remove every possible quoted pseudo-core.

All 36 partial controls pass. Of 1,033 tests run, 1,028 pass and five previously
unimplemented goals remain explicit expected failures. Only one of 1,218 seen
development records gains briskly; cores, windows and other slots do not change.
Legacy/default, old profiles, E1 and existing edit behaviors are preserved.
No deployment, new blind validation or corpus recall estimate is claimed. See
[MANNER_VOCAB_STATUS](context/MANNER_VOCAB_STATUS.md).

## 20. Shared body frames (BODY-FRAME-01.v1)

role_bound_v1 and slot_lean_v1/v2 share determiners, surface-aware with/using connectors and
bounded particle-before-body NPs. A use lemma alone does not establish using; a raise prior
does not establish hands. Body configurations and spatial references retain their separate roles.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

def traced(text):
    return parse_motion_text_events_traced(
        text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
        event_profile="slot_lean_v2", generic_body_motion="modifier")

ctx = traced("A person throws something using its right hand.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "throw"
assert g.event["slots"]["body_parts"] == ["right_hand"]
p = g.slot_provenance["/slots/body_parts/0"]
assert p["grounding_status"] == "located" and p["capability"] == "blocked"
r = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                 policy="compact_side_v2")
assert r.status == "no_editable_span" and r.rewritten_caption is None

g = traced("A person raises up their left leg.").grounded_events[0]
assert g.event["slots"]["body_parts"] == ["left_leg"]
g = traced("A person walks with its left hand down.").grounded_events[0]
assert "direction" not in g.event["slots"]
assert g.event["slots"]["manner_state"][0]["body_parts"] == ["left_hand"]
```

New sources certify extraction, not editing or pronoun antecedence. Previously certified sources
retain their existing editing policies. At most two particles may be traversed, with core,
punctuation, reservation and NP-closure checks—not an arbitrary wider search. The shared helper
is runtime-fingerprinted; renew contexts/refs. No new slots/public graph/event_local/propagation
are enabled. Forty-three controls pass, twelve fixed-pool deltas received partial review, and
5,941 old E1 requests are preserved; see [BODY_FRAME_STATUS](context/BODY_FRAME_STATUS.md).

## 21. Strong posture roles (POSTURE-FRAME-01.v1)

Only role_bound_v1 and slot_lean_v1/v2 use this increment. Existing posture families and
source_state/result_state are reused: no new slots or attached-predicate structure. Static/entry
meaning and core/modifier use are resolved within the same candidate lifecycle. Frozen examples:

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

def posture_events(text):
    return parse_motion_text_events_traced(
        text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
        event_profile="slot_lean_v2", generic_body_motion="modifier").grounded_events

assert [g.event["verb"] for g in posture_events(
    "A person stays in a squatting position.")] == ["squat_still"]
assert [g.event["verb"] for g in posture_events(
    "A sitting person sits very still.")] == ["sit_still"]
g = posture_events("From a standing position, the person jumps forward.")[0]
assert g.event["slots"]["source_state"] == [{"value": "standing"}]
assert g.event["slots"]["direction"] == "forward"
assert g.slot_provenance["/slots/source_state/0"]["capability"] == "blocked"
g = posture_events("A person returns to a standing position.")[0]
assert g.event["verb"] == "return"
assert g.event["slots"]["result_state"] == [{"value": "standing"}]
```

`starts crouched down` uses crouch_still for a given initial configuration, not an inferred entry;
`starts crouching down` does not receive that static classification. Repeated squatting retains
generic squat; bare `to sit` is not swallowed as an endpoint NP. Objects, new subjects,
negation/intention/quotation and independently maintained intervals are guarded. State values may
normalize seated→sitting while preserving raw evidence. New states are not directly editable.

All seven fixed-pool layouts and old macro/default behavior are preserved. Four seen structural
representatives improve locally, not a corpus accuracy claim. Five new random texts pass only
predeclared partial conditions; missing backflip, purpose-as-target and exercise-ball pseudo-core
remain separately archived old residuals. See [POSTURE_FRAME_STATUS](context/POSTURE_FRAME_STATUS.md).
Event-local editing remains the next batch, not an enabled feature.

## 22. Explicit event-local side editing (EVENT-LOCAL-EDIT-01.v1)

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
ctx = parse_motion_text_events_traced(
    "A person holds their left arm up while waving their right hand.",
    open_vocab=True, use_caption_nlp=True, event_profile="slot_lean_v2")
g = ctx.grounded_events[0]
r = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_arm",
                 policy="compact_side_v2", scope="event_local")
assert r.status == "success"
assert r.rewritten_local_text == "holds their right arm up"
assert r.local_event["slots"]["manner_state"][0]["body_parts"] == ["right_arm"]
assert r.local_event["slots"]["manner_state"][0]["value"] == "up"
assert r.rewritten_caption is None and r.updated_context is None
```

Default scope="caption" preserves full-caption guards. The new scope only supports existing
compact_side_v1/v2 and slot_lean_v1/v2, still authenticated against the complete original context.
One literal token changes, with same-head root/state lateral projections synchronized; up/down
and other bodies/actions are unchanged. Local collisions, quotes/negation, unknown/inherited/both
and newly unauthorized sources remain refused. No free fallback or propagation is introduced.

Schema motion.local_slot_rewrite.v1 supplies raw rewritten_local_text and an ordinary local_event
(whose local_text is normalized). It is not a chainable trace/context; token indices remain in
caption coordinates. Existing rewrite_slot_text(scope="local") is still a view of a caption
transaction, not this feature. No proposed_text fallback on local failure. Motion-window independence
and negative validity require downstream validation. Fixed requests: local155/1163 vs caption59;
see [EVENT_LOCAL_EDIT_STATUS](context/EVENT_LOCAL_EDIT_STATUS.md).

## 23. Reviewed manner vocabulary and directed edits

MANNER-DIRECTED-01.v1 adds 42 adverbs to the shared v2 expression/ownership path (66 total).
Recognition and editing are separate. configs/manner_edit_edges_v1.json admits 11 directed edges:
retained slowly↔quickly; bounded post-core physical-speed slowly↔rapidly and fast→slowly;
caution-motion carefully↔carelessly, cautiously↔incautiously; postural-steadiness steadily↔unsteadily.
No group/synonym closure, automatic reverse edge, force/emotion opposition or duration fallback.

Use rewrite_slot(ctx, event_ref, "/slots/manner/i", new_value, policy="manner_literal_v1") in
caption scope. One raw token changes; all other projections are frozen and validated. log records
the directed edge/frame. Candidate is source preflight, not permission for a requested target.
See [MANNER_DIRECTED_STATUS](context/MANNER_DIRECTED_STATUS.md) for executable examples and exact
core/frame guards. No runtime WordNet; registry SHA is part of context identity, so reparse after
updates. Acceptance: 1,237 run, 1,232 passed, 5 existing expected failures; 76 scoped controls.
Earlier per-version limitations are historical; current top matrix and §§22–24 govern.

## 24. Closed explicit simultaneity

EXPLICIT-RELATION-01.v1 uses the final-core RolePlan to recover `at the same time` and
`simultaneously` on a bounded coordinated pair, including a trailing cue. It fills the existing
relation_to_prev="parallel" field; no new slots/graph/weak-sequence label. Available only in
role_bound_v1 and slot_lean_v1/v2, both generic-body modes. Default legacy/macro outputs stay fixed.

Quoted, negated, approximate, non-closed time-of-day expressions, hard clause crossings and
unbounded three-way coordination do not gain a new relation. A closed simultaneous cue conflicting
with then/before/after for the same pair leaves None. Bare and/comma and static posture+and remain
unresolved by this increment. Relation orientation is current relative to previous, not cue copying.
See [EXPLICIT_RELATION_STATUS](context/EXPLICIT_RELATION_STATUS.md) for an executable example.

All three stages are complete: [handoff and remaining limits](context/REMAINING_THREE_STATUS.md).
Final acceptance: 1,275 run/1,270 passed/5 retained expected failures; local24/manner76/relation37
controls and six joint checks. Five new random L1 texts passed 8/9 predeclared partial checks;
the raised-stand fixture pseudo-core failure remains recorded, not tuned away. No full semantic
accuracy or motion-negative truth claim. The deployed sibling has not been updated.

## 25. Word identity and pseudo-predicate protection

PREDICATE-ROLE-01.v1 retains genuine drive/complete/angle/alternate/outstretch predicates, corrects
their reviewed forms, and separates lexical identity from event status. Colors, during and literal
direction adverbs do not become events through suffix shape. Existing nominal-action ownership
keeps alternating in doing alternating arm raises as a modifier. Closed with-alternating-limbs
qualities, static outstretched/angled body configurations and described object NPs use existing
manner/manner_state/target fields. No new slots or editing policy; recognition is not edit permission.

The same object-NP range governs candidate lifetime and complete target extraction (raised stand,
gymnastic rings). A bounded adjacent plural-state referent may survive through them; it remains
inherited, spanless and blocked for editing, not automatic edit propagation. Core ordinals, windows
and target values can change: rebuild contexts/caches rather than attach new outputs to old IDs.
Ordinary local_text stays normalized; caption/raw_local_text/source spans retain the actual words.

See [PREDICATE_ROLE_STATUS](context/PREDICATE_ROLE_STATUS.md) for executable examples, regression
results and limits. 64 scoped controls pass; default/macro/E1 remain fixed. The downstream count
of about 475 has not been re-counted on the full export. Complex nominal senses remain; this is
not a claim that every pseudo-verb or English ambiguity is solved. The original library is unchanged.

## 26. Unresolved lateral references in controlled edits

LOCAL-SIDE-SAFETY-01.v1 tightens the existing compact policies in both caption and event_local
scope. A phrase such as `crosses his left arm over right` cannot safely change left_arm to
right_arm merely because the omitted counterpart is absent from the slots. It returns
`ambiguous_grounding / unverified_lateral_reference`, with raw phrase/span diagnostics and no
consumable rewrite. It does not infer which body part the reference means.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
ctx = parse_motion_text_events_traced(
    "a person crosses his left arm over right.", open_vocab=True,
    use_caption_nlp=True, event_profile="slot_lean_v2", generic_body_motion="modifier")
r = rewrite_slot(ctx, ctx.grounded_events[0].event_ref, "/slots/body_parts/0",
                 "right_arm", policy="compact_side_v2", scope="event_local")
assert r.reason_code == "unverified_lateral_reference"
assert r.rewritten_local_text is None
```

Owned directions, explicit other body heads and source-grounded complete targets such as
`the right wall` are not treated as missing body references. A proform such as `the right one`
does not establish a literal target head. Other independent events do not become local vetoes.
The ordinary source preflight remains candidate-only; new body-frame sources are still blocked.
This bounded guard does not solve every elliptical relation or physical limb dependency. Parser
consistency is not semantic proof. No extraction, slot schema, default, propagation or deployment change.
See [scope and validation](context/LOCAL_SIDE_SAFETY_STATUS.md); rebuild old contexts/refs after upgrading.

## 27. Action-name cores and internal modifiers

NOMINAL-FRAME-01.v1 uses the same bounded carrier/action-name receipt for candidate selection,
carrier span, duplicate retirement and owned internal modifiers in role_bound_v1 and both lean profiles.
It does not add slots or a public predicate graph. Explicitly select slot_lean_v2 for new integrations.

```python
from newproj.data.motion_event_parser import parse_motion_text_events

def extract(text):
    return [e.to_dict() for e in parse_motion_text_events(
        text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
        event_profile="slot_lean_v2", generic_body_motion="modifier")[1]]

assert [e["verb"] for e in extract("A person takes a drink.")] == ["drink"]
assert [e["verb"] for e in extract("A person takes a cup.")] == ["take"]
turn = extract("A person makes a left turn.")[0]
assert turn["verb"] == "turn" and turn["slots"]["direction"] == "left"
```

This is positive reviewed action-name knowledge plus a bounded NP grammar, not arbitrary noun-to-verb
promotion. `takes a jump rope` does not realize jumping; `front/high kick` retain action types rather than
invent motion directions. Existing quantities, nominal body sources and standing/alternating modifiers
are protected. Only covered/classified expressions retire the old nearby-carrier guess; unclassified
legacy admission/span compatibility remains. This is not complete nominal, entity or assertion parsing.

Traced turn direction retains the literal source: for `A person makes a left turn.`,
`/slots/direction` has value `left`, explicit/located evidence `left` at caption span `[17, 21)`.
Its capability is still `blocked` (`compact_renderer_not_enabled`); it is not a newly editable direction.
New nominal-body sources also remain blocked. Unknown U/180-turn direction is not forced into four axes.

Core count, local windows and refs can change; rebuild contexts/caches and do not match events by old
ordinal or normalized local_text alone. local_text remains a normalized view, not a guaranteed raw slice.
Existing caption/local edit guards stay active; a local-only success never certifies the whole caption.
Default legacy/macro outputs, old successful edits and E1 replay remain fixed. See
[validation, failed prototypes and limits](context/NOMINAL_FRAME_STATUS.md). No deployment was performed.

## 28. Closed posture source, result and maintenance

POSTURE-FRAME-02.v1 reuses the extensible six-family posture registry and one bounded expression
reader before core lifetime, windows and direct state-slot projection. It adds no public structure or slot.

```python
from newproj.data.motion_event_parser import parse_motion_text_events

def extract(text):
    return [e.to_dict() for e in parse_motion_text_events(
        text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
        event_profile="slot_lean_v2", generic_body_motion="modifier")[1]]

events = extract("A person punches from a crouched position.")
assert [e["verb"] for e in events] == ["punch"]
assert events[0]["slots"]["source_state"] == [{"value": "crouching"}]
events = extract("a person lowers themselves into a seated position.")
assert events[0]["slots"]["result_state"] == [{"value": "sitting"}]
events = extract("a person in a squatting position raises his arms.")
assert [e["verb"] for e in events] == ["squat_still", "raise"]
events = extract("A person waves in a lying position.")
assert [e["verb"] for e in events] == ["wave"]
assert events[0]["slots"]["manner_state"] == [{"value": "lying"}]
```

The role depends on the actual local actor/action frame, not just in/from or word position. Stop/end,
explicit get…up, reviewed nominal tumbling and reflexive whole-actor lower can own closed endpoints;
lowering an object, it or a hand does not prove the actor enters a posture. Subject/front closed posture
frames and explicit maintenance retain ordinary static cores; ordinary trailing posture adjuncts become
manner_state. No duplicate state copy or new weak temporal relation is inferred.

`is still crouched down` is held posture; `still kneeling down repeatedly` is not made static just for
containing still. Static means a given/maintained posture, not inactivity of unmentioned limbs or proof
that it lasts throughout the caption. General bare from-X-to-Y and broad entity/assertion reasoning
remain incomplete. The original object-NP/end counterexample remains an explicit expected failure;
the negation test correction and original goals are retained, not silently relabeled as passes.

Traced states retain the original phrase/spans, including seated normalized to sitting; these new state
values remain blocked for rewriting. Existing policies, caption/event_local guards and default legacy
profile are unchanged. Rebuild contexts/refs/cache after upgrading. See [validation and known limits](context/POSTURE_FRAME_V2_STATUS.md):
the fixed pool has four scoped changes, not full semantic gold; existing body-routing/target errors remain.
No original-library or downstream frozen-data update was performed.

## 29. Scoped new body-source certification

LOCAL-BODY-SOURCE-01.v1 reuses the existing using/its/particle body receipts and explicit balance-on
support. Only root `/slots/body_parts/i`, same canonical part and left↔right, can gain new permission
under `scope="event_local"`. No new state/target entrypoint, inheritance, arbitrary part swap or full
caption propagation is enabled. All old request guards and frozen reparse checks still apply.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

ctx = parse_motion_text_events_traced(
    "A person waves using their right hand.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v2",
    generic_body_motion="modifier")
g = ctx.grounded_events[0]
path = "/slots/body_parts/0"
entry = g.slot_provenance[path]
assert entry["capability"] == "blocked"  # Legacy/caption SOURCE signal is unchanged.
assert entry["scope_capabilities"]["event_local"]["capability"] == "candidate"
result = rewrite_slot(ctx, g.event_ref, path, "left_hand",
                      policy="compact_side_v2", scope="event_local")
assert result.rewritten_local_text == "waves using their left hand"
assert result.rewritten_caption is None and result.updated_context is None
```

The additive `scope_capabilities` object has `caption` and `event_local` entries containing
`capability`, `reason_code`, and (for a candidate) `edit_policy`. Coordinates remain solely in existing
evidence/side components, not duplicated here. Candidate is a **source-only preflight**, not permission:
the stretch-left-arm-using-right-hand counterexample is a local candidate but still rejected as
`unverified_body_role_coupling`. Consumers filtering local requests must read the scoped signal rather
than require the legacy top-level candidate. Do not force a rewrite after refusal.

Unknown possessors/attachments, clipped NPs and unverified actors also refuse explicitly. `in its … hand`
is not newly certified; start/standing predicate binding restrictions remain. `both`/plural derived and
inherited sources stay blocked. Old ordinary Event/13 business slots are unchanged; only traced body
provenance has additive metadata. All contexts/refs/caches must be rebuilt for the new runtime fingerprint.

Fixed-pool local successes157→158 with all157 old patches retained; both caption profiles remain61/1165.
The16 HML strata yield13 new source candidates,8 program successes, all8 locally reviewed. This is not
the337-case census, semantic accuracy, motion validity or an independent human-validation protocol.
Do not splice a local result into the full caption and call it validated: other events may conflict.

## 30. Round-two candidate handoff

ROUND2-JOINT-01.v1 aligns posture realization with the actual predicate start, shares the literal using
connector with manner closure, and reuses the relation inventory for clipped new-body-source windows.
No new business slots or edit policies. Existing guards/defaults remain; source preflight is not permission.
Run `python tools/verify_candidate.py` against root `CANDIDATE_VERSION.json` in a fresh process before
using a copied checkout. It checks all delivery hashes, runtime/config/prior, import origin and minimal
ordinary/traced/local-side/caption-refusal/manner behavior; no motion data is read.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
opts = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
            event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person waves slowly using their right hand.", **opts)
g = ctx.grounded_events[0]
r = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                 policy="compact_side_v2", scope="event_local")
assert r.status == "success" and r.rewritten_local_text == "waves slowly using their left hand"
assert r.updated_context is None and r.rewritten_caption is None
```

Rebuild refs/outputs/caches under separate version/profile/mode/backend namespaces. The older normalizer
and motion-cache construction entrypoints still use legacy defaults; do not infer migration from a file
update or the presence of namespaced signature helpers. No universal cross-version event ID is guaranteed.
Original library and formal downstream6717271 remain untouched. See the self-contained
[handoff](context/ROUND2_HANDOFF.md) for API matrix, token/raw-span conventions, deployment boundary and rollback.

Known limits are material: an independent5-text L1 check finds scene cups/stack pseudo-cores (18/20 partial
checks met, not90% corpus accuracy). Complex instrumental-posture sources, mentioned/unclassified action
nouns, take objects and using-object lifecycle remain incomplete. Keep failed goals; filter pseudo-labels,
and independently validate counterfactuals. This is a retest candidate, not a full semantic-gold generator.

## 31. Controlled left/right direction edits

DIRECTION-LR-01.v1 adds explicit `semantic_direction_lr_v1`: full-caption, `slot_lean_v2`, root
`/slots/direction`, literal left↔right only. Defaults and legacy front/back policy are unchanged;
no new business slots. Earlier restrictions on lateral edits describe the older policies.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.semantic_rewrite import plan_semantic_edit, execute_semantic_edit
from newproj.data.slot_rewrite import rewrite_slot

text = "A person turns left then waves the right hand."
ctx = parse_motion_text_events_traced(text, open_vocab=True, use_caption_nlp=True,
                                     allowed_verbs=None, event_profile="slot_lean_v2")
g = next(g for g in ctx.grounded_events if g.event["verb"] == "turn")
policy = "semantic_direction_lr_v1"
plan = plan_semantic_edit(ctx, g.event_ref, "/slots/direction", "right", policy=policy)
assert plan.status == "ready"
r = execute_semantic_edit(ctx, plan)
assert r.status == "success"
assert r.rewritten_caption == "A person turns right then waves the right hand."
assert r.updated_event.event["slots"]["direction"] == "right"
assert len(r.replacements) == 1 and ctx.source_context["caption"] == text
direct = rewrite_slot(ctx, g.event_ref, "/slots/direction", "right", policy=policy)
assert direct.rewritten_caption == r.rewritten_caption
```

Select Events in the same fresh context; no legacy verb rematch is needed. Retain original caption,
version/options, full plan/result, patches and event_map. A ready plan is only preflight: execution
reauthenticates it and publishes new caption/context only on success. Exactly one left/right token
changes, case and every other character preserved. Independently owned opposite words in other
Events are allowed; no global replacement or limb-state swapping occurs.

Require the actual motion_direction writer source, one explicit local literal, whole-motion and
closed attachment certification. Protect cores, all other Events/slots/parts/relations, tokens,
body bindings and slot source ownership. Head/limb motion, position/target, gaze, multiple/elliptical
directions, repeated sources, quotes/conditions or unknown scopes abstain. Bounded existing nominal
left-turn sources may be edited without touching core tokens. Existing provenance capability or
semantic_contract attachment is NOT permission for this policy and may remain blocked/unverified;
use this policy's plan.status for preflight and execute.status for the final decision.

Reasons include slot_not_present, direction_pair_not_supported, unverified_predicate_binding,
whole_motion_not_certified, non_whole_body_direction, multiple_direction_occurrences,
unverified_direction_attachment/complement, unverified_actor_scope and unverified_assertion_scope.
Execution guards include outside_frozen_event_projection, body_binding_changed and source_binding_changed.
Only success publishes a new caption; LR failure logs do not expose proposed_text either.

On 582 feedback requests:274 program successes,306 conservative refusals,2 cross-version exclusions;
all successes are single-token patches, NOT semantic/motion accuracy. Quickly prefixes, again tails,
long/repeated subjects still over-refuse. Possessive to-his/her-left may lack an extracted direction;
this increment does not alter extraction or insert words. No up/down, rotation literals, literal back,
free rewrite or cross-event propagation. Success does not certify global return routes, coordinates,
motion verdicts or hard-negative truth; independently review and create new downstream snapshots.
See [scope/results and known limits](context/DIRECTION_LR_STATUS.md).

## 32. Owned manner sources in direction qualification

DIRECTION-LR-02.v1 keeps the same policy/API and single-token contract. Qualification before the core,
between core and direction, and after direction now consumes existing explicit/located manner writer
receipts. Qualified phrases and closed manner NPs are supported; only an explicit and between two
owned manners joins their corridor. No -ly inference, new extraction, arbitrary word skipping or new slots.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.semantic_rewrite import plan_semantic_edit, execute_semantic_edit
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2")
ctx = parse_motion_text_events_traced("A person steps quickly to the left.", **options)
g = ctx.grounded_events[0]
policy = "semantic_direction_lr_v1"
plan = plan_semantic_edit(ctx, g.event_ref, "/slots/direction", "right", policy=policy)
assert plan.status == "ready"
assert plan.transaction["attachment_receipt"]["neutral_modifier_sources"]
r = execute_semantic_edit(ctx, plan)
assert r.status == "success"
assert r.rewritten_caption == "A person steps quickly to the right."
assert r.updated_event.event["slots"]["manner"] == ["quickly"]
repeat = parse_motion_text_events_traced("A person turns left then turns left again.", **options)
blocked = rewrite_slot(repeat, repeat.grounded_events[-1].event_ref,
                       "/slots/direction", "right", policy=policy)
assert blocked.reason_code == "unmodeled_repeat_dependency"
assert blocked.rewritten_caption is None
```

Extent/degree expressions such as slightly/fully are not neutral corridor evidence. Body arguments,
positions/targets, unknown phrases, punctuation boundaries, quotes, conditions and multiple/elliptical
directions remain guarded. A standalone again tail is supported only without an earlier same-core
candidate: otherwise its repeat antecedent may change, so no propagation/reinterpretation is attempted.
Plans include authenticated neutral_modifier_sources and predicate_receipt; execution still rebuilds
permission before patching and validates all Event/token/slot-source/body-binding invariants.

Rebuild contexts/refs/plans/caches and restart workers: policy name stability does not imply fingerprint
compatibility. 582 feedback requests now yield281 program successes (7 added, all274 old ones retained),
299 refusals and2 alignment exclusions. All14 changed requests were locally reviewed;6 trial repeat
successes were withdrawn. No up/down, rotation literals, back, arbitrary body replacement or global-route
guarantee. Five independent new L1 texts met13/15 partial extraction goals, with old plant/rock failures;
The repeat guard only checks earlier same-core candidates for the selected repeated action: it does
not certify all later references after editing an antecedent. Do not automatically accept success for
cross-event reference captions; conservatively exclude or independently validate them.
they do not validate new LR permission coverage. Remaining predicate/NP/source-posture work is documented
in [STATUS](context/DIRECTION_MODIFIER_STATUS.md). No deployment or frozen downstream rewrite.

## 33. Bounded spatial noun phrases

OBJECT-NP-01.v1 reuses the existing internal NP receipt before Event layout. Its noun head can
retire a pseudo-core without asserting where an entire NP ends: `edge of the tub` and `center of
their body` must not lose their complements. No new public fields, slots or edit permissions.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
scene = parse_motion_text_events_traced("A person gestures over a stack of boxes.", **options)
assert [g.event["verb"] for g in scene.grounded_events] == ["gesture"]
actual = parse_motion_text_events_traced("A person stacks a cup on a box.", **options)
assert [g.event["verb"] for g in actual.grounded_events] == ["stack"]
nominal = parse_motion_text_events_traced("A person goes into a spin.", **options)
assert any(g.event["verb"] == "spin" for g in nominal.grounded_events)
```

New spatial checks cover on/under/over/behind/beside/near/by/between/among with bounded determiner,
reviewed descriptor or licensed plural evidence. A plural of-complement needs an already classified
NP parent; `couple of jabs` is not such a receipt. Body/direction/posture and reviewed nominal/locomotion
families are protected. Unknown compound tails abstain; old described-NP behavior remains compatible.
This is not a complete NP parser: new at/in/from/to/into/with exclusions are deliberately disabled,
because PPs may express actual action names (`into a spin`, `with a stretch`). Direct-object `boxes`,
`to/from a rock`, complex source posture, unknown `plant` and environment `surround` remain documented
residuals. Do not infer that an unrecognized NP is a verified action or an editable source.

Fixed1218: legacy/macro unchanged, each of5 role/lean layouts has3 reviewed changes; old editing
workloads remain compatible, including582 LR requests/281 program successes. No new unseen test was
consumed and no semantic/motion accuracy is claimed. Rebuild contexts/refs/plans/caches and restart
workers: retired cores can change Event ordinals/windows. Original library and frozen downstream stay unchanged.

## 34. Nominal actions, objects and mentioned names

NOMINAL-USE-01.v1 shares the existing reviewed carrier/name inventory, without expanding action-name
admission. A closed ordinary argument of an actual lexical predicate can retire its pseudo-core before
layout. A closed name after describe/discuss/mention is not an executed action: its entire certified
NP range is reserved before slot writers, so its direction/body modifiers cannot leak to an earlier Event.
These are internal decisions, not new output slots, attached predicates or edit permissions.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
obj = parse_motion_text_events_traced("A person stacks boxes.", **options)
assert [g.event["verb"] for g in obj.grounded_events] == ["stack"]
named = parse_motion_text_events_traced("A person walks forward and describes a clockwise turn.", **options)
assert [g.event["verb"] for g in named.grounded_events] == ["walk"]
assert named.grounded_events[0].event["slots"]["direction"] == "forward"
actual = parse_motion_text_events_traced("A man walking stumbles to the right.", **options)
assert any(g.event["verb"] == "stumble" for g in actual.grounded_events)
```

Articles/plurals do not prove an object rather than an action name. Unknown carrier/phase complements
remain unclassified; maintenance verbs such as hold/keep require explicit entity-description evidence
for new object retirement. Bare participles and posture/self-motion governors cannot establish an object
merely from a following s-form. Unknown mention PP/adverb tails and compounds abstain, rather than
dropping a core and reallocating its modifiers. This is not a general subject/actor/assertion parser.

Fixed1218: legacy/macro and old scores unchanged; each role/lean layout has4 reviewed changes. All old
edit workloads remain compatible, including582 LR outcomes individually (281 program successes).
Trial predicate-loss regressions are retained and corrected, not counted as legitimate alignment exclusions.
Bare hold brush, using windows, keeps squat, unknown plant and complex source-posture remain incomplete.
Rebuild contexts/refs/plans/caches, restart workers and retain version/options; no deployment was performed.

## 35. Instrument links and body-purpose complements

INSTRUMENT-FRAME-01.v1 settles a certified instrument's carrier/core lifetime before windows and slots
in the explicit role/lean profiles. Trailing using plus a closed body/tool NP can attach to the actual
prior core; independent finite use stays. A complete use-body-to-action receipt jointly supplies the
core, prefix window and per-head body arguments. Unknown unchanged bases require a determined object
in this strong body frame, not a plant-specific list or a general after-to rule.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
tool = parse_motion_text_events_traced("A person waves slowly using a red stick.", **options)
assert [g.event["verb"] for g in tool.grounded_events] == ["wave"]
assert tool.grounded_events[0].event["slots"]["manner"] == ["slowly"]
purpose = parse_motion_text_events_traced("A person uses both hands to plant a shrub.", **options)
assert [g.event["verb"] for g in purpose.grounded_events] == ["plant"]
assert purpose.grounded_events[0].event["slots"]["body_parts"] == ["left_hand", "right_hand"]
finite = parse_motion_text_events_traced("A person is using a red stick.", **options)
assert any(g.event["verb"] == "use" for g in finite.grounded_events)
```

The shared frame keeps slowly on walk in `walk slowly using a hand to sculpt a figure`. It does not
infer full assertion scope, arbitrary tool-purpose, fronted-using or unknown-compound ownership.
Legacy/macro and unclassified fallback remain. No new slots, graph, editing policy, propagation or
automatic parallel relation. Plural hands may project left/right leaves without an editable side literal.
Event.local_text remains normalized; exact editing uses traced raw caption/provenance, never a normalized
string search. Grounding is not edit permission.

1720 tests run/1708 pass/12 retained expected failures;51 scoped controls pass. Fixed1218 has16 reviewed
changes per role/lean layout; legacy/macro and scores unchanged. Old successful edits and582 LR outcomes
are individually preserved;34 new plural-side requests all refuse. No unseen benchmark or semantic/motion
accuracy claim. Rebuild contexts/refs/plans/caches and restart workers; never overwrite frozen outputs.
See [handoff](context/INSTRUMENT_FRAME_HANDOFF.md) and [results/limits](context/INSTRUMENT_FRAME_STATUS.md).

## 36. Complete body corridors and actor-posture ownership

POSTURE-CORRIDOR-01.v1 reuses the existing posture registry/expression classifier. A closed direct
body/reflexive NP and one with/using body instrument may bridge the actual action to its posture,
provided every intermediate token is accounted for. This is not a wider distance scan or arbitrary
object/PP rule. A whole-actor state reserves its expression so a following writer cannot reinterpret
it as a hand's location. Genuine body configurations and independent entry/static cores remain.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person stretches their left arm using their right hand from a standing position.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["stretch"]
assert ctx.grounded_events[0].event["slots"]["source_state"] == [{"value": "standing"}]
held = parse_motion_text_events_traced("A person punches with their right hand in a standing position.", **options)
assert held.grounded_events[0].event["slots"]["manner_state"] == [{"value": "standing"}]
assert held.grounded_events[0].event["slots"]["body_parts"] == ["right_hand"]
safe = parse_motion_text_events_traced("A person waves slowly using its right hand from a standing position.", **options)
r = rewrite_slot(safe, safe.grounded_events[0].event_ref, "/slots/body_parts/0", "left_hand",
                 policy="compact_side_v2", scope="event_local")
assert r.reason_code == "unverified_local_body_posture_dependency"
assert r.rewritten_local_text is None
```

Restored windows do not authorize new editing: the existing newly certified local-body-source guard
still rejects an unverified whole-actor posture dependency. No new slots/edit policy/propagation or
automatic parallel relations. Source/result posture editing remains closed; legacy/macro stay unchanged.
Unknown objects/tools, complex body configurations and general actor/assertion scope remain incomplete.

1771 tests run/1759 pass/12 retained expected failures;47 local controls pass. Fixed1218 and all old
edit regressions remain unchanged. Independent frozen5 L1 meets12/14 partial goals, with missing burpee
and spurious plant in hands planted retained as old failures (all5 Events identical to frozen parent).
No full-caption or corpus accuracy claim. Rebuild contexts/refs/plans/exports/caches and restart workers;
preserve raw/frozen data. See [handoff](context/POSTURE_CORRIDOR_HANDOFF.md) and [limits](context/POSTURE_CORRIDOR_STATUS.md).

## 37. Closed maintained body states

MAINTAINED-STATE-01.v1 extends the existing configuration writer, not the public Schema. A realized
maintenance predicate plus a complete direct body NP and a closed past-participle complement can
express a maintained configuration: `keeps hands planted`, not an additional plant action. Known
state normalizations remain (raised → up); newly certified values retain their surface participle
(planted, clasped, flexed). keep/maintain project maintain_pose; the existing hold core stays hold.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person keeps their left hand planted.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["maintain_pose"]
g = ctx.grounded_events[0]
assert g.event["slots"]["manner_state"] == [{"value": "planted", "body_parts": ["left_hand"]}]
path = "/slots/manner_state/0/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    r = rewrite_slot(ctx, g.event_ref, path, "right_hand", policy="compact_side_v2", scope=scope)
    assert r.status != "success"
real = parse_motion_text_events_traced("A person planted their left foot on the floor.", **options)
assert any(g.event["verb"] == "plant" for g in real.grounded_events)
```

This is joint frame/NP/complement evidence, not a global -ed filter. Genuine past actions and dynamic
-ing complements remain; unknown compound/purpose tails and shared multi-head complements abstain.
The new body components carry role_bound_maintenance_state_component evidence, with no new side-edit
or pronoun-inheritance permission. Existing accepted source/edit policies are unchanged. No added slots,
graph, parallel relation, default-profile switch or runtime NLP dependency. Precise editing still uses
traced raw text; normalized Event.local_text is not the original replacement buffer.

48 scoped controls pass, including two counterexample rounds. Fixed1218 has one reviewed role/lean
change (keeping upper body lifted); legacy/macro and scores stay unchanged. Old caption/local/manner/
direction edits remain compatible. No new holdout was released; the prior hands-planted failure is now
a seen development repair, while the original burpee-naming failure remains. See [handoff](context/MAINTAINED_STATE_HANDOFF.md)
and [results/limits](context/MAINTAINED_STATE_STATUS.md). Rebuild contexts/refs/plans/exports/caches and
restart workers; do not overwrite raw data or frozen downstream outputs. No deployment was performed.

## 38. Maintained nominal postures

MAINTAINED-NOMINAL-01.v1 shares posture-NP head recognition with the existing prepositional posture
writer. A realized keep/hold/maintain plus a complete direct posture NP selects the registry's static
core, without adding a duplicate maintenance event or synonymous manner_state. Other slots/API stay
unchanged. The original finite/dynamic posture remains available in other frames.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
held = parse_motion_text_events_traced("A person keeps a squat.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["squat_still"]
assert held.grounded_events[0].event["slots"] == {}
named = parse_motion_text_events_traced("A person holds a kneeling posture.", **options)
assert [g.event["verb"] for g in named.grounded_events] == ["kneel_still"]
dynamic = parse_motion_text_events_traced("A person performs a squat.", **options)
assert [g.event["verb"] for g in dynamic.grounded_events] == ["squat"]
safe = parse_motion_text_events_traced("A person holds a standing pose with their left hand up.", **options)
g = safe.grounded_events[0]; path = "/slots/manner_state/0/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    assert rewrite_slot(safe, g.event_ref, path, "right_hand", policy="compact_side_v2", scope=scope).status != "success"
```

All six registered families support explicit pose/position/posture/stance heads. Bare nominal forms
require an optional nominal_forms list in each posture_concepts_v1.json member, initially only squat
and crouch. Omission means no bare-noun permission; do not derive nouns from every verb (a stand/a lie).
The old three-field registry remains valid, and invalid/duplicate/cross-family forms fail validation.
Add definitions with reviewed examples and freeze a new runtime/version; this is not a hot mutable map.

Unknown compounds, quantities, actor/intent/quote ambiguities and unclassified action nouns abstain.
Absence from the action-name inventory does not prove an ordinary object: bare holds a brush remains
unresolved; holds a stretch is protected. Existing entity-described objects remain on their old path.
New body sources use role_bound_maintenance_nominal_component and do not acquire side-edit or anaphora
permission. Normalized local_text is not the original editing buffer; parts_hint is not explicit anatomy.

46 scoped conditions pass (45 production cases and one configured-extension case), with two counterexample
rounds. One fixed1218 change locally reviewed; old default/edit workloads preserved. The old literal
require=squat judgment is retained, alongside its explicit static-core correction; no new blind accuracy
claim or deployment. See [handoff](context/MAINTAINED_NOMINAL_HANDOFF.md) and [limits](context/MAINTAINED_NOMINAL_STATUS.md).
Copy the full manifest bundle, restart workers and rebuild contexts/refs/plans/exports/caches; retain raw
and frozen downstream outputs.

## 39. Complete body and surface configurations

BODY-CONFIGURATION-01.v1 binds a complete body NP, closed configuration and its owner before slot
projection. Existing manner_state records now include out (axis unspecified) and palm_facing_*.
Palms up is surface orientation, not a raised hand or a motion direction; arms out to the sides keeps
the reference inside its state instead of a root target. No extra slot, public graph or default change.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person holds their arms out to the sides with palms up.", **options)
g = ctx.grounded_events[0]
assert g.event["slots"]["manner_state"] == [
    {"value": "out", "body_parts": ["left_arm", "right_arm"], "relation": "to", "reference": "sides"},
    {"value": "palm_facing_up", "body_parts": ["left_hand", "right_hand"]}]
assert "direction" not in g.event["slots"] and "target" not in g.event["slots"]
old = parse_motion_text_events_traced(
    "A person is holding their right arm out while kicking with their right leg.", **options)
g = old.grounded_events[0]
r = rewrite_slot(old, g.event_ref, "/slots/body_parts/0", "left_arm", policy="compact_side_v2")
assert r.status == "success"
assert r.rewritten_caption == "A person is holding their left arm out while kicking with their right leg."
assert len(r.replacements) == 1
path = "/slots/manner_state/0/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    assert rewrite_slot(old, g.event_ref, path, "left_arm", policy="compact_side_v2", scope=scope).status != "success"
```

New state members carry role_bound_configuration_component provenance and remain blocked for direct
editing. Palm-to-hand is a local anatomical projection, not a global body alias. An already authorized
root side edit can synchronize its same-Event/same-head/same-span state projection through the existing
frozen closure; it still changes exactly one token, never propagates to another Event. Logs expose
same_event_configuration_projection_paths. Do not treat this as new state-value or orientation editing.

Real raise/move and hold-up motion/object readings remain; unknown complements and alternative or
phrases abstain.45 scoped checks pass after two counterexample rounds and closure review; two fixed1218
changes reviewed.1935 tests run/1923 pass/12 retained expected failures. Old success texts/patches remain;
5 new state requests are refused, and one old local result gains the newly extracted state. No blind
semantic accuracy claim or deployment. See [handoff](context/BODY_CONFIGURATION_HANDOFF.md) and
[limits](context/BODY_CONFIGURATION_STATUS.md). Copy the full37-file manifest, restart workers and
rebuild contexts/refs/plans/exports/caches. Never overwrite raw or frozen downstream outputs.

## 40. Nominal-member ownership and grammatical governors

NOMINAL-SPAN-01.v1 shares the existing object NP evidence across its head and contained candidates.
This prevents an object modifier such as trekking in trekking poles from surviving as an independent
action. Known posture/action-concept heads retain priority: an NP is not necessarily an ordinary object.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person holds walking sticks.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["hold"]
assert "walking sticks" in ctx.grounded_events[0].raw_local_text
purpose = parse_motion_text_events_traced(
    "A person climbs up using their hands to find holds below the ledge quickly.", **options)
assert [g.event["verb"] for g in purpose.grounded_events] == ["climb"]
assert purpose.grounded_events[0].event["slots"] == {"direction": "up"}
static = parse_motion_text_events_traced("A person remains in a seated position.", **options)
assert [g.event["verb"] for g in static.grounded_events] == ["sit_still"]
ambiguous = parse_motion_text_events_traced("A person turns juggling balls.", **options)
assert any(g.event["verb"] == "juggle" for g in ambiguous.grounded_events)
named = parse_motion_text_events_traced("A person moves the juggling balls.", **options)
assert all(g.event["verb"] != "juggle" for g in named.grounded_events)
```

A grammatical find/seek/locate/select/choose can establish a nominal object without being selected
as a motion Event. A complete using-body-to purpose corridor with such an unselected governor is
retained as unresolved scope rather than donating body/PP/manner/direction to the nearest action.
Already selected predicates and real body-purpose actions keep their existing path. No added slots,
public graph, attached predicates, edit policy or propagation.

Recognition combines realization, NP markers/plural morphology, closure and semantic-type protection.
The frozen bare-object valence inventory is positive lexical knowledge, not a motion/body prior or a
noun blacklist; unsupported bare complements abstain. Do not treat finite -s/-ed alone as transitivity.
Unknown singular/multi-head NPs, rock face and general actor/assertion scope remain incomplete.

Event.local_text remains the historical normalized token view: walking sticks/find holds may appear
as walk sticks/find hold. For natural-language training/generation and controlled editing, use traced
raw_local_text and the original caption. This update does not silently migrate frozen training data.

50 scoped conditions pass;1989 tests run/1977 pass/12 existing expected failures. Three fixed1218
changes reviewed; old defaults and success edits retained, without new holdout or deployment claims.
See [handoff](context/NOMINAL_SPAN_HANDOFF.md) and [limits](context/NOMINAL_SPAN_STATUS.md). Verify the
full37-file bundle, restart workers and rebuild contexts/refs/plans/exports/caches; preserve raw data.

## 41. Opt-in original text export

SOURCE-TEXT-EXPORT-01.v1 is an exporter component on unchanged NOMINAL-SPAN-01.v1 extraction.
Use `--include-source-text` or `export_dataset(..., include_source_text=True)`. Default is off:
old JSONL/local_text/schema remain unchanged. New mode requires fresh paths outside the input
directory and forbids `--force` in every profile. It does not regenerate formal datasets automatically.

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir /path/to/HumanML3D/texts --output /path/to/new_exports/events_source_v1.jsonl \
  --event-profile slot_lean_v2 --generic-body-motion modifier --include-source-text
```

The new schema is the base schema plus `.source_text.v1`; for lean v2 it is
`humanml3d.text_events.slot_lean.v2.source_text.v1`. Each exported event gains `raw_local_text`
and `raw_local_caption_span`, using the same view as traced. Spans are half-open Unicode code-point
offsets in the record's stripped `caption`, not bytes, raw-line offsets or normalized token indices.
Example: `A person holds walking sticks.` → local_text `hold walk sticks`, raw `holds walking sticks`,
span `[9,29]`. No duplicate normalized_local_text field, slots, extraction rules or edit permissions.

Record `source_text_alignment` has status `aligned`/`unaligned` and reason_code
`caption_token_alignment_verified`/`caption_token_alignment_failed`. On unaligned input, both raw
event fields are null; never substitute local_text. Empty-caption/tag-only input is still rejected
by macro/role/lean as before. Only legacy supports its original external-tag mode. Event.to_dict
and traced APIs are unchanged; this is not a full provenance/context export or an editable event_ref.

Manifest `source_text.schema=motion.event_source_text.v1` declares base schema, both views, coordinate
semantics, alignment/source counts, component version, runtime and alignment-module hash. One Parser
pass per record reuses traced's alignment helper; tests check equality with full traced output.

```python
import json
from pathlib import Path
import tempfile
from export_humanml3d_text_events import export_dataset

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    texts = root / "texts"
    texts.mkdir()
    (texts / "000001.txt").write_text("A person holds walking sticks.\n", encoding="utf-8")
    output = root / "events.jsonl"
    manifest = export_dataset(
        texts_dir=texts, output_path=output, manifest_path=root / "events.manifest.json",
        open_vocab=True, use_caption_nlp=True, dataset_version="demo", limit=None, force=False,
        event_profile="slot_lean_v2", generic_body_motion="modifier", include_source_text=True)
    row = json.loads(output.read_text(encoding="utf-8"))
    event = row["events"][0]
    assert event["local_text"] == "hold walk sticks"
    assert event["raw_local_text"] == "holds walking sticks"
    a, b = event["raw_local_caption_span"]
    assert row["caption"][a:b] == event["raw_local_text"]
    assert manifest["source_text"]["schema"] == "motion.event_source_text.v1"
```

Put tools/datasets/data_utils on PYTHONPATH as in the handoff. Positive and negative texts must use
the SAME view. For successful side event_local edits, raw negative is `rewritten_local_text`,
normalized negative is `local_event['local_text']`. For manner_literal_v1, keep the existing caption
scope: use `updated_event.raw_local_text` or `updated_event.event['local_text']`; manner event_local
is not newly enabled. Rebuild a full traced context before editing, never use export e0 as event_ref.

Raw character fidelity is not sentence completeness, argument self-sufficiency or semantic edit
permission. It can retain an unmatched boundary bracket or context-dependent pronoun; never repair
or fabricate these silently. Preserve source data. New publication refuses existing/late-arriving
targets and staging files; output/manifest are NOT a cross-file atomic pair. Require a complete
manifest and verify its output SHA before consumption; an interrupted/unpaired output is not a
completed export. Unsupported hardlinks fail explicitly. Use another fresh path rather than overwrite.

28 focused tests;2033 overall run/2021 pass/12 retained expected failures, fixed1218/3201 raw views
equal traced and old Events unchanged. The scene-noun box false action remains an explicitly unmet
human goal, not an exporter fix. See [handoff](context/SOURCE_TEXT_EXPORT_HANDOFF.md) and
[limits](context/SOURCE_TEXT_EXPORT_STATUS.md). Verify the refreshed37-file component bundle,
restart workers/rebuild exports and caches only when explicitly upgrading; no formal deployment.

## 42. Known action-name boundaries and head ownership

NOMINAL-BOUNDARY-01.v1 shares nominal-link evidence between positive carrier/name recognition
and weak lexical candidate spans. A determined do/perform/repeat NP may contain one internal
descriptive comma before a known action head; a real clause, head-adjacent comma, unknown compound
tail, quotation or hard punctuation receives no new license. This is not an excited blacklist,
an unconditional -ed filter, or a new public graph/slot.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person does a quick, excited victory dance.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["dance"]
assert ctx.grounded_events[0].raw_local_text == "does a quick, excited victory dance"
clauses = parse_motion_text_events_traced("A person does a dance, then hammers a nail.", **options)
assert [g.event["verb"] for g in clauses.grounded_events] == ["dance", "hammer"]
```

The flat13 business slots and all editing policies remain unchanged. Legacy/macro fixed outputs
are unchanged; the five role/lean layouts each change one reviewed text among the fixed1218.
One false excit core retires; dance keeps anchor7 and owns its complete nominal phrase. Cross-version
exports are not promised byte-identical. Rebuild contexts/refs/plans/exports/caches when upgrading.

SOURCE-TEXT-EXPORT-01.v1 is retained and reaccepted with the new runtime, not silently dropped or
made default. Section41 API, source spans, no-overwrite rules and same-view editing still apply.
New-mode vs same-runtime default differs only in its declared source fields/schema; raw fidelity is
not completeness. No formal data, original library or downstream training target was changed.

21 scoped controls and bounded counterexample review are not full-caption gold or corpus accuracy.
Ordinary scene/tool NPs, bare/posture source uses, unknown action names and general assertion scope
still have known gaps. See [handoff](context/NOMINAL_BOUNDARY_HANDOFF.md) and
[results/limits](context/NOMINAL_BOUNDARY_STATUS.md); verify the37-file bundle before migration.

## 43. Registered nominal posture uses

POSTURE-USE-01.v1 routes the existing registry.nominal_forms through the same closed posture
expression recognizer used for held-form NPs. Existing ownership rules then choose source/result/
manner state or an independent maintained core. There is no new slot, public graph, wordlist,
runtime dependency or editing policy. Known nominal names require an explicit determiner, bounded
qualifiers and full closure; they are not every bare core, noun sense or -ing word.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person walks forward in a crouch.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
assert ctx.grounded_events[0].event["slots"] == {
    "direction": "forward", "manner_state": [{"value": "crouching"}]}
held = parse_motion_text_events_traced("A person remains in a squat.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["squat_still"]
dynamic = parse_motion_text_events_traced("A person crouches down.", **options)
assert [g.event["verb"] for g in dynamic.grounded_events] == ["crouch_down"]
```

Default independent noun names remain the already registered crouch/squat. Other posture families
keep existing held-form + position/pose/etc. support; not all bare names are automatically licensed.
Add reviewed nominal_forms to a versioned posture_concepts_v1.json family, with positive/negative
tests and a new freeze, never a mutable global/hot update. One explicit test-only alias illustrates
reuse; it is not default production coverage. Unknown higher NPs such as squat rack abstain, and
the original actor/body, quotation, punctuation and from-X-to-Y guards stay in force.

Flat13, interfaces, all editing permissions and default legacy/macro outputs remain. Source/result
states are still not independently editable; new manner states do not acquire permission by
extraction alone. SOURCE-TEXT-EXPORT-01.v1 remains optional and is reaccepted with this runtime.
Use original/raw text for natural language and the same view for positives/negatives (section41).
Rebuild contexts/refs/plans/exports/caches on migration; do not overwrite frozen formal outputs.

23 scoped conditions (one explicit-configuration-only) pass, not full-caption gold or corpus
accuracy. Fixed1218 changes one reviewed text per role/lean layout: crouch retires as a separate
core and qualifies the first walk, not the later walk. The throws something twice source-posture
case still needs argument ownership work; do not assume it is fixed. See
[handoff](context/POSTURE_USE_HANDOFF.md) and [results/limits](context/POSTURE_USE_STATUS.md).

## 44. Positive entity noun uses and bounded scope

ENTITY-NP-01.v1 combines a reviewed noun USE with a closed NP grammar frame, rather than deleting
a lemma whenever it can name an object. caption_frames.ENTITY_NP_USES currently contains the tool
senses of hammer/brush, the drum kit artifact and the rock face terrain referent, each in declared
object/instrument/reference/path domains. Determiners, bounded material/color modifiers, complete
head/closure, actual grammatical governors (even unselected use) and action/posture protection are
still required. Unknown higher compounds/of tails/quotations abstain. Add reviewed senses with
counterexamples and a new freeze, not all WordNet nouns or an implicit non-verb blacklist.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
held = parse_motion_text_events_traced("A person holds a brush.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["hold"]
true = parse_motion_text_events_traced("A person brushes their left hand with a brush.", **options)
assert [g.event["verb"] for g in true.grounded_events].count("brush") == 1
climb = parse_motion_text_events_traced("A person climbs up the rock face slowly.", **options)
assert [g.event["verb"] for g in climb.grounded_events] == ["climb"]
assert climb.grounded_events[0].event["slots"] == {"direction": "up", "manner": ["slowly"]}
```

One existing object_nps receipt controls head and contained candidate lifetime before layout and
slot writers. No new public entity graph, slot, dependency, Event API or rewrite policy. The existing
unselected-purpose reservation now also isolates a certified tool + unmodeled to-purpose; removing
hammer must not donate nail down's down to kneel. Selected tap/wipe remain, unknown purposes do not
get an invented Event. Entity recognition is not permission to assign a following posture to the actor.

Legacy/macro defaults, old successful edit texts/patches and source-text-export remain supported.
9 fixed source rows (7 unique captions) change in role/lean layouts. Two slowly sources now belong to
climb, not pseudo-rock: under the unchanged manner policy, 2 previously refused quickly edits succeed.
Directed manner is133/44 (was42), speed57/25 (was23); 2 rapidly requests still refuse. Four directed
work items and two speed mirrors have reviewed binding migrations, not zero request deltas. Approval
checks exact caption/source token/global character span and cannot move an old successful edit.

Rebuild contexts/refs/plans/exports/caches when upgrading; no stable cross-version event_ref/ordinal
or verb/local_text-only matching. Flat13 and all permission/policy boundaries stay unchanged. Use
original/raw text and same-view positives/negatives (section41), never overwrite formal frozen data.
37 local conditions are not full-caption gold or overall accuracy. NU:D05's unchanged hold-brush
goal now passes; the remaining11 expected failures stay visible. Unknown actor/pronoun+count scope,
scene box, burpee and several coordination/window gaps remain. See
[handoff](context/ENTITY_NP_HANDOFF.md) and [results/limits](context/ENTITY_NP_STATUS.md).

## 45. Complete count-argument corridors and posture control

ARGUMENT-CORRIDOR-01.v1 separates complete intervening grammar from actor ownership.
The existing count slot writer and posture corridor share internal _repeat_adverb;
recognized words are not skipped by a wider scan. Existing count values/traces are retained.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
caption = "a man throws something twice from a seated position and then rises and throws one more time."
ctx = parse_motion_text_events_traced(caption, **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["throw", "rise", "throw"]
assert ctx.grounded_events[0].event["slots"] == {
    "source_state": [{"value": "sitting"}], "repeat_count": 2}
assert ctx.grounded_events[2].event["slots"] == {"repeat_count": 1}
assert ctx.grounded_events[0].raw_local_text == "throws something twice from a seated position"
unclear = parse_motion_text_events_traced(
    "A person lifts a doll twice from a seated position.", **options)
assert "source_state" not in next(
    g.event["slots"] for g in unclear.grounded_events if g.event["verb"] == "lift")
```

The first throw has a sitting source_state, not an extra sit action. Rise remains the
transition; no posture propagates to the later throw. Flat13/API/edit policies/renderers
and propagation permissions are unchanged. A located source/result state is not independently
editable. local_text is still normalized; use raw_local_text/original caption for natural
language and observe the same-view rules in §41 and the retained source-text exporter.

New object corridors accept only complete nonreferential thing pronouns
(something/anything/everything), only with from and a positive actor-controlled frame:
existing CONTACTS plus throw/toss/hurl/catch. This is bounded grammatical control knowledge,
not a body prior or Event-admission vocabulary. Existing body/reflexive corridors can consume
one full repetition phrase and a body instrument. Unknown/person objects, unresolved it,
modified pronoun tails, punctuation/actor changes and placeholder in/to/into remain outside
this extension. Lift/lower may instead describe an object's posture. Refusing the attachment
does not certify any surviving independent posture candidate or the whole caption. Existing
scale/comparison count behavior such as twice as fast is not repaired by this release.

Only one fixed1218 row changes in each modern role/lean layout; legacy/macro remain unchanged.
Thirty scoped conditions are not full-event gold. All old edit workloads are replayed:
manner133/44 and speed57/25 retain the preceding two reviewed slowly bindings, with no new
successes/migrations this round. Rebuild contexts/refs/plans/exports/caches; never reuse old
ordinals or overwrite formal frozen outputs.
See [handoff](context/ARGUMENT_CORRIDOR_HANDOFF.md) and [limits](context/ARGUMENT_CORRIDOR_STATUS.md).

## 46. Shared closed action-mention use

ACTION-USE-01.v1 shares the existing closed mention receipt across strong action names,
compound aliases and already-admitted weak candidates. Identity does not prove execution;
a describes/discusses/mentions topic can retire its carrier and contents without deleting
a later actual action with the same name. This is an opt-in role/lean-profile change,
not a new public slot, graph or motion vocabulary. Legacy/macro behavior is retained.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
for caption in ("A person describes a lunge.",
                "A person describes jumping jacks."):
    assert not parse_motion_text_events_traced(caption, **options).grounded_events

caption = "A person describes jumping jacks while doing jumping jacks."
ctx = parse_motion_text_events_traced(caption, **options)
assert [(g.event["verb"], g.event["trigger_idx"]) for g in ctx.grounded_events] == [
    ("jumping_jack", 8)]

ctx = parse_motion_text_events_traced(
    "A person walks forward and describes three lunges.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
assert ctx.grounded_events[0].event["slots"] == {"direction": "forward"}
```

After ordinary candidate identity detection, the existing action_nominal_frames function
runs a mention-only confirmation using exact admitted expression spans/heads. It cannot
invent a new action concept. The same receipt drives retirement and RolePlan reservations
before attribute/window/slot/anaphoric projection, so mentioned counts/body words cannot
donate to a neighboring action. Conflicting identities and expressions crossing a certified
range abstain. The internal mention_candidates parameter is not an Event API or sidecar.

Unknown compound heads, trailing argument PPs, how-to/relative clauses, quoted carriers and
unresolved pronouns remain outside the extension. An explicit and/or + determiner/quantity
continuation is not certified as a partial topic. Abstention does not certify surviving
old candidates as real actions. This is not a complete assertion/actor or coordination parser.

Flat13, rewrite policies/renderers/propagation and dependencies are unchanged. Source/result
states are not independently editable; extraction never grants editing. Rebuild contexts,
refs, plans, exports/caches after upgrading. local_text remains normalized and raw_local_text
remains the original window; removing a mentioned Event does not promise removal of all
topic words from a preceding window or a newly grammatical standalone sentence. Observe §41.

Twenty-nine scoped conditions pass (not full-event gold); fixed1218 outputs remain identical,
lean v2 still3189. Old edit workloads remain unchanged, including the inherited two reviewed
speed-source mappings; no new edit successes are claimed. The source-text exporter is retained.
See [handoff](context/ACTION_USE_HANDOFF.md) and [limits](context/ACTION_USE_STATUS.md).

## 47. Collection action-NP heads and qualifier windows

COLLECTION-NP-01.v1 recognizes a bounded determined singular series/set/sequence + of
header, then reuses existing carrier/name compatibility, semantic heads, modifier/closure
guards, mention uses and body writers. The overall scan bound stays unchanged. It does not
invent ballet_step, treat every post-of word as an object, or add a collection graph.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "The girl performs a series of ballet steps.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["step"]
assert ctx.grounded_events[0].raw_local_text == "performs a series of ballet steps"
assert "ballet" in ctx.grounded_events[0].event["local_text"].split()

ctx = parse_motion_text_events_traced(
    "A person repeats a sequence of expressive right hand waves.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["wave"]
assert ctx.grounded_events[0].event["slots"]["body_parts"] == ["right_hand"]

ctx = parse_motion_text_events_traced(
    "A person describes a series of kicks.", **options)
assert not ctx.grounded_events
```

Ballet, tap dance and deep can remain in local/raw text without becoming new action/style
slots. Internal content_start bounds body backtracking and descriptive commas; it is not
an Event field. Action names remain the existing positive knowledge; unknown burpee is not
automatically admitted, and the old seated-rows attribute path is protected.

The original girl caption also failed an earlier subject guard. Nominal realization now
shares the existing nine body_grounding actor nouns rather than adding another person list
or changing global legacy PEOPLE_WORDS. The body actor regex is unchanged. This is bounded
lexical subject evidence, not general actor/coreference/assertion proof; arbitrary nouns
such as dog do not acquire a human-subject license.

Outer group counts/nested sets are unsupported; two sets of three is not flattened to six.
Existing count-slot semantics, flat13, rewrite policies/renderers, propagation and dependencies
stay unchanged. Header/head-adjacent punctuation, unknown higher compounds, spatial sets of
steps, quotations and unclosed coordinated topics abstain; surviving old candidates are not
thereby certified as real. Extraction never grants editability. Legacy/macro are retained.

Thirty-three scoped goals pass, including four real-delta reviews, not full-event gold.
Four fixed1218 source rows change in modern profiles; lean v2 3189→3187. Other explicit Events/
slots are protected. Rebuild contexts/refs/plans/exports/caches; never mix old ordinals/refs or
overwrite formal outputs. local_text remains normalized; follow §41 for raw text and matching
positive/negative views. No automatic downstream deployment or formal export is performed.
See [handoff](context/COLLECTION_NP_HANDOFF.md) and [limits](context/COLLECTION_NP_STATUS.md).

## 48. Unified action-name knowledge and bounded admission

ACTION-NAMES-01.v1 (2026-10-23), parent2227cba, tag action-names-01-v1.
Existing interfaces/layouts/edit policies remain. This completes the earlier use → collection
head/window → knowledge-maintenance sequence; the next goal is systematic RoMo L1 activity discovery.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person performs a series of burpees.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["burpee"]
assert ctx.grounded_events[0].raw_local_text == "performs a series of burpees"
assert ctx.grounded_events[0].event["parts_hint"] == []

ctx = parse_motion_text_events_traced(
    "A person describes a burpee, then performs a burpee.", **options)
assert [(g.event["verb"], g.event["trigger_idx"])
        for g in ctx.grounded_events] == [("burpee", 8)]
assert not parse_motion_text_events_traced(
    "A person mentions a burpee.", **options).grounded_events
```

Reviewed nominal names/carriers, body permissions and the existing12 two-token aliases now live in
`configs/action_names_v1.json` under the event_processing package. Inspect through
`action_concepts.action_name_tables()`; `action_nominal_knowledge` remains the shared positive
carrier/name view. Posture membership is composed from the original posture registry; lexical_forms
and body priors keep their own roles. Registration does not authorize body guesses or slot editing.
Only burpee was added here (do/perform/repeat), not general multiword activities.

The behavior-preserving migration has0 deltas on all7 fixed1218 layouts. Admission adds2 reviewed
RoMo source rows' burpee events while preserving old drop/jump fields; legacy/macro stay unchanged.
A certified closed mention followed by an existing coordinator no longer blocks a later actual
nominal action. Plan/negation/modality and unclosed topics are not thereby licensed.
Historical unknown-name controls retain their original specs with an unregistered-name fixture.

Content-based loading and validation prevent stale knowledge/conflicting names; the config joins
runtime fingerprints and the portable bundle (now38 files). Rebuild contexts/refs/exports/caches.
Do not reuse import-time compatibility dictionaries as live configuration. Unknown nominal plurals,
arbitrary multiword names, general actor/assertion/coreference and activity/component independence
remain limited. No new edit policy, propagation or deployment is implied.

See [handoff](context/ACTION_NAMES_HANDOFF.md), [status](context/ACTION_NAMES_STATUS.md),
[review](context/ACTION_NAMES_REVIEW.md), [next main line](context/ROMO_ACTION_CONCEPT_MAINLINE.md).
Acceptance/final-gate COMPLETE and summary are the evidence;31 scoped cases are not corpus accuracy.

## 49. Registered named-action forms and expression ownership

NAMED-EXPRESSION-01.v1 (2026-10-23), parent0489ed1, tag named-expression-01-v1.
The existing Event/slot interfaces remain. The same reviewed action-name registry now handles finite
surface expressions, not only single words.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person does two push ups.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["push_up"]
assert ctx.grounded_events[0].raw_local_text == "does two push ups"
assert "direction" not in ctx.grounded_events[0].event["slots"]
assert "ups" not in ctx.grounded_events[0].event["modifier_text"].split()

ctx = parse_motion_text_events_traced(
    "A person performs a right leg block.", **options)
assert ctx.grounded_events[0].event["slots"]["body_parts"] == ["right_leg"]
assert ctx.grounded_events[0].event["parts_hint"] == ["lower"]

ctx = parse_motion_text_events_traced(
    "A person describes a push up, then performs a push up.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["push_up"]
ctx = parse_motion_text_events_traced(
    "A person lies with their head on a block.", **options)
assert all(g.event["verb"] != "block" for g in ctx.grounded_events)
```

Optional `forms` in `configs/action_names_v1.json` lists reviewed one-to-four-token expressions.
Names with spaces/hyphens require explicit forms. Old entries retain their original form behavior.
Compilation and longest matching are shared by actual/mentioned nominal uses; existing12 lexical
aliases and6 take aliases remain. Unknown higher object heads, quotes, modality and boundaries still
guard admission. The full name is protected as core components, including the ups in push ups.

This batch adds push_up/crunch/mime nominal concepts and consolidates lunge/block and curtsy lunge
uses; lunge/block were already available through weaker routes. Routine is a generic umbrella.
Reviewed block body modifiers use existing body permissions with explicit anatomy, while certified
object/instrument/reference senses keep head on a block an object reference. No new Event graph,
slots, body priors or runtime WordNet dependency is introduced.

66 scoped conditions passed, including12 mechanically selected natural variants and6 reviewed fixed
changes. Full2407 tests:2396 pass/11 retained expected failures. Default legacy/macro outputs and old
editing workloads remain. New nominal body slots still require provenance/request guards:3 inspected
compact-side requests remained blocked. A parsed slot is not an editing promise.
Source-text export remains; use raw text, rebuild contexts/refs/exports/caches on upgrade.

See [handoff](context/NAMED_EXPRESSION_HANDOFF.md), [status](context/NAMED_EXPRESSION_STATUS.md),
[review](context/NAMED_EXPRESSION_REVIEW.md). Completion evidence is the acceptance/final-gate
COMPLETE and summary, not these declarations. RoMo main-line B/C (concrete play activities, whole
dance names, joint role review and independent validation) continue; this is not full corpus coverage.

## 50. Specific activities and lexical carrier contributions

ACTIVITY-CORE-01.v1 (2026-10-24), candidate tag activity-core-01-v1, parent4960ef1.
The reviewed activity argument plus its carrier supplies play_guitar or tug_of_war;
actual play still supplies grammatical evidence for role/manner binding. Tap dance is
one named concept, including licensed nominal and finite forms. Event/flat13 stays unchanged.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
text = "A person plays a guitar slowly with the left hand."
ctx = parse_motion_text_events_traced(text, **options)
g = ctx.grounded_events[0]
assert g.event["verb"] == "play_guitar"
assert g.event["slots"]["body_parts"] == ["left_hand"]
assert g.event["slots"]["manner"] == ["slowly"]
edited = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quickly",
                      policy="manner_literal_v1")
assert edited.status == "success"
assert edited.to_dict()["rewritten_caption"] == text.replace("slowly", "quickly")
held = parse_motion_text_events_traced("A person holds a tap dance shoe.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["hold"]
dance = parse_motion_text_events_traced("A person performs a tap dance step.", **options)
assert [g.event["verb"] for g in dance.grounded_events] == ["tap_dance"]
```

A registry member can declare lexical_carrier="play" only with that sole carrier;
its nominal_forms remain shared but it is excluded from global action-noun/mention guards.
Guitar in holds/carries/using remains an object or instrument. Guarded aliases require
realization and closure; tap dance shoe is an object compound and taps ... and dances
remain separate. Explicit tool-purpose activity needs the existing certified instrument NP,
actual use and adjacent to; plans and arbitrary infinitives receive no such license.
A short called/named complement stays with its already certified NP, preserving raw wording.

No body prior, finite lexicon, public slots, edit policy or propagation is added.
The demonstrated manner and hand-side edits use existing policies. Check each actual request;
these examples do not promise universal editability or semantic/motion correctness.
Legacy remains the default. Keep raw captions, rebuild contexts/refs/exports/caches on upgrade.
See [handoff](context/ACTIVITY_CORE_HANDOFF.md), [review](context/ACTIVITY_CORE_REVIEW.md),
[status](context/ACTIVITY_CORE_STATUS.md). RoMo B completes this scoped batch; joint role/posture
residual review and independent validation remain C. No automatic deployment or formal re-export.

## 51. Closed nominal contexts, posture uses and count idioms

NOMINAL-CONTEXT-01.v1 (2026-10-24), parent5503727, tag nominal-context-01-v1.
Recommended modern profiles distinguish entity NPs, nominal modifiers and posture uses.
The public Event/flat13 schema and editing policies remain unchanged.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def events(text):
    return [g.event for g in parse_motion_text_events_traced(text, **options).grounded_events]

assert [e["verb"] for e in events("A person stands in a lunge.")] == ["lunge_still"]
assert [e["verb"] for e in events("A person lunges forward.")] == ["lunge"]
source = events("A person rises from a lunge.")[0]
assert source["slots"]["source_state"] == [{"value": "lunging"}]
assert all(e["verb"] != "exercise" for e in events("A person sits on an exercise ball."))
assert not any(e["verb"] in {"exaggerat", "exaggerate"}
               for e in events("A person moves with exaggerated gestures."))
assert "repeat_count" not in events("A person plays two guitars at once.")[0]["slots"]
assert events("A person claps once.")[0]["slots"]["repeat_count"] == 1
```

The existing noun-use registry certifies exercise ball/plant only in closed licensed contexts;
finite exercises/plants/pots remain verbs. Descriptive with-NPs retire modifier candidates,
preserving raw wording and the existing head policy. New posture family lunge uses lunge_still
for held posture; source/result/manner states use the existing slots. Explicit entry motions
remain motions. Extend the same posture_concepts_v1.json registry with reviewed contrasts.

Count masks distinguish at once, for once and once in a while from genuine action counts.
They use full-caption context and respect punctuation; temporal segmentation is not redesigned.
Default legacy behavior remains compatible. Use raw_local_text/caption for source text and
rebuild contexts/refs/exports/caches on upgrade. No new edit authorization is implied.
See [handoff](context/NOMINAL_CONTEXT_HANDOFF.md), [review](context/NOMINAL_CONTEXT_REVIEW.md),
[status](context/NOMINAL_CONTEXT_STATUS.md). The separate [independent developer report](context/ROMO_ACTION_VALIDATION_REPORT.md)
records12 frozen-text local judgments and remaining gaps. The report is outside the minimal runtime
bundle; neither these controls nor the small review establish corpus accuracy or a final Human Validation Protocol.

## 52. Expression role arbitration before slot writers

ROLE-ARBITRATION-01.v1 (2026-10-24), parent5bc2ee9, tag role-arbitration-01-v1.
Modern profiles share the existing RolePlan; Event/flat13 fields and edit policies stay compatible.
`next_to` is a new value of the existing target_relation field, never a direction or goal.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def events(text):
    return [g.event for g in parse_motion_text_events_traced(text, **options).grounded_events]

purpose = events("A person extends his right arm to hand money to someone.")[0]
assert purpose["slots"] == {"body_parts": ["right_arm"]}
noun = events("A person brings a cup to his left hand.")[0]
assert noun["slots"]["target"] == "left_hand"
location = events("A person walks next to a wooden post.")[0]
assert location["slots"]["target_relation"] == "next_to"
assert location["slots"]["target_role"] == "location"
held = events("A person keeps his upper body upright and arms bent.")
assert [e["verb"] for e in held] == ["maintain_pose"]
assert len(held[0]["slots"]["manner_state"]) == 2
assert [e["verb"] for e in events("A person bends his arms.")] == ["bend"]
drink = events("A person reaches for a bottle to take a drink.")
assert [e["verb"] for e in drink] == ["reach", "drink"]
```

A bare recognized predicate after `to` needs positive noun-use evidence before becoming a
spatial target. Determined body NPs and body+height/level/length retain their previous treatment.
Unresolved purposes cannot donate targets to a preceding core; identifying purpose syntax does
not add an Event or prove it happened. Existing selected child predicates keep their arguments. Unresolved trace evidence is clipped
to the current Event window; unrelated future scopes add no source operations.

An already selected registered action-name core owns its closed carrier/name expression once;
its duplicate light carrier retires without new admission. Earlier certified instrument/purpose
receipts take precedence. A bounded mention+gerund does not consume a later finite action.
Closed maintained body properties such as upright use existing manner_state/maintain_pose;
coordinated arms bent stays static, whereas bends his arms stays a dynamic core.

No new action name, posture family, body prior or edit permission. New maintained-property
sources remain blocked. Use provenance/capability and the actual rewrite result for every edit.
The legacy/macro default retains its behavior. Rebuild contexts/refs/plans/exports/caches after
upgrading; preserve raw caption/raw_local_text and the source-text export contract in §41.

See the [handoff](context/ROLE_ARBITRATION_HANDOFF.md), [development review](context/ROLE_ARBITRATION_REVIEW.md)
and [validation status](context/ROLE_ARBITRATION_STATUS.md). Completion requires the acceptance
and final-gate COMPLETE records. The60 controls are local development goals, not full-caption or
population accuracy. General purpose factuality, actor attachment, nominal quantities and
unregistered activity specificity remain incomplete; no automatic deployment or formal re-export.

## 53. Certified action-name quantities

NOMINAL-QUANTITY-01.v1 (2026-10-24), parent3cd0b86, tag nominal-quantity-01-v1.
A closed, registered carrier/name NP supplies its quantity to the existing repeat_count writer.
It neither admits an unknown action nor assigns the nearest numeral to an Event.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person performs ten mini squats.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "squat"
assert g.event["slots"]["repeat_count"] == 10
source = g.slot_provenance["/slots/repeat_count"]
assert source["origin"] == "explicit" and source["grounding_status"] == "located"
assert source["evidence"][0]["source_text"] == "ten mini squats"
assert source["capability"] == "blocked"
assert "repeat_count" not in parse("A person plays two guitars at once.").grounded_events[0].event["slots"]
layered = parse("A person does three squats twice.").grounded_events[0]
assert layered.event["verb"] == "squat" and "repeat_count" not in layered.event["slots"]
grouped = parse("A person performs two sets of three steps.")
assert all("repeat_count" not in e.event["slots"] for e in grouped.grounded_events)
```

New quantities retain the complete literal source phrase and exact spans, but stay blocked for
editing. Existing legacy count_times editing and written-number style remain; modern profiles
do not acquire that renderer. No Event/flat13 field, action vocabulary, body prior or edit policy
is added. Current lexical-carrier activity arguments have no event-quantity authorization.

Explicit positive integers are distinct from object amounts, measures and repetition layers.
Three squats twice or two sets of three steps cannot be reduced to one scalar or multiplied.
Unknown/ambiguous quantity absence means neither zero nor one. The full caption is required: a
local window may omit its outer group. Inspect GroundedEvent.history for unresolved count claims.
Registered physical NPs also accept cardinal prefixes; two wooden blocks is not a block action.

Rebuild contexts/refs/plans/exports/caches after upgrading, preserve caption/raw_local_text, and
continue source-text export §41. See [handoff](context/NOMINAL_QUANTITY_HANDOFF.md),
[development review](context/NOMINAL_QUANTITY_REVIEW.md) and [status](context/NOMINAL_QUANTITY_STATUS.md).
Completion requires acceptance/final_gate COMPLETE. The50 local controls are development cases,
not corpus accuracy. Action-family specificity and plank arbitration remain; no automatic deployment.

## 54. Named semantic families and argument NP ownership

SEMANTIC-FAMILY-01.v1 (2026-10-24), parent75f7beb, tag semantic-family-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
from newproj.data.compact_slots import ROLE_SIDE_POLICY, MANNER_POLICY

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person performs three pull-ups.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "pull_up" and g.event["slots"]["repeat_count"] == 3
assert g.slot_provenance["/slots/repeat_count"]["capability"] == "blocked"
assert parse("A person plays two small hand drums.").grounded_events[0].event["slots"] == {}
ctx = parse("A person plays a short flute slowly with the left hand.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "play_flute"
assert g.event["slots"] == {"manner": ["slowly"], "body_parts": ["left_hand"]}
side = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_hand", policy=ROLE_SIDE_POLICY)
assert side.status == "success"
assert side.rewritten_caption == "A person plays a short flute slowly with the right hand."
speed = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quickly", policy=MANNER_POLICY)
assert speed.status == "success"
assert speed.rewritten_caption == "A person plays a short flute quickly with the left hand."
seq = parse("A person jumps three times in a row.")
assert [g.event["verb"] for g in seq.grounded_events] == ["jump"]
assert seq.grounded_events[0].event["slots"] == {"repeat_count": 3}
```

The shared action_names registry adds nine exercise families: row, pull_up, pushdown, dip,
curl, sit_up_exercise, deadlift, mountain_climber and jumping_jack (the latter already had
lexical aliases). sit_up_exercise names the abdominal exercise, distinct from a posture transition.
Eleven instrument families extend the existing play_guitar mechanism: drum, flute, violin,
accordion, saxophone, trumpet, harmonica, bagpipes, cello, clarinet and piano, with play_<name>
cores. Hand drums and drum kits share play_drum. Equipment and descriptive adjectives keep
raw wording rather than creating a separate core for each variation.

The actual play anchor retains existing argument binding. Instrument NP adjectives and name
components do not become action style, manner or body parts. Explicit action-name quantities
remain located but blocked; instrument amounts do not count action repetitions. New names
add no finite vocabulary, body priors, edit or antonym permission. Existing explicit hand and
postposed manner edits still require their original policies. Candidate provenance is not edit
approval: plays slowly a flute extracts slowly, but its current protected expression still blocks
rewriting. A bilateral phrase does not authorize replacing an arbitrary single component.

Whole in a row is an adverbial, not a rowing Event or spatial target. Rows a boat remains an
action. A spatial plural collection with an of-complement provides noun-use evidence, as in
between two rows of chairs. In a row of chairs is not consumed as that closed adverbial; this
is not a claim to solve all such physical-object or spatial readings.

Event/flat13 and legacy/macro behavior remain compatible. Modern outputs may add or specialize
cores and change windows; rebuild contexts/refs/plans/exports/caches, preserve caption/raw_local_text,
and continue source-text export §41. The111 local checks include three narrowed compatibility
cases whose original posture goals remain deferred: sit up core unification, head stand meaning,
and static sit inference in the rowboat context. The26 natural cases are exposed development
texts, not independent accuracy. Layup carrier/quantity and plank posture/object arbitration follow.

[Handoff](context/SEMANTIC_FAMILY_HANDOFF.md), [review](context/SEMANTIC_FAMILY_REVIEW.md), [status](context/SEMANTIC_FAMILY_STATUS.md).

Local offsets must be rebuilt with contexts: one reviewed jumping-jacks speed patch keeps the
identical caption edit but shifts local_span because the window now includes its carrier.
The acceptance gate checks both coordinate frames and the absolute patch independently.

For discovery use allowed_verbs=None. A fixed allow-list filters canonical semantic cores,
so include new names such as play_flute or pull_up when retaining those events.

## 55. Eventive nouns across lexical and light carriers

EVENTIVE-ARGUMENT-01.v1 (2026-10-25), parentce6712f, tag eventive-argument-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person shoots three layups.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "layup" and g.event["slots"]["repeat_count"] == 3
assert g.slot_provenance["/slots/repeat_count"]["capability"] == "blocked"
assert parse("A person performs three layups.").grounded_events[0].event["verb"] == "layup"
past = parse("A person shot two layups.").grounded_events[0]
assert past.event["verb"] == "layup" and past.event["slots"]["repeat_count"] == 2
assert "repeat_count" not in parse("A person plays two flutes.").grounded_events[0].event["slots"]
assert all(g.event["verb"] != "shoot" for g in parse("A person holds a shot glass.").grounded_events)
assert "repeat_count" not in parse("A person shoots two handed jump shots.").grounded_events[0].event["slots"]
text = "the man stands in a boxing stance and throws a single jab with his left hand."
ctx = parse(text)
g = next(g for g in ctx.grounded_events if g.event["verb"] == "jab")
edit = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_hand", policy="compact_side_v1")
assert edit.status == "success" and len(edit.replacements) == 1
assert edit.rewritten_caption == "the man stands in a boxing stance and throws a single jab with his right hand."
```

The same reviewed action name can use a light or lexical carrier: performs a layup and shoots
a layup both identify layup. Shoot and throw are compatible only with registered names, never
arbitrary following nouns. Four names add layup, jump_shot, jab and uppercut. Lexical realizations
retain their actual shoot/throw anchor; light carriers retain the existing nominal anchor.

Optional nominal_role in action_names.v1 separates action from argument. Certified action names
can supply units to the existing repeat_count writer and nominal mention guard. Argument amounts
do not become action counts. Existing nonlexical entries default to action; existing lexical entries
default to argument, preserving old permissions. Argument also includes bounded activity arguments
such as tug-of-war; it is not a physical-object POS label. A lexical_carrier only applies to its matching
carrier in a mixed list. Additional carriers must already be frozen lexical bases.

Optional shared carrier_forms (shot to shoot here) is used only with a certified compatible named NP.
It adds no general finite normalization. Shot glass and splash shot keep parent behavior; general
shot a basketball support is not claimed. The rejected global-form experiment is preserved and the
lexical_forms config is byte-identical to the parent.

Three layups counts events, two flutes counts arguments, and two handed quantifies an anatomy
adjective. New count provenance is located but blocked; no a-to-one inference or group multiplication.
Unmodeled single/count expressions remain sparse, not zero or one. New names grant no body prior
or editing permission. One reviewed jab fusion now passes the existing literal side policy; the same
explicit mention, single character patch and unchanged slots are verified. Old successful edits stay.
Pre-nominal slowly can extract but its protected trigger expression still blocks rewriting.

The56 scoped checks and six deferred structural goals stay separate. The16 natural representatives
are exposed development captions, not independent or full-caption accuracy. Event/flat13 and §54
capabilities remain compatible. Update fixed allow-lists for new cores, or use allowed_verbs=None
for discovery. Rebuild contexts/refs/plans/exports/caches and local offsets, preserve caption/raw_local_text,
and continue source-text export §41. No automatic deployment or formal re-export.

[Handoff](context/EVENTIVE_ARGUMENT_HANDOFF.md), [review](context/EVENTIVE_ARGUMENT_REVIEW.md), [status](context/EVENTIVE_ARGUMENT_STATUS.md).

The compiled registry cache includes both name and lexical-table contents.

## 56. Complete posture names, transitions and artifact senses

POSTURE-SENSE-01.v1 (2026-10-25), parent 257dfb6, tag posture-sense-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

assert parse("A person performs a head stand.").grounded_events[0].event["verb"] == "headstand"
assert parse("A person holds a headstand.").grounded_events[0].event["verb"] == "headstand_still"
assert parse("A person sits up from the floor.").grounded_events[0].event["verb"] == "sit_up"
assert parse("A person does three sit-ups.").grounded_events[0].event["verb"] == "sit_up_exercise"
ctx = parse("A person walks her hands out to a plank.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "walk"
assert g.event["slots"]["result_state"] == [{"value": "planking"}]
assert "target" not in g.event["slots"]
assert g.slot_provenance["/slots/result_state/0"]["capability"] == "blocked"
edit = rewrite_slot(ctx, g.event_ref, "/slots/result_state/0", {"value": "kneeling"})
assert edit.status != "success" and not edit.replacements
obj = parse("A person places a wig onto a foam head stand.")
assert all(g.event["verb"] not in {"stand", "headstand"} for g in obj.grounded_events)
assert obj.grounded_events[0].event["slots"]["target"] == "foam head stand"
assert all(g.event["verb"] != "plank_still" for g in parse("A person holds a plank.").grounded_events)
```

The existing posture registry now has 10 families, adding plank, headstand and handstand.
Complete names share the action-NP and posture-NP readers; internal stand/body words do
not independently create actions or effectors. Existing action/static cores and source,
result and manner states remain the public representation. Event/flat13 adds no structure.
Sit up maps to transition sit_up; the abdominal noun exercise remains sit_up_exercise.
Location and -ing morphology alone do not prove sustained stillness.

posture_concepts.v1 nominal_forms accepts exact 1–4 word forms. A nominal-only family can
have empty held_forms if it declares nominal_forms. State values keep the original held
form, or use the core when none exists. Posture forms participate in the name compiler
cache key and runtime fingerprint. New names require reviewed controls, actual closed
realization frames, and supply no automatic body prior, editing or antonym permission.

object_homograph=true keeps bare hold a plank unresolved. Explicit pose heads, registered
side plank, realized do a plank, and certified actor support expansion receive their
respective existing readings. The latter needs locomotion, a possessive hand/foot direct
argument, out and a completely accounted corridor; move hands to, walk to, walk feet up
to and instrumental with hands are insufficient. Material description plus a closed
complete name proves artifacts such as foam head stand without emitting internal stand;
spatial targets retain the full phrase. This is bounded sense arbitration.

65 scoped controls pass; four composite natural goals remain uncertified. 69 judgments
are saved and all five fixed-pool changes reviewed, using exposed development data.
The previous F2 six composite goals remain open. These counts are not population semantic
accuracy. New state/count provenance stays read-only; a state record has provenance at
/slots/source_state/0 or result_state/0 rather than a guaranteed /value leaf. Existing
editors still require their policy, capability and independent binding checks.

Start with allowed_verbs=None; update any downstream fixed core allow-list deliberately.
Rebuild contexts, refs, plans, exports, caches and local coordinates after upgrading. Use
caption/raw_local_text for source wording; source-text export remains in §41. The original
deployed library and formal downstream exports are unchanged. Freeze the next independent
release contract before taking fresh reserve texts; the old 12 are development cases.
Rollback parent 257dfb6 while retaining review/exposure/failure history.

[Handoff](context/POSTURE_SENSE_HANDOFF.md), [review](context/POSTURE_SENSE_REVIEW.md), [status](context/POSTURE_SENSE_STATUS.md).

## 57. Modifier ownership and noun-phrase boundaries

EXPRESSION-SCOPE-01.v1 (2026-10-25), parent c30eaa3, runtime parent 3da5c6a, tag expression-scope-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

text = "A person performs a slow controlled pirouette then waves with her left hand."
ctx = parse(text)
assert all(g.event["verb"] != "control" for g in ctx.grounded_events)
wave = next(g for g in ctx.grounded_events if g.event["verb"] == "wave")
assert wave.event["slots"]["body_parts"] == ["left_hand"]
assert "manner" not in wave.event["slots"]
edit = rewrite_slot(ctx, wave.event_ref, "/slots/body_parts/0", "right_hand", policy="compact_side_v1")
assert edit.status == "success" and edit.rewritten_caption == text.replace("left", "right")
assert len(edit.replacements) == 1
assert parse("A person performs a breaststroke kick underwater.").grounded_events[0].event["verb"] == "kick"
assert parse("A person holds a headstand outdoors.").grounded_events[0].event["verb"] == "headstand_still"
assert all(g.event["verb"] != "box" for g in parse("A person holds a blue box.").grounded_events)
assert any(g.event["verb"] == "wave" for g in parse("A person performs a quick waving motion.").grounded_events)
assert any(g.event["verb"] == "control" for g in parse("A person controls a puppet.").grounded_events)
```

A determined, bounded NP can establish its adjective/participle modifier range before
its action identity is known. This protects controlled/focused from becoming control/focus
actions. Existing semantic head, entity and later certification paths remain available;
syntax alone neither registers pirouette nor invents perform nor suppresses an existing
dance/waving action component. Finite controls/focuses remain ordinary predicates.

The postnominal place adverbs underwater, underground, indoors, outdoors and overhead can
certify an NP boundary when followed by closure or a licensed connector. Unknown compound
tails are not accepted. These words stay outside the trigger/name span and in raw_local_text;
they do not enter manner/direction. Prenominal overhead squats and indoor/outdoor are distinct.
The grammar remains bounded, including its original internal-comma limit.

There is no new public Event/13-slot field, provenance interface or edit policy. The private
syntax receipt supplies no actor truth, body or editing permission. Action-name, lexical-form
and posture resources and body priors are unchanged. Retain the original caption for phrases
whose specific activity remains unrecognized; missing extraction is not absence of an action.

63 scoped checks pass. Four current and ten earlier deferred goals remain uncertified;
all14 deferred developer texts have unchanged outputs.70 human judgments are saved. Two
fixed-pool texts change: removing false control, and assigning quick waving motion to wave.
Only a unique retained NP core can receive a raw text prefix after semantic binding; the
lexical trigger stays narrow. The three older role layouts move slow from false control to roll, and quick from raise
to wave through their existing reader. The two v2 layouts add no manner values; syntax
does not license an unknown core.
One old successful event-local side edit has a reviewed shorter window, but the same
absolute right-to-left patch, target core and slots. Its full-caption mode stays refused.
Failed trials, the first full-test failure and rejected metadata are retained. These are
developer checks, not population semantic or named-activity recall. Breaststroke/pirouette
specificity, rolling-ball ownership and complex states remain open.

Existing editors still need policy/capability and full-caption context. Three new program
probes yield two literal side edits and one refused new count source; this is not independent
human counterfactual validation. Rebuild contexts, refs, plans, exports, caches and local
coordinates after upgrading. Use caption/raw_local_text; source-text export remains in §41.
The original deployment and formal downstream exports are unchanged. No new reserve release;
186+186 remain eligible.

[Handoff](context/EXPRESSION_SCOPE_HANDOFF.md), [review](context/EXPRESSION_SCOPE_REVIEW.md), [status](context/EXPRESSION_SCOPE_STATUS.md).

## 58. Complete body complements and state ownership

STATE-SCOPE-01.v1 (2026-10-26), working parent44595a8, runtime parent6acb97d, tag state-scope-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person walks with the right leg elevated on a box and arms extended forward.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
walk = ctx.grounded_events[0]
assert walk.event["slots"] == {"manner_state": [
    {"value": "elevated", "body_parts": ["right_leg"], "relation": "on", "reference": "box"},
    {"value": "extended", "body_parts": ["left_arm", "right_arm"]}]}
path = "/slots/manner_state/0/body_parts/0"
assert walk.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    r = rewrite_slot(ctx, walk.event_ref, path, "left_leg", policy="compact_side_v2", scope=scope)
    assert r.status != "success" and not r.replacements

dynamic = parse("A person walks with his left arm being extended forward.")
assert [g.event["verb"] for g in dynamic.grounded_events] == ["walk", "extend"]
assert "body_parts" not in dynamic.grounded_events[0].event["slots"]
extend = dynamic.grounded_events[1]
assert extend.event["slots"] == {"body_parts": ["left_arm"], "direction": "forward"}
assert "being extended" in extend.raw_local_text
assert extend.slot_provenance["/slots/body_parts/0"]["capability"] == "blocked"

text = "A person waves with her left hand."
wave = parse(text)
r = rewrite_slot(wave, wave.grounded_events[0].event_ref, "/slots/body_parts/0",
                 "right_hand", policy="compact_side_v1")
assert r.status == "success" and r.rewritten_caption == text.replace("left", "right")
assert len(r.replacements) == 1
```

The shared reader proves a complete anatomical head and complement before retiring static
modifier candidates and assigning their owner. With-body, direct maintenance and coordinated
configurations share bounded relation/reference closure. Earlier false elevate/clasp cores
can no longer steal the following arms/feet. Explicit being processes retain their action
and body; that body is not also assigned to walk. Finite folds/extends and while/then actions
remain dynamic. Unknown tails, negation and external agents receive no new static permit.

Prenominal modifiers require a complete anatomical head. Gloved hands protects the adjective
without inventing a posture; hand movements is not an anatomical head. Existing configuration
normalization and source_state/result_state/manner_state are reused. No public field, graph,
action-name/lexical/posture knowledge, body prior or edit policy is added. Static forward stays
in raw_local_text rather than becoming walk.direction; no nested direction field is introduced.

New static body components and role_bound_configuration_process sources remain capability=blocked
in caption and event_local scopes. Plural arms can yield two derived side components; that is
not literal left/right evidence. Older sources keep their original policies and permissions.

46 scoped controls pass; all five changed texts in the1218-text fixed pool have local human
reviews. Legacy/macro outputs are unchanged. There are3051 tests:3040 passed,11 retained expected
failures.51 judgments are saved. Side requests change1204→1202 through10 added and12 retired
refused requests; exact inventory proofs preserve all159 local and62 caption successful edits.
Manner133/44 and speed57/25 remain; older LR582, forward/backward2172 and default E15941 are
protected. These are exposed development checks, not corpus semantic accuracy or final HVP.

Original goal denominators remain:77/93 main,21/22 counter,1/7 post-output,2/2 binding. Some
states inside an unrecognized stretch activity are still unresolved; attached objects, rolling
ball modifiers, maintained activity identities and lexical families follow in B/C. The previous14
deferred texts retain their outputs and goals. No fresh reserve release;186+186 remain eligible.

Rebuild contexts, refs, plans, exports, caches and local coordinates after upgrading. Use
caption/raw_local_text for source wording; source-text export remains in §41. The original
deployed library and formal downstream exports are unchanged. Rollback parent44595a8 while
retaining human review, exposure and failure history.

[Handoff](context/STATE_SCOPE_HANDOFF.md), [review](context/STATE_SCOPE_REVIEW.md), [status](context/STATE_SCOPE_STATUS.md).

## 59. Complete object phrases and modifier ownership

OBJECT-SCOPE-01.v1 (2026-10-26), working parent241a8d9, runtime parent7aff8c6, tag object-scope-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person holds a slow rolling ball.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["hold"]
assert ctx.grounded_events[0].event["slots"] == {}
assert ctx.grounded_events[0].raw_local_text == "holds a slow rolling ball"

ctx = parse("A person holds a rope attached to a brown horse.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["hold"]
assert ctx.grounded_events[0].event["slots"] == {}
assert "attached to a brown horse" in ctx.grounded_events[0].raw_local_text
ctx = parse("A person walks forward with a resistance band looped around his feet.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
assert ctx.grounded_events[0].event["slots"] == {"direction": "forward"}
assert [g.event["verb"] for g in parse("A person carries a bucket filled with green leaves.").grounded_events] == ["carry"]
assert [g.event["verb"] for g in parse("A person attaches a rope to a hook.").grounded_events] == ["attach"]

text = "A person waves with her left hand."
ctx = parse(text)
edit = rewrite_slot(ctx, ctx.grounded_events[0].event_ref, "/slots/body_parts/0",
                    "right_hand", policy="compact_side_v1")
assert edit.status == "success" and edit.rewritten_caption == text.replace("left", "right")
assert len(edit.replacements) == 1
```

Determiner, descriptive prefix, head and closure jointly establish a bounded object phrase;
a participle need not immediately follow the determiner. Its internal slowly/clockwise and
relation/body references stay owned by that phrase. Reduced attached/looped/opened/filled
relations do not become person actions or donate targets/body states to hold/walk. Real finite
predicates, while/and/then clauses, explicit being processes and existing action NPs retain
their paths. Unknown tails, external agents and ambiguous actor roles receive no new license.

The existing NP receipt and blocked mask are reused. No public field, object graph,14th slot,
action-name/posture/lexical-form JSON, body prior or edit policy is added. Existing colors are
shared as a lexical class with identical non-predicate membership. Raw wording remains in
caption/raw_local_text, including object properties not represented by a business slot.
Syntax alone does not prove an unknown maintained activity is an artifact: standing split
and paddling stroke remain for the activity-identity stage, including their residual errors.

49 scoped controls pass; two uncertain actor cases remain deferred. Four real fixed-pool
changes are locally reviewed.3101 tests:3090 passed and11 retained expected failures. Two
historical technical scope premises keep their original annotations/reader and have separate
current production checks; no semantic gold is silently relabelled.52 judgments in7 batches
are saved, including one post-acceptance backlog review checked by a supplemental Run.

Caption side1202/62 per profile, local1202/159, manner133/44, speed57/25 and default E15941
remain. New extraction does not authorize editing: check policy/profile/capability as before.
Three program probes keep one old literal side success and refuse two direction requests;
this is not independent human counterfactual validation. Original developer goals now84/93,
22/22,1/7 and2/2 in separate denominators; other maintained activity and lexical goals remain.
Of14 old backlog texts,12 retain their output and two improved local scopes are verified.

Rebuild contexts, refs, plans, exports, caches and local coordinates on upgrade. Source-text
export stays in §41. No deployment/formal re-export or new reserve release;186+186 remain.
Rollback241a8d9 while preserving review, exposure and failure history. Next is maintained
activity identity and reviewed concrete action-noun/activity families, followed by a fresh
independent validation after freezing those changes.

[Handoff](context/OBJECT_SCOPE_HANDOFF.md), [review](context/OBJECT_SCOPE_REVIEW.md), [status](context/OBJECT_SCOPE_STATUS.md).

## 60. Maintained named activities and posture modifiers

MAINTAINED-ACTIVITY-01.v1 (2026-10-26), parent a54db37, tag maintained-activity-01-v1.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

text = "A person holds a kneeling stretch with the right arm extended forward."
ctx = parse_motion_text_events_traced(
    text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v2", generic_body_motion="modifier",
)
assert [g.event["verb"] for g in ctx.grounded_events] == ["stretch"]
g = ctx.grounded_events[0]
assert g.event["slots"] == {"manner_state": [
    {"value": "kneeling"},
    {"value": "extended", "body_parts": ["right_arm"]},
]}
assert g.raw_local_text == text[len("A person "):-1]
path = "/slots/manner_state/1/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    result = rewrite_slot(ctx, g.event_ref, path, "left_arm",
                          policy="compact_side_v2", scope=scope)
    assert result.status != "success" and not result.replacements
```

Optional `maintenance={core,carriers}` on an existing action-name member declares a reviewed
maintainable activity separately from its execution carriers. Complete nominal scope and
compatible carrier must hold before a light hold/keep/maintain retires. First members are
stretch, pose and balance; balance is not globally motionless. Bare position, hold a balance,
unknown names, artifact tails and unmodeled coordinated complements gain no new license.
Registered posture modifiers inside the activity NP become existing manner_state; actual
later transitions retain their cores. No new public graph, slot, body prior or edit policy.

67 scoped controls pass;3182 tests include3171 passed and11 retained expected failures. Five
fixed-pool changes are locally reviewed.70 judgments/10 batches are saved with original and
superseded premises. Rebuild contexts/refs and slot paths; a state can move from index0 to1.
New located sources remain blocked for editing. Old successful side/manner/speed/direction
patches are preserved. These checks are not independent human counterfactual validation.

Concrete action names/activity families, lexical risk and fresh independent validation remain
next. No deployment, formal re-export, model/metric/HVP changes or new reserve release.
[Handoff](context/MAINTAINED_ACTIVITY_HANDOFF.md), [status](context/MAINTAINED_ACTIVITY_STATUS.md).

## 61. Complete action names, types and nominal modifiers

NAMED-ACTIVITY-01.v1 (2026-10-26), working parent db335f3, runtime parent7a3f261,
tag named-activity-01-v1. Explicitly select slot_lean_v2; default legacy_v1 stays unchanged.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person executes a high spinning kick with the right leg.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["kick"]
assert ctx.grounded_events[0].event["slots"] == {
    "body_parts": ["right_leg"], "manner": ["high", "spinning"]}

ctx = parse("A person holds a standing split.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["maintain_pose"]
assert ctx.grounded_events[0].event["slots"] == {"manner": ["standing-split"]}
assert [g.event["verb"] for g in parse(
    "A person holds a spinning kick illustration.").grounded_events] == ["hold"]

ctx = parse("A person performs a slow pirouette.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "pirouette" and g.event["slots"] == {"manner": ["slow"]}
assert g.slot_provenance["/slots/manner/0"]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    result = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quick",
                          policy="manner_literal_v1", scope=scope)
    assert result.status != "success" and not result.replacements
```

The existing action registry now compiles complete named realizations before shorter generic
heads consume their words. A realization carries its core and declared type together. Typed
breaststroke/spinning kicks retain kick; reverse lunge retains lunge. Their action_type projects
into the existing manner list in v2. No style field is reintroduced. Lexicalized bird_dog,
elephant_walk and pirouette retain dedicated cores; step-up and sit-to-stand use step_up and
sit_to_stand. Paddle/paddling stroke uses paddle; held standing split/downward dog uses existing
maintain_pose plus type. These choices are reviewed static knowledge, not an unrestricted
noun-to-action classifier. Register names/forms/carriers in action_names_v1.json and rerun scope,
entity, finite-form and editing controls; do not copy new JSON alone to an older compiler.

An already certified NP shares type, quality and external direction-prefix ownership. A slow
pirouette and a slow walk share this path; internal reverse/downward/standing name words do not
automatically become root direction or independent cores. A separate artifact head after a
known multiword name protects illustration/poster/card phrases. Execute reuses the perform
action-carrier class. Demonstrate can only reconcile an already selected matching core inside
a complete name; it never independently licenses a new action or resolves actor factuality.
Four reviewed lexical bases assemble/fire/carve/glide repair their forms without a generic
suffix or added body prior. Existing maintenance/posture semantics and 13-slot Event remain.

81 scoped controls pass;3273 tests include3262 passed and11 retained expected failures. Seven
layouts each cover1218 texts: legacy/macro have0 changes; role/lean_v1/separate_v1 each20 and
unified/separate_v2 each21, all within the21 locally reviewed changes. Original C2 goals75/75,
11/11 and2/2 are separate development denominators; two actor readings remain deferred. These
are not corpus semantic accuracy, independent reserve validation or final HVP. Original developer
results are93/93,22/22,3/7 and2/2; four post-output goals remain open.

Extraction and editing permissions remain separate. Newly located nominal qualities/directions
and shared name types gain no automatic editing license. Existing caption-side1202/62 per
profile, local1202/159, manner133/44, speed57/25, LR582/281 and forward/back2172/638 are
preserved, including successful text patches. Consult provenance/capability and the explicit
policy; a newly extracted value is not a guarantee that replacement is safe. Programmatic
reparse agreement still does not prove natural-language or motion truth.

Rebuild contexts, event refs, plans, exports, caches and paths after upgrading. For example,
shoot a layup now has the complete trigger-expression range even when verb/slots are unchanged.
Keep source wording in caption/raw_local_text. Old separated profiles still attach slow from
slow clock to walk in a frozen counterexample; recommended v2 does not. Complex actor readings,
carving turns composition, on a stand, rest/yoga blocks and earlier scoped backlog remain.
No original deployment/formal export, models, metrics or HVP change. No fresh reserve release;
186+186 remain eligible. Rollback db335f3 (runtime7a3f261), retaining reviews/exposure/failure
history. Next is a fresh independent validation of the frozen runtime, followed by bounded
prioritization of its residuals.

[Handoff](context/NAMED_ACTIVITY_HANDOFF.md), [review](context/NAMED_ACTIVITY_REVIEW.md),
[status](context/NAMED_ACTIVITY_STATUS.md).

Four LR receipts changed their internal source_ref ordinal after extracting large; identical
literal evidence, owner, coordinates and text patches are proved in the final gate. Rebuild
contexts; source_ref is not a cross-version identifier. Final delivery uses delivery_v2/final_gate_v2.

## 62. ACTION-NP-01.v1: complete known activity NPs and edit eligibility

Registered names, aliases, light carriers, reviewed lexical forms and the common quality class
now share bounded NP recognition. Examples include assisted pull-ups, slow neck stretch and
fluid signing motions. Syntactic anatomy scope, action identity and body-role authorization
remain separate. APIs, 13 business slots and both generic_body_motion branches are unchanged;
no new runtime vocabulary, WordNet dependency or edit permission is added. Nominal quality
sources remain blocked for editing. expression_span may cover the complete NP; core_anchor
retains its existing anchoring convention. Missing body_parts or an empty parts_hint means
uncertified body information, never inactivity or independence of unmentioned limbs. Mentioning
one moving hand does not imply the other is still. Candidate provenance is not caption edit permission.

More complete extraction can conservatively withdraw a former caption edit. In this example,
newly recognized deadlift has no certified body scope: single leg does not prove independence
from the hand. Rejection is not proof of natural-language uneditability. An event_local result
is a local artifact, never a validated caption. Only the requested word changes; other limb
states are not swapped.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")

def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person performs a slow neck stretch.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "stretch"
assert g.event["slots"] == {"manner": ["slow"]}
assert g.raw_local_text == "performs a slow neck stretch"
assert g.slot_provenance["/slots/manner/0"]["capability"] == "blocked"

text = ("the man performs a single leg deadlift, balancing on his left leg "
        "while holding a dumbbell in his right hand.")
ctx = parse(text)
assert [g.event["verb"] for g in ctx.grounded_events] == ["deadlift", "balance", "hold"]
g = ctx.grounded_events[-1]
result = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                      policy="compact_side_v2")
assert (result.status, result.reason_code) == (
    "ambiguous_grounding", "unverified_cross_event_body_scope")
assert not result.replacements and result.rewritten_caption is None
local = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                     policy="compact_side_v2", scope="event_local")
assert local.status == "success" and local.rewritten_caption is None
assert local.rewritten_local_text == "holding a dumbbell in his left hand"
```

Each compact layout retains 1,202 caption-side requests, with success changing from 62 to 61.
The one shared source withdrawal has frozen-parent and identical-target/source evidence;
all other old successful texts and patches remain. Local 1202/159, manner 133/44, speed 57/25,
direction and legacy behavior remain. Two documented old counterexamples remain unresolved:
participles before unknown heads, and higher entity tails. These development checks are not
corpus accuracy. Rebuild contexts/caches/exports; event_ref and internal source ordinals are
not cross-version identifiers. Preserve historical annotations, failed Runs and eligibility
records. See context/ACTION_NP_HANDOFF.md and context/ACTION_NP_STATUS.md for evidence and limits.

## 63. POSTURE-NP-01.v1: owned source/result posture phrases

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person moves from a kneeling position to a standing position.", **options)
assert len(ctx.grounded_events) == 1
move = ctx.grounded_events[0]
assert move.event["verb"] == "move"
assert move.event["slots"]["source_state"] == [{"value": "kneeling"}]
assert move.event["slots"]["result_state"] == [{"value": "standing"}]
assert all(p["capability"] == "blocked" for path, p in move.slot_provenance.items()
           if path.startswith(("/slots/source_state/", "/slots/result_state/")))

ctx = parse_motion_text_events_traced(
    "A person lifts it up to a standing position.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["lift"]
assert "result_state" not in ctx.grounded_events[0].event["slots"]

ctx = parse_motion_text_events_traced(
    "A person shifts to a hands and knees stance.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["shift"]
assert ctx.grounded_events[0].event["slots"] == {}
```

The recommended slot_lean_v2 profile retains the flat 13-slot schema. Closed posture NP syntax is separated from actor control and assertion evidence. State provenance stays blocked for editing. This is a scoped extraction update, not full pose or actor coverage. See context/POSTURE_NP_HANDOFF.md and context/POSTURE_NP_STATUS.md for exact validation status and remaining gaps.


## 64. NOMINAL-SCOPE-01.v1 — guarded nominal ownership

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person does not perform a quick controlled bicep curl.", **options)
assert not ctx.grounded_events

ctx = parse_motion_text_events_traced(
    "A person walks forward and does not perform a bicep curl with the left arm.",
    **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
assert ctx.grounded_events[0].event["slots"] == {"direction": "forward"}

ctx = parse_motion_text_events_traced(
    "A person does not perform a bicep curl but curls the left arm.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["curl"]
assert ctx.grounded_events[0].event["slots"]["body_parts"] == ["left_arm"]
```

The modern profiles preserve closed known nominal syntax even when its carrier is explicitly guarded. Inactive nominal arguments cannot migrate to a surviving action. This scope-only C1a release keeps 13 business slots and all edit permissions unchanged. C1b type/name knowledge is still pending. See context/NOMINAL_SCOPE_HANDOFF.md and context/NOMINAL_SCOPE_STATUS.md for limits and validation status.


## 65. QUALIFIER-KNOWLEDGE-01.v1 — reviewed nominal and type knowledge

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person performs barbell squats.", **options)
g = ctx.grounded_events[0]
assert len(ctx.grounded_events) == 1
assert g.event["verb"] == "squat"
assert g.event["slots"]["manner"] == ["barbell"]
p = g.slot_provenance["/slots/manner/0"]
assert (p["origin"], p["grounding_status"], p["capability"]) == ("explicit", "located", "blocked")
assert p["evidence"][0]["source_text"] == "barbell squats"

ctx = parse_motion_text_events_traced("A person takes a selfie.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["take_selfie"]

ctx = parse_motion_text_events_traced("A person performs chest compressions.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["compression"]
assert "body_parts" not in ctx.grounded_events[0].event["slots"]

ctx = parse_motion_text_events_traced("Another person performs barbell squats.", **options)
assert ctx.grounded_events[0].event["slots"]["manner"] == ["barbell"]
assert not parse_motion_text_events_traced(
    "Another person does not perform barbell squats.", **options).grounded_events
```

Reviewed action types retain their base core and project to existing manner values in slot_lean_v2. Inspect provenance semantics.kind to distinguish action_type from motion_manner. Type evidence can cover the entire named phrase and stays blocked for editing. Four nominal registrations use only compatible carriers. The 13-slot schema, body priors and edit permissions are unchanged. See context/QUALIFIER_KNOWLEDGE_HANDOFF.md and context/QUALIFIER_KNOWLEDGE_STATUS.md for limits and acceptance status.

## 66. COMMON-NOMINAL-HEAD-01.v1: shared noun-phrase head evidence

This opt-in modern-profile release shares existing NP evidence across object and
spatial readers. `curl diagram` and `tap dance studio` preserve their whole
phrase and do not emit an internal action; true nominal activities and finite
verbs remain available. A competing head predicate prevents an unproved entity
classification (`kick spin`); independent material or reviewed noun-domain evidence
can still prove artifact use (`foam stretch board`, `kick drum`). Reviewed rock noun senses require their grammatical
domain. No new public slots, body priors or edit permissions are introduced.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person carries a quick curl diagram and lifts the left arm.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["carry", "lift"]
assert "manner" not in ctx.grounded_events[0].event["slots"]
assert ctx.grounded_events[1].event["slots"]["body_parts"] == ["left_arm"]

ctx = parse_motion_text_events_traced("A person throws a rock with the right hand.", **options)
assert len(ctx.grounded_events) == 1
g = ctx.grounded_events[0]
assert g.event["verb"] == "throw" and g.event["slots"]["body_parts"] == ["right_hand"]
result = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                      policy="compact_side_v2")
assert result.status == "success"
assert result.rewritten_caption == "A person throws a rock with the left hand."

ctx = parse_motion_text_events_traced("the person jumped with the kick spin.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["jump", "kick", "spin"]
```

The side edit above uses the existing `compact_side_v2` writer after improved
argument binding. Continue checking each result's status; extraction or a
literal span alone does not authorize an edit. Rebuild contexts, event refs,
exports and caches with version/options/source recorded. Default legacy entry
points retain their prior profile.

See [handoff](context/COMMON_NOMINAL_HEAD_HANDOFF.md) and
[release status](context/COMMON_NOMINAL_HEAD_STATUS.md) for actual completed gates
and known limitations. Local developer goals are not whole-caption accuracy or
Human Validation. Preparation/purpose predicates, weak-carrier tap dance,
adjustments, compound-action granularity and maintained-state coordination are
still separate work. The original deployed sibling and frozen 6717271 training
outputs are unchanged.


## 67. CONCEPT-ADMISSION-01.v1: complete names and qualified scope

Modern profiles admit a complete registered action name under a compatible carrier
without first requiring a word-level candidate with that same canonical identity.
Whole-NP boundaries distinguish motion wrappers, entity heads and repetition tails.
Attributive prepared person differs from preparing to perform; a proved finite
coordinated action differs from an inherited nonfinite complement.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person demonstrates a tap dance repeatedly.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["tap_dance"]
assert "repeat_count" not in ctx.grounded_events[0].event["slots"]

ctx = parse_motion_text_events_traced(
    "The prepared person demonstrates a tap dance.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["tap_dance"]
assert not parse_motion_text_events_traced(
    "A person is preparing to demonstrate a tap dance.", **options).grounded_events

ctx = parse_motion_text_events_traced("A person demonstrates three kicks.", **options)
assert ctx.grounded_events[0].event["verb"] == "kick"
assert ctx.grounded_events[0].event["slots"]["repeat_count"] == 3
```

The flat Event and 13 slots, public entry points, body priors and edit policies
are unchanged. Nonquantified repetition does not create an exact count. New
extraction alone grants no editing permission; continue checking rewrite status
and provenance capability with the existing APIs.

Reparse captions and rebuild contexts, event refs, exports and caches when changing
versions. Complete noun names may change core anchors (paddling stroke now anchors
at stroke). Record version, options and source IDs; preserve the literal source
when reviewing cross-version matches or edit migrations.

See [handoff](context/CONCEPT_ADMISSION_HANDOFF.md) and
[release status](context/CONCEPT_ADMISSION_STATUS.md) for completed gates and limits.
Local developer goals are not corpus accuracy or Human Validation. Bare-plural
purpose arguments, tool/body licensing, ordinary preparatory verb scope, complete
posture names, adjustments and compound granularity remain separate work.
The deployed sibling and frozen 6717271 training outputs are unchanged.


## 68. PURPOSE-ARGUMENT-01.v1: complete arguments and guarded purpose

Modern profiles share complete object-NP evidence before admitting purpose verbs
and binding explicit arguments. A hand can identify an effector; a tool alone
cannot. Complete object nouns do not become extra actions or action repetition.
Existing actuality guards distinguish actual tool use from negated/intended use.

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person uses the right hand to arrange leaves.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["arrange"]
assert ctx.grounded_events[0].event["slots"]["body_parts"] == ["right_hand"]

ctx = parse_motion_text_events_traced(
    "A person uses a stick to move small blocks.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["move"]
assert "body_parts" not in ctx.grounded_events[0].event["slots"]

ctx = parse_motion_text_events_traced("A person lifts three blocks.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["lift"]
assert "repeat_count" not in ctx.grounded_events[0].event["slots"]

caption = "the man bends forward and places a yoga block on the floor with his right hand."
ctx = parse_motion_text_events_traced(caption, **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["bend", "place"]
place = ctx.grounded_events[1]
result = rewrite_slot(ctx, place.event_ref, "/slots/body_parts/0", "left_hand",
                      policy="compact_side_v2")
assert result.status == "success"
assert result.rewritten_caption == caption.replace("right hand", "left hand")
assert len(result.replacements) == 1
```

No public slots, graph, body priors or edit permissions were added. Caption and
event-local editing retain their existing policies, scope and refusal statuses.
A known lexical form does not by itself license an actual action or an edit.

Reparse and rebuild contexts, event refs, exports and caches. Core ownership can
change when ordinary nouns retire; in the example block is an object and place
owns the explicit hand. The old refused request has an exact review, not automatic
cross-version matching. No previously successful edit is silently moved.

See [handoff](context/PURPOSE_ARGUMENT_HANDOFF.md) and
[release status](context/PURPOSE_ARGUMENT_STATUS.md). Local goals and mechanical
replays are not full-caption accuracy or Human Validation. Unknown mass-purpose
verbs, complete posture names, manner prefixes and compound granularity remain.
The deployed sibling and frozen 6717271 training outputs are unchanged.
