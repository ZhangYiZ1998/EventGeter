# ACTION-USE-01.v1：下游交接
2026-10-23，父db86eef（运行父d5370de），tag action-use-01-v1。只工作候选，不部署原库/
正式6717271，不重导训练数据或改模型目标/指标。原库仍SLOT-EDIT-02.v1。

## 用法与实际输出

没有新公开API/slot/图，推荐显式role/lean配置；默认legacy及macro保持原行为。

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

描述的lunge/jumping jacks不证明实际执行。同句后面的真实动作按各自span保留，且描述
部分的次数/身体不会倒灌前walk。只有完整提及NP被认证时，描述/讨论/提及carrier自身
也随之退休；不是全局禁止describe/discuss/mention或某个动作lemma。

## 机制和兼容边界

既有action_nominal_frames仍先识别强动作名；候选齐备后，同一函数仅补提及用途，
复用实际已准入candidate的精确表达起止/语义head（含alias和弱词形），不增加执行
动作准入/词义表/部位先验。同一kind=mention receipt控制carrier/内容退场和RolePlan
预留，位置在attribute/window/slot/回指恢复之前。内部mention_candidates参数不是
新的Event字段/附属谓词/下游结构。冲突候选身份或跨越证据范围不认证。

只支持有界、闭合的直接名词化表达；原unknown compound/PP/how-to/relative/引语/指代
门禁保留。明显and/or＋限定词/数量引出的未建模并列NP不认证部分topic，不能只删
前半就假称完整。明确另一人物或真实后谓词只在原有限边界有据时保留，不证明一般
actor/assertion完备。弃权可能保留旧伪核心，不等于它们被认证为实际动作。

flat13、Event接口、编辑policy/renderer/传播/依赖不变。提取成功不自动可编辑；
source/result仍非独立编辑槽。升级必须重建context/ref/plan/export/cache，不跨版本
复用ordinal/ref。local_text仍规范化、raw_local_text仍原文窗口；提及排除并不承诺
把所有话题文本从前一个local窗口删掉或将它改成独立完整句。自然语言/正负同视图及
SOURCE-TEXT-EXPORT-01.v1见USAGE §41。

## 验证、证据与限制

25初始目标13→25过；次轮4先声明后1失败（部分并列提及），共享闭合规则收紧后29/29。
另2技术条件与三profile检查包含在专项32内，不重复计数。固定1218七布局无Event变化、
lean v2仍3189，不夸称自然池准确率提高；真实变化审批为空数据清单，不造空人工batch。
父29构造输入15不变/14变化，含旧判断复用，不是独立真实样本或人口比例。

完整测试2232/2221/11EF：Parser1947、foundation60、tools225；87冻结源。旧caption侧别
两profile各1204/61、local1204/158、manner133/44、speed57/25、LR582、前后2172及
E15941的逐项结果以acceptance_v1及final_gate_v1 COMPLETE/summary为准。历史speed
两处source映射继承严格复核，本轮没有新迁移/成功率主张。原文导出组件保留并重验8
布局、固定raw/traced、37隔离-S/篡改拒/3文档例；原14hash不动。运行冻结后不改源码。

人工+29/2batch，2998原始/2340规范化文本，含重复/局部/构造，不全独立gold；释放85，
无新原始数据/动作/留出。证据artifacts/action_use_20261023_：baseline1、candidate1、
countercheck1（1失败保留）、candidate2最终；其余source_freeze/acceptance/编辑与方向/
legacy回放/parent_comparison/delivery/final_gate均v1。回退db86eef或运行d5370de，
人工/gold/Run/曝光不回滚。下一独立批审series/set-of的语义头与限定窗口，再正向动作名
知识；burpee、ballet窗口、一般主体/指代/协调仍有缺口，不制定最终Human Validation。
