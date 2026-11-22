# NOMINAL-BOUNDARY-01.v1 增量接入

2026-10-22，父a924ece，tag nominal-boundary-01-v1。仅工作候选，不是原库或两端正式6717271
升级。完整接口仍见USAGE/USAGE_zh，本页对应§42。核`python tools/verify_candidate.py --root .`
的37文件SHA、实际导入路径、全部继承功能和原文导出smoke；重建context/event_ref/plan/
export/cache，重启worker，不覆盖原始caption或正式冻结训练输出。

## 变化与示例

同一已知动作名NP的强识别和弱词形候选共用边界证据。do/perform/repeat后有明确限定词、
已知动作名和受限修饰串时，允许其中一个描述性逗号；真正分句/未知复合尾仍弃权。先认领
语义head，再生成窗口；不是excited黑名单、词形修补或末尾删除Event。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person does a quick, excited victory dance.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["dance"]
assert ctx.grounded_events[0].raw_local_text == "does a quick, excited victory dance"
clauses = parse_motion_text_events_traced("A person does a dance, then hammers a nail.", **options)
assert [g.event["verb"] for g in clauses.grounded_events] == ["dance", "hammer"]
named = parse_motion_text_events_traced("A person does jumping jacks.", **options)
assert any(g.event["verb"] == "jumping_jack" for g in named.grounded_events)
```

flat13业务slot、接口和编辑policy均不变；legacy/macro旧输出不变。保留SOURCE-TEXT-EXPORT-01.v1
组件：`include_source_text=True`/`--include-source-text`仍为独立opt-in，默认导出格式不变。
新运行会改变少量Event内容，不承诺跨版本JSONL逐字节一致。新原文模式与同运行默认导出
只差声明的附加字段，坐标仍为原caption Unicode半开区间。见§41；raw保真不保证窗口完整。

21局部检查、两轮边界/反例收窄；固定1218每个role/lean布局仅1变化：真实excited victory
dance从伪excit＋dance变成完整dance。其余未验证内容不当全文gold。旧caption侧别各1204/61、
local1204/158、manner133/42、speed57/23、LR582和前后2172、E15941逐条保持；未放宽权限。
完整验收与失败历史见STATUS/REVIEW。不部署原库、不修改训练目标或Evaluator指标。

未解决：未知多修饰/多逗号、dance routine等未认证复合尾的全句用途、scene box/drum kit/
rock face、bare hold-brush与hold-stretch区分、burpee正向命名、裸crouch/源seated的局部
归属及通用主体/断言/指代/窗口。不能称所有伪动词已解决。下一按顺序联合普通NP与已有
动作/姿态用途保护，再做已审核正向语义知识。回退a924ece或lexical-use-study-01-v1；
人工/gold/Run/曝光记录不随代码回滚。
