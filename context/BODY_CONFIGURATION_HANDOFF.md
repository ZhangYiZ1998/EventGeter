# BODY-CONFIGURATION-01.v1 增量接入

2026-10-21工作候选，代码父0cf3e31，运行父c4b9e37；tag body-configuration-01-v1。
不是原库或两端正式6717271部署。完整接口仍看USAGE/USAGE_zh；本页对应§39。
先运行`python tools/verify_candidate.py --root .`核37文件SHA及实际导入来源，再重建
context/event_ref/edit plan/export/cache、重启worker；不拼接不同版本文件，不覆盖原文
或正式冻结训练输出。跨版本event_ref不稳定，兼容不保证逐条输出完全相同。

## 本批语义变化

既有manner_state增加有明确身体归属的out与palm_facing_up/down/forward/backward/left/right
值。out不推轴或伸直；palm_facing_up不是hand的位置up。`arms out to the sides`的to/sides
留在状态record的relation/reference，不进根target；掌面up不进根direction。
13个稀疏业务槽不增加，legacy/default/macro不变，无新图、附属谓词或运行时依赖。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person holds their arms out to the sides with palms up.", **options)
g = ctx.grounded_events[0]
assert g.event["slots"]["manner_state"] == [
    {"value": "out", "body_parts": ["left_arm", "right_arm"], "relation": "to", "reference": "sides"},
    {"value": "palm_facing_up", "body_parts": ["left_hand", "right_hand"]}]
assert "direction" not in g.event["slots"] and "target" not in g.event["slots"]
old = parse_motion_text_events_traced(
    "A person is holding their right arm out while kicking with their right leg.", **options)
g = old.grounded_events[0]
r = rewrite_slot(old, g.event_ref, "/slots/body_parts/0", "left_arm", policy="compact_side_v2")
assert r.status == "success"
assert r.rewritten_caption == "A person is holding their left arm out while kicking with their right leg."
assert len(r.replacements) == 1
path = "/slots/manner_state/0/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    assert rewrite_slot(old, g.event_ref, path, "left_arm", policy="compact_side_v2", scope=scope).status != "success"
```

## 来源与编辑边界

追溯仍走slot_provenance已有normalized_value/evidence/字符跨度。新状态整体来源覆盖完整
配置短语；身体成员来源由实际head及side组件构成，rule_id=role_bound_configuration_component。
palms归到hand只在已认证的表面朝向NP中，不是全局palm→hand别名，也不开放raise palm的
新身体参数/改写许可。明确复数可为双侧；one of只为未定侧hand，不能从单侧猜另一侧。

直接选择新增状态的编辑仍blocked。原本获准的根body_parts侧别编辑可在同一Event中，
经同一head/part/side/span及父状态语义验证后同步更新这个同源状态投影；只改原来的一个
left/right词。日志含same_event_configuration_projection_paths和冻结预期；不是跨事件
传播、不是交换两侧动作，也不开放状态value、palm朝向或out的自由替换。
event_local只交付选中窗口，不将其当成已验证整句。capability仍只是来源预判，不是许可。

未知out补语/多head共享/复杂表面短语仍弃权；or备选不新增固定配置断言。真实raise/move、
hold up身体或物体保留旧动态解释，不能将hold一律设静态。不保证旧fallback全文均正确。

45局部条件（两轮反例＋闭合复核）通过；固定1218仅2文本变化已逐条审；旧61 caption与
158 local成功patch保持。新5状态请求全拒绝，旧1 local返回Event只新增同源out状态。
1935运行1923通过12既有EF；旧LR582、前后2172、E15941和原库14SHA保持。不读新留出，
无新总体语义/动作准确率或Human Validation Protocol。详见BODY_CONFIGURATION_STATUS。

回退代码父0cf3e31（其运行=c4b9e37）或maintained-nominal-01-v1；人工/gold/Run/曝光历史
不随代码回滚。后续优先完整器物NP/非Event governor的共同用途，合看trekking poles与
find holds，不为trek/hold各加黑名单；本轮在此边界停止扩覆盖。
