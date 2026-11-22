# NAMED-EXPRESSION-01.v1：动作名表达接入

2026-10-23，父0489ed1（运行父c8d2a97），tag named-expression-01-v1。
只工作候选，原库仍SLOT-EDIT-02.v1，正式下游仍6717271，不自动重导训练数据。
接口仍原Event/flat13/slot编辑；本批新增受控命名表达能力，不新增Event图/slot。

## 使用示例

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

支持的push-up表面形式包括pushup/pushups/push-up/push-ups/push up/push ups，
同一核心push_up；up/ups属于完整动作名，不作direction或额外modifier_text。
crunch、mime进入明确的名词动作入口；lunge/block原已有弱识别，本轮补正向知识及
完整NP范围，curtsy lunge映射lunge并保完整原文。routine是泛承载头，不是独立动作。

这不是任意多词英语解析：只匹配受审配置的有限表达，仍要符合carrier/用途、闭合
及语法边界。pushes a box up不因此叫push_up，push-up bar等高层物体head不获练习义。
新名字不自动成为finite词形，不向lexical_forms或部位prior抄入新成员。

## 知识维护与接口

原configs/action_names_v1.json、schema motion.action_names.v1保持，可选forms为
一个非空列表，每个字符串为1–4个小写token；允许词内连字符、必须含主name。
多词或连字符主name必须显式给forms，避免猜测不规则复数/短语变形。
未提供forms的旧成员继续原base/base+s/base+es行为，原12词级alias/6take保持。

```json
"pushup": {
  "core": "push_up",
  "forms": ["pushup", "pushups", "push-up", "push-ups", "push up", "push ups"],
  "carriers": ["do", "perform", "repeat"],
  "body_carriers": []
}
```

action_concepts.action_name_tables()在同一来源编译nominal_forms/mention_forms，
按内容缓存、独立副本。最长匹配先尝试，最多4次tuple查表；内部读取可只复制需要的
表，避免在每个身体候选中复制完整表达库。冲突形式、坏类型或覆盖原词级alias拒绝。
本例只是已验收知识展示，后续新增仍需反例/词义/作用域/自然验证，不开放自由LLM兜底。

action_nominal_frames复用原receipt与生命周期。name_span仅内部多词坐标，供整个
表达成为core components；不加公开附属谓词或槽。既有主体/提及/计划/否定/引语、
集合、同句前后动作及未知更高head检查保持。描述逗号仍至多一个、只在修饰词间；
确定词或受审复数head能提供NP证据，不跨carrier、head或分句边界。

body_carriers仍是独立许可。本批经自然arm blocks及左右臂/右腿对照，给block在
do/perform/repeat的显式body名词修饰登记许可（SCOPE_REVIEW记录相对于初始范围
的补充）；不固定为手，不猜未提肢体。block的实体object/instrument/reference义
进入原ENTITY_NP_USES，用语法域认证并保护head on a block，真实blocks仍为动作。
不是block专用fallback，也不能从“是动作名”推出它在任何位置都不是物体。

## 兼容与验证边界

先仅迁移匹配机制，原知识下固定1218的v2输出0delta，局部目标仍14/30；
准入后66局部目标通过（含12条机制选自然变体和6条固定变化复核）。
固定现代5布局各6条RoMo源行变化，v2 3189→3194；4处新增push_up、2处crunch，
其中一处替代旧push而非额外重复。旧显式组成动作/姿态保持，while balancing的
relation更新parallel有原文证据。legacy/macro/两套旧评分保持。完整数以STATUS/
acceptance_v2/final_gate_v1 COMPLETE为准，不把富集局部通过率当自然总体准确率。

旧side/local/manner/speed/LR/前后/E1编辑回放逐项保持。新部位名词block的3个
compact_side_v2探测仍blocked/no_editable_span；本批没有放宽writer/renderer/传播。
提取有body_parts不等于可编辑，调用者仍检查provenance和实际request状态。
body_parts只记明示提及，parts_hint是生成路由提示，空不等于无动作/未提侧静止。

原文仍raw_local_text/原caption，local_text为既有规范化视图，别用后者当自然语言
重写源。SOURCE-TEXT-EXPORT继承，升级重建context/ref/plan/export/cache，不能
跨版本复用旧event ordinal/ref或把规范化文本混入原文负例。默认profile仍legacy_v1。

## 后续主线仍要完成

本批是ROMO_ACTION_CENSUS_REPORT中A。B的play guitar/tug-of-war具体活动绑定与
tap dance整体表达、C的对象/修饰/姿态联合回看及独立验收继续进行，未声称整个
RoMo概念目标已完成。400新预留和7旧库存保持未见/未释放，final gate再核隔离。
原gold保留，旧unknown routine/weak lunge技术前提用历史fixture，当前知识另有测试。
回退0489ed1（或运行父c8d2a97）；人审/旧gold/失败Run/曝光只追加，不抹除。
