# NOMINAL-CONTEXT-01.v1：名词语境与姿态用途

2026-10-24；父5503727 / ACTIVITY-CORE-01.v1；tag nominal-context-01-v1。
工作候选，不自动部署原库或重导正式下游。验收与最终门禁COMPLETE才是完成凭据。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def events(text):
    return [g.event for g in parse_motion_text_events_traced(text, **options).grounded_events]

assert [e["verb"] for e in events("A person stands in a lunge.")] == ["lunge_still"]
assert [e["verb"] for e in events("A person lunges forward.")] == ["lunge"]
source = events("A person rises from a lunge.")[0]
assert source["slots"]["source_state"] == [{"value": "lunging"}]
assert all(e["verb"] != "exercise" for e in events("A person sits on an exercise ball."))
assert not any(e["verb"] in {"exaggerat", "exaggerate"}
               for e in events("A person moves with exaggerated gestures."))
assert "repeat_count" not in events("A person plays two guitars at once.")[0]["slots"]
assert events("A person claps once.")[0]["slots"]["repeat_count"] == 1
```

本批只改现有caption_frames、extraction_roles及posture_concepts_v1.json。
完整物体NP经ENTITY_NP_USES登记exercise ball、plant的语境名词义，才认领内部
exercise/potted等候选。已知描述/有限-ed前缀须有受审完整头，不能凭形容词或后缀
证明任意词是物体。around补入该正向实体参考域；不是新增direction或编辑许可。
真实exercises/plants/pots/controls保持，与该词在其他句中的名词用途无关。

with下有界描述NP可由受审动作名词/泛动作头证明修饰位置；只退休修饰位置的候选，
用既有prefix_starts保留整个raw局部短语，不额外准入head或把未知描述猜填manner。
exaggerated仍在原文/修饰文本；是否有另一个gesture Event沿现有head政策，不把
本批局部禁止伪词的判断当整句gold。身体姿态描述仍由原有身体模块处理。

姿态集合6→7，新增lunge：static_core=lunge_still、held_forms=[lunging]、
nominal_forms=[lunge]、entry_particles={}。无需硬造lunge_down。保持姿态/真实前冲/
源状态/结束状态/方式状态各复用原规则；MAINTENANCE_FRAMES把stand登记为姿态
位置载体，显式stand up等转换优先。standing in a lunge可收束为一个lunge_still，
不推出未提肢体静止。用户新增姿态仍编辑同一版本化配置，正反例/验收要求不变。

次数识别前按完整caption识别at once/for once/once in a while并使用原token mask；
不把时间惯用语填repeat_count，不跨标点匹配。原local窗口可能在while前截断，
不因此把“偶尔”当“一次”；本批不重做全部时间分句或新增时间slot。真实once/twice/
three times仍有效。默认legacy识别器保持兼容，语义修正使用推荐现代profile。

无新Event/flat13槽、附属谓词图、身体prior、manner词库、编辑policy或传播。
原文仍caption/raw_local_text，升级重建context/ref/plan/export/cache，导出原文继续
USAGE §41；提取/归类不等于新slot可编辑。已知范围、实例与失败见REVIEW/STATUS。
C实现验收时400新预留/7旧库存保持未读；随后已独立释放12条，两层各剩194。
局部结果及新缺口见单独的ROMO_ACTION_VALIDATION_REPORT.md和下一轮计划（开发资料，
不属最小运行包）；Parser源与本版实现不变，不将小样本当总体正确率或最终Human
Validation Protocol。文档/验证指针修订以romo-action-validation-01-v1回滚；实现回退5503727，
不抹人工、旧gold、失败或曝光。
