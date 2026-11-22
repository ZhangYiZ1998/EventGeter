# NOMINAL-SPAN-01.v1 增量接入

2026-10-22，父095d30e，tag nominal-span-01-v1。只工作候选，不是原库或两端正式6717271部署。
完整接口仍见USAGE/USAGE_zh，本页对应§40。先运行`python tools/verify_candidate.py --root .`
核37文件SHA与实际导入来源；重建context/event_ref/edit plan/export/cache、重启worker。
不混用版本、不覆盖原始caption或正式冻结训练输出；跨版本Event数量/窗口可变化。

## 变化

一个已有object_nps证据现在同时决定已认证名词前缀内部候选和头词的生命周期；姿态/动作
概念头优先保护，不能“语法是NP就删里面所有动词”。有限复数-ing器物NP用相同算法，
不是trek/juggle/hold黑名单。语法谓词可提供名词支配证据而不一定被选为Event。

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

## 范围与用法

裸-ing NP并非自动可判断：`holds juggling balls`有较强宾语证据，`turns/moves juggling balls`
可能是同时杂耍，证据不足保留旧候选；有the可提供额外NP证据。caption_frames中的
BARE_OBJECT_VALENCE是32词的正向语法valence集合，NOMINAL_OBJECT_GOVERNORS是5词
寻找/选择支配类，均非人体部位先验、运行时LLM或WordNet。核心机制还检查实际谓词、
限定/复数形态、完整尾界、已知姿态/动作概念；不是遇到集合中的词就删后面的词。
新增成员需补实例/反例、冻结新版本，不是热更新全局可变状态。未知普通单数/复杂NP仍弃权。

`using完整身体NP to find/seek/locate/select/choose＋认证名词宾语`中，若该语法谓词未选成
Event，就在下个谓词/硬标点/协调时序边界前保守登记为未建模目的范围，不把里面的手脚/
PP/方式/方向猜给最近剩余动作。trace规则role_bound_unselected_purpose_scope记录原因，
原文留存；没有额外find动作、图、公开侧车或业务slot。已选find等不会因此删除，真正
plant/push等目的动作继续已有身体归属。复杂NP协调和通用主体/断言范围不承诺完整。

没有新增编辑policy、传播或独立编辑路径。原caption侧别各1204/61、local1204/158、
manner133/42、speed57/23，以及LR582逐条281/299/2、前后2172、E15941保持。
默认legacy/macro不采用新提取逻辑；固定1218仅3个role/lean文本变化，均已人工复核。
1989运行1977通过12既有EF；50局部条件过，不是50全文gold或总体准确率。

特别注意：Event.local_text仍是历史规范化token视图，NP中的walking/holds也可能变成
walk/hold；本批不改变这个兼容行为。需要自然语言原文用于训练/生成或改写时，使用
traced的raw_local_text及原caption，不把规范化local_text作为原文替换缓冲，也不静默
改写正式训练数据。内部目的范围暂不输出为独立动作，不代表该内容在自然语言中不存在。

未解决：原rock face伪rock/slowly误绑、R08 stand动静解释、裸holds-brush、burpee命名、
未知单数和多head/一般主体等。不能把局部修复当全文正确。详见NOMINAL_SPAN_STATUS。
回退095d30e或body-configuration-01-v1；人工/gold/Run/曝光不随代码回滚。
