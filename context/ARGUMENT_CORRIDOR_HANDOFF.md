# ARGUMENT-CORRIDOR-01.v1：下游交接
2026-10-23，父770b335，tag argument-corridor-01-v1。只工作候选；原库仍SLOT-EDIT-02.v1，
正式下游6717271/PREDICATE-ROLE-01.v1未部署、未重导，不改变训练目标/指标。

## 接口与实际例子

原接口和flat13不变，显式推荐slot_lean_v2。不是新API/附属谓词/公开关系图。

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

source_state说明执行者的起始姿态，不是一次sit动作。rise仍是实际转换；第二次throw
不继承坐姿。local_text继续规范化，可能含sit position；自然语言用raw_local_text及
原caption，升级重建context/ref/plan/export/cache；旧ordinal/ref不能跨版本套用。

## 机制、边界与编辑

次数writer和姿态论元corridor共用内部_repeat_adverb，支持原有once/twice/thrice及
数字/数词＋原有more/additional等＋time(s)，不改变原次数策略/trace rule。它识别片段，
不证明归属或尺度语义。corridor完整消费至姿态PP，最多一个次数、直接论元和身体工具；
不跨标点、未知词、旧purpose/mention预留。旧body/reflexive路径保留。

新增普通宾语只有限非指代thing pronouns（something/anything/everything），仅from
且正向执行者控制框架：已有CONTACTS族及throw/toss/hurl/catch。它是语法控制知识，
不是部位先验、动作词表或非动词名单。lift/lower/move的对象姿态歧义、人物/未知NP、
it等指代、修饰后缀、from-X-to-Y不借此放行；in/to/into不新增placeholder许可。
未认证姿态仍可能有旧独立候选，拒绝错误绑定不等于该句已全部正确。

无新增编辑权限/renderer/传播；source/result仍不能独立编辑，新manner_state不会因
提取而自动可改。次数/其他编辑用既有policy，不承诺所有已提取值可编辑。旧成功文本/
patch逐项保持；manner133/44、speed57/25只是继承ENTITY-NP两处slowly归属纠正，本轮
没有新增编辑成功或迁移。原文导出SOURCE-TEXT-EXPORT-01.v1保留，正负必须同视图。

## 验证与证据

30局部目标（25首轮＋4次轮＋1真实差异复核），不是全文gold；技术一致性与三profile
检查包含在专项32测试中，不重复计数。固定1218五role/lean布局仅1已审变化：M009043:l002，
sit7退休、throw2源姿态及窗口恢复；rise11/throw13不变。lean v2 3190→3189，
legacy/macro及旧评分保持。83父冻结文件基础新增1专项，84冻结源。完整验收与交付结果
以artifacts/argument_corridor_20261023_acceptance_v1及final_gate_v1的COMPLETE/summary为准；
历史源/人工/失败Run不抹除。人工+30/3batch，2945原始/2309规范化，不全独立gold，
无新留出（85）。原库14hash保持。回退770b335/entity-np-01-v1，证据曝光不回滚。

下一先审既有动作名/carrier的语义头与用途知识，再衡量动作名正向扩展。未知NP、一般
主体/断言/指代窗口、box/burpee/协调仍有缺口；不宣称自然语言/动作准确率或最终人工
Human Validation Protocol。详见CONTRACT、REVIEW、STATUS和USAGE §45。
