# 维护型活动身份与接入

MAINTAINED-ACTIVITY-01.v1，2026-10-26，父a54db37，tag maintained-activity-01-v1。
推荐显式slot_lean_v2 + generic_body_motion=modifier；默认legacy_v1保持。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

text = "A person holds a kneeling stretch with the right arm extended forward."
ctx = parse_motion_text_events_traced(
    text, open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
    event_profile="slot_lean_v2", generic_body_motion="modifier",
)
assert [g.event["verb"] for g in ctx.grounded_events] == ["stretch"]
g = ctx.grounded_events[0]
assert g.event["slots"] == {"manner_state": [
    {"value": "kneeling"},
    {"value": "extended", "body_parts": ["right_arm"]},
]}
assert g.raw_local_text == text[len("A person "):-1]
path = "/slots/manner_state/1/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    result = rewrite_slot(ctx, g.event_ref, path, "left_arm",
                          policy="compact_side_v2", scope=scope)
    assert result.status != "success" and not result.replacements
```

这不是按hold后有动词就改核心。既有action_names_v1.json的action成员可选添加
`maintenance: {"core": "stretch", "carriers": ["hold", "keep", "maintain"]}`。
成员的执行carriers与维护carriers互不替代。配置与编译代码须按同一版本更新，不能
只将新JSON复制给旧compiler。compiler校验角色/字段/载体/值及缓存内容；
每个新活动及core命名仍需局部人工目标、词义/实体反例和回放审核。知识新增/撤回/
恢复即时生效，不需要为每个新成员增加语法分支，也不会自动加入有限动词或身体prior。

首批stretch→stretch，pose/posture/stance/明确static position→maintain_pose，
balance→balance（只keep/maintain）。不接裸position或歧义hold a balance。
已知standing position/seated pose等优先沿原姿态static_core；保持平衡可以持续调整。
完整活动NP内的注册姿态词沿manner_state表示，如kneeling stretch、lunge stretch；
后续实际stand up/does lunges等保持独立核心。with手臂状态由完整表达归属到此活动，
forward不泄漏成stretch运动方向。不构造未提及的另一只手状态。

Event仍扁平、13业务槽，返回接口不变。没有公开附属谓词/对象图。语法许可、活动身份、
身体prior、编辑权限分离。新来源可定位不等于可改；新维护身体组件默认blocked，
保留失败原因/完整记录。旧成功改写的token与其他表达保持；别用新标签猜编辑权限。

升级后重建context/event_ref/计划/缓存/导出及局部路径；没有跨版本稳定ref。
本批extended从manner_state[0]移到[1]，就是不能沿用旧索引的实例。
3条旧“维护知识未登记”检查继续在撤回相应maintenance的精确历史配置下跑原注释；
1条旧静态兼容快照单独复核，仅替换原未审preserved_events，语义目标仍在当前版检查。
新生产检查独立存在；不全局跳过旧检查，也不修改原gold。

完整结果见[状态](MAINTAINED_ACTIVITY_STATUS.md)及[复核](MAINTAINED_ACTIVITY_REVIEW.md)。
工作副本完成验收不自动更新原部署库或正式6717271数据。回退a54db37时保留人工库、
曝光账本、失败及修订历史。C2动作名称/词形与新独立验证继续，不宣称主线完成。
