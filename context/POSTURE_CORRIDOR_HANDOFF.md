# 接入增量：POSTURE-CORRIDOR-01.v1

2026-10-19，父a8fde22，tag posture-corridor-01-v1。只工作候选，原库及两端正式6717271未更新。
仍相同Parser/API/13业务槽，显式role/lean profile改进身体通路到人物姿态的归属，不加图或
附属谓词。完整提取/编辑API仍看USAGE；本增量不能替代全部使用说明。

复制CANDIDATE_VERSION.json的全部配套文件，保留datasets/newproj软链接；新进程运行
python tools/verify_candidate.py（可-S），核SHA/runtime/实际导入/API，不只换parser单文件。
重启worker，重建context/ref/plan/export/cache；跨版本不强套旧序号/local_text/ref/plan，
按原句＋实际trigger anchor/core＋版本选项对齐。原文与正式训练/实验导出不覆盖。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person stretches their left arm using their right hand from a standing position.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["stretch"]
assert ctx.grounded_events[0].event["slots"]["source_state"] == [{"value": "standing"}]
held = parse_motion_text_events_traced("A person punches with their right hand in a standing position.", **options)
assert held.grounded_events[0].event["slots"]["manner_state"] == [{"value": "standing"}]
assert held.grounded_events[0].event["slots"]["body_parts"] == ["right_hand"]
safe = parse_motion_text_events_traced("A person waves slowly using its right hand from a standing position.", **options)
r = rewrite_slot(safe, safe.grounded_events[0].event_ref, "/slots/body_parts/0", "left_hand",
                 policy="compact_side_v2", scope="event_local")
assert r.reason_code == "unverified_local_body_posture_dependency"
assert r.rewritten_local_text is None
```

原姿态registry与动静区分保留；源、结果和方式不凭介词一律归类。新桥接需所有中间token
有完整身体/修饰证据，普通对象、任意工具/PP、新主体不猜。已归人物的姿态范围不能再被
手的位置认领；真实身体状态仍可保留。来源更完整不等于可独立编辑，原policy/preflight/
execute检查都不能跳过；capability只来源预判。local_text仍规范化，精确编辑用traced原文。

1771运行/1759过/12旧expectedFailure，47局部条件过；固定1218和旧编辑回放均保持。
独立5L1仅14局部条件12满足，burpees/手部planted两旧残差仍在；不称全文或总体准确率。
普通器物姿态等也未完整。详[结果/限制](POSTURE_CORRIDOR_STATUS.md)。
