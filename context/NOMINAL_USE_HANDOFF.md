# 接入增量：NOMINAL-USE-01.v1

2026-10-18，父1778168，tag nominal-use-01-v1。仅工作副本，原库/下游正式6717271未部署。
本版在候选布局前共同区分：已认证动作名、普通对象、仅被提及的动作名、未分类。仍是原
扁平Event/13业务槽；mention是内部用途判定，不是新公开附属谓词/图，不增编辑policy。
范围与结果见[STATUS](NOMINAL_USE_STATUS.md)、[USAGE §34](../USAGE_zh.md#34-动作名普通宾语与提及范围)。

复制候选或CANDIDATE_VERSION.json列出的配套文件，保留datasets/newproj软链接；用相同
Python新进程运行python tools/verify_candidate.py（可-S）。核SHA/实际导入/运行时，不只换
parser单文件；重启worker，重建context/ref/plan/export/cache。退出伪core会改变序号与窗口，
跨版本按原句+实际trigger span/core+版本选项对齐，不强套旧序号/local_text/ref/plan。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
obj = parse_motion_text_events_traced("A person stacks boxes.", **options)
assert [g.event["verb"] for g in obj.grounded_events] == ["stack"]
named = parse_motion_text_events_traced("A person walks forward and describes a clockwise turn.", **options)
assert [g.event["verb"] for g in named.grounded_events] == ["walk"]
assert named.grounded_events[0].event["slots"]["direction"] == "forward"
actual = parse_motion_text_events_traced("A man walking stumbles to the right.", **options)
assert any(g.event["verb"] == "stumble" for g in actual.grounded_events)
```

冠词/复数不是非动作证明；实际carrier×name知识复用，不自动派生未知动作名。hold/keep等
裸补语、未知载体/阶段保持弃权，描述明确实体的维护对象可有界识别；分词后s词形不能单独
证明宾语。describe/discuss/mention只支持闭合受审NP和一个已识别直接turn方向尾；后置PP/
副词/未知compound不认证。提及NP内方向/身体来源一并隔离，不重新绑定前动作。

1667测试运行/1654过/13expectedFailure：旧N15恢复，3父版旧目标新登记；62当前硬条件过，
原65目标仍3未满足，不称全文gold。1218五role布局各4变化全局部复核，legacy/macro/评分和
所有旧编辑回放保持。LR582仍281成功且全部状态/原因/patch/文本保持，不把相同成功总数
当兼容证明。原先3个伪alignment回归已撤回/保留证据，无新语义/动作准确率或独立留出结论。

裸hold brush、using窗口、keeps squat、plant未知基形、复杂源姿态等仍待；无继承传播、任意
部位/全方向编辑或全局路线/回指保证。capability仅来源预判，成功以正式execute/rewrite结果
为准；保留原句/版本/选项/完整plan/result/patch，新导出不覆盖正式训练/实验文件。
