# SEMANTIC-FAMILY-01.v1：动作名词与器乐活动

2026-10-24启动，2026-10-25收尾；父75f7beb，tag semantic-family-01-v1。
完成以acceptance/final_gate的COMPLETE为准，工作副本候选，不自动部署原库或正式重导。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
from newproj.data.compact_slots import ROLE_SIDE_POLICY, MANNER_POLICY

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person performs three pull-ups.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "pull_up" and g.event["slots"]["repeat_count"] == 3
assert g.slot_provenance["/slots/repeat_count"]["capability"] == "blocked"
assert parse("A person plays two small hand drums.").grounded_events[0].event["slots"] == {}
ctx = parse("A person plays a short flute slowly with the left hand.")
g = ctx.grounded_events[0]
assert g.event["verb"] == "play_flute"
assert g.event["slots"] == {"manner": ["slowly"], "body_parts": ["left_hand"]}
side = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_hand", policy=ROLE_SIDE_POLICY)
assert side.status == "success"
assert side.rewritten_caption == "A person plays a short flute slowly with the right hand."
speed = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quickly", policy=MANNER_POLICY)
assert speed.status == "success"
assert speed.rewritten_caption == "A person plays a short flute quickly with the left hand."
seq = parse("A person jumps three times in a row.")
assert [g.event["verb"] for g in seq.grounded_events] == ["jump"]
assert seq.grounded_events[0].event["slots"] == {"repeat_count": 3}
```

复用原action_names配置新增9练习族：row、pull_up、pushdown、dip、curl、
sit_up_exercise、deadlift、mountain_climber、jumping_jack；后者已有别名，统一名词
知识和表达范围。sit_up_exercise是腹肌练习，不把姿态起身自动改成它。
11器乐族沿既有play_guitar机制：drum、flute、violin、accordion、saxophone、trumpet、
harmonica、bagpipes、cello、clarinet、piano，core为play_<名称>。drum kit/hand drums
与drum同族；大小、设备/握法等不逐个造core，原短语保留。

实际play锚点用于旧身体/方式绑定，论元内部short/small/hand不变成动作style、
manner或部位。动作NP数量仍可定位但blocked，乐器数量不当活动次数。新名称不
自动授权身体绑定、编辑、反义替换或新finite动词；外部明确with left hand及后置
slowly沿原策略工作。capability=candidate仍须实际rewrite校验；plays slowly a flute
可提取slowly，但当前原范围保护会拒绝编辑。双臂也不允许任选一个分量侧换。

完整in a row复用副词短语归属，不发划船Event或空间target；rows a boat保留。
空间复数集合的of补语提供名词证据，between two rows of chairs不发划船；
in a row of chairs不误当完整副词短语，但不宣称所有这类物体/空间角色已覆盖。
保持legacy/macro与Event/flat13字段，现代profile可能新增/具体化core并改变窗口。
升级须重建context/ref/plan/export/cache，保留caption/raw_local_text，原文导出见§41。

111局部检查包含3项收窄后的兼容边界；原sit up核心统一、head stand含义及
rowboat上下文静态sit判定3个姿态目标仍待办。26自然例来自已曝光开发池，不是
独立准确率；旧gold、修订和失败均保留。layup载体/数量和plank姿态/物体是下一批。

知识字段、语法、身体绑定、编辑权限分开；新增成员仍需按同一合同审正反例，
修改action_names后重新冻结并回归。不按安装包、外部词典或LLM改变运行行为。
完整细节见SEMANTIC_FAMILY_CONTRACT/REVIEW/STATUS；开发资料不属于最小运行包。
预留累计只释放12，两层各194；旧12用于开发。回退75f7beb保留人工/曝光/失败记录。

升级重建局部偏移：一项jumping-jacks速度替换的caption绝对patch完全同，local_span
因窗口纳入does显式迁移。验收分别重算两坐标系并核实际切片；不直接套用旧local_span。

首次分析建议allowed_verbs=None；固定allow-list按规范core过滤，如需保留play_flute、
pull_up等新概念，应同步纳入这些名称，不会自动按旧play/pull别名放行。
