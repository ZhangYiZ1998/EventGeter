# Judge/模型侧接入：DIRECTION-LR-01.v1

2026-10-17，父45868ec；候选tag direction-lr-01-v1。原库及正式冻结6717271不动。
新能力仅slot_lean_v2整体位移/转向的direction left↔right，完整句子单词编辑。
范围/统计/残差见[DIRECTION_LR_STATUS](DIRECTION_LR_STATUS.md)，API见[USAGE §31](../USAGE_zh.md#31-左右方向受控改写)。

复制完整候选或根CANDIDATE_VERSION.json列出文件，保留datasets/newproj软链接。用相同Python
先运行python tools/verify_candidate.py（可加-S），核全部SHA、实际导入、runtime、侧别/方式及
左右方向正反例。重启worker，重建traced context/ref/export/cache；不只复制parser单文件。
不会提供任意跨版本稳定ID：event_ref绑定版本/文本/选项；直接在新v2 context选事件即可，
不要切legacy按verb+direction重匹配。旧导出若仍用，必须严格对齐实际core并单列排除。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.semantic_rewrite import plan_semantic_edit, execute_semantic_edit
from newproj.data.slot_rewrite import rewrite_slot

text = "A person turns left then waves the right hand."
ctx = parse_motion_text_events_traced(text, open_vocab=True, use_caption_nlp=True,
                                     allowed_verbs=None, event_profile="slot_lean_v2")
event = next(g for g in ctx.grounded_events if g.event["verb"] == "turn")
policy = "semantic_direction_lr_v1"
plan = plan_semantic_edit(ctx, event.event_ref, "/slots/direction", "right", policy=policy)
assert plan.status == "ready"  # 只是冻结/预检，不是编辑成功。
result = execute_semantic_edit(ctx, plan)
assert result.status == "success"
assert result.rewritten_caption == "A person turns right then waves the right hand."
assert ctx.source_context["caption"] == text
assert result.updated_event.event["slots"]["direction"] == "right"
assert len(result.replacements) == 1
assert result.log["semantic_edit_plan"]["policy"] == policy
# 等价一站式入口；默认policy没有改变。
direct = rewrite_slot(ctx, event.event_ref, "/slots/direction", "right", policy=policy)
assert direct.rewritten_caption == result.rewritten_caption
```

只在success消费rewritten_caption/updated_context及event_map，保存原句、完整plan/result、
版本/选项、patches和拒因。plan交易明细有attachment_receipt和allowed_field_changes；
ready后执行还会重建核计划，改计划字段或旧runtime均拒绝。拒绝不把候选全文塞入失败日志。

原provenance capability/semantic_contract attachment并不是新policy授权，可能仍blocked/
unverified；不要拿旧预判把所有新LR请求提前过滤。新策略预判用plan.status==ready，正式结果
仍看execute.status==success。没有新slot/公共图/全局稳定事件号。

不迁移legacy forward/backward到v2，不开放up/down、clockwise/counterclockwise、back字面。
source必须实际明确；头/肢体、位置/目标、视线、重复/多方向、未知绑定均保守拒绝。
比如to his left未被提取时不能补词，quickly前缀/again/长主体会过拒，见STATUS。
success不是整段回返路径/坐标/动作判据/负例真值保证；Judge仍需自行复核，再新建输出快照，
不要覆盖当前正式库。原第二轮姿态/场景伪core等残差未在本批修复。
