# ACTIVITY-CORE-01.v1：具体活动与实际谓词贡献

2026-10-24；父4960ef1 / NAMED-EXPRESSION-01.v1，tag activity-core-01-v1。
只工作候选，完整验收/最终门禁COMPLETE为交付凭据。原库和正式下游不自动更新。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
text = "A person plays a guitar slowly with the left hand."
ctx = parse_motion_text_events_traced(text, **options)
g = ctx.grounded_events[0]
assert g.event["verb"] == "play_guitar"
assert g.event["slots"]["body_parts"] == ["left_hand"]
assert g.event["slots"]["manner"] == ["slowly"]
edited = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "quickly",
                      policy="manner_literal_v1")
assert edited.status == "success"
assert edited.to_dict()["rewritten_caption"] == text.replace("slowly", "quickly")
held = parse_motion_text_events_traced("A person holds a tap dance shoe.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["hold"]
dance = parse_motion_text_events_traced("A person performs a tap dance step.", **options)
assert [g.event["verb"] for g in dance.grounded_events] == ["tap_dance"]
```

同一action_names_v1.json的受审guitar/tug-of-war论元，只在play载体下投影为
play_guitar/tug_of_war。完整表达及乐器修饰保留原文；实际play继续供角色/部位/
方式绑定，trigger_idx仍锚定play。不是把guitar全局标为动作词，不推未提身体。
名词tap dance在do/perform/repeat下整体tap_dance；有限tap dances复用有界alias。
独立taps a box and dances保持两个动作；tap dance shoe依更高物体head归物体。

知识表可选lexical_carrier必须与唯一carriers成员相同，不能混入body_carriers/
legacy_take；它说明实际词法贡献而非另一公开槽。nominal_forms仍统一准入，
guard_nominal和mention_forms不将这些活动论元提升为全局动作名词。受审词级phrase
可选realized_only=true，只有原实现许可和短语闭合才进新alias；旧12alias完整保留。
相同核心、无额外slot的受限alias可与名词表达重合，冲突核心或可能丢失slot仍拒绝。
精确长表达优先于泛承载step/sequence/routine；短单词的原head政策仍保留。

有限复合形容词如five-string进入原有界修饰前缀，不增加开放扫描长度。命名补语
called/named +限定词+1–3名称词由已闭合NP接管，不产生标签中的伪动作；不跨协调/
标点吞后续真实动作。工具用途只对实际use、已认证工具/身体NP紧接to、受审具体活动
共同成立时复用_instruments。暂存候选未核验即撤回；leash的名词工具义进入既有
ENTITY_NP_USES，有限leashes a dog保持动词。未登记工具或任意to补语仍保守。

slots/flat13/默认legacy接口不变，不增谓词图、身体prior、词形库、编辑policy或传播。
新play核心在显式手/slowly例中沿旧规则可改手侧和速度，其他新词仍须逐请求检查
provenance/capability/status，不能把两条探测当一般编辑覆盖率。原文仍caption/
raw_local_text；升级重建context/ref/plan/export/cache，导出原文继续USAGE §41。
完整结果与失败记录见STATUS/REVIEW；B只是本批完成范围，C对象/分词/姿态联合残差及
冻结后独立验收继续，不消费400新预留/7旧库存。回退4960ef1，人工/曝光/失败只追加。
