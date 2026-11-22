# 接入增量：INSTRUMENT-FRAME-01.v1

2026-10-18，父c218b90，tag instrument-frame-01-v1。仅工作候选；原库/正式下游6717271未更新。
仍相同Parser、公开接口和13业务槽，显式role/lean profile在窗口前使用共同工具/身体purpose
receipt，不输出附属谓词或图。结果/限制见[STATUS](INSTRUMENT_FRAME_STATUS.md)、USAGE §35。

复制CANDIDATE_VERSION.json列出的全部配套文件，保留datasets/newproj软链接；新进程运行
python tools/verify_candidate.py（可-S）核SHA、runtime、实际导入与API，不只换parser单文件。
重启worker并重建context/ref/plan/export/cache；跨版本不重用旧event序号/local_text/ref/plan，
按原句＋实际trigger anchor/core＋版本选项对齐。原文与正式训练/实验导出不覆盖。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
tool = parse_motion_text_events_traced("A person waves slowly using a red stick.", **options)
assert [g.event["verb"] for g in tool.grounded_events] == ["wave"]
assert tool.grounded_events[0].event["slots"]["manner"] == ["slowly"]
purpose = parse_motion_text_events_traced("A person uses both hands to plant a shrub.", **options)
assert [g.event["verb"] for g in purpose.grounded_events] == ["plant"]
assert purpose.grounded_events[0].event["slots"]["body_parts"] == ["left_hand", "right_hand"]
finite = parse_motion_text_events_traced("A person is using a red stick.", **options)
assert any(g.event["verb"] == "use" for g in finite.grounded_events)
```

强身体purpose的未知基形需紧接限定词宾语及词形/作用域守护，不是全局to规则/自动词表。
动作名不因冠词变器物；工具purpose、前置using、未知compound/复杂held补语继续弃权。
Event.local_text仍为规范化词视图；精确编辑用traced原始caption/provenance，不按规范化
字符串搜索替换。定位不等于编辑授权，原policy及完整validation仍须通过。

1720运行/1708过/12旧expectedFailure，51局部控制通过。固定1218五role布局各16变化全局部
复核，旧默认/评分/编辑回放保持。新增34复数身体侧别请求全部拒绝，旧成功不丢，未扩权限。
旧plant目标恢复不是全文gold；无新盲验、语义/动作率或自动部署结论。完整提取、编辑接口与
限制仍看USAGE，不要只用本增量当全部说明。
