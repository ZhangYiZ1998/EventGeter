# COMMON-NOMINAL-HEAD-01.v1：共享实体中心词与动作信息保护

2026-10-28，候选12247d6，运行父0e79678 / QUALIFIER-KNOWLEDGE-01.v1。
完整验收及交付状态以COMMON_NOMINAL_HEAD_STATUS.md为准。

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

三个已有NP读者复用完整名称、描述前缀、普通中心词和闭合语法证据：curl diagram、
tap dance studio中内部动作词不再另立核心；有独立证据的限定协调成员也能一起
保留范围。that/which/where形成关系边界，不把从句谓词吞进器物范围。

核心原则是先证明普通实体用途。中心词若仍有动作候选，且没有材料描述或已审
名词域等独立证据，不能只因前面识别到动作名就判成物体；kick spin仍保留动作
信息。foam stretch board的材料证据、kick drum的普通鼓词义仍能证明器物，
drums这个真实谓词不会被全局排除。真正的performs a curl、dance move、
head stand等名词动作以及同形finite curl/dance/rock继续保留。rock的石块义通过
既有ENTITY_NP_USES在object/instrument/reference域登记，不全局禁止rock动词。

原图式、13个业务槽、body prior和编辑权限没有扩展。更准确的核心/论元归属可能
让既有guard认可上例方向明确的侧别编辑，但没有增加新的writer或兜底重写。其他
文本仍须逐条调用接口并检查status，不能由可解析、词性或字面命中推定可编辑。

推荐布局的业务槽仍为verb修饰信息；API返回的local_text是规范视图。源定位、
编辑与复现继续使用原caption、raw_local_text及traced上下文。重新导出时重建ctx、
event_ref、缓存，并记录version/options/source；不要将旧序号强行套到新版事件。
默认legacy_v1与旧HumanML读取入口不会自动采用这个现代布局。

主要开发证据：30构造/58目标从44到57，9边界反例/21目标从父14到21，另2事后/
4目标全部满足；三现代布局/两body模式一致。原NH自然24/27不变、构造15→17/18、
复用6→9/15，C0原83→84/87。目标组有复用与局部范围，不是全文准确率或盲测。

固定1218推荐布局首检发现kick spin回退，保留失败输出/精确源后修复共同判定；
最终只剩exercise ball的预期改动：移除伪exercise，将side to side归swing。动作
组合最终是否合成kick_spin并非本批决策，上例保留的拆分形式不是通用粒度标准。

waves using a jump rope现在能通过完整器物NP形成既有工具关系。原IF:A06的
“没有新复合NP证明”保护前提保留在精确历史测试；生产能力由独立新判断检查，
using a dance move不能因此被当工具，也不能由工具名推断人物手部。

维护仍沿caption_frames的共享语法和有类型词义表，不按studio/diagram添加独立
补丁。新增词义应具备上下文判断、同形真实谓词反例及完整回归；不要从名词表
推身体部位或编辑权。否定、他人、姿态及动作generic head的既有约束继续有效。

未结案：rolls it left的方向漏填、prepare/arrange身份与候选循环、弱载体下tap
dance碎片、adjustments名义化、dance move修饰及协调extended静态/动态粒度。
先完成本批正式交付，再按C2b/C2c/C3/D次序推进。无新预留释放，不改变原部署、
正式6717271、生成模型、训练目标、评价指标或最终HVP。
