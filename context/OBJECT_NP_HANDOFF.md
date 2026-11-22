# 接入增量：OBJECT-NP-01.v1

2026-10-18，父7bccf3f，tag object-np-01-v1。只工作副本；不自动部署原库或改下游冻结6717271。
本版统一已有空间NP的head候选去留与完整短语尾界认证，保留原13业务槽、扁平Event和所有
编辑policy。边界/验证见[STATUS](OBJECT_NP_STATUS.md)、[USAGE §33](../USAGE_zh.md#33-有界空间名词短语)。

复制整个候选或CANDIDATE_VERSION.json列出的配套文件，保留datasets/newproj软链接；用相同
Python在新进程运行python tools/verify_candidate.py（可-S），检查SHA/运行时/实际导入/API。
不能只替换parser单文件。伪core退出会改变序号与窗口，需重建context/ref/plan/export/cache，
重启worker；跨版本按原句、原trigger span、core、版本/选项对齐，不按序号或旧local_text强套。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
scene = parse_motion_text_events_traced("A person gestures over a stack of boxes.", **options)
assert [g.event["verb"] for g in scene.grounded_events] == ["gesture"]
actual = parse_motion_text_events_traced("A person stacks a cup on a box.", **options)
assert [g.event["verb"] for g in actual.grounded_events] == ["stack"]
nominal = parse_motion_text_events_traced("A person goes into a spin.", **options)
assert any(g.event["verb"] == "spin" for g in nominal.grounded_events)
```

新增空间许可只限on/under/over/behind/beside/near/by/between/among的闭合确定NP和跟随认证
head的of复数。身体、方向、姿态、动作名/移动族保护，未知compound弃权。from/to/into/
in/with/at不获得新的器物排除许可：冠词后的名词可能本身就是动作。旧描述NP兼容保留。

1601测试/1590过/11expectedFailure（5新登记旧目标）；51硬控制满足，固定1218五role布局
各3变化全局部复核，legacy/macro和原评分不变；全部旧编辑回放保持，582LR仍281程序成功。
没有新语义准确率/动作真值保证。部分编辑capability/preflight仍blocked，不得绕过正式execute。
继承传播、任意部位替换、所有方向编辑、全局路线与回指认证依旧未支持。

仍有直接宾语boxes、at/to/from a rock、复杂源姿态、plant漏提和surround环境谓词等。
上轮已见三个场景NP本批局部修复不是新的独立测试；种植句原require_plant继续失败。
保留原文、版本/选项和完整编辑plan/result/patch，创建新导出命名空间，不覆盖正式训练/实验数据。
