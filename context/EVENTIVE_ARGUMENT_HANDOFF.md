# EVENTIVE-ARGUMENT-01.v1：动作名词角色与载体实现

2026-10-25；父ce6712f，tag eventive-argument-01-v1。以acceptance/final_gate的COMPLETE为完成凭据。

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

配置维护时保留原schema/posture_carriers/phrases等字段；以下是新增字段片段，不能覆盖全文件：

```json
{"carrier_forms":{"shot":"shoot"},"nominal_names":{"layup":{"core":"layup","forms":["layup","layups","lay-up","lay-ups"],"carriers":["do","perform","repeat","shoot"],"lexical_carrier":"shoot","nominal_role":"action","body_carriers":[]}}}
```

新增成员需先审对应载体、动作单位、别名及正反例，运行前冻结；不凭词形表或
名词存在而认证动作/编辑，不按机器上的NLTK/外部词典改变运行行为。
开发资料EVENTIVE_ARGUMENT_CONTRACT/REVIEW/STATUS在最小运行包外；本交接和使用指南随包。
预留累计仍12曝光，两层各194未释放；回滚ce6712f不抹人工/曝光/失败记录。

动作名编译缓存同时关联动作名和词形表内容，避免同进程更新后沿用旧资格校验。
