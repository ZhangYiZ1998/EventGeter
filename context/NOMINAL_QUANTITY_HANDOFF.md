# NOMINAL-QUANTITY-01.v1：动作名称中的明确数量

2026-10-24，父3cd0b86 / ROLE-ARBITRATION-01.v1；候选tag nominal-quantity-01-v1。
以acceptance/final_gate的COMPLETE与summary为完成凭据，不自动部署原库或重导下游。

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

数字不是动作证据。现有action_nominal_frames先确认完整、已登记的carrier/name
表达及最终核心，才把一个正整数数量交给同一个_extract_repeat_slots writer。
不是按离verb最近的数字扫描；不扩大动作名、身体prior、姿态家族或方式词库。
新知识仍通过原action_names配置维护，数量规则不枚举squat、kick等各个动词。

支持整数数字与既有one至ten，动作名可有受审修饰、复合名称或单数集合包装。
来源保留数字至动作名的完整短语，包括三次右臂raise中的身体修饰；可以和别的
槽有重叠。新来源located但blocked，不授权整个短语替换。legacy的count_times
改写接口和英文数字词形保留，现代profile不因此继承该renderer。

当前lexical_carrier活动论元没有获得动作数量许可：two guitars数物体。度量与
未解析的组合数词不能变成动作次数：180 degree、five second、one hundred不会
误填180、5、1。冠词a也不自动推成一次。这里只处理有证据的正整数，不是通用
英语数字、断言或计量单位理解器。

three squats twice有两个重复层次，不计算乘法或任选一个数。two sets of three
steps通过既有集合语法的只读作用域证明阻止旧step分支误填3；不借这个证明新增
核心或扩大正式集合动作准入。未决信息保留在GroundedEvent.history，标量槽缺省。
local窗口可能只留下three steps；应解析完整caption，不能把单独重解析local_text
当成整句语义等价。原文仍caption/raw_local_text；来源导出继续USAGE §41。

已知物体头可接受明确基数前缀，two wooden blocks仍为物体，不是block动作；
单个数字本身不证明任意词是物体。次数短语也能关闭动作名词NP，并结束空间目标
短语，避免on one foot three times把three times吞进target。支撑部位和侧别的
完整语义不在此自动补齐。完整next to与内部形容词逗号复用原边界规则。

50条局部开发目标及1条英文数词样式修订已保存；不是总体准确率或新独立gold。
剩余预留194+194与旧库存7不消费。升级重建context/ref/plan/export/cache，不复用
跨版本event_ref。无新Event/flat13字段、编辑policy或传播；未支持/未决数量缺省
不代表0或1。具体失败和两轮反思见REVIEW/STATUS（开发资料不属最小运行包）。
后续继续动作语义族与plank姿态/物体仲裁，不把本批当全库覆盖或最终Human
Validation Protocol。回退3cd0b86不抹旧gold、人工、失败或曝光记录。
