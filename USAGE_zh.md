> 2026-11-22仓库整理：当前安装、验收和版本以README、CHANGELOG及releases/parser-20261122为准。本文按时间追加了历史增量，其中测试数、工作区/部署路径和“当前”指各节制定时的状态。核心源码固定为已验收30f1350b；后续候选未启用。

# 语义解析器接入与受控编辑

[English](USAGE.md) · PURPOSE-ARGUMENT-01.v1 · 2026-10-29

这是工作副本说明；原部署库仍为SLOT-EDIT-02.v1，没有随本次开发更新。
当前版本/源码指纹见`context/CURRENT_PARSER_VERSION.json`，验证和限制见
[本轮范围与结果](context/PURPOSE_ARGUMENT_STATUS.md)及[交接/迁移](context/PURPOSE_ARGUMENT_HANDOFF.md)。
近期变化包括表达归属（§52）、动作名数量（§53）、语义族动作名（§54）、动作名角色与载体（§55）、
完整姿态名（§56）、修饰归属与NP边界（§57）完整身体补语（§58）对象短语归属（§59）、维护型活动（§60）及完整命名表达（§61）。
新接入推荐显式`event_profile="slot_lean_v2"`、`generic_body_motion="modifier"`；
仍是13类稀疏业务槽、扁平Event。默认保持`legacy_v1`。

| 使用范围 | profile / 显式编辑policy | 当前边界 |
|---|---|---|
| 新提取/筛选伪标注 | slot_lean_v2 | manner合并style；带侧别body_parts，不保证完整语义 |
| 身体侧别组成编辑 | slot_lean_v1/v2 + compact_side_v1/v2 | 整句权限保持；v2另含有界状态/身体目标侧别 |
| 事件局部侧别 | 上述compact策略 + scope="event_local" | 只返回局部新文本/Event，同head侧别投影同步，不认证新全文 |
| 原词方式编辑 | slot_lean_v2 + manner_literal_v1 | 11条显式有向边，另有义项/核心守护（§23），不是同族互换 |
| 显式同时关系 | role_bound_v1 / slot_lean_v1/v2 | 闭合双核心线索，沿用parallel（§24），不是裸and/逗号推断 |
| 伪谓词保护 | role_bound_v1 / slot_lean_v1/v2 | 词形身份与名词/身体状态归属（§25），不是完整词性/英语解析 |
| 动作名核心/内部修饰 | role_bound_v1 / slot_lean_v1/v2 | 已审carrier/name框架（§27）；有界v2内部turn方向可编辑（§31） |
| 强姿态用途 | role_bound_v1 / slot_lean_v1/v2 | 共用闭合源/结果/维持框架（§28）；裸形式仍有界 |
| 旧side/target_side/次数 | legacy_v1 + strict_fields_v1 | 旧接口与全文守护保持 |
| 前后方向编辑 | legacy_v1 + semantic_atomic_v1 | 仅有界forward↔backward；不迁移到新profile |
| 左右方向编辑 | slot_lean_v2 + semantic_direction_lr_v1 | 整体运动字面left↔right、已归属修饰走廊（§31–32）；不是身体侧别或位置 |

新身体来源仍禁止整句改写；其中有界根body子集可event_local认证（§29），不再一概关闭。event_local侧别可显式开启（§22）；
继承传播和任意部位替换仍未开放；capability=candidate也不是许可。§2–6是旧接口说明，其中槽名/默认policy不代表
新profile；§8以后按显式profile/policy叠加能力，不应混用。更换版本须重解析、重启worker并
隔离缓存/ref；不要只替换motion_event_parser.py，需保持共用模块和配置配套。

## 1. 环境与兼容性

Python ≥3.10。核心解析与新API无强制第三方依赖；完整测试和mask工具需要PyTorch。
本版验收环境是Python 3.10.13、无NLTK的local_heuristics；其他NLP后端尚未作等价验收。
不要为新功能随意安装NLTK：后端/资源变化会改变解析与定位指纹。

从库根目录运行：

```bash
export PYTHONPATH="$PWD/modified_tree/datasets:$PWD/modified_tree/common/data_utils${PYTHONPATH:+:$PYTHONPATH}"
python tools/parser_features_demo.py
python -m unittest discover -s modified_tree/common/event_processing/tests -p 'test_*.py'
```

其他项目将上述两个目录以绝对路径放入PYTHONPATH或sys.path；保留
`modified_tree/datasets/newproj -> ../common/event_processing` 相对软链接。
多个目录含同名newproj时，确认 `newproj.data.motion_event_parser.__file__` 指向目标库。
更新后重启worker/Notebook kernel；已导入模块不会自动刷新。

旧 `parse_motion_text_events` 调用/返回结构与Event字段保留，新功能只有显式调用才启用。
兼容不等于与9月快照逐条输出相同：源姿态转为所属动作修饰、名词动作名称保护及明确exercise
核心恢复等规则已优化，并非仅对RoMo的特例。历史gold/导出/patch保留原结果，不是新版重算。
当前验收1,667项运行、1,654通过，保留13项expectedFailure（一个旧目标恢复、三个旧目标新登记）；
62项当前名词用途硬条件满足，原目标仍三项未满足，本批未消耗新独立样本。
§8–33记录之前增量，当前矩阵与§34优先；局部不代表全文正确。
历史SLOT-EDIT-02验收为178项解析/trace/editor、全流程302项及35端到端；当时8,988条
旧Event保持并不代表当前新profile逐条相同，也不是语义准确率100%的证明。

## 2. 普通解析与Event

```python
from newproj.data.motion_event_parser import parse_motion_text_events

record, events = parse_motion_text_events(
    "A person raises the right hand, then walks forward.",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None)
rows = [event.to_dict() for event in events]
```

接受普通caption或 `caption#lemma/POS ...#from_tag#to_tag`；caption-NLP忽略旧词性作为解析输入，
但保留完整记录/时间标签。RoMo只需传L1文本，无须动作数组或其他level。

Event是按原文触发位置排列的**flat序列**，没有child action树。字段包括verb、trigger_lemma、
trigger_idx、local_text、modifier_text、parts_hint、relation_to_prev、local_start/local_end、
trigger_local_start/trigger_local_end、slots。旧token索引零基且端点包含；local_text可能是归一化
token重组，不是原文的可编辑切片。以原README输出结构说明为准。

slots按证据稀疏出现，包括side、direction、manner、body_parts、effector、target_relation、
target/target_side、repeat_count/repeat_text及名称/别名元信息；并非每个事件填满所有slot。
词形/意义可能归一化（如back→backward），也有保留短语的字段。body_parts通常是hand等名称，
side另存left/right，不要假设旧Event直接输出left_hand。
parts_hint/mask是粗粒度语义部位提示；未提及/掩码0不能当作静止事实。

## 3. 原文来源追踪（按需开启）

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
saved = ctx.to_dict()  # 可JSON存档；不是修改原Event
```

包装schema为 `motion.slot_provenance.v1`：

| 字段 | 含义 |
|---|---|
| source_context | 完整原行/caption、source_id、digest、参数、NLP/源码指纹、token原文映射 |
| grounded_events[].event | 原有Event字典 |
| event_ref/context_ref | 绑定当前来源/内容/运行时的引用，修改后需重新取 |
| raw_local_text/raw_local_caption_span | 原文窗口，不同于旧local_text |
| trigger_provenance | 触发核心与表达锚点 |
| slot_provenance | `/slots/key`或`/slots/key/index`对应各个实际值 |
| field_provenance/history | parts_hint依赖和真实writer识别/聚合/赋值记录 |

每项含normalized_value、origin、grounding_status、evidence、edit_spans、depends_on、capability、
reason_code；可能多段证据、多slot共用来源、跨事件继承。无法定位就unresolved/unaligned，
推断不编造原文位置。**capability=candidate不是编辑许可**，还须检查指定新值和依赖。
所有新增字符坐标都是Python Unicode字符、左闭右开 `[start,end)`，不是UTF-8字节/token索引。
caption_span相对完整caption，local_span相对raw_local_text；超出窗口可为null。

## 4. 修改选中Event的slot

```python
from newproj.data.slot_rewrite import rewrite_slot, rewrite_slot_text

result = rewrite_slot(ctx, event.event_ref, "/slots/side", "right")
if result.status == "success":
    assert result.rewritten_caption == "The woman waves her RIGHT hand."
    new_ctx = result.updated_context
    new_event = result.updated_event
    # 本地窗口适配接口（仍必须提供完整ctx）
    local = rewrite_slot_text(event.raw_local_text, event, "/slots/side", "right", context=ctx)
```

当前仅授权：显式单一left/right+配对部位的side、target_side，以及明确time(s)表达的
repeat_count（新值int 1–10，bool不算int）。保留大小写/原有数字风格并处理time/times。
direction/manner/body_parts/target/verb及任意列表改写暂不开放；child路径不支持。
“三倍快/高”等倍率比较尚未可靠处理；不要向编辑器提交这类次数请求，已知误放行未宣称修复。

参数实际要求caption-NLP、open_vocab=True、allowed_verbs=None；不同指纹/profile会拒绝。
ctx可传对象或 `.to_dict()` 字典；输入不修改。仅传lemma local_text或旧Event不足以保护其他事件。

## 5. 按身体部位修改显式动作/状态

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

右手改为wave只替换右手显式谓语，左手wave保留；不交换左右状态，不用左手wave.side替换
冒充右手动作编辑。没提到目标部位就拒绝，不插入动作。
支持left/right × hand/arm/foot/leg八个单数选择器，wave/move/shake/rotate/swing五类动作及
明确静止still/motionless/stationary；wave限手/臂。仅覆盖已实现的明确主语/直接宾语谓语框架。
复杂修饰、未绑定补语、多个部位共用谓语和不明确否定/条件等可能拒绝。

`body_assertions(ctx)` 的 `motion.body_assertions.v1` 旁路视图保存assertions与mentions；每条含
assertion_ref、body_part、actor_ref、kind/value、frame、assertion_status、body/verb/predicate等
原文span和literal。部分明确状态原来没有Event，event_ref可为null，不改变旧Event schema。
同部位有多条断言时用 `assertion_ref=...` 指定，不能凭部位名称猜人物/时间。
`get_body_state(..., assertion_ref=...)` 可按选中证据查询；不限定范围而出现多个断言时返回unknown。
未知只说明该查询没有充分证据，不证明其他动词/句法没有描述动作。

新结果schema `motion.body_action_rewrite.v1` 增加body_part、updated_body_state和assertion_map；
新状态限定所选断言，不把同名部位全部判为运动。谓语替换可合理改变目标核心/部位提示；
原先省略的状态改动作时可增加目标Event，并依明确连接词记录必要的首事件关系变化。
不声明身体动作编辑始终保留目标verb/Event数量；未指定事件与断言受到保护。

## 6. 结果、日志与安全边界

成功返回rewritten_caption/rewritten_text、updated_event、updated_context、replacements、event_map、
diagnostics/log；可 `result.to_dict()` 存档。连续编辑只能用新context和新引用。
输入原行有#标签时只输出新caption，**不能沿用旧lemma/POS标签假装已更新**。
建议将原文、请求、结果和日志写入新文件；不要覆盖源数据。

| status | 调用方处理 |
|---|---|
| success | 使用新文本；仍需独立语义审查 |
| no_change | 未执行新修改，不一定返回新context |
| no_editable_span | 无独立可编辑来源/目标未知，不用自由改写兜底 |
| ambiguous_grounding | 绑定或作用域不明，交人工或跳过 |
| overlapping_slot_dependencies | 来源、其他部位/事件或静止约束冲突 |
| rewrite_validation_failed | 草案重解析未通过保护检查，不发布草案 |
| invalid_source_context | 旧/被改动context、runtime或引用不匹配，重新trace |
| unsupported_replacement/unsupported_binding | 路径、新值、renderer/profile或child不支持 |

失败的新文本/context为空；日志中的proposed_text仅为诊断草案。日志保留原文、fingerprint、
before/after digest、请求、补丁位置、检查与映射，含真实文本时遵守数据权限，不自动上传。

自动检查原文重放、精确span补丁、完整重解析、目标值及其他Event/slot/parts不变量；
slot编辑要求核心/数量/关系不变，身体编辑允许上述明确记录的目标变化。
人物共指、条件/否定和时间仍是有界启发式；**解析一致不等于自然语言语义一定正确**。
当前不使用LLM/自由模板兜底，也没有正式人工审查协议。
真实新身体编辑覆盖窄：常规25请求/2授权/1成功；机制结构组256/15/13。两组可能重叠，
不能合并成随机准确率，不能只报高条件成功率。

## 7. 更新与回滚

`DEPLOYED_VERSION.json`记录来源Git版本、文件SHA和备份位置；部署证据另保存在工作副本。
原目录历史标注/导出/head_originals/September patch保持原样，开发判断库继续在工作副本累计。
不要在运行中部分替换模块；停止/重启使用此库的进程。恢复时先在独立目录从备份验证，
恢复批准的运行代码/文档，不删除后续人工判断、曝光记录或源数据。

## 8. 工作副本：共同语义解释视图

新入口一次解析返回原Event和旁路slot_metadata，不改变旧to_dict结构：

```python
from newproj.data.semantic_contract import parse_motion_text_events_semantic, semantic_contract

view = parse_motion_text_events_semantic(
    "The man slowly walks forward.", open_vocab=True, use_caption_nlp=True,
    allowed_verbs=None, include_trace=True)
e = view["events"][0]
assert e["slot_metadata"]["/slots/direction"]["attribute_refs"] == e["slot_metadata"]["/slots/manner/1"]["attribute_refs"]
ctx = view["traced_context"]  # 交现有editor，不必再trace一次
```

schema `motion.semantic_contract.v1` 的events含原event、slot_metadata、binding、anchor；
attributes含语义类型/归一化值/原文span/literal/识别claim/字段投影；fields/edges记录字段、
列表容器、属性投影、派生、继承与共享文本。已有context可直接调用semantic_contract(ctx)。
slot_metadata提供semantic_kind、attribute_refs、origin、grounding_status、source_scope、
source_spans、depends_on、unresolved和candidate/blocked信号，后者依然不是编辑许可。

方向样式manner与direction同属性只在有明确注册规则、类型/角色/值/来源一致时合并；
slowly独立，pick up内的up是action_core_component，未知左右是unresolved_lateral。
这只是实际writer记录的部分解释，不证明所有身体角色绑定正确，legacy side输出尚未改。
人物和真实/模拟/提及作用域仍unmodeled，图完整性始终false；端点存在不代表依赖语义可靠。
锚点不保证跨版本身份。direction改写、继承传播仍未开放，原严格editor行为不变。

本阶段198核心/契约测试＋60底座＋64工具＝322通过，12局部契约与35旧编辑对照通过；
1,218输出/评分字节相同，E1 5,941项匹配/状态/成功文本零变化。未重算运动学有效性。
未部署到原库；完整范围和下一阶段见context/SEMANTIC_CONTRACT_STATUS.md。

## 9. 工作副本：显式同属性方向事务

默认strict_fields_v1不变。显式启用semantic_atomic_v1，支持canonical forward↔backward
及原文forward/backward/forwards/backwards的动作后直接副词框架；同源manner项一起更新。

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

# 简便入口使用同一个计划/执行器，不是另一条放行路径
same = rewrite_slot(ctx, ref, "/slots/direction", "backward", policy="semantic_atomic_v1")
```

§8 include_trace=True返回的traced_context也可直接使用。计划schema为motion.semantic_edit_plan.v1，
含精确patch、许可字段、所有Event预期、源码/来源摘要与plan_digest。ready不是改写成功；
执行时从当前来源重新生成并比较计划，不能通过改dict/重算摘要扩大许可。
结果沿用motion.slot_rewrite.v1，日志保存冻结计划，只有success才使用新文本/context。
所有未列字段、其他事件、parts、核心/关系与未编辑字词保持；只改变一个自然语言词，
保留大小写和-s形式。图/人物/完整自然语言语义仍未证明，success不是语义真值。

名词标签、伴随身体姿态、目标补语、比较、否定/条件/引语、多方向/多次来源、未确认横向
角色、跨事件依赖、back字面、up/down/旋转、body_parts及传播暂不支持。合法句式也可能因
覆盖限制拒绝。旧context应重新trace，后续编辑用新ref；原始#行/旧标签只保留日志。

本批344测试通过，26有效范围用例（含明确记录的人工范围修订）、35旧编辑、8真实局部
复核回放通过；1,218旧输出/评分字节一致、E1 side5,941零变化。
方向全请求成功44/253和594/1,919；这不是全量方向候选或语义准确率，不只报授权后的100%。
原库未更新；详见context/SEMANTIC_TRANSACTION_STATUS.md。

## 10. 旧谓词角色／单元视图（仅兼容保留）

该实验结构不再是目标表达，仅保留兼容；不继续让消费方依赖owner链。§11以普通Event
开始替代它，但直接状态slot迁移尚未完成。

新层在contextual pruning前保留表达，登记实际源姿态、名词属性和承载结构决定，再投影
为独立单元或附属信息。默认解析、MotionEvent字典、编辑策略保持不变。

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

该入口固定open_vocab=True、use_caption_nlp=True、allowed_verbs=None，另接受
source_id/file_id/line_idx。输出motion.predicate_units.v1包含：

- predicate_structure（motion.predicate_structure.v1）：每个表达的semantic_kind、
  semantic_family、specificity、alternatives、discourse_role、owner_predicate_ref、
  attachment_status、rule_id、原文source_text/expression_span、arguments及旧事件输出情况。
- units：独立动作、转换、状态或未决根单元，含attached_predicate_refs和legacy_event_ref。
  action_unit_refs/state_unit_refs/unresolved_unit_refs分别索引这些根单元。
- legacy_contract：旧Event值及既有slot元数据，不重新绑定新单元的槽位。
- unresolved_attachment_refs、coverage：明确未决及覆盖边界；可选traced_context。

字符span使用Unicode码点半开区间。主体／动作定语、源姿态、有界turn-to-face目标朝向
保留表达及owner引用，不额外制造独立时间事件；唯一站立／持物状态仍保留。
实际static_configuration证据优先于extend/straighten词面。move可同时有部位与方向；
go/come/exercise不强推具体动作。object_candidate不是已经验证的实体类型。

底层traced接口include_predicates=True要求上述完整caption profile；过滤动词、关闭开放
词汇、使用外部标签的profile明确拒绝。§8语义接口启用该选项时也返回predicate_structure。
默认context不增加inventory或选项。

这是有界解释，不是断言真值或完整人物／时间图。模态、关系从句、新主语、标点间隔可使
owner未决；一般起始／结果／伴随状态挂接、命名技能、命名姿态类型尚未完整覆盖。
没有进入action_unit_refs不等于动作不存在：可能保留在属性、状态或未决表达中，不能据此
构造穷尽负标签。静态配置也不证明其他未提部位静止。

units不能直接替换planner用的Event：新单元slot／时间关系绑定尚未完成，旧slot_projection
只是引用，不是新认证角色。view和unit_ref不是editor输入或许可；编辑时用traced_context及
其中新的legacy event_ref，仍经过原有guard，不扩大权限。ref不能跨profile／版本复用。
源码指纹已变化，旧序列化context须重新trace。

验收396测试、32构造局部预期、22既有诊断探针；1,218旧输出／评分字节一致，35旧编辑和
26方向事务实例保持，E1 side5,941状态／文本零变化。无新盲测准确率、下游修改或部署。

## 11. 宏观姿态核心与可扩展类别集合

显式传入event_profile="macro_core_v1"，同时open_vocab=True、use_caption_nlp=True、
allowed_verbs=None。默认仍legacy_v1；返回仍为(record, List[MotionEvent])，字典字段不变，
不需要使用方读取附属谓词图。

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

统一集合：modified_tree/common/event_processing/configs/posture_concepts_v1.json。
初始六类stand、kneel、sit、lie、crouch、squat，每个成员登记static_core、held_forms、
entry_particles（进入粒子→转换核心）。共同框架判断明确维持/转换，词表本身不是答案；
普通名词、练习、源修饰或未消歧表达不强制归静态。维持标签为相应*_still，明确进入标签
包括stand_up与相应*_down。

以后新增同类词：登记成员＋同框架正反例＋审查变化＋版本记录，无须新增判断函数。
两条模拟lean登记已验证这一扩展路径；默认集合不含lean。不是运行时无审查自动加词。

*_still表示维持该姿态，不表示所有关节或未提部位都不动；parts_hint仍只是粗部位提示。
裸stand/kneel及含混进行式保留泛义，不能只凭粒子判转换，例如is lying down不强判lie_down。
多义、人物、断言作用域及准确时间未完整处理，不能据此构造穷尽负标签。

traced/semantic入口接受同一profile，source options与运行指纹包含类别文件摘要。
原文/字符坐标保留，不把新核心标签写入原句；不允许与include_predicates联用，也不支持
过滤/闭词表/外部标签profile。旧生成器/Judge词表不会自动升级，运行版变化后旧context须重trace。

新profile的slot/body/semantic编辑暂时明确拒绝unsupported_macro_edit_profile，不扩大编辑许可。
旧legacy profile编辑继续原guard。源/结束/方式状态slot及静态身体配置重构属于下一阶段，
**本首批尚未实施**；冻结边界见context/MACRO_CORE_CONTRACT.md。

## 12. 归属绑定的普通Event与直接状态slot

完整caption profile显式传入event_profile="role_bound_v1"；普通Event增加可选slot，不需要
附属谓词图。默认legacy_v1及旧macro_core_v1兼容保持；旧默认方向/部位提取缺陷不会悄悄
改掉，消费方须显式选择新profile才能使用新行为。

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

source_state/result_state/manner_state均为扁平记录列表，value外可有body_parts、side、
relation/reference、qualifier或degree。rise from kneeling是源状态，turn to face left是
结果状态，hand down/on hip是伴随配置；明确keeping部位配置可为普通maintain_pose静态
核心，hold原实意保留。姿态登记集合的动静核心保持，新profile以stationary明确静态证据
补充维持框架；裸姿态含混时不强制静态。

direction是核心运动方向，不再把in front of位置、back to starting position回返、
side to side往复、front kick类型或伴随手部状态混进去。path_relation使用return/oscillating；
空间槽在target_relation/target外增加target_role=goal/contact/location/reference。
body_parts/side仅是核心绑定论元，不汇总全部身体提及；目标target_side和状态side各自保留。
manner仍为词值列表。

实际来源/核心组成先追溯再投影，分离小品词不吞中间对象、数量或类型。字符span基于保留
原文，不是规范化event.local_text；状态父记录定位不代表每个leaf可以独立编辑。
不推断未提另一只手静止；parts_hint不是关节运动真值。

新profile编辑全部明确拒绝unsupported_macro_edit_profile；旧legacy编辑仍原守护，不增加
renderer/编辑许可/自由重写兜底。运行版变化须重新trace，event_ref不能跨版本/profile使用；
新profile不能联用predicate inventory。

覆盖有界：当前只投影一个空间关系，裸姿态、一般源/结果状态、复杂NP归属、人物/断言/
注视及对象/动作名多义未全面完成；槽缺失不能当负事实。v1首批验收507测试、36局部控制、原37跨槽
条件通过；1218默认输出/评分与5941旧E1 side结果保持。v3的5条独立检查暴露缺口，
最终v4对它们只能称已见回放，不是新盲测准确率。契约/失败/修订/迁移边界见
context/ROLE_BOUND_CONTRACT.md及ROLE_BOUND_STATUS.md；本批不包含部署。

ROLE-BOUND-01.v2在同一profile中补充执行论元＋配置的混合并列归属：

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

这是最近配置中心词的有界主读法，不是所有共享修饰歧义已经消解的证明。同类部位并列或
执行证据不足时，前项可在traced history中保留未决，不编造另一部位状态。真实move、
明确both hands和核心真实方向继续保留。knees in a living room这类场景PP不能仅因
邻接部位词就归配置；混合并列中的空间型配置需要身体局部参照证据，外部参照覆盖仍有界。

验收538测试、53构造控制＋9复用诊断；1218默认输出/评分及5941旧E1 side保持。
初版候选的真实颠球回归原样保留且未接受，最终v2对旧v1的固定1218新profile池零Event值
变化。这是兼容证据，不是语料准确率或新盲验；见context/MIXED_BODY_ROLE_FIX_STATUS.md。
只改role_bound_v1，默认legacy解析及原部署库不切换，编辑仍未开放。

ROLE-LIFECYCLE-01.v1在同一profile中增加最终核心归属复核。删除一个候选不意味着可以把它的
修饰交给相邻Event；只有实际识别器明确将泛核心替换为具体motion、且范围证据通过时，
才保留相应配置，不把新核心的承载短语吞进配置来源：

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

内部部位/侧别事实保留实际身体中心词，不增加公共图或槽。本轮生命周期首批尚未解决左手＋
右腿等混合执行部位的scalar投影、一般身体词归属或任意核心替代。新profile编辑仍关闭，
运行指纹变化后旧traced context须重解析。验收557测试、61构造控制及2来源边界控制；默认
固定回放及旧编辑保持。这是局部回归证据，不是未见语义准确率。见context/ROLE_LIFECYCLE_STATUS.md；
本批不包含部署。

BODY-PROJECTION-01.v1在同一opt-in profile中实现逐部位投影有界首批：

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

不同部位的混合左右不压成side=both；确认绑定不能共同概括时省略单值side/effector，
body_parts仍为列表。parts_hint逐绑定映射，lower无法表达左右腿；未知侧别手可以有双侧
候选hint，但不据此断言side=both或双手运动。不推断对侧部位静止。raise先验表没有改变；
裸raise可保留core_prior粗提示，但先验不提供字面身体槽或继承根。

可选traced body_head_index/head_index/region_index是原caption token索引，不是字符偏移。
parts来源可有prior_core/prior_parts/core_support_parts及逐绑定region/source_event_index。
它们说明识别/派生，不证明完整人物归属或提供编辑许可；旧traced context须重建。
明确body区域的状态记录可有body_region，top/bottom归一为upper/lower。
walks with his upper body still为伴随manner_state（body_region=upper）；
keeping his upper body still可为独立maintain_pose核心。

593测试和32新增构造控制通过，默认固定输出/评分与旧编辑保持。新profile有212记录变化，
不是212条认证改善；名词身体动作/复杂NP覆盖仍未完整，缺槽不是负事实。
本轮没有新未见准确率结论或部署，新profile编辑仍关闭。证据/限制见context/BODY_PROJECTION_STATUS.md。

## 13. 生成业务槽精简及侧别编辑（SLOT-LEAN-EDIT-02.v1，显式启用）

完整caption处理下传event_profile="slot_lean_v1"。普通Event仍为扁平结构，但这个明确
版本化profile以带侧别body_parts替换独立body_parts/side/effector业务字段；旧profile及原
部署库保持，不静默改旧值。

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

未知侧别仍为hand/leg；明确both hands统一为left_hand/right_hand，保留共享来源，不能
当成独立可编辑片段。状态内部使用同样标签，如`{"value":"forward","body_parts":["right_leg"]}`；
身体目标可为target=left_shoulder，不再另存target_side。关系/reference和不同语义角色
仍区分，不推另一侧静止。parts_hint仍是粗兼容/路由提示，不是生成事实或密集活动掩码。

解析辅助标志移到按需traced history诊断；命名T-pose由核心或style保留语义，未instrument
的style来源明确unresolved。来源新增组成词和/slots/manner_state/0/body_parts/0等叶路径，
字符位置仍对应原文Unicode坐标；继承保留依赖，不编本地literal。人物/断言尚未完整，
旧context和slot路径不能跨profile/runtime直接复用。

L1/L2及L3首批根部位侧别renderer完成。candidate是policy限定的来源预筛，不是编辑许可；
须显式选择新策略：

```python
from newproj.data.slot_rewrite import rewrite_slot

result = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_hand",
                      policy="compact_side_v1")
assert result.status == "success"
assert result.rewritten_caption == "A person raises his right hand and right leg."
assert result.updated_event.event["slots"]["body_parts"] == ["right_hand", "right_leg"]
```

仅支持/slots/body_parts/i中同part/region的明确单数left↔right；只改一个侧别token并保留
大小写和其他原文字符。补丁前冻结业务slots、规范文本、部位路由、逐head归属及全文
Event/token anchors，随后重解析核对。排序可能改变成员位置，连续编辑用log.after_slot_path、
新event_ref及context，不复用旧index。支持序列化context和带此policy的rewrite_slot_text；
原#标签只保留日志，新文本仅caption。程序一致不证明自然语言语义一定正确。

未知/both共享/多mention、成员碰撞、继承/传播、状态/target路径、跨部位，以及未确认的
断言/身体作用域继续拒绝。缺依赖不证明独立：其他核心相关部位侧别未知、路由未知或同
核心再次被提及但无独立归属，均可挡住编辑。其他地方存在对侧提及保守拒绝，不自动声称
文本一定矛盾；不改变另一部位来补偿。默认strict_fields_v1、旧legacy及其他profile不扩权。
无自由重写兜底、不部署或改模型。

导出工具支持--event-profile slot_lean_v1，schema为humanml3d.text_events.slot_lean.v1，
记录profile/runtime；使用新路径，非legacy导出拒绝--force。缓存签名支持显式profile
namespace，但运动缓存构建仍仅legacy；不能覆盖/无声复用旧缓存。

626测试、20新增结构控制和1来源类型检查通过；默认固定输出/评分、旧role-profile Event值
及5941旧side结果保持。固定开发池slot条目5091→3700是精简量，不是准确率；初5未见L1
的11局部条件通过，来源细节修正后最终只称已见回放。详情见context/SLOT_LEAN_STATUS.md。

L3首批663测试、28有界控制通过；默认/role/compact普通Event值及5941旧side结果保持。
已见固定1218池：根部位定位1138/1154（98.6%）；1046侧别请求中195来源候选，58成功，
即全部请求5.5%/候选29.7%。分母含836个共享/派生both成员与15继承值。7真实输出后局部
复核符合6条原预期；1条本可自然编辑，却因伴随核心smil未识别、路由未知而拒绝。覆盖
损失及原判断保留，不计为语义正确。无新盲测或正式Human Validation Protocol。
详见context/SLOT_LEAN_EDIT_STATUS.md。

### 13.1 方式状态部位与身体目标的侧别组成

显式policy="compact_side_v2"复用同一editor支持根部位、
/slots/manner_state/i/body_parts/j及明确身体/slots/target。旧v1仍只允许根路径，
默认仍strict_fields_v1；只替换同part的明确单数left↔right组成词：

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

状态叶只改变部位侧别及父记录相应投影，value/reference、其他记录和核心路由保持；
独立maintain_pose允许由认证同head维持配置同步路由。target只改目标侧别，执行部位/
路由保持；同head的target_role来源文本可同步，但target_role值不变。原writer现将已有
anatomical head记录到target_role receipt，editor补丁前确认这些窄重叠，不放行全部共享槽。

source/result状态部位、整个parent/状态value、未知/both/继承/共享、跨part和传播仍关闭。
其他核心的未知或新同侧宏观部位耦合可阻止编辑，即使arm/hand字面不同。on+下肢支撑
保护与旧editor共用；target前未归属PP可挡住嵌套参照，也可能遗漏合法的先instrument后goal。
这些是有界安全排除，不是完整人物/附着分类器。

701测试、28个v2运行控制通过（12个成功均只改一个token）。原18个构造语义目标符合17，
near目标缺口另存，未覆盖原判断。固定普通Event字节及1046个旧v1根请求逐条保持。
93个状态侧别请求只有3来源候选，13个目标请求均为来源候选；这106个已见固定池新请求
最终均未授权。初2个目标成功因人工发现支撑/嵌套参照未确认而收回；6条输出后局部复核
归档。无新盲测准确率或正式人工协议，见context/SLOT_LEAN_ROLE_EDIT_STATUS.md。

### 13.2 直接身体支撑与嵌套on短语归属

BODY-SUPPORT-01.v1仅改变role_bound_v1/slot_lean_v1提取；默认legacy_v1和业务slot schema
保持。确认的balance on＋身体NP使用已有body_parts，不再误作target：

```python
support = parse_motion_text_events_traced(
    "A person balances on his left leg.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
sg = support.grounded_events[0]
assert sg.event["slots"]["body_parts"] == ["left_leg"]
assert "target" not in sg.event["slots"]
assert sg.slot_provenance["/slots/body_parts/0"]["capability"] == "blocked"
```

新支撑来源role="support"，traced body_bindings可有此可选字段；不自动授权编辑或转移
论元继承，旧已验收支撑/侧别editor保持兼容。balance a ball on his left leg不是人物自身
支撑框架；look at something on his right hand的嵌套归属未决，不强填直接身体目标。
leg of a chair等同形器物名词不能证明人体。只是有界确认，不是完整人物/NP解析；
不推未提及肢体运动或静止。

旧context须重新解析，runtime/cache隔离；schema未变不代表opt-in的slot值/路径/路由不变。
并非“前有介词就拒绝”通用规则：正常源→目标、非on空间提取保持原路径。726测试、
24局部控制通过；默认1218输出/评分和5941旧side结果保持，新profile池4变化作局部复核。
新随机5条L1的14局部条件过13，drilling→dril既存归一化缺口保留，不把旧预期改成通过。
详见[BODY_SUPPORT_STATUS](context/BODY_SUPPORT_STATUS.md)；不表示已部署原库。

### 13.3 只供候选识别的核心词形

CORE-FORMS-01.v1在role_bound_v1/slot_lean_v1使用独立、有界的词形知识；默认legacy与
macro保持。认识一个词不证明它是谓词、身体论元或可编辑属性。此政策不重写共享token、
caption或local_text：back to beginning中的beginning仍须是目的地，不能变成begin。

```python
ctx = parse_motion_text_events_traced(
    "A person is drilling a board.", open_vocab=True,
    use_caption_nlp=True, allowed_verbs=None, event_profile="slot_lean_v1")
g = ctx.grounded_events[0]
assert g.event["verb"] == "drill"
assert g.event["local_text"] == "drilling a board"
assert g.event["parts_hint"] == []  # 词形身份不提供身体推断。
forms = ctx.source_context["actual_nlp"]["lexical_normalizations"]
assert any(r["surface"] == "drilling" and r["canonical_lemma"] == "drill"
           and r["token_index"] == 3 for r in forms)
```

每个词形receipt记录surface/input_lemma/canonical_lemma/token_index/candidates/status/
rule_id/basis。tokens[i].lemma及Event.trigger_lemma保留预处理证据，不保证等于Event.verb。
这是诊断词形证据，不是slot provenance或编辑许可。未知词仍走旧开放路径且不获得词形
认证；歧义/未确认注册形式不强选。真实保留的WordNet lemma与启发式fallback明确区分，
直接extract接口无法重建缺失的backend证据。

369个基形包含旧兼容知识，不是全人工认证英语词典；扩词须验证拼写、名词/定语及谓词
反例。module和JSON内容进入runtime fingerprint，旧context须重解析并隔离缓存。
holds a drill仍只有hold；明确performs a drilling exercise恢复drill，不编身体slot。
smile/drill的未知路由仍会挡部分跨事件编辑，不因词名正确就放行。

755测试/22控制通过；默认1218字节、旧E1 5941 side结果保持。5条opt-in变化仅smil→smile，
1151个compact编辑请求逐条保持。新随机5L1局部14/14；原drill失败仅已见回放恢复，不称
新盲测。两工程全绿候选因真实回归被拒绝并保留。详见
[CORE_FORMS_STATUS](context/CORE_FORMS_STATUS.md)；不是全语义准确率或原库部署。

### 13.4 已存在动作名称内部的身体短语

NOMINAL-BODY-01.v1只改role_bound_v1/slot_lean_v1：在槽和局部窗口投影前，给已检测的
具体动作名绑定其内部身体NP，不增加Event、业务slot或公共图。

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

复用逐head绑定，left hand and right leg circles不会概括成双手，也不提前把lift/raise
限定手臂。单数类别hand保留未知侧别，明确复数arms用既有左右投影；粗parts_hint不是
所有部位活动真值，不能推未提及另一肢体静止。

10个已确认动作名共用机制，并限定载体/名称组合：do/perform/repeat支持该类；make
先支持circle/gesture/nod/wave，use先支持gesture，伴随with先支持gesture/nod/wave。
uses hand taps to cut threads不能认证为手在tap，performs left hand taps则可以。
器物、更高名词中心词、提及、否定、意图和未确认主体保守不新增绑定；这不是完整
assertion/actor解析。generic movement/motion粒度没有通过加move别名强行解决。

新来源role仍为effector，rule_id=role_bound_nominal_effector；可定位不等于可编辑，
此来源保持blocked且不是新的代词继承根。通用编辑拒绝码仍可能把政策关闭合并为
no_unique_explicit_side_component，应同时查看evidence/grounding/capability，不能反推
原文没有来源。旧use-body-to-verb提取和拒绝保持；uses his left hand to wave的原自然
编辑success目标仍未实现，不重新包装成已交付能力。

788测试/31运行范围控制通过（含常用否定缩写），固定池20变化/18独立文本保持核心和anchor、局部38/38，
不称完整句子gold。默认1218和旧E1保持；旧1151编辑请求逐条不变，新2请求blocked、
成功仍59。本批无新盲测或部署。旧context须重解析并隔离runtime缓存：schema未变也
可能改变opt-in局部窗口、身体值及路由。具体反例、被拒首候选和限制见
[NOMINAL_BODY_STATUS](context/NOMINAL_BODY_STATUS.md)。

## 14. 泛称身体运动的输出策略（GENERIC-MOTION-01.v1）

仅工作副本启用，原部署和默认legacy_v1不变。role_bound_v1、slot_lean_v1支持
generic_body_motion="modifier"（这两种profile的默认值）或"separate_event"；
其他profile显式设置会拒绝，不无声忽略。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

text = "A person walks with rhythmic arm movements."
ctx = parse_motion_text_events_traced(
    text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v1", generic_body_motion="modifier",
)
# walk.slots.manner_state:
# [{"value": "moving", "body_parts": ["arm"], "qualifier": "rhythmic"}]
# arm不进入walk的根执行身体，手臂方向也不进入walk.direction。

separate = parse_motion_text_events_traced(
    text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v1", generic_body_motion="separate_event",
)
# walk + move；move.slots = {"body_parts": ["arm"], "manner": ["rhythmic"]}
# move.relation_to_prev = "parallel"，walk不再重复同一份manner_state。
```

两模式共用有界NP判断和身体归属；makes arm movements主动作及while making独立谓语
都可保留move，hand gestures等具体动作名保持原路径。短语内明确身体方向只归短语，
不归前驱运动方向。parallel不是新的时间图，也不证明两个动作的时间段完全等长。

普通parse_motion_text_events、iter_text_lines同样接受该参数。文本导出CLI支持
--generic-body-motion modifier|separate_event，须配role profile及新输出路径，manifest记录
有效策略。traced options/context_ref及重解析校验保留选择；缓存键须包含runtime/版本、
profile和有效mode，显式cache-signature参数支持隔离，但motion缓存构建仍仅legacy。
不得跨版本/模式对齐event_ref或无声复用旧context/cache。

不增公共slot/图、编辑或代词继承权限；新来源即使located也保持编辑blocked。
提及/否定/意图/外部所有者/更高NP保守，未知方式与协调并未成为完整英语作用域解析器。

844测试和46双模式运行控制通过，默认1218/旧E1保持。固定池17变化/16文本已全局部
复核，其中2条仍缺身体方式结构化；旧1153编辑请求status/reason/文本及实际patch保持，
1成功updated Event另保留rhythmic方式。不称整句全部修复/新盲测，未部署。有限motions
旧覆盖缺口、一般move→具体动作去重、in…manner空间歧义仍待处理。见
[GENERIC_MOTION_STATUS](context/GENERIC_MOTION_STATUS.md)。

## 15. 统一修饰及字面方式编辑（MANNER-EDIT-01.v1）

新工作推荐显式event_profile="slot_lean_v2"，与v1共用Parser、身体/状态布局和泛称运动策略。
业务输出13种可选字段：style并入已有manner字符串列表。front、twisting、t-pose等类型/
名称信息保留，不因此丢弃或改名核心；来源层仍保留原语义角色。manner_state、源/结果
状态和direction仍分开。旧profile（含slot_lean_v1）保持，不自动切换默认。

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

首组只开放slowly↔quickly，不是任意方式重写。要求真实writer选中的唯一字面来源、
明确谓词/断言/附着和独立性检查。程度/比较、引用词、重复/共享、成员碰撞、归属未确认
可拒绝；up and down等已确认非分句表达复用路径来源，不误作边界。其他一般manner、
类型/名称值、slow→quickly词形转换、整个状态和verb未开放。candidate只是来源预筛，
不是完整编辑许可。

修改前冻结全部Event/slot/token/身体/来源投影；重解析只允许所选manner和对应local/
modifier词改变，字符位置按字长映射。其他动作/槽保持，输入不变；失败不返回可消费的新
caption/context，不使用诊断中的proposed_text制造数据。支持序列化context、连续编辑及
带全文认证的local/caption适配器。既有compact_side_v1/v2可用于v2，侧别许可不扩大；
旧profile不自动获得新manner策略。

文本导出支持--event-profile slot_lean_v2，新schema为humanml3d.text_events.slot_lean.v2，
只写新路径。数据/缓存记录版本、runtime/profile/mode/backend，旧context重新解析；
旧normalizer/motion-cache构建仍用旧入口，不会自动迁移。本批不改模型/Evaluator/原部署。

881测试和27范围控制通过；已见固定池172个manner值中171可定位，60通过来源预筛，
60速度编辑请求23程序成功、37保守拒绝。这是覆盖/程序检查，不是语义准确率。
初2次错误owner放行、途中路径表达误拒均保留并纠正。旧1218/旧E1保持，两compact profile
各1153侧别请求状态/原因/文本保持。无新盲测或最终Human Validation Protocol。

当前可以用于分析和筛选式伪标注试验，不视为人工gold/正式评价器。大规模训练前固定
数据版本，核对任务核心/字段并独立抽检；槽缺失是unknown，不当否定标签。编辑程序
成功不证明与动作构成负例。详见[MANNER_EDIT_STATUS](context/MANNER_EDIT_STATUS.md)和
[DOWNSTREAM_READINESS](context/DOWNSTREAM_READINESS.md)。

## 16. 方式表达识别与归属（MANNER-ROLE-01.v1）

在同一显式slot_lean_v2中，普通方式从剩余词扫描升级为有界表达识别＋核心归属，
业务schema仍13类slot。词族提供语义线索，不直接决定填槽；不按任意-ly/POS兜底。
旧默认/role/lean_v1不变。仍须记录版本/runtime/profile/backend，不复用旧context/ref。

- carefully、gently、rhythmically、rapidly、smoothly等须有局部动作归属。
- with force、in a controlled manner、at a steady pace等以完整短语填manner。
- very slowly仍以slowly为中心值，完整来源是very slowly；限定信息在provenance及
  原文中保留，不能只看中心值便认为无程度限定。该来源不获原子编辑许可。
- with fluid arm movements归manner_state的身体配置及qualifier，不复制成全局方式。
- force sensor、fast car、high chair的对象属性不能凭词面提升为动作方式。

```python
ctx = parse_motion_text_events_traced(
    "A person carefully raises his right hand.",
    open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v2",
)
assert ctx.grounded_events[0].event["slots"]["manner"] == ["carefully"]
```

提取增多不扩大编辑：manner_literal_v1仍只支持符合全部守护的slowly↔quickly。
新短语、限定、多来源和其他词族不能强制替换。当前明确覆盖仍有界：slow circle、
协调质量短语和controlled伪core等会留下缺失，保留local_text/unknown，不假装不存在。

926测试、41构造控制＋1已见回归通过；固定1218中方式值172→224、不同值17→33，
不等于准确率提升。原23速度编辑成功及两profile各1153侧别行为保持。119条Event记录
变化包括28窗口归属、5其他槽变化，38真实局部判断不是119条全句gold。未部署原库。
见[MANNER_ROLE_STATUS](context/MANNER_ROLE_STATUS.md)；旧§15指标是上一接受批的历史。

## 17. 离线词汇候选与反义研究（LEXICAL-KNOWLEDGE-01.v1）

本可选工具不改变Parser、slot或编辑许可。显式读取本地SHA锁定的OEWN2025，
无运行时WordNet/NLTK、自动下载或安装。资源配置和派生产物保留
[Open English Wordnet](https://en-word.net/)署名及
[CC-BY 4.0许可](https://creativecommons.org/licenses/by/4.0/)。不附完整词典，
须显式提供本地XML gzip路径。

```bash
# 工作副本根目录；输出必须是全新的artifacts目录。
PYTHONPATH=tools python tools/build_wordnet_knowledge.py build \
  --wordnet <local-oewn2025.xml.gz> \
  --reviews tools/wordnet_lexical_reviews_20261014_v1.json \
  --output artifacts/<new-run>

PYTHONPATH=tools python tools/build_wordnet_knowledge.py query \
  --library artifacts/wordnet_knowledge_20261014_build_v1 \
  --word slowly --dimension motion_speed
```

构建只读取已接受的固定1218条已见开发caption，不扫描新的数据划分。产物分别保存
未审词汇候选、原始sense反义边、词汇用途审查、已审反义关系和暂缓记录。计数区分
原词次数、caption记录/独立文本、Event窗口、槽精确值/短语/身体质量共现。词在词典里
有副词义项，不证明本次语境就是副词或manner；词库外数量不是漏提数或召回率。

```python
from wordnet_knowledge import query_antonyms  # PYTHONPATH包含tools
relations = query_antonyms(
    "artifacts/wordnet_knowledge_20261014_build_v1", "slowly",
    dimension="motion_speed", sense_id="oewn-slowly__4.02.02..",
)
assert relations[0]["target"]["lemma"] == "quickly"
assert relations[0]["edit_authorized"] is False
```

每项保留两端sense/synset ID、定义、真实sense边、角色、维度及审查条件。查询返回
全部匹配的已审义项，不猜第一个sense；未知或未审核返回空，不证明语言中不存在
对立。同义/相似关系不自动生成反义。尤其lightly/heavily已登记的节制义关系，
不得挪用成动作力度对立。

首批154种候选、36原始sense对、10用途词义审查、6已审关系/5研究维度、4暂缓。
审查含显式资源种子，不是caption人工gold。所有关系仍需语境义项验证及独立Parser
编辑授权，不保证动作负例。manner_literal_v1仍只开放slowly↔quickly，不从本库增加
writer。词汇准入必须另做结构/归属及回归试验。960测试通过，含34新增词汇工具测试；
两次构建的7个数据产物逐字节一致。Parser/runtime/原部署保持不变。
见[WORDNET_KNOWLEDGE_STATUS](context/WORDNET_KNOWLEDGE_STATUS.md)。

## 18. 闭合方式名词短语与完整来源（MANNER-NP-01.v1）

显式slot_lean_v2在候选分配角色前、最终核心确认后共用同一个闭合短语识别器。
at a slow, controlled pace中的controlled是pace修饰，不另成control事件。
既有in ... manner/way、at ... pace/speed、with质量名词共用这一流程；本批有界增加
with high/low energy完整方式，不将high/low孤立当方向或建立全局副词规则。
仍13个业务槽，无运行时WordNet、新副词词表或编辑许可。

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

短语值仍小写token形式，raw来源保留标点与完整字符span。最终窗口裁剪不截断已拥有
的完整短语、不越过下一核心。located仍不自动可编辑：manner_literal_v1仍只开放
原有守护下的单词slowly↔quickly。energy drinks/force sensors等复合对象、真正的
controls/paces谓语以及身体专属质量均有有界反例检查。

广义rhythm/tempo试验未准入：旧对象名伪核心和未决归属可能获得错误新方式。
原四条构造目标仍暂缓；第五条保留目标是原已漏提的逗号后controls谓语。
995项运行中990通过、5项明确expectedFailure，原语义目标没有改成“应当不提取”；
不宣称995项问题全部解决，也不是语料准确率。

最终只5条已见开发记录变化，已局部复核；移除2个伪control事件、4条窗口改变，
保留核心的其他槽不变。旧默认/role/lean_v1固定输出、5941旧E1、57速度请求以及两
profile各1153侧别编辑行为保持。v2两条请求因删伪事件而序号前移；须重新解析并
确认所需事件，不跨版本复用旧序号/ref，也不保证全部JSON相同。无新部署或新盲测。
见[MANNER_NP_STATUS](context/MANNER_NP_STATUS.md)。

## 19. 离线审查后的副词准入（MANNER-VOCAB-01.v1）

显式`slot_lean_v2`新增briskly、cautiously，以原词填manner，不归一成quickly/carefully。
准入参考离线WordNet的具体词义关系，运行时仍无WordNet/NLTK；不自动扩形容词/同义簇。
共同框架读取同一副词集合，前置修饰链共同绑定核心：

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

可定位不等于可编辑。新词不获得writer权限；manner_literal_v1仍仅原守护下slowly↔quickly，
上述并列链恢复也不扩大速度编辑范围。词典反义/同义不证明语境义项或动作负例。
句内引用如`sign says "briskly"`不直接当方式；保留既有整句外包引号约定，
`“A person slowly walks forward.”`原速度编辑成功保持。此守护不负责消除所有引用伪core。

36局部控制全过；1033项运行中1028通过、5项原未实现目标仍保留。固定已见1218文本
只有1条briskly补提，核心/窗口/其他槽不变；旧默认/profile/E1与既有编辑行为保持。
没有新部署、盲测或总体召回率结论。详[MANNER_VOCAB_STATUS](context/MANNER_VOCAB_STATUS.md)。

## 20. 共用身体框架（BODY-FRAME-01.v1）

role_bound_v1与slot_lean_v1/v2共用限定词/with-using/受控粒子后身体NP。不能只靠
lemma=use判断using，也不能从raise先验猜手。其余身体配置、空间参照仍独立归属：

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
assert p["grounding_status"] == "located"
assert p["capability"] == "blocked"
r = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                 policy="compact_side_v2")
assert r.status == "no_editable_span" and r.rewritten_caption is None

g = traced("A person raises up their left leg.").grounded_events[0]
assert g.event["slots"]["body_parts"] == ["left_leg"]
g = traced("A person walks with its left hand down.").grounded_events[0]
assert "direction" not in g.event["slots"]
assert g.event["slots"]["manner_state"][0]["body_parts"] == ["left_hand"]
```

这些新增来源只认证提取，不直接认证编辑/代词继承；已认证旧来源仍按原策略可编辑。
粒子跨越至多两个且受核心/标点/已认领来源/NP闭合约束，不是任意扩大窗口。
共用helper已纳入runtime指纹，旧context/ref不可复用。无新slot/公开图、event_local
或传播开关。43控制、固定池12变化局部复核、5941旧E1回放保持；详
[BODY_FRAME_STATUS](context/BODY_FRAME_STATUS.md)。

## 21. 强姿态用途（POSTURE-FRAME-01.v1）

本批仅role_bound_v1、slot_lean_v1/v2；复用原姿态集合和source_state/result_state，
无新slot/附属谓词结构。核心静态或转换，与它在本句作核心还是修饰，分开判断但在同一
生命周期执行。示例均来自冻结控制：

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

`starts crouched down`用既有crouch_still表示给定的初始配置，不推一次crouch_down；
`starts crouching down`不据此静态化。`is squatting repeatedly`仍保留泛义squat；
`walks to sit`不因to把sit吞成终点。器物/新主体/否定/意图/引用和独立持续区间受保护。
状态原词可规范化（seated→sitting），原文来源完整保留；新状态仍不能直接改写。

旧macro/default与固定1218所有布局输出保持；4个已见真实结构代表局部修复，不能从此
推整体频率/准确率。新随机5条只通过预设局部条件，backflip漏提、purpose当目标、
exercise ball伪核心等旧残差另存，不声称5句全文全对。详
[POSTURE_FRAME_STATUS](context/POSTURE_FRAME_STATUS.md)。event_local仍为下一批，未开放。

## 22. 显式事件局部侧别编辑（EVENT-LOCAL-EDIT-01.v1）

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

默认scope="caption"保持旧整句保护；新scope只支持compact_side_v1/v2及slot_lean_v1/v2。
仍需完整原context认证，不能截local_text独立解析绕过归属。只改一处left/right，认证
同head同侧别root/state投影同步，不改变up/down或其他部位/事件。局部内部冲突、
引用/否定、未知/继承/both、新增未授权来源仍拒绝。

返回schema为motion.local_slot_rewrite.v1，使用rewritten_local_text（raw）或local_event
中的归一化local_text；不产新全文/context，不能作为可链式编辑的trace。token索引仍
对应完整caption坐标。原rewrite_slot_text(scope="local")仍是整句事务的局部视图，
不是本功能；失败没有proposed_text兜底。语义正确性、动作窗口独立性/负例有效性另验。
固定请求局部155/1163程序成功、caption59；详[EVENT_LOCAL_EDIT_STATUS](context/EVENT_LOCAL_EDIT_STATUS.md)。

## 23. 方式词准入与有向编辑

MANNER-DIRECTED-01.v1在v2共同表达/归属通路新增42个原词副词，共66个。提取与编辑许可
分开：configs/manner_edit_edges_v1.json明确登记11条有向边，不按同族互换。
slowly↔quickly原行为保持；物理运动frame后置slowly↔rapidly、fast→slowly；谨慎运动
frame后置carefully↔carelessly、cautiously↔incautiously；姿态稳定frame后置
steadily↔unsteadily。多义/程度/引用/同维冲突/未知绑定会拒绝，不自动反向扩展。

继续调用rewrite_slot(ctx, event_ref, "/slots/manner/i", new_value, policy="manner_literal_v1")，
仅caption范围。只改原文一个token，冻结并验证其他投影，log记录有向边/frame。
可运行实例、精确核心范围与统计见[MANNER_DIRECTED_STATUS](context/MANNER_DIRECTED_STATUS.md)。
配置SHA进入context指纹，更新后重解析；无运行时WordNet。情绪/力度反义、briefly时长
不开放；candidate仅来源预判。本阶段1237运行1232通过5既有expectedFailure、76控制；
旧版本限制以顶部矩阵及§22–24为准。

## 24. 闭合的显式同时关系

EXPLICIT-RELATION-01.v1在最终核心RolePlan上识别`at the same time`及`simultaneously`，
包含后置线索。只恢复有界协调双核心的relation_to_prev="parallel"，不新增slot/公开图/
弱seq枚举。支持role_bound_v1、slot_lean_v1/v2两种generic-body模式，旧default/macro不变。

引用、否定、近似限定、未闭合的same time of day、硬分句跨越和无界三连协调不新增
关系。同一对的明确同时与then/before/after冲突则保留None；裸and/逗号、静态姿态+and
不自动推并行或弱序。关系表示“当前相对前一表面事件”，不是直接复制提示词。
可运行示例见[EXPLICIT_RELATION_STATUS](context/EXPLICIT_RELATION_STATUS.md)。

三阶段已完成，交付和残差见[REMAINING_THREE_STATUS](context/REMAINING_THREE_STATUS.md)。
最终1275运行1270通过5既有expectedFailure；24局部/76方式/37关系控制及6联合检查。
5新随机L1的9个预登记局部检查通过8个；raised stand器物伪core失败保留，未调规则。
不称全文准确率或动作负例真值；原部署库没有随本轮开发更新。

## 25. 词形身份与伪谓词保护

PREDICATE-ROLE-01.v1区分“词是什么”和“在句中做什么”：确认drive/complete/angle/
alternate/outstretch等词形，保留真正谓语；颜色、during、方向副词不因后缀形似动词
就生成事件。doing alternating arm raises的alternating按名词动作归属保留修饰；
闭合with alternating limbs方式、outstretched/angled静态身体配置、描述性器物NP
分别复用manner/manner_state/target，不新增slot/附属谓词/编辑policy。

同一器物NP范围同时约束候选退役和target完整性，如raised stand/gymnastic rings。
明确紧邻复数状态身体来源可保留them指代；来源仍inherited、无本地字面span且编辑
blocked，不意味着编辑自动传播。事件序号、窗口和target值可能变化，须重解析/隔离
cache/ref，不能跨版按序号拼接。local_text仍是规范化token视图，caption/raw_local_text/
字符来源保留真实表达。新增提取内容不自动获得writer授权。

可运行例子、边界与回归见[PREDICATE_ROLE_STATUS](context/PREDICATE_ROLE_STATUS.md)。
64局部正反例通过，旧default/macro/E1保持。反馈约475是下游原统计，本批未重跑全量
导出，不称全部清除；复杂名词义项和with动作名等残差已列明。原部署库仍未更新。

## 26. 受控编辑中的未确认侧别参照

LOCAL-SIDE-SAFETY-01.v1在现有compact策略的caption/event_local两种scope中收紧安全门。
`crosses his left arm over right`不能因为省略的参照没有填槽，就安全地将left_arm改为right_arm。
此时返回`ambiguous_grounding / unverified_lateral_reference`，diagnostics带原短语/字符位置，
不输出可消费改写，也不猜测该参照具体指哪个部位。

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

已有明确归属的方向、另一个明确身体head，以及同一空间关系中有实际来源的完整target
（如`the right wall`）不当作省略肢体；`the right one`这类代指不算明确名词head。
其他独立事件不成为局部否决。来源预检仍只是candidate，新身体框架来源仍blocked。
此有界安全门不解决全部省略/物理肢体耦合；Parser一致不等于语义证明。不改提取、槽结构、
默认、传播或部署；升级需重建context/ref。详[验证与边界](context/LOCAL_SIDE_SAFETY_STATUS.md)。

## 27. 动作名核心与内部修饰

NOMINAL-FRAME-01.v1在role_bound_v1和两个lean profile中，用同一个有界carrier/动作名
receipt决定候选、carrier范围、重复退役与内部修饰归属。不新增slot或公开谓词图；
新接入仍显式选择slot_lean_v2。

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

这是正向审词知识配合闭合NP语法，不是任意名词升级动词。takes a jump rope不认证跳跃；
front/high kick保留动作类型，不造实际运动方向；原次数、名词身体来源及standing/alternating
修饰受到保护。只对receipt覆盖并分类的表达退役旧nearby-carrier猜测，未分类结构仍保留
旧准入/跨度兼容；不声称完成一般名词、实体或断言解析。

traced输出保留内部方向原文来源：A person makes a left turn.的`/slots/direction`值为left，
origin=explicit、grounding_status=located，真实left的caption字符span为`[17,21)`。
capability仍是blocked，reason_code=compact_renderer_not_enabled，不因此开放方向编辑；
新名词身体来源也保持blocked。U/180 turn不强制塞入四类方向。

事件数量、窗口与ref可能变化，须重解析/隔离cache，不跨版按旧序号或规范化local_text挂接。
local_text仍是规范化视图，不保证与原文连续字符切片相同。已有caption/local编辑守护保持，
局部success绝不认证整句。默认legacy/macro、旧成功补丁及E1回放保持；
详[验证、失败试验与剩余边界](context/NOMINAL_FRAME_STATUS.md)。未部署原库。

## 28. 闭合姿态的源、结果与维持用途

POSTURE-FRAME-02.v1复用六族可扩展姿态注册与同一有界表达读取，在核心生命周期、窗口和
直接状态槽之前定用途。不增加公开结构或slot。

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

具体角色取决于实际局部主体/动作框架，不只看in/from或前后位置。stop/end、明确get…up、
已审翻滚动作名及lower-self整人转换可认领闭合终点；lower器物/it/单手不证明人物进入姿态。
主语/前置闭合姿态及明确维持保留正常静态核心，普通后置姿态附加内容填manner_state，
不同时复制相同状态，也不新增弱时间关系。

is still crouched down是维持；still kneeling down repeatedly不能只据still判静。
静态仅表示给定/维持姿态，不推未提及肢体静止，也不证明贯穿整条caption。一般裸from-X-to-Y、
实体/断言理解仍未完成。原器物NP/end目标明确保留expectedFailure；否定预期修订与原失败并存，
不悄悄改成通过。

traced状态保留完整原短语/字符来源，seated可归一为sitting；这些新状态value仍禁止改写。
现有policy、caption/event_local守护与默认legacy不变；升级须重建context/ref/cache。
详[验证与已知边界](context/POSTURE_FRAME_V2_STATUS.md)：固定池4条只是局部变化，不是全文gold，
旧部位路由/target错误仍有记录。未修改原库或下游冻结数据。

## 29. 新身体来源按作用域认证

LOCAL-BODY-SOURCE-01.v1复用既有using、its、粒子后身体NP和明确balance-on支撑收据。
只新增`scope="event_local"`下根`/slots/body_parts/i`的同部位left↔right认证；不开放新状态/目标
入口、继承/派生、任意部位替换、传播或整句权限。不是所有located都能改。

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
assert entry["capability"] == "blocked"  # 旧caption来源预判含义不变。
assert entry["scope_capabilities"]["event_local"]["capability"] == "candidate"
result = rewrite_slot(ctx, g.event_ref, path, "left_hand",
                      policy="compact_side_v2", scope="event_local")
assert result.rewritten_local_text == "waves using their left hand"
assert result.rewritten_caption is None and result.updated_context is None
```

新增`scope_capabilities`只有caption/event_local两组来源预检信号，每组含capability、reason_code，
candidate另有edit_policy；字符位置仍在原evidence的side组件，不重复存坐标。candidate不是编辑许可。
例如stretch left arm using right hand也是局部来源candidate，但请求仍以
unverified_body_role_coupling拒绝。局部消费方需改读scoped信号，不能继续用旧顶层blocked一概过滤。

新来源额外保护同肢族实际head耦合、未知所有者/attachment/actor及不完整NP窗口，继续执行原
碰撞、关系侧词、省略、条件/引用及冻结重解析。不猜另一肢体静止，不交换动作。`in its … hand`
暂未新增认证；start/standing谓词绑定的旧限制、both/复数派生、继承来源仍保守拒绝。
普通Event/13业务槽无变化，只traced身体来源增加元信息；升级须重建context/ref/cache及重启worker。

固定池局部157→158，旧157补丁保持；两版整句仍各1165/61。另16句HML按四类原文线索固定抽取，
13个新来源candidate、8个程序成功，8个逐条局部审查。不是337条全量、总体准确率或动作真值。
局部结果不能直接塞回全文后声称已验证：其他事件可能因此冲突；本批仍不返回新全文/context。

## 30. 第二轮候选交付

ROUND2-JOINT-01.v1将姿态realization与实际predicate起点对齐；manner闭合共用using原词
连接器；新来源未闭合窗口共用现有介词集合。没有新slot/公开图/policy，不扩整句编辑或传播。
复制到独立目录后，先在新进程运行`python tools/verify_candidate.py`，核对根CANDIDATE_VERSION.json。
程序只读，检查交付SHA、完整runtime/config/先验、导入位置和最小API，不读动作数组。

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

版本/profile/mode/backend及缓存/输出/ref需隔离重建；旧normalizer和motion-cache建造入口仍走
legacy，不能只换源码就认为它们会用新13槽。没有保证跨版本稳定的event_ref；不按旧序号硬对齐。
原库及两端正式6717271不变。完整权限矩阵、span约定、迁移/回滚见[交接文档](context/ROUND2_HANDOFF.md)。

5条独立L1有两处场景名词cups/stack误成动作，20局部条件18满足不代表全语料90%正确。
复杂instrumental源姿态、描述/未分类动作名、take器物和using器物生命周期仍有缺口。
保留所有未满足目标；适合独立复测、筛选伪标注和反事实候选，不可免审当全文gold或动作真值。

## 31. 左右方向受控改写

DIRECTION-LR-01.v1新增显式`semantic_direction_lr_v1`，仅完整句子、`slot_lean_v2`、
根`/slots/direction`的字面left↔right。默认policy及legacy前后策略不变；无新业务槽。
旧章节的“不支持左右方向”是旧policy边界，不适用于这里的新显式策略。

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

必须在同一新context中选择事件，不切legacy按verb匹配。保存原句、版本/选项、完整plan/result、
patch和event_map。plan仅ready，执行重新认证计划，成功才发布新全文/context。只改一个
left/right token，保持大小写和其他字符；允许独立事件含另一对侧词，不全局替换。

来源须实际motion_direction、唯一/本事件字面，另认证整体位移/转向与闭合连接形式；保护
核心、全部其他Event/槽/parts/关系、token以及slot来源/身体绑定。头/肢体、位置/目标、
视线、多个方向或省略方向、重复来源、引用/条件/未知作用域拒绝。已有动作名内部left turn
可有界支持，不能改其core。原provenance capability和semantic_contract attachment并非新
policy授权，仍可能blocked/unverified；请用本policy的plan.status预检，最终看执行success。

拒绝代码包括slot_not_present、direction_pair_not_supported、unverified_predicate_binding、
whole_motion_not_certified、non_whole_body_direction、multiple_direction_occurrences、
unverified_direction_attachment/complement、unverified_actor_scope、unverified_assertion_scope；
执行失败另有outside_frozen_event_projection、body_binding_changed、source_binding_changed等。
只有success可用新全文；新LR失败日志也不发布proposed_text。不能靠失败日志拼出绕过校验的文本。

本批582反馈请求274成功、306保守拒绝、2跨版排除；全是单token替换，不是语义/动作准确率。
quickly前缀、again尾词、长/重复主语仍会过拒；to his/her left可能根本未被当前提取器写入
direction，本批不改提取/补词。无up/down、旋转方向词、back字面、自由改写或跨事件传播。
success不认证全局回返路线、坐标、动作判据或负例真值；下游仍需独立复核并创建新版本输出。
证据与完整限制见[DIRECTION_LR_STATUS](context/DIRECTION_LR_STATUS.md)。

## 32. 已归属方式与方向认证

DIRECTION-LR-02.v1保留同一policy/API和单词编辑契约。核心前、核心到方向之间、方向后的
认证共同消费已有explicit/located manner writer来源；支持限定方式短语、闭合方式NP，
仅两个实际已归属方式间的显式and可连接成走廊。不凭-ly词尾、词表命中或随意跳词放行，
不改提取、不加slot。前面§31统计为上一增量，当前结果如下。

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

slightly/fully等extent程度词不作为中性来源。身体论元、位置/目标、未知短语、标点、引用/
条件、多方向/省略仍保护。独立again尾粒子只在没有更早同核心候选时支持，否则可能改动
重复前项而拒绝，不传播/重新解释指代。计划记录neutral_modifier_sources和predicate_receipt，
执行仍重建权限并检查全部Event/token/槽来源/身体绑定不变量。

升级须重建context/ref/plan/cache、重启worker；policy名没变不等于指纹兼容。582反馈请求
当前281程序成功（新增7，旧274保持）、299拒绝、2对齐排除。14变化全做局部复核，曾有
6条again试验成功被收回，不隐藏trial。无up/down/旋转词/back/任意部位编辑/全局路线保证。
5个独立新L1只有15局部提取目标13满足，plant/rock旧失败保留，不验证新LR许可覆盖。
again保护只检查选中重复动作的更早同核心，不保证编辑前项后所有后文回指仍成立。
含跨事件回指的文本即使success也不能自动采纳，需保守排除或独立验证。
尚余谓词/NP/复杂源姿态工作及统计见[STATUS](context/DIRECTION_MODIFIER_STATUS.md)；
原部署和下游冻结库未修改。

## 33. 有界空间名词短语

OBJECT-NP-01.v1复用候选布局之前的内部NP receipt。名词head足以排除伪核心，不等于能
断言整个短语在此结束：`edge of the tub`、`center of their body`的补语不能被截短。
不新增公开字段/slot/编辑许可。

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

新增空间检查限定on/under/over/behind/beside/near/by/between/among，需冠词/所有格、
已审描述词或受限定的复数证据；of复数补语必须跟随已认证NP head，不能吞couple of jabs。
身体、方向、姿态、已有动作名与LOCOMOTION族均保守保护，未知复合尾弃权；旧描述NP兼容。
名词不等于非动作：新at/in/from/to/into/with排除许可故意不开，防止误删into a spin、
with a stretch等动作名。直接宾语boxes、to/from a rock、复杂源姿态、plant漏提、环境
surround仍有残差。未认证NP不等于已认证动作，更不是编辑来源授权。

固定1218：legacy/macro不变，五个role/lean布局各3条变化全做局部复核；旧编辑回放保持，
包括582个LR请求/281程序成功。本批没有新独立留出或语义/动作准确率结论。升级需重建
context/ref/plan/cache并重启worker，退出伪核心可能改变序号/窗口；原部署与正式下游不变。

## 34. 动作名、普通宾语与提及范围

NOMINAL-USE-01.v1复用同一已审carrier/name知识，不扩大动作名准入。实际实义谓词的明确
普通对象在布局前排除伪core；describe/discuss/mention的闭合动作名不算执行该动作，整个
认证NP范围在slot writer前隔离，内部方向/身体词不会转绑前一个Event。这些是内部用途判定，
不是新增公开附属谓词、图、slot或编辑权限。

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

冠词/复数不证明物体语义；未知carrier/阶段补语仍保留未分类fallback，hold/keep维护族需
实体描述证据才新增对象排除权。裸分词、自移动/姿态核心后接s词形不能单独证明宾语。
未知mention后置PP/副词、compound一律弃权，不先删核心再重分配修饰；不是完整主体/
actor/assertion解析器。旧引用/意图守护和保守编辑取向保持。

固定1218的legacy/macro及评分不变，五role布局各4变化全局部复核；旧编辑回放保持，
582左右方向请求的状态/原因/文本/补丁逐条保持（仍281程序成功）。试验中真实谓词丢失
回归已修正并保留证据，不算合法对齐排除。裸hold brush、using窗口、keeps squat、plant
及复杂源姿态等仍待；升级须重建context/ref/plan/cache、重启worker，原库与正式下游未部署。

## 35. 工具连接与身体目的补语

INSTRUMENT-FRAME-01.v1在显式role/lean profile中，于窗口和槽填写前共同确定工具carrier与
实际核心去留。前动作后的using＋闭合身体/器物NP可作为连接器，独立有限use仍保留。
use＋完整身体NP＋to＋动作共用receipt，决定核心、窗口前界和逐head身体归属；未知未变化
基形还需紧接限定词宾语，不是plant专用名单或通用to规则。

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

共同机制也防止walk slowly using hand to sculpt中的slowly被后项抢走。不解决完整断言、
任意工具purpose、前置using或未知compound；legacy/macro及未分类fallback保持。不增slot/
图/编辑policy/传播/自动parallel关系。复数hands可投影left/right叶，却无单侧可替换原词。
Event.local_text仍为规范化视图，精确编辑用traced原始caption/provenance，不按规范化文本
搜索替换。定位不等于授权，仍须原编辑policy与完整validation。

1720运行/1708通过/12旧expectedFailure，51局部控制过。固定1218五role布局各16变化已局部
复核，legacy/macro及评分保持；旧成功编辑与582 LR行为逐条保持，新34复数侧别请求全拒绝。
无新盲验或语义/动作率结论。升级重建context/ref/plan/export/cache，重启worker，不覆盖正式
冻结输出。参见[交接](context/INSTRUMENT_FRAME_HANDOFF.md)与[结果/限制](context/INSTRUMENT_FRAME_STATUS.md)。

## 36. 完整身体通路与人物姿态归属

POSTURE-CORRIDOR-01.v1复用现有姿态registry/表达判定。实际核心到姿态可跨一个完整直接
身体/自指NP和一个with/using身体工具NP，中间每词须有依据，不是扩大距离或任意跳对象/
PP。已归整人的姿态范围不得再次读成手的位置；真实身体配置、独立进入/静态核心保持。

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

窗口恢复不带来新许可：原需额外认证的新局部身体来源若跨整人姿态，仍保守拒绝。不增
slot/编辑policy/传播/自动parallel；源结果姿态本身未开放编辑，legacy/macro保持。普通
对象/工具、复杂身体配置及一般主体/断言仍未完整。精确编辑用traced原文，不按规范化
local_text搜索替换；来源capability不能代替正式编辑检查。

1771运行/1759过/12旧expectedFailure，47局部控制过；固定1218与旧编辑回放全部保持。
冻结后独立5L1的14局部目标12满足，漏burpee及hands planted伪plant保留为旧失败（父版5条
Event全部相同），不称全文/总体准确率。升级重建context/ref/plan/export/cache、重启worker，
原文及正式冻结输出不覆盖。见[交接](context/POSTURE_CORRIDOR_HANDOFF.md)与[限制](context/POSTURE_CORRIDOR_STATUS.md)。

## 37. 闭合维护身体状态

MAINTAINED-STATE-01.v1复用原配置writer，不增公开Schema。已实现的维护谓词＋完整直接身体
NP＋闭合过去分词可表达持续配置：keeps hands planted不是另一次plant。旧raised→up等归一
保留，新认证的planted/clasped/flexed保留分词原词。keep/maintain投影maintain_pose，hold旧核心
仍为hold；manner_state内保留对应身体，不额外推断未提另一侧静止。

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

判断联合依靠维护框架、身体NP及补语闭合，不是全局-ed过滤。真过去式、-ing运动保留；未知
复合/目的尾、多head共享补语不强猜。新身体组件来源rule_id为role_bound_maintenance_state_component，
不新增caption/event_local侧别编辑或后续代词继承许可。旧已认证来源的编辑不撤回。不增slot/
图/parallel/default/运行时NLP依赖；精确编辑仍用traced原文，不搜索规范化local_text替换。

48局部控制过，含两轮反例；固定1218仅1条role/lean局部变化（keeping upper body lifted）已复核，
legacy/macro及评分不变，旧各编辑工作负载保持。本批未新释放留出，旧hands-planted失败仅作为
已见开发修复，原burpee命名漏提仍保留。见[交接](context/MAINTAINED_STATE_HANDOFF.md)与[结果/限制](context/MAINTAINED_STATE_STATUS.md)。
升级重建context/ref/plan/export/cache、重启worker；原文及正式输出不覆盖，本批未部署到原库/下游。

## 38. 维护名词姿态

MAINTAINED-NOMINAL-01.v1与原介词姿态writer共用姿态NP头部识别。已实现的keep/hold/maintain
带直接完整姿态NP时，选择registry的static_core，不再拆成维护词＋另一次姿态动作，也不加
同义manner_state副本；其他槽/API保持，真动态/进入动作仍可按原框架提取。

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

现有六族均支持显式pose/position/posture/stance头。裸名词需posture_concepts_v1.json成员中
可选nominal_forms正许可，初仅squat/crouch；缺省为空，不从所有动词根自动造名词（如a stand/
a lie）。旧三字段registry仍合法，新字段非法/重复/跨族冲突会拒绝；后续增定义须配正反例、
冻结新版及runtime，不是热更新全局词典。

未知compound/数量/主体/意图/引语与未分类动作名仍弃权。动作名表没收录不代表物体，裸
holds a brush仍未解决，holds a stretch不误删，旧有实体描述的对象路径保持。新身体来源
rule_id为role_bound_maintenance_nominal_component，无新侧别编辑/后续代词继承权限；
local_text仍规范化，精确改写用traced原文；parts_hint是路由提示，不是显式身体事实。

46局部条件过（45生产条件＋1显式附加registry条件），含两轮反例；固定1218仅1条变化已局部
复核，旧默认/各编辑回放保持。旧require=squat字面目标及失败保留，另记录静态概念修订，
不称旧字面gold恢复或新盲验准确率。见[交接](context/MAINTAINED_NOMINAL_HANDOFF.md)与[限制](context/MAINTAINED_NOMINAL_STATUS.md)。
完整复制manifest配套、重启worker并重建context/ref/plan/export/cache，原文/正式输出不覆盖；未部署。

## 39. 完整身体与身体表面配置

BODY-CONFIGURATION-01.v1先联合完整身体NP、闭合配置、所属核心，再共用既有证据填写槽。
现有manner_state可有out（轴向不明）和palm_facing_*。palms up是掌面朝上，不是手的位置
在上方或动作方向up；arms out to the sides的参考信息留在状态内，不进根target。无新增槽、
公开图或默认profile变化。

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

新增状态部位来源标记role_bound_configuration_component，直接编辑仍blocked。palm→hand
只是已认证配置的局部解剖投影，不是全局别名。已获准的根部位侧别编辑，可以经原有冻结
闭包验证同Event/同head/同part-side/同字符跨度与父state后同步状态投影；仍只替换原来
一个left/right词，不传播到别的Event。日志增加same_event_configuration_projection_paths。
这不开放新state value、掌面朝向或out的直接替换。精确编辑用traced原文，不用规范化local_text。

真实raise/move及hold up身体/持物保持；未知补语或or备选不新增固定配置断言。两轮反例与
闭合复核后45局部目标通过；固定1218仅2变化已逐条审。1935运行1923过12既有EF，旧成功
文本/patch保持；新增5状态请求全拒，旧1局部结果仅补上新状态。不是总体语义准确率或新
部署。见[交接](context/BODY_CONFIGURATION_HANDOFF.md)及[限制](context/BODY_CONFIGURATION_STATUS.md)。
完整复制37文件manifest、重启worker并重建context/ref/plan/export/cache；原文/正式冻结输出不覆盖。

## 40. 名词内部成分归属与语法支配词

NOMINAL-SPAN-01.v1让认证的object_nps证据同时决定名词头与内部候选的用途，防trekking poles
里的trekking继续成为独立动作。已知姿态/动作概念头优先保护；语法是NP不等于普通对象。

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

find/seek/locate/select/choose可以提供名词宾语证据，不必都成为动作Event。using完整身体NP
to＋未选语法谓词的完整目的范围保留为unresolved，不把其中身体/PP/方式/方向猜给最近
剩余动作；原文留存。已选谓词及plant/push等真实目的动作仍走原路径。无新slot、公开图、
附属谓词、编辑policy或传播。新trace规则为role_bound_unselected_purpose_scope。

机制联合实际谓词、限定/复数形态、闭合、语义类型保护；bare-object valence静态集合是
正向词法知识，不是人体部位先验或名词黑名单。有限-s/-ed本身不证明及物，未知裸补语弃权。
未知单数、多head、rock face、通用主体/断言仍不完整，不能将局部例通过当全文正确。

Event.local_text仍为历史规范化token视图，walking sticks/find holds可能成为walk sticks/
find hold。自然语言训练/生成和受控编辑应使用traced.raw_local_text及原caption；本批
不静默更改正式训练数据。50局部条件过，1989运行1977过12既有EF；固定1218仅3变化全审，
旧默认/成功编辑保持，无新留出或部署。见[交接](context/NOMINAL_SPAN_HANDOFF.md)和
[限制](context/NOMINAL_SPAN_STATUS.md)。核37文件manifest，重启worker、重建context/ref/
plan/export/cache；保留原始及冻结输出。

## 41. 可选附带原文的导出

SOURCE-TEXT-EXPORT-01.v1只更新导出组件，抽取运行仍NOMINAL-SPAN-01.v1。新增
`--include-source-text`，API为`export_dataset(..., include_source_text=True)`，默认关闭。
默认JSONL/local_text/schema不变；新模式必须选源目录外的新路径，所有profile均拒
`--force`。不自动重导或覆盖正式实验数据。

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir /path/to/HumanML3D/texts --output /path/to/new_exports/events_source_v1.jsonl \
  --event-profile slot_lean_v2 --generic-body-motion modifier --include-source-text
```

新schema是原schema加`.source_text.v1`；lean v2为
`humanml3d.text_events.slot_lean.v2.source_text.v1`。每个导出Event只加
`raw_local_text`和`raw_local_caption_span`，与traced的同名视图一致。span相对已strip
的record.caption，Unicode码点半开区间；不是字节、raw_line坐标或规范化token偏移。
例`A person holds walking sticks.`：local_text=`hold walk sticks`，原文切片为
`holds walking sticks`，span=`[9,29]`。无重复normalized_local_text、新slot或新图。

记录`source_text_alignment`包含`status=aligned/unaligned`，以及reason_code
`caption_token_alignment_verified/caption_token_alignment_failed`。无法对齐时两个
原文字段均null，不回退冒用local_text；空caption+tags在macro/role/lean仍按旧规则
拒绝，外部tags仅保留legacy原许可。Event.to_dict和traced接口结构未改；这不是完整
provenance/context导出，导出e0编号不是rewrite_slot可用的event_ref。

manifest的`source_text.schema=motion.event_source_text.v1`声明基础schema、两视图/
坐标、对齐/来源计数、组件版本及runtime/对齐模块hash。每条只解析一次，复用traced
已有对齐函数；验收与完整traced逐字段比对，不另建定位规则或新增NLP依赖。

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

按交接将tools/datasets/data_utils加入PYTHONPATH。正负文本必须同视图：side的
event_local成功时，raw负例取rewritten_local_text，规范化负例取local_event['local_text']；
manner_literal_v1仍用caption作用域，分别取updated_event.raw_local_text与
updated_event.event['local_text']，不新开放manner_local。编辑前须重建完整traced
context/ref，不能拿导出e0编号直接改写或用find反查重复词。

原文保真不等于完整句、论元自足或编辑许可，可能保留边缘括号缺口/上下文指代，不自动
补句或猜隐含动作。新模式拒已有/晚到目标和临时文件；两个输出不是跨文件原子事务，
消费前必须要求完成manifest并核output SHA。中断/冲突后单独一个数据文件不是完成
导出；不支持hardlink的文件系统明确失败，换一组新路径，不覆盖或清理他人文件。

28专项过，总2033运行2021过12既有EF；固定1218/3201原文视图与traced全同、旧Event
零变化。纯场景box伪动作仍是保留的未满足人工目标，不伪称本组件修好。详见
[交接](context/SOURCE_TEXT_EXPORT_HANDOFF.md)及[限制](context/SOURCE_TEXT_EXPORT_STATUS.md)。
核刷新后的37文件组件清单；显式升级才重启worker、重建export/cache，未部署原库/正式下游。

## 42. 已知动作名的边界与头认领

NOMINAL-BOUNDARY-01.v1让强动作名框架与弱词形候选共用边界证据。do/perform/repeat后有
限定词、已知动作名及受限修饰串时，允许一个位于修饰串内部的描述性逗号；分句、紧邻
语义head的逗号、未知复合尾、引语及硬标点不获得新许可。不是excited黑名单或全删-ed，
也不新增业务slot/公开图。强语义head先认领，过滤时不将其修饰词变回独立动作。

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

flat13业务slot、全部编辑policy和默认legacy/macro保持；固定1218的五个role/lean布局各
只变化1条已复核文本：伪excit退出，dance保留anchor7并收回完整名词短语。跨版本Event/
导出不保证逐字节相同，升级要重建context/ref/plan/export/cache，不能混旧event_ref。

原文导出组件SOURCE-TEXT-EXPORT-01.v1保留并随新运行重新验收，不静默丢失或默认开启。
§41接口、原文坐标、拒覆盖和正负同视图规则继续适用；同运行新模式与默认仅差声明的
原文字段/schema。raw保真不保证句子完整。不部署原库、覆盖正式数据或修改下游训练目标。

21局部条件和有界反例检查不是全文gold/总体准确率。普通场景/工具NP、部分裸姿态/源姿态、
未知动作名和通用断言范围仍有缺口。见[交接](context/NOMINAL_BOUNDARY_HANDOFF.md)与
[结果/限制](context/NOMINAL_BOUNDARY_STATUS.md)；升级先核37文件bundle。

## 43. 登记姿态名的用途接入

POSTURE-USE-01.v1让registry.nominal_forms复用完整姿态表达识别，再由原规则判断源状态、
结束状态、方式状态或独立持续核心。不增slot/公开图/词表/依赖/编辑policy。新增名词路径
必须有限定词、有限qualifier、已登记名及完整闭合，不是全部bare core、名词义项或-ing。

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

默认独立名词写法仍只有已登记crouch/squat；其他姿态族保留held_form＋position/pose等原
表达，不自动许可全部裸名词。后续可在版本化posture_concepts_v1.json的family下新增审核
过的nominal_forms，附正反例再冻结新版本；不是全局可变热更新。1条显式测试别名只证明
复用流程，不算生产默认覆盖。squat rack等未知高层NP、人物/身体主体、引语/标点和
from-X-to-Y的旧门禁继续生效，不凭“有姿态词”就任意绑定。

flat13、接口、编辑权限和默认legacy/macro保持；source/result状态仍不能独立编辑，新
manner_state不因提取成功自动获得权限。原文导出SOURCE-TEXT-EXPORT-01.v1保留并随新运行
重验，§41原文/同视图规则继续适用。跨版本内容/窗口可变，要重建context/ref/plan/export/
cache，不覆盖正式冻结数据。23局部条件（1显式配置专用）不是全文gold或总体准确率。

固定1218每个role/lean布局仅1已审变化：crouch不再独立，而修饰第一walk，不继承给后面的
walk。throws something twice from a seated position的宾语归属仍待后续，不把它当已修好。
见[交接](context/POSTURE_USE_HANDOFF.md)及[结果/限制](context/POSTURE_USE_STATUS.md)。

## 44. 正向实体名词用途与有界范围

ENTITY-NP-01.v1联合“审核过的名词用途＋完整NP语法”，不因词能表器物就全局删动词。
caption_frames.ENTITY_NP_USES当前4写法为hammer/brush工具义、drum kit器物和rock face
地形，并限定对象/工具/空间/路径域。需明确限定词、有限材质/颜色修饰、完整头/闭合及
实际语法governor（可未选为Event的use），已有动作/姿态先保护。未知compound/of尾/
引语保守弃权，不复制全部WordNet名词义或新增隐形非动词表。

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

旧object_nps一个receipt共用于头/内部候选生命周期及target，不最后清洗Event，不新增
公开实体图/slot/依赖/API/改写policy。已认证工具＋未建模to-purpose复用同一unresolved
范围：删除hammer后，不能把nail down里的down倒灌kneel；实际tap/wipe保留，未知目的
不强制造Event。实体识别也不等于其后姿态必属于actor。新成员须审核词义/语法域并补
反例后冻结版本，未登记名词保留原判断，不全删名词或全认动作。

固定1218五role/lean布局9源行（7独立caption）变化。2处slowly纠正归climb而非伪rock，
原policy下原先拒绝的2条quickly改写成功：manner133/42→44、speed57/23→25；另2条rapidly
仍拒绝。4定向工作项及2speed镜像为显式审核的绑定迁移，不是假称全请求零变化。验证
同caption/source token/全局字符span，不按verb/local_text猜匹配，不允许迁移任何旧成功。

flat13、编辑权限/renderer和默认legacy/macro保持；SOURCE-TEXT-EXPORT-01.v1保留。升级
重建context/ref/plan/export/cache，不复用旧ordinal/ref，不覆盖正式冻结数据；原文及
正负同视图规则见§41。37局部条件不是全文gold/总体准确率；NU:D05原hold-brush目标已
恢复，剩余11个既有EF保留。未知指代/次数/actor归属、box、burpee、协调和窗口等仍待。
见[交接](context/ENTITY_NP_HANDOFF.md)及[结果/限制](context/ENTITY_NP_STATUS.md)。

## 45. 完整次数论元通道与姿态控制

ARGUMENT-CORRIDOR-01.v1将“中间文本能否完整消费”与“姿态属谁”分开判断。次数填槽和
姿态通道共用内部_repeat_adverb，不靠扫描跳过twice；保留原次数数值、规则及trace。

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

执行者起始坐姿进入既有source_state；rise仍是真实转换，后一个throw不继承坐姿。
source_state提取不意味着独立可编辑；flat13、API、原编辑policy/renderer/传播均不变。
local_text仍规范化（可能出现sit position），自然语言用raw_local_text或原caption；
原文导出及正负同视图要求见§41。

新增通道只认完整的非指代thing pronouns something/anything/everything，且仅from
搭配正向执行者控制框架（既有CONTACTS及throw/toss/hurl/catch）；它是有限语法控制，
不是动作词表/部位先验。原body/reflexive通道加一次完整次数和身体工具组合，不增加
人物/未知宾语、it等指代、任意形容尾、标点/主体跨越或in/to/into的placeholder绑定。
例如lift/lower的对象可能有姿态，不能强行当actor。未知表达仍可能保留旧独立姿态
候选：弃权于归属不代表全文解析正确；twice as fast的旧尺度/次数问题不在本批承诺内。

固定1218仅1行已审变化：第一次throw恢复source_state并退休独立sit，rise及第二次throw
保持。30局部目标并非全文gold；旧编辑任务逐项保持，manner133/44、speed57/25仅继承上版
两处slowly纠正，本轮无新成功或迁移。默认legacy/macro保持；升级重建context/ref/plan/
export/cache，不复用旧ordinal/ref、不覆盖正式冻结数据。
见[交接](context/ARGUMENT_CORRIDOR_HANDOFF.md)及[结果/限制](context/ARGUMENT_CORRIDOR_STATUS.md)。

## 46. 动作提及用途的统一闭合判断

ACTION-USE-01.v1让强动作名、复合别名和已准入弱候选共用原有mention认证/退场/预留。
动作表达身份不证明执行；描述/讨论/提及的完整topic可退休carrier与内容，而同句后面
真正执行的同名动作保留。只影响显式role/lean profile，默认legacy/macro保持原行为。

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

普通候选身份齐备后，既有action_nominal_frames再用精确表达span/head补一次提及用途，
不创造新动作概念或复制词表。旧kind=mention receipt在attribute/window/slot/回指前
统一控制退场与RolePlan预留，防止被提及次数/身体倒灌相邻动作。身份冲突或跨范围弃权。
内部mention_candidates不是新Event字段、附属谓词、公开图或下游API。

未知高层head/后置PP、how-to/relative、引语carrier和指代仍不认证。and/or＋限定/数量
引出的未建模并列名词不当作已闭合的部分topic。弃权不代表存留的旧候选是实际动作，
不是一般断言/actor/英语协调的完整实现。series-of/ballet窗口和burpee概念仍待后续。

flat13、编辑policy/renderer/传播/依赖不变；source/result仍不能独立编辑，提取不授予
改写权。升级重建context/ref/plan/export/cache，不跨版本套ordinal/ref。local_text仍
规范化，raw_local_text仍原文窗口；退休提及Event不保证从前local窗口删掉全部topic
词或生成独立完整句。原文导出和正负同视图规则继续按§41。

29局部目标通过（非全文gold），固定1218输出保持、lean v2仍3189，旧编辑任务逐项保持。
继承的两处speed source映射不是本批新收益；无新权限/成功率主张。
见[交接](context/ACTION_USE_HANDOFF.md)及[结果/限制](context/ACTION_USE_STATUS.md)。

## 47. 集合动作短语的语义头与限定窗口

COLLECTION-NP-01.v1将“限定词＋单数series/set/sequence＋of”作为一个有界集合前缀，
接入原有carrier/name兼容、语义head、修饰/闭合、提及用途与身体writer。扫描上限不变，
不新造ballet_step，不因词在of后就把它删掉或当普通对象。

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

ballet、tap dance、deep等可留在local/raw文本中，不自动产生新style或动作slot。
内部content_start只给正文/身体回扫/描述逗号提供边界，不是新Event字段或层级图。
动作核心仍来自既有正向动作名知识，未知burpee等不因此自动注册；旧rows属性分支保留。

原例还受girl主体漏认阻挡：现在名词框架复用body_grounding已有的9词actor类，不新增
人物名单或全局修改legacy PEOPLE_WORDS；body actor regex原样。它只提供有界主体
词类证据，不证明一般actor/指代/断言。dog等任意名词不获新主体许可。

外层数量/多个集合不支持，不把two sets of three推为6，不改次数slot语义。header里的
逗号、head旁逗号、未知高层NP、空间set of steps、引语/未闭合并列topic均保守弃权，
不等于认可存留旧候选。原编辑policy/renderer/传播/依赖及flat13不变；提取不自动可改。
默认legacy/macro保持。升级重建context/ref/plan/export/cache，不跨版本套ordinal/ref。

33局部目标通过（含4真实差异复核，非全文gold），固定1218五现代布局各4源行变化，
lean v2 3189→3187；其他明确Event/slots受保护。原文导出与正负同视图按§41，local_text
仍规范化，原文训练/生成用raw视图。正式部署/重导没有自动进行。
见[交接](context/COLLECTION_NP_HANDOFF.md)及[结果/限制](context/COLLECTION_NP_STATUS.md)。

## 48. 统一动作名知识与受控准入

ACTION-NAMES-01.v1（2026-10-23），父2227cba，tag action-names-01-v1。
既有Event/slot/编辑接口保持。本批收尾此前“用途→集合头/窗口→知识维护”的三步工作；
下一主线转向RoMo L1具体活动名与多词动作表达的系统发现。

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

知识配置为event_processing包的`configs/action_names_v1.json`，schema
`motion.action_names.v1`。用`action_concepts.action_name_tables()`查看，既有
`action_nominal_knowledge`仍提供共享正向carrier/name知识。nominal_names记录
表面名→核心、允许carrier、身体修饰许可；phrases存原12个两token alias及原style/
open_vocab_only；姿态成员从原posture配置派生。词形、部位prior不当动作本体。

本轮只新增burpee的do/perform/repeat搭配；body_carriers为空，不自动猜部位或授予
动作/slot编辑。新条目可按同格式扩展，但必须先有正反例和验收。多词活动、乐器活动
不能仅靠登记一个物体词来解决；当前base/base+s/base+es匹配不承诺完整不规则复数。

先不增词迁移，固定1218七布局0变化；新增后仅2条已见RoMo增加burpee，原drop/
jump全字段保持，legacy/macro保持。已认证闭合提及NP之后的已有协调边界能解除那
一处mention carrier对后续真实动作的阻挡，plan/否定/模态等约束仍保持。
历史未知名控制的原判断保留，以未注册fixture复核；另建生产已注册的对应例子。

配置按内容读取与缓存，校验未知carrier/冲突名/重复alias等；加入runtime指纹，
最小交付包由37变38文件。升级须重建context/ref/plan/export/cache，不能编辑导入时
兼容常量字典来代替配置。raw原文和正负同视图继续§41。不新增编辑policy/传播，
也不把活动与组成动作自动视为独立。原库/正式下游未部署或覆盖。

见[交接](context/ACTION_NAMES_HANDOFF.md)、[状态](context/ACTION_NAMES_STATUS.md)、
[实例反例](context/ACTION_NAMES_REVIEW.md)、[RoMo主线](context/ROMO_ACTION_CONCEPT_MAINLINE.md)。
验收以COMPLETE/summary为准；31局部目标不是总体语义准确率或命名动作召回率。

## 49. 动作名表面形式与完整表达认领

NAMED-EXPRESSION-01.v1（2026-10-23），父0489ed1，tag named-expression-01-v1。
Event/slot/编辑接口保持。同一知识入口支持受审多词/合写/连字符表面形式，
不再只在名词动作入口查一个词，也不另加公开图或附属谓词。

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

`configs/action_names_v1.json`成员可选`forms`，每项1–4token，允许词内连字符；
多词/连字符主name必须显式给形式。旧成员未填forms继续原行为，原12词级alias/
6take别名保持。实际/提及、集合、语义head与完整闭合共用现有nominal frame，长式
优先，未知更高物体head、引语/计划/边界仍检查。所有名称词进入core components，
push ups中的ups不再作direction或modifier_text，不自动扩finite词形库。

本批补push_up/crunch/mime正向入口及lunge/block/curtsy lunge用途，lunge/block原已
有弱识别；routine为泛承载头。block身体名词许可经显式arm/leg例子审查后登记，
不是猜双手或未提肢体静止；其object/instrument/reference义经原实体NP机制认证，
防止head on a block误发block动作。没有WordNet运行依赖或新slot/body prior。

最终66局部目标通过，含12机制选自然变体/6固定变化审核；完整2407 run/2396 pass/
11保留EF。默认legacy/macro与旧编辑回放保持。新名词部位3个compact_side探测仍拒绝，
不是槽有值就能改；沿用原provenance与请求验证。原文导出与正负同视图继续§41，
升级重建context/ref/plan/export/cache，不用规范化local_text冒充自然原文。

见[交接](context/NAMED_EXPRESSION_HANDOFF.md)、[状态](context/NAMED_EXPRESSION_STATUS.md)、
[实例反例](context/NAMED_EXPRESSION_REVIEW.md)。完成以acceptance/final_gate的
COMPLETE/summary为准，不以声明代替。RoMo主线B的play类具体活动、tap dance整体身份，
以及C联合角色回看/独立验收仍需继续，不把本批当全库语义覆盖。

## 50. 具体活动核心与实际谓词贡献

ACTIVITY-CORE-01.v1（2026-10-24），父4960ef1，候选tag activity-core-01-v1。
play与受审活动论元共同决定play_guitar/tug_of_war，实际play仍供语法绑定；
tap dance整体为tap_dance。Event/flat13没有新增槽或附属谓词图。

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

同一action_names表可选lexical_carrier须等于唯一carrier，不能同时登记body许可。
统一nominal_forms准入；这类活动论元从全局动作名词/提及guard中排除，所以hold/
carry/using guitar仍可为物体/工具。有限alias的realized_only许可要求原实现及闭合
证据；tap dance shoe不当动作，独立taps ... and dances不合并。已有动作NP的
called/named短名称仍归该NP；真实后续roll保留。工具用途须实际use、已认证完整
工具/身体NP紧接to、受审具体活动共同成立，临时候选未核验即撤回，不放宽任意to。

无新身体prior/词形库/编辑policy/传播。示例的速度和显式手侧沿旧规则可改，但每次
仍检查provenance/capability/status，不把少量成功探测当通用可编辑率。原文导出
继续§41，升级重建context/ref/plan/export/cache。默认仍legacy。
见[交接](context/ACTIVITY_CORE_HANDOFF.md)、[实例反例](context/ACTIVITY_CORE_REVIEW.md)、
[验证状态](context/ACTIVITY_CORE_STATUS.md)。B本批结束后继续C对象/分词/姿态联合
残差回看及独立验收；400新预留/7旧库存本批不释放，不自动部署原库或重导正式数据。

## 51. 完整名词语境、姿态用途与次数惯用语

NOMINAL-CONTEXT-01.v1（2026-10-24），父5503727，tag nominal-context-01-v1。
推荐现代profile在原有结构中区分物体NP、名词修饰和姿态用途；Event/flat13和编辑
policy保持，不增加附属谓词图。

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

exercise ball/plant须在正向名词域和闭合NP中才获物体身份，有限exercises/plants/pots
保留。with名词前描述只退休修饰位置的伪候选，未知描述保留原文，不猜填manner。
lunge进入同一可扩姿态配置表：持续姿态为lunge_still，真实lunge/显式转换保留；
源/结束/方式姿态沿用source_state/result_state/manner_state，不另建状态图。

次数mask按完整caption排除at once/for once/once in a while，不跨标点，真实once等
仍有效。本批不重做全部时间分句；默认legacy保持兼容，修正用推荐现代profile。
原文仍caption/raw_local_text，升级重建context/ref/plan/export/cache，来源导出继续
§41；提取有值不意味着已获编辑许可。见[交接](context/NOMINAL_CONTEXT_HANDOFF.md)、
[实例反例](context/NOMINAL_CONTEXT_REVIEW.md)、[验证状态](context/NOMINAL_CONTEXT_STATUS.md)。
冻结后的12条独立局部验证已完成，见单独的[开发报告](context/ROMO_ACTION_VALIDATION_REPORT.md)
及[下一轮计划](context/ROMO_ACTION_NEXT_CYCLE_PLAN.md)（不属最小运行包）。仍有具体动作名、
计数和角色缺口；这些小样本不作总体语义准确率，不制定最终Human Validation Protocol，
不自动部署原库或重导正式输出。

## 52. 表达用途先裁决、结构槽后填写

ROLE-ARBITRATION-01.v1（2026-10-24），父5bc2ee9，tag role-arbitration-01-v1。
现代profile复用RolePlan；Event/flat13字段和编辑policy兼容。next_to是既有
target_relation的新取值，表示邻接参考位置，不是direction，也不是goal。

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

to后既有词形知识中的原形、身体同形词或受审carrier，缺乏名词用途证据时不能当
空间目标。to his hand/to his face、身体词+height/level/length仍沿旧名词处理。
未决用途不向前一个核心捐献target；识别用途句式不新增动作，也不证明用途已执行。
已经选中的子动作继续拥有自己的论元；未决来源追溯按当前Event窗口裁剪，
不把后续无交集的用途记为本事件来源。

已选中的受审动作名核心只认领一次闭合carrier/name表达，退休重复轻载体；不放宽
动作准入，已有完整工具/用途receipt优先。相邻提及+gerund只认领闭合提及范围，
不吞掉后续真正有限动作。完整保持身体属性upright复用manner_state/maintain_pose，
协调arms bent不另发bend；真实bends his arms仍保留动态核心。

没有新动作名、姿态家族、身体prior或编辑权限。新upright保持来源仍blocked；每次
编辑继续检查provenance/capability及实际status。默认legacy/macro行为保持；升级
重建context/ref/plan/export/cache，原文取caption/raw_local_text，原文导出见§41。

见[交接](context/ROLE_ARBITRATION_HANDOFF.md)、[开发复核](context/ROLE_ARBITRATION_REVIEW.md)、
[验证状态](context/ROLE_ARBITRATION_STATUS.md)。完成须核对acceptance/final_gate的
COMPLETE。60条只是局部开发目标，不作全文或总体准确率；一般用途事实性、主体
附着、动作名数量及未登记活动具体身份仍未完成，不自动部署或重导正式输出。

## 53. 已认证动作名词的数量

NOMINAL-QUANTITY-01.v1（2026-10-24），父3cd0b86，tag nominal-quantity-01-v1。
已登记且闭合的carrier/name动作NP向原repeat_count writer提供数量，不按最近数字
猜测，也不凭数量新增未知动作。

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

新数量保留完整原文短语与精确位置，但仍blocked。原legacy count_times编辑与英文
数字词形保持；现代profile不因此继承该renderer。无新Event/flat13字段、动作词库、
身体prior或编辑policy。当前lexical_carrier活动论元没有动作数量许可。

明确正整数与物体数量、度量、重复层次分开。three squats twice、two sets of three
steps不任选一个数或计算乘法；未支持/未决数量缺省不等于0或1。local窗口可能缺少
外层组数，须解析完整caption；未决计数记录可在GroundedEvent.history查看。受审物体
NP也接受基数前缀，two wooden blocks不当block动作。

升级重建context/ref/plan/export/cache，保留caption/raw_local_text，原文导出继续§41。
见[交接](context/NOMINAL_QUANTITY_HANDOFF.md)、[开发复核](context/NOMINAL_QUANTITY_REVIEW.md)、
[验证状态](context/NOMINAL_QUANTITY_STATUS.md)。完成以acceptance/final_gate COMPLETE
为准；50条局部目标是开发样本，不是总体准确率。动作语义族具体化与plank仲裁仍需
继续，不自动部署原库或重导正式输出。

## 54. 语义族动作名与论元短语归属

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

复用原action_names配置新增9练习族：row、pull_up、pushdown、dip、curl、
sit_up_exercise、deadlift、mountain_climber、jumping_jack；后者已有别名，统一名词
知识和表达范围。sit_up_exercise是腹肌练习，不把姿态起身自动改成它。
11器乐族沿既有play_guitar机制：drum、flute、violin、accordion、saxophone、trumpet、
harmonica、bagpipes、cello、clarinet、piano，core为play_<名称>。drum kit/hand drums
与drum同族；大小、设备/握法等不逐个造core，原短语保留。

实际play锚点用于旧身体/方式绑定，论元内部short/small/hand不变成动作style、
manner或部位。动作NP数量仍可定位但blocked，乐器数量不当活动次数。新名称不
自动授权身体绑定、编辑、反义替换或新finite动词；外部明确with left hand及后置
slowly沿原策略工作。capability=candidate仍须实际rewrite校验；plays slowly a flute
可提取slowly，但当前原范围保护会拒绝编辑。双臂也不允许任选一个分量侧换。

完整in a row复用副词短语归属，不发划船Event或空间target；rows a boat保留。
空间复数集合的of补语提供名词证据，between two rows of chairs不发划船；
in a row of chairs不误当完整副词短语，但不宣称所有这类物体/空间角色已覆盖。
保持legacy/macro与Event/flat13字段，现代profile可能新增/具体化core并改变窗口。
升级须重建context/ref/plan/export/cache，保留caption/raw_local_text，原文导出见§41。

111局部检查包含3项收窄后的兼容边界；原sit up核心统一、head stand含义及
rowboat上下文静态sit判定3个姿态目标仍待办。26自然例来自已曝光开发池，不是
独立准确率；旧gold、修订和失败均保留。layup载体/数量和plank姿态/物体是下一批。

[交接](context/SEMANTIC_FAMILY_HANDOFF.md)、[复核](context/SEMANTIC_FAMILY_REVIEW.md)、[状态](context/SEMANTIC_FAMILY_STATUS.md)。

升级重建局部偏移：一项jumping-jacks速度替换的caption绝对patch完全同，local_span
因窗口纳入does显式迁移。验收分别重算两坐标系并核实际切片；不直接套用旧local_span。

首次分析建议allowed_verbs=None；固定allow-list按规范core过滤，如需保留play_flute、
pull_up等新概念，应同步纳入这些名称，不会自动按旧play/pull别名放行。

## 55. 词汇载体中的动作名及数量单位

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

同一个动作名可用轻载体或词汇动词实现：performs a layup与shoots a layup都为layup；
shoot/throw只对已注册配对有效，不对任意后续名词授权。新增layup、jump_shot、jab、
uppercut四个名称，复用原配置；前两个实际载体shoot，后两个throw，保留真实动词
锚点以沿用已认证论元语法。轻载体继续按原动作名锚点，不能跨版本复用event_ref。

action_names.v1可选nominal_role为action或argument。前者允许已认证动作名作为
原repeat_count的数量单位，并进入原提及保护；后者只细化所注册活动，不因数词而
获得动作次数。旧非lexical成员缺省action，旧lexical成员缺省argument，旧配置不
自动扩权。argument包括原tug-of-war等活动论元，不能简单等同物体词性。
lexical_carrier在混合carriers中只对相等载体生效；新载体须为冻结词形表已有base。

另有共享可选carrier_forms（本版shot→shoot），只在已认证命名NP的有限框架中
使用，不进入普通finite规范化，shot glass/splash shot保留父版处理。不能据此认为
所有shot或过去式都已解析；未匹配名称的shot a basketball仍保持父版能力。
全局登记该形式产生反例的尝试已撤回并保存，当前lexical_forms配置与父版一致。

three layups是动作次数，two flutes是论元数量，two handed中的two是身体构词量；
这些不相互代替。新计数来源可定位但blocked，a不推一次、多层数量不乘算；single
等未支持表达的次数槽缺省不代表零或一。新名不自动获得身体prior或编辑许可。
仅在原编辑policy证明绑定后可替换：本版1条真实jab绑定由拒绝变可编辑，逐项
复核同一left hand明示来源、唯一字符patch及其他槽；旧成功编辑保持，不传播。
动词与动作名之间的slowly可提取，原protected_trigger_expression仍会拒绝编辑。

56条局部检查与6条明确待审目标分开；自然16个代表来自已曝光开发池，包含组合、
drill及用途等不能仅凭邻近词认证的线索，不作独立准确率或完整gold。使用指南
§54能力保持，Event/flat13无新增结构；新名称需纳入固定allow-list，首次扫描建议
allowed_verbs=None。升级重新解析context/ref/plan/export/cache与局部坐标，原文取
caption/raw_local_text，源文本导出继续§41。原部署库及正式输出没有自动更新。

[Handoff](context/EVENTIVE_ARGUMENT_HANDOFF.md), [review](context/EVENTIVE_ARGUMENT_REVIEW.md), [status](context/EVENTIVE_ARGUMENT_STATUS.md).

动作名编译缓存同时关联动作名和词形表内容，避免同进程更新后沿用旧资格校验。

## 56. 完整姿态名称、转换与实体义

当前POSTURE-SENSE-01.v1（2026-10-25，父257dfb6，tag posture-sense-01-v1）。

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

plank/headstand/handstand加入原姿态族，族数7→10。动作名、明确持续姿态和动作的
源/结果/方式状态，复用原core/static_core及三个state槽；Event/flat13不增加结构。
head stand、hand stand作为完整名称，不拆内部stand或给身体slot自动填head/hand。
sit up使用sit_up，腹肌名词练习仍为sit_up_exercise；地点和-ing不推全程静止。

同一posture_concepts.v1的nominal_forms支持1–4词；没有held词形的命名姿态可留
空held_forms，但必须有nominal_forms。state值沿用原held形式，没有时用core。
配置形式参与动作名缓存键及运行指纹；新增配置必须有正反例，不自动授予身体
prior、编辑或反义权限。允许的动作载体仍要通过已实现且闭合的原NP框架。

object_homograph=true使裸hold a plank不强判姿态。显式姿态head、注册side plank、
已实现do a plank和证实自身支撑展开的结果可识别；walk自己的手/足out to a
plank要求完整走廊，普通move hands to、walk to、walk feet up to不获得此许可。
材料描述与闭合完整名称供同一个实体判断，foam head stand/wooden head stand
整体保留，内部stand不发Event。该机制不宣称解决所有plank的歧义。

65局部目标与4待审自然组合目标分开；69人工判断入库，5固定变化逐条复核，
都是曝光开发文本。旧F2六个复合目标保持未认证，不报总体覆盖率或完整gold。
新state和名词次数可定位仍只读；state来源挂在/slots/source_state/0或result_state/0
整条记录，不保证/value叶子。既有基础改写继续按policy/capability/绑定证明使用。

首次建议allowed_verbs=None；固定allow-list需主动接受新core。升级重建context/ref/
plan/export/cache和局部坐标；原文用caption/raw_local_text，源文本导出沿§41。
原部署库及正式下游未自动更新。下一冻结独立释放合同后再用新预留验收，旧12
不能再次称未见；工作版回退257dfb6，保留人工/曝光/失败记录。

[交接](context/POSTURE_SENSE_HANDOFF.md)、[复核](context/POSTURE_SENSE_REVIEW.md)、[状态](context/POSTURE_SENSE_STATUS.md)。

## 57. 修饰范围与名词短语边界

EXPRESSION-SCOPE-01.v1（2026-10-25），父c30eaa3，运行父3da5c6a，tag expression-scope-01-v1。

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

先证语法修饰范围，再由原语义规则决定核心。明确限定词＋形容/分词前缀＋有界
闭合NP可保护controlled/focused等修饰，即使具体名字尚未知。它不会自动注册
pirouette，不强补perform，也不把已有dance/waving名词动作压成修饰。原实体/
名词头/后续语义认证路径优先，普通finite controls/focuses仍保留。

underwater/underground/indoors/outdoors/overhead按处所状语提供NP后边界证据，
不入manner/direction；要求其后闭合或合法连接，未知compound头不放行。它们
保持在trigger/name之外且保留于raw_local_text。前置overhead squats与后置位置
不同，indoor/outdoor也不混用。范围仍有界，内部逗号沿原限制，不保证通用英语NP。

Event/13业务slot和公开provenance/rewrite接口未新增字段；新内部语法记录不授予
主体事实性、身体或编辑许可。动作名、词形、姿态资源、身体prior、编辑policy均
与父版一致。未知名字未提取时仍需保留caption，不把缺失Event当作没有动作。

63局部目标通过；另4本批目标、F2六项与姿态四项待审，合计14开发回放输出
不变，原目标尚未认证。70人工判断入库。固定池两条文本变化：去掉controlled
伪control；将quick waving motion的文字归回wave。仅在已有唯一NP核心时，
语义绑定后才补原文窗口前缀，核心trigger范围不变。旧三布局沿原reader将slow从control归回roll、quick从raise
归回wave；v2两布局不新填这两个manner，不借语法证据造未知核心。
一条旧成功局部侧别编辑随窗口缩短，绝对right→left补丁、目标核心和槽均相同，
整句模式原拒绝保持。初版回归、首次全测失败和元数据拒绝均保留，不改历史gold。
63通过不是命名活动召回率；breaststroke/pirouette身份、rolling ball归属和复杂
状态仍未解决。

原编辑按policy/capability用完整caption调用；3新程序探测2个字面侧别成功、1个
新次数来源拒绝，不构成独立人工反事实质量证明。升级重建context/ref/plan/
export/cache及局部坐标；原文用caption/raw_local_text，源文本导出沿§41。
原部署库及正式下游未自动更新。剩余预留186+186，本批没有再释放。

[交接](context/EXPRESSION_SCOPE_HANDOFF.md)、[复核](context/EXPRESSION_SCOPE_REVIEW.md)、[状态](context/EXPRESSION_SCOPE_STATUS.md)。

## 58. 完整身体补语与状态归属

STATE-SCOPE-01.v1（2026-10-26），工作父44595a8，运行父6acb97d，tag state-scope-01-v1。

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

先证明完整解剖head和补语范围，再退休静态修饰候选，最后绑定保留核心/身体/状态。
with身体补语、直接维护及配置协调复用有界关系/引用闭合，避免前一伪elevate/clasp
抢走后一arms/feet。显式being过程保留动作及其身体，不再同时把该身体赋给walk。
实际folds/extends、while/then动作仍保留；未知尾、否定和外施事不获新静态许可。

前置修饰须以完整身体head闭合。gloved hands只保护形容位置，不发明姿态；hand
movements不当解剖head。沿用配置归一及source_state/result_state/manner_state，
公开Event/13槽不增。没有新增公开谓词图、动作名/词形/姿态知识、身体prior或编辑
policy。静态extended的forward保留在raw_local_text，不填walk.direction或新嵌套槽。

新状态身体组成及role_bound_configuration_process来源在caption/event_local两种
scope都capability=blocked。复数arms的双侧组成是derived，不能伪称字面left/right；
原有来源仍按原policy/capability使用。可以定位不是安全改写的充分条件。

46局部控制通过，固定1218文本中5实际变化均有局部人工复核，legacy/macro无变化。
完整3051测试中3040通过、11旧预期失败。51新增判断保存。side请求1204→1202，
10新增/12退休均为拒绝请求；严格清单核对，原159局部及62整句成功文字/补丁保持。
manner133/44、speed57/25，旧LR582、前后2172及E1默认5941继续保护。这些是曝光
开发检查，不是语料准确率或最终HVP。

原分母保持：主目标77/93、反例21/22、输出后1/7、绑定2/2分别报告；未认证stretch
活动内部的状态尚未全解。对象attached/rolling ball、维护活动身份及词形家族留B/C，
旧14待办输出不变且原期望保留。没有新预留释放，仍186+186可供未来独立验证。

升级须重建context/ref/plan/export/cache及局部坐标。原文用caption/raw_local_text，
源文本导出沿§41。原部署库和正式下游输出未更新。回退44595a8时继续保留人工、
曝光和失败历史。

[交接](context/STATE_SCOPE_HANDOFF.md)、[复核](context/STATE_SCOPE_REVIEW.md)、[状态](context/STATE_SCOPE_STATUS.md)。

## 59. 完整对象短语及内部修饰归属

OBJECT-SCOPE-01.v1（2026-10-26），工作父241a8d9，运行父7aff8c6，tag object-scope-01-v1。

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

限定词、描述前缀、名词head和闭合边界共同证明有界对象短语，不再只看分词是否
紧邻限定词。其内部slowly/clockwise、关系及身体引用由同一范围保留；attached/
looped/opened/filled不另发人物动作，也不将目标/身体状态送给hold或walk。实际
有限谓词、while/and/then、显式being过程及已认证动作NP沿原路径；未知尾、外施事
和有歧义的人物归属不给新许可。

复用现有NP receipt及blocked，没有新增公开字段/对象图/第14槽、动作名/姿态/
词形JSON、身体prior或编辑policy。已有颜色类共用，原非谓词成员不变。未作为
业务slot表达的对象属性仍保留在caption/raw_local_text。语法不能单独把未知维护
活动当物体：standing split及paddling stroke的活动身份与原残余错误留给后续C。

49局部控制通过，2施事例子待审；固定池4真实变化全局部复核。完整3101测试中
3090通过、11旧预期失败。两条历史技术边界按原注释/原reader继续验证，另有新
生产目标，不暗改语义gold。52判断/7批已保存，其中验收后1条旧待办复核由补充
Run单独核验，不回填49分母。

整句side每profile1202/62、局部1202/159、manner133/44、speed57/25及默认E15941
保持。新提取不授予编辑，继续按profile/policy/capability检查。3个程序探测保留
1旧字面侧别成功、拒绝2方向请求，不等于独立人工反事实验证。原开发目标84/93，
另22/22、1/7、2/2分别报告，维护活动和词形等原目标仍待解决。旧14待办12输出
不变，2改善的局部范围已核，不宣称全文正确。

升级须重建context/ref/plan/export/cache及局部坐标；源文本导出沿§41。没有部署、
正式重导或新预留释放，仍186+186。回退241a8d9时保留人工/曝光/失败历史。下一
维护活动身份、具体动作名词/活动短语家族，冻结新实现后再做新的独立验证。

[交接](context/OBJECT_SCOPE_HANDOFF.md)、[复核](context/OBJECT_SCOPE_REVIEW.md)、[状态](context/OBJECT_SCOPE_STATUS.md)。

## 60. 维护型活动身份与姿态修饰

MAINTAINED-ACTIVITY-01.v1（2026-10-26），父a54db37，tag maintained-activity-01-v1。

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

原动作名成员可选maintenance={core,carriers}，单独声明可维持活动及兼容载体；完整
NP与已审知识共同证明后才能退休轻hold/keep/maintain。首批stretch、pose、balance；
balance不等于全身静止。裸position、hold a balance、未知名称/实体尾和未闭合并列
不获新许可。活动NP中的注册姿态词入现有manner_state；后续实际转换保留核心。
没有新公开图/slot、身体prior或编辑policy；新可定位来源仍blocked。

67局部控制通过；3182测试中3171通过、11旧预期失败；固定5变化全局部复核。
70判断/10批已保存，原前提/修订/失败均保留。升级须重建context/ref/slot路径：状态
可能由索引0移到1。原成功侧别/方式/速度/方向文字补丁保持；不代替独立人工Validation。
下一具体动作名/活动短语、词形风险及冻结后的新独立验证。未部署或正式重导。

[交接](context/MAINTAINED_ACTIVITY_HANDOFF.md)、[状态](context/MAINTAINED_ACTIVITY_STATUS.md)。

## 61. 完整动作名称、类型与名词短语修饰

NAMED-ACTIVITY-01.v1，2026-10-26，工作父db335f3，运行父7a3f261，tag named-activity-01-v1。
推荐显式slot_lean_v2；默认legacy_v1不变。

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

既有action_names资源统一编译完整名称的core和类型，再交给名词frame；不让较短kick/
walk先消费内部词而丢类型。breaststroke/spinning kick仍是kick，reverse lunge仍是lunge，
action_type沿原机制在v2写manner，不加回style字段。bird_dog、elephant_walk、pirouette
保留专用概念；step-up/sit-to-stand归step_up/sit_to_stand，paddle/paddling stroke归paddle。
保持standing split/downward dog沿maintain_pose+类型，不新造姿态有限动词或第14槽。
这仍是离线审过的名称知识，不能识别任意未知动作名词。后续在action_names_v1.json添加
名称/forms/carriers并复跑局部目标、实体反例、有限词形与编辑检查；新JSON与compiler必须同版。

同一已证NP共享类型、方式和名称外方向前缀归属，slow pirouette/slow walk共用机制。
名称内reverse/downward/standing不自动变根direction或独立动作。明确名称之后还有实体
head的illustration/poster/card保留为物体。execute复用perform的执行载体类；demonstrate
仅整合已选匹配核心，不独立准入未知动作，也不解决玩偶/示意等施事含义。assemble/fire/
carve/glide四个审核base修词形，不引入通用补-e，不扩身体prior。扁平Event、13业务槽不变。

81局部控制全过；3273测试中3262通过、11原预期失败。七布局各1218条：legacy/macro零变化；
role/lean_v1/separate_v1各20，unified/separate_v2各21，均包含于21条已审局部变化。
原C2主75/75、反例11/11、结构2/2保持独立分母；两条施事读法递延。不是总体语义准确率/
新独立验证或最终HVP。旧研究开发目标为93/93、22/22、3/7、2/2，4个输出后目标仍开放。

可定位不等于可编辑。新名词方式/方向与名称共享类型不自动授编辑许可；需看具体policy/
profile/capability。旧caption side每profile1202/62、local1202/159、manner133/44、speed57/25、
LR582/281及前后2172/638保持，旧成功文本补丁不变。重解析一致仍不证明自然语言/动作真值。

升级重建context/event_ref/计划/缓存/导出/局部坐标；shoot a layup现在使用完整触发短语范围，
即使verb/slot相同也不能沿用旧span。原词从caption/raw_local_text取。旧分离式配置在已冻结
slow clock反例仍误挂slow；推荐v2没有该问题。carving turns的组合、on a stand场景核心、
rest/yoga blocks、复杂施事与先前待办未全部解决。无原库部署/正式重导/模型/指标/HVP改变，
无新预留释放，eligible186+186。回退db335f3（运行7a3f261）时保留人工/曝光/失败历史。
下一在冻结版本上做新的独立验证，再按残差安排有界改动。

[交接](context/NAMED_ACTIVITY_HANDOFF.md)、[复核](context/NAMED_ACTIVITY_REVIEW.md)、
[状态](context/NAMED_ACTIVITY_STATUS.md)。

4条LR记录因新增large事实改变source_ref内部编号；同一字面来源/owner/坐标及补丁经最终
门禁证明，编号不能跨版本复用。最终证据是delivery_v2/final_gate_v2。

## 62. ACTION-NP-01.v1：完整已知动作短语与编辑资格

复用已登记动作名、别名、轻动词载体、词形和共同quality分类，保留完整已知NP；
`assisted pull-ups`不再误发assist，`slow neck stretch`及`fluid signing motions`
的既有核心/质量接回共同入口。解剖限定的语法范围、动作身份与身体绑定许可分开。
接口、13个业务槽、两种generic_body_motion分支不变，没有新词库/WordNet或编辑许可。
名义质量可追溯但仍blocked；`expression_span`可包含完整NP，`core_anchor`保持原锚点惯例。
`body_parts`缺省或`parts_hint=[]`表示未认证的身体信息，不代表其余肢体静止或无关；
只提一只手有动作，也不能据此填写另一只手静止。capability候选信号不等于整句编辑许可。

识别更完整可能使旧整句编辑资格被保守撤回。下例新增deadlift无认证身体范围，不能
凭single leg断言它与手无关；整句拒绝不等于证明原句自然语言无法改写。独立的
`event_local`结果仍是局部产物，不能当作已验证整句。只改指定词，不交换其他肢体状态。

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

固定池两种compact布局各1202个整句侧别请求，成功62→61；同一来源的1项撤回经冻结
父源码及同目标/同来源证明单列，其他旧成功文本和补丁保持。局部1202/159、方式133/44、
速度57/25、方向及旧默认保持。保留2个已登记旧反例：未知head前分词、高层实体尾。
它们不因其他测试通过而结案；不是全数据集准确率。重建上下文/缓存/导出，event_ref
及内部来源序号不跨版本稳定。旧原始标注、失败Run和资格记录不可覆盖。
完整证据/限制见`context/ACTION_NP_HANDOFF.md`、`context/ACTION_NP_STATUS.md`。

## 63. POSTURE-NP-01.v1：源与结束姿态短语归属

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

推荐的slot_lean_v2仍为平铺13业务槽。完整姿态NP的语法范围与实际发生、actor控制分开；状态来源可定位仍不可编辑。真实转换保留，未知身体姿态不编造身份、部位或目标。完整验证状态与尚存缺口见context/POSTURE_NP_HANDOFF.md及context/POSTURE_NP_STATUS.md。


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

现代布局保留已认证且受守护的完整动作NP语法，退休动作的部位、方向、次数和方式不能移交存活动作。本批仅C1a范围修正，仍为13业务slot、原编辑许可；C1b类型/名称知识待下一批。限制与验证状态见context/NOMINAL_SCOPE_HANDOFF.md及context/NOMINAL_SCOPE_STATUS.md。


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

动作类型保留基础核心，v2仍投影到manner；按provenance的semantics.kind区分action_type与普通方式。证据可以是完整名称短语，保持blocked，不自动授类型编辑。四项名义登记只使用兼容载体；仍为13业务slot、原body prior及编辑许可。限制与验收状态见context/QUALIFIER_KNOWLEDGE_HANDOFF.md及context/QUALIFIER_KNOWLEDGE_STATUS.md。

## 66. COMMON-NOMINAL-HEAD-01.v1：共用名词短语中心词证据

现代布局的宾语/空间读者共用既有NP证据：curl diagram、tap dance studio保留完整
原词范围，不从内部另立动作。真实名词动作和有限动词仍保留；中心词存在竞争
动作候选时，仍需材料描述或已审名词域等独立证据（保护kick spin，保留foam
stretch board和kick drum的器物义）。rock普通名词义仍需具体语法域支持。
不增加公开slot、身体prior或编辑权限，默认legacy入口仍采用原布局。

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

上例由更准确的核心与论元归属恢复既有compact_side_v2路径，不增加writer。
每次编辑仍检查status；识别到字面词不代表可独立改写。跨版本重新建立ctx、
event_ref、导出和缓存，记录版本/options/source，不强套旧事件序号。

实际验收结果和已知边界见[交接文档](context/COMMON_NOMINAL_HEAD_HANDOFF.md)与
[发行状态](context/COMMON_NOMINAL_HEAD_STATUS.md)。局部目标不是全文准确率或HVP。
prepare/arrange、弱载体tap dance、adjustments、复合动作及协调静态姿态仍是后续
任务；原部署目录和正式6717271训练输出保持。


## 67. CONCEPT-ADMISSION-01.v1：完整名称与有语法依据的作用域

现代布局在兼容载体和完整名称证据成立时创建动作概念，不先要求同名的词级候选。
完整NP边界分别处理动作外层、器物中心词及重复尾部；prepared person人物修饰与
preparing to perform准备补语不同。已证明的有限协调动作与继承守护的非有限补语分开。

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

仍使用原flat Event和13槽、公开入口、body prior及编辑policy。非定量重复不造精确次数；
新增提取不自动授编辑许可，调用既有rewrite接口时仍核status和provenance capability。

切换版本时重新解析caption，重建ctx、event_ref、导出和缓存。完整名词名称可能改变
core锚点，例如paddling stroke从paddling移到stroke。记录版本/options/source ID，
跨版本匹配和编辑迁移必须核原词来源，不能仅用verb/local_text或事件序号强套。

实际完成的门禁和限制见[交接](context/CONCEPT_ADMISSION_HANDOFF.md)及
[发行状态](context/CONCEPT_ADMISSION_STATUS.md)。局部目标不是语料准确率或HVP。
裸复数目的宾语、工具/身体许可、普通准备谓词作用域、完整姿态名、adjustments及
复合粒度仍有待办；原部署目录和正式6717271训练输出保持。


## 68. PURPOSE-ARGUMENT-01.v1：完整宾语与受守护用途

现代profile共用完整宾语NP证明，再做用途谓词实际发生、词形准入及显式部位绑定。
手部明示可提供effector，工具本身不能推出手；物体复数/数量不等于动作或动作次数。
否定/意图沿既有guard，不因识别出动词词形便断言发生。默认仍legacy_v1。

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

公开扁平Event/13槽、身体prior、改写policy及拒绝机制保持。event_local仍只返回局部
文本/Event，不认证新全文。提取成功或来源可定位不等于获得改写许可，须逐条看status。

换版后重建Context、event_ref、导出及缓存；普通名词退休可能改变核心归属。上例block
属于器物、right hand归place；仅该旧失败来源做精确人审迁移，没有自动迁移旧成功。
不要按local_text相同或序号对齐跨版本事件。记录版本、选项、source_id及原文。

详见[交接](context/PURPOSE_ARGUMENT_HANDOFF.md)和[状态](context/PURPOSE_ARGUMENT_STATUS.md)。
局部开发目标/机械回放不是全文语义准确率或最终Human Validation。未知mass用途、完整
姿态名、前置方式、复合粒度继续推进；原部署库及正式6717271训练输出不改。
