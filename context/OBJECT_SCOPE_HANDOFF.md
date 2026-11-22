# OBJECT-SCOPE-01.v1：对象短语的完整归属

2026-10-26，工作父241a8d9，运行父7aff8c6，tag object-scope-01-v1。
交付完成凭据是本版acceptance与final_gate的COMPLETE；仅更新working副本。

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

完整确定NP的描述前缀、名词head和闭合边界共同证明对象用法，不能只看分词是否
紧邻a/the。slow/red/metal/quickly/clockwise隔在限定词与分词之间，也不能把物体
的rolling/spinning当成人物动作。前缀中的方式/方向由同一范围保留，不流入hold。
对真实slowly rolling a ball、while/and/then谓词及已认证动作名词框架保持原路径。

已闭合对象后的attached/looped/opened/filled关系按同一NP/引用范围认领，不单独
发人物动作，也不把内部to horse/on table/around feet送给主动作。完整身体引用
只作对象关系的引用，不推人物的活动身体或姿态。that后从句、being过程、外施事、
未知尾与否定不会被新静态语法吞掉；它们仍可能需要后续施事/事实性判断。

实现复用object_nps、原成员退休和blocked，没有新公开对象图、字段或第14槽。
旧bare/plural路径保留；新增确定NP和引用共用有界reader。-ed词先判head还是修饰，
long green screed、weighted sled不会靠scre/sl黑名单修补。既有颜色类提为共享
COLOR_SURFACES，原NON_PREDICATE_SURFACES的成员不变；词形/动作名/姿态JSON不扩。

语法不能单独证明未知活动是物体。维护中的standing split、展示框架的paddling
stroke需活动身份判断，不能凭-ing+名词抹掉实意核心；此类原输出只作兼容保留，
不宣称原拆分及方向绑定已经正确。真正持物hold继续保留，源/结果/方式状态仍沿
现有设计。没有新增编辑policy、身体prior或未知动作许可；既有编辑仍需profile、
policy、capability及其独立绑定检查。可解析的新范围不是自动编辑授权。

49个局部控制通过，2个施事/人物宾语待审不计分。固定1218文本中现代五布局各4
变化，均为RoMo L1：两条牵绳关系、一条桶/绿叶、一条weighted sled。push获得原
明示forward，后续drive/lean保持。legacy/macro无变化。不得以这些局部复核认证
整句其他词义、主体真值或总体召回率。

两条旧技术边界有显式迁移：NS:B03 walking stick的“当时只准复数head”和IF:C11
painted stick的“当时未知副词不能闭合”。原判断不改，以原bare reader继续验证
历史能力前提；新OS:H01/H02在未屏蔽的新生产路径分别检查对象/工具范围、核心及
方式不泄漏。只适用于完全相同的记录/策略/原注释，不跳过其他旧反例。

验收时51新增判断/6批，库3880原始/3053规范；验收后XS:R02再存1判断并由补充
Run核对，合计52/7批、3881原始/3053规范，49控制分母不变。此前研究原93/22/7/2分母和
原独立46均保留，当前开发回放见STATUS；held lunge stretch、具体动作名称/词形、
维护动作身份与复杂施事仍有缺口。下一直接C，不继续无界扩展本批语法。

全测试3101/3090/11旧EF，原caption1202/62每profile、local1202/159、manner133/44、
speed57/25及默认E15941保持。原研究84/93，另22/22、1/7、2/2，无丢失；原14待办
12输出不变、XS:R02/W04两条局部目标5项核过，其他目标仍未认证。273父源变化范围、
274新源冻结及38包由acceptance/gate核实。升级应重建context/ref/plan/export/cache及局部坐标；无跨版本稳定event_ref。
原文用caption/raw_local_text，local_text仍可规范化；源文本导出沿USAGE §41。
原部署库14SHA与正式6717271输出不更新，不改模型/指标/最终HVP。

开发合同/基线/复核/状态见OBJECT_SCOPE_CONTRACT/BASELINE_REPORT/REVIEW/STATUS。
无新预留，仍28曝光、186+186可用、旧库存7。回退241a8d9恢复运行父版，继续保留
人工、曝光和失败历史。主目标仍开放，局部通过不能代表动作概念主线完成。
