# POSTURE-SENSE-01.v1：完整姿态名称、转换与实体义

2026-10-25，父257dfb6，tag posture-sense-01-v1。
完成凭据是本版acceptance和final_gate的COMPLETE。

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

姿态族从7扩到10：plank、headstand、handstand。动态／持续／修饰继续使用原机制：
do/perform/repeat加已实现闭合动作名供普通core；hold等明确维护框架供static_core；
from/to/in等在证实归属后写原source_state/result_state/manner_state。所有族都由
同一姿态配置供动作NP和姿态NP读取，不增加公开谓词图、子图或业务slot。

sit up登记在原sit.entry_particles中，转换core为sit_up；腹肌练习的名词核心仍是
sit_up_exercise。地点、有限词形和-ing本身不证明全程静止。sit in a rowboat仍不
据此强加sit_still；复合练习中后续sitting up的阶段结构仍没有完整认证。

nominal_forms现在支持1–4词精确名称，例如head stand/hand stand；最长完整名称
优先于内部stand和身体词。名词型姿态可令held_forms为空，但必须有nominal_forms，
无需虚构分词；source/result值优先用原held形式，没有时用注册core。配置改动纳入
运行指纹，动作名编译缓存也关联姿态形式内容；旧配置仍可读取。

plank.object_homograph=true表示还存在实体义。裸hold a plank不强判姿态；明确的
plank position/pose、注册side plank、已实现do a plank与已证实支撑展开结果按
相应原框架处理。walk one's hands/feet out to a plank可作为结果姿态证据；必须
有自己的手/足直接论元、locomotion核心及out，且整个走廊闭合。move hands to a
plank、walk to a plank、walk feet up to a plank、with hands不获得此许可。
这不是对所有裸plank的消歧保证。

材料描述＋完整名称＋闭合实体NP优先于内部谓词，用于空间和直接宾语的同一规则。
foam head stand/wooden head stand归实体，目标保留完整短语；名称本身不提供
主体、身体动作、编辑、反义或运动真值许可。新姿态名称不自动补任何效应器prior。

65条局部目标通过，另4自然组合目标显式待审；69条人工判断已入库，5条固定变化
逐条复核。都是已曝光开发文本，不能作总体语义准确率。原F2六个复合目标继续
未认证。新state和名词计数有来源也保持只读，provenance挂在整条state的/0路径，
不保证存在/value叶子。基础编辑继续沿原policy、capability及独立绑定证明使用。

使用slot_lean_v2并建议首次allowed_verbs=None；固定词表消费方须主动接受新core。
升级重建context/ref/plan/export/cache，不能跨版复用event_ref或旧局部坐标；原文
取caption/raw_local_text，源文本导出沿§41。原部署库和正式下游输出未自动更新。
当前没有扩大body prior、一般finite词表、公开slot或改写policy。

开发合同、复核、状态见POSTURE_SENSE_CONTRACT/REVIEW/STATUS，最小运行包只随附
本handoff和使用指南；不自行制定最终人工Validation Protocol。回退257dfb6，
保留人工、曝光、失败诊断和历史gold。后续先更新独立释放合同并重新冻结，再从
剩余194+194预留验证；旧12条不可重新称作独立。
