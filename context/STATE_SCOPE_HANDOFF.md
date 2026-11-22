# STATE-SCOPE-01.v1：完整身体补语与状态归属

2026-10-26，开始于2026-10-25；工作父44595a8，运行父6acb97d，tag state-scope-01-v1。
完成凭据是本版acceptance与final_gate的COMPLETE；仅更新working副本。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

ctx = parse("A person walks with the right leg elevated on a box and arms extended forward.")
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
walk = ctx.grounded_events[0]
assert walk.event["slots"] == {"manner_state": [
    {"value": "elevated", "body_parts": ["right_leg"], "relation": "on", "reference": "box"},
    {"value": "extended", "body_parts": ["left_arm", "right_arm"]}]}
path = "/slots/manner_state/0/body_parts/0"
assert walk.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    r = rewrite_slot(ctx, walk.event_ref, path, "left_leg", policy="compact_side_v2", scope=scope)
    assert r.status != "success" and not r.replacements

dynamic = parse("A person walks with his left arm being extended forward.")
assert [g.event["verb"] for g in dynamic.grounded_events] == ["walk", "extend"]
assert "body_parts" not in dynamic.grounded_events[0].event["slots"]
extend = dynamic.grounded_events[1]
assert extend.event["slots"] == {"body_parts": ["left_arm"], "direction": "forward"}
assert "being extended" in extend.raw_local_text
assert extend.slot_provenance["/slots/body_parts/0"]["capability"] == "blocked"

text = "A person waves with her left hand."
wave = parse(text)
r = rewrite_slot(wave, wave.grounded_events[0].event_ref, "/slots/body_parts/0",
                 "right_hand", policy="compact_side_v1")
assert r.status == "success" and r.rewritten_caption == text.replace("left", "right")
assert len(r.replacements) == 1
```

共享边界语法先证明完整的解剖NP及配置/引用补语，再退休被该表达认领的静态分词，
最后把身体和状态交给保留的核心。这样elevated不会先成为第二项arms的owner。
with、直接维护和配置协调复用相同的闭合证据，覆盖degree、on a box、at sides、
in front of the chest等已有关系；未知尾、否定、外施事或不闭合片段不获新许可。
显式being过程保留动态核心及其身体主语；while/then中的实际动作仍保留。

前置修饰必须以完整解剖head闭合。folded arms可提供配置；gloved hands只保护
修饰位置，不凭未知属性发明姿态；focused hand movements的最终head不是hand。
沿用现有配置归一、source_state/result_state/manner_state和13个业务槽，没有新增
公开字段、附属谓词图、身体prior、动作名或词形知识。静态extended的forward保留
在原文窗口中，不借此填walk.direction，也没有新增嵌套方向槽。

新增来源可定位不等于可编辑。新静态身体组成和role_bound_configuration_process
来源在caption/event_local两种scope都blocked，原有来源及编辑policy沿原权限。
复数arms展开的两侧来自原文双侧语义，origin为derived，不能伪称字面出现left/right。
原有body source、event_ref、rewrite_slot接口与provenance结构不变。

46个局部控制全部通过；固定池1218文本中现代五布局各5条变化，legacy/macro为0。
这5条分别是relaxed arms at sides、clasped hands in front of chest以及最后一个hop
的伴随手臂状态等；均逐条复核，不宣称整句所有动作已正确。完整测试3051项，
3040通过、11原有预期失败，273份源码冻结。

原局部side成功159条、caption每profile成功62条均保持文本及补丁。请求1204→1202，
有10个新拒绝请求、12个旧错误/重复请求退休；22项迁移均有人工清单和严格检查器，
不能豁免成功改写或真实补丁变化。manner133/44、speed57/25保持；LR582、前后2172
含source_ref的补丁逐字段一致，E1默认5941无变化。程序检查不是最终人工反事实验证。

51条新增人工判断/4批已保存，库3829原始/3023规范文本。此前研究原93目标从61到77，
其中身体31/31、对象17/19、维护10/14、旧复用6/13、自然13/16；另22反例21满足、
7个输出后目标1满足、2个绑定目标2满足，各分母独立，不是语料准确率。
RAV2:09含未认证stretch owner，原两个状态目标仍失败；对象attached、slow rolling
ball、held lunge stretch/重复hold及词形问题留在后续B/C，原14待办回放不变。

升级应重建context/ref/plan/export/cache与局部坐标；没有跨版本稳定event_ref。
原文用caption/raw_local_text，local_text仍可规范化。38文件最小包、隔离/篡改拒绝、
三份文档例、八种导出布局及3190个lean_v2原文窗由final_gate核实。原部署库14SHA及
正式6717271输出未更新，不改动作模型、评价或最终HVP。

开发合同/复核/状态见STATE_SCOPE_CONTRACT/REVIEW/STATUS。下一先B对象NP head及修饰
范围，再C维护活动身份与词形/动作名称家族。无新预留释放，累计28曝光，剩186+186，
旧库存7。回退44595a8可恢复运行父版，人工/曝光/失败历史仍应保留。
