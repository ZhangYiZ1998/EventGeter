# 完整命名动作接入与迁移

NAMED-ACTIVITY-01.v1，2026-10-26。工作父db335f3，运行父7a3f261。
tag named-activity-01-v1。推荐显式slot_lean_v2+generic_body_motion=modifier。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person executes a high spinning kick with the right leg.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["kick"]
assert ctx.grounded_events[0].event["slots"] == {
    "body_parts": ["right_leg"], "manner": ["high", "spinning"]}

ctx = parse("A person holds a standing split.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["maintain_pose"]
assert ctx.grounded_events[0].event["slots"] == {"manner": ["standing-split"]}
assert [g.event["verb"] for g in parse(
    "A person holds a spinning kick illustration.").grounded_events] == ["hold"]

ctx = parse("A person performs a slow pirouette.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "pirouette" and g.event["slots"] == {"manner": ["slow"]}
assert g.slot_provenance["/slots/manner/0"]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    result = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quick",
                          policy="manner_literal_v1", scope=scope)
    assert result.status != "success" and not result.replacements
```

实现只改5个运行文件：action_concepts/extraction_roles/caption_frames及action_names、
lexical_forms两个JSON。公开Event及13业务槽不变。compiler从原名称与realized-only
别名生成统一名义实现，保持旧facade的tuple结构及原冲突拒绝；名称/core/属性一起
在闭合NP阶段裁决。不是在最终slot字典补标签。缓存按配置内容，新增/撤回/恢复即时检查。

首批6名称：bird dog→bird_dog；elephant walk→elephant_walk；pirouette；step-up→step_up；
sit-to-stand→sit_to_stand；paddling/paddle stroke→paddle。执行do/perform/repeat，
body_carriers为空；名义许可不等于有限动词或身体推断。8个类型别名形式对应5组：
breaststroke kick、spinning/spin kick、reverse lunge、standing split(s)、downward dog(s)。
前3组沿kick/lunge+类型，后2组沿pose/maintain_pose+类型。原v2的style已并入manner，
没有增加新slot。保持姿态与进入姿态仍分开，不因名字含standing而新发stand动作。

execute作为perform执行实现类，只对闭合action角色NP应用；demonstrate只合并已被
旧流程选择的唯一匹配实意核心，不能据名称从零断言动作/施事。新修饰来源
named_np_quality/named_np_direction及共享action_type默认不新授编辑许可。旧方式
编辑有向边与字面成功保持。扩知识时一起验证名词/实体/提及/事实性/词形/编辑边界；
不能只将新JSON给旧compiler或靠verbs prior推身体。assemble/fire/carve/glide四base
独立审核，不加通用后缀规则。其他未登记词形/名称不承诺自动正确。

迁移必须重新parse，重建refs、计划、缓存、导出及路径。事件数/触发范围可变化：
reverse lunge退休伪reverse，demonstrate paddling stroke整合重复载体/stroke；
shoot a layup即使槽不变，触发短语也从单词扩为完整表达。不要跨版本复用event_ref。
源词和编辑坐标取caption/raw_local_text与provenance，local_text可归一化。

测试、人工记录和残差见[状态](NAMED_ACTIVITY_STATUS.md)、[复核](NAMED_ACTIVITY_REVIEW.md)。
两施事读法待审，复杂主体/事实性不完整；旧role/lean_v1 slow clock问题明确保留，
推荐v2边界正确。新功能不是最终人工HVP。原库和正式6717271输出不变；下一新独立验证。
回退db335f3（运行7a3f261）保留人工库、曝光账本、修订及失败Run。

source_ref是单次trace内部引用，不保证跨版本编号相同。本批4个LR成功请求新增large
方式后由op0→op2；原词、来源字符窗、owner和实际文本补丁相同并已严格证明。升级仍
必须重建context，不能将ref编号视为稳定身份。最终验收3273/3262/11旧EF，交付v2。
