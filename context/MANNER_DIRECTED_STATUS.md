# MANNER-DIRECTED-01.v1

2026-10-14，剩余三阶段第2阶段；父版2b6886d / EVENT-LOCAL-EDIT-01.v1。
只工作副本，不部署、不切默认、不修改模型/评价目标。统一表达/归属与静态有向许可分离。

## 能力和调用

slot_lean_v2 的 ADVERBS 从24到66，增加42个已批准原词方式副词（含新增反义端点
incautiously）。沿原RolePlan、表达闭合、身体/空间证据保留和实际核心归属通路；不是
遇到词就填槽。hard/fast的形容词与leisurely双词性、冠词引出的修饰NP不抢核心manner。
不由WordNet运行时判断，不自动派生形容词，不新增业务slot或公开关联图。

`configs/manner_edit_edges_v1.json` 冻结11条有向边及frame/维度/义项/冲突成员。配置
SHA进入runtime_fingerprint/context身份；变更配置后旧context必须重新解析。历史
MANNER_EDIT_GROUPS仅保留导入兼容，不再充当许可。注册表无同义/反义闭包：

- slowly↔quickly：原守护保持。
- slowly↔rapidly、fast→slowly：仅后置、注册的物理运动核心；没有slowly→fast。
- carefully↔carelessly、cautiously↔incautiously：仅后置的有界谨慎运动frame。
- steadily↔unsteadily：仅balance/stand/stand_still/hold稳定frame；不含run的恒定速率。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
ctx = parse_motion_text_events_traced("A person walks rapidly.",
    open_vocab=True, use_caption_nlp=True, event_profile="slot_lean_v2")
g = ctx.grounded_events[0]
r = rewrite_slot(ctx, g.event_ref, "/slots/manner/0", "slowly", policy="manner_literal_v1")
assert r.status == "success"
assert r.rewritten_caption == "A person walks slowly."
assert r.log["directed_edge"]["frame"] == "physical_speed"
```

仍为默认caption事务；event_local只开放既有compact侧别，不开放manner局部校验。
只一个原始token替换，保留其余字节；补丁前冻结全部Event/token/来源，完整重解析验证。
新边拒绝未确认sense/core、同维其他值、程度/引用/否定/作用域与来源不独立；不因重解析
一致就宣称语义证明。real/really/pretty程度保护仅新增边，不改变旧速度请求结果。
capability=candidate只说明来源有writer候选，不代表给定新值/语境可编辑。
情绪/力度可提取不开放自动反义，briefly时长、全局WSD和更广前置编辑仍暂缓。

## 验收和反例

`artifacts/manner_directed_20261014_`：baseline_v1 19/72；candidate_v1 72/72，初20
新成功中real fast原子放行被复核否决；bounds与candidate_v2 76/76、19新成功。
acceptance_v1记录19个旧测试仍断言cautiously不可编辑的契约过期失败，原gold未改；
测试明确迁移至本阶段source preflight。最终acceptance_v2/source_freeze_v2：
1237运行/1232通过/5既有expectedFailure；76语义控制+2注册机械测试。

固定1218七布局，仅v2两种mode各6条manner补提（firmly×2、calmly、deeply、hard×2），
六条变化全局部复核；core数量/身份、窗口、关系、其他slot保持。原两profile各1163
caption侧别行为/patch与59成功、57旧速度/23成功、E1 5941、原库14SHA保持。
静态有向边在固定池133请求/42程序成功：23原速度+19新增；89未确认、2无唯一来源。
新19成功全逐条文本复核，不等于motion负例或整句真值；未命中稳定/新谨慎端点的真实
覆盖只由构造例支持。原driv词形/float地点误槽等未搭车修复。

人工新增101判断：72首批+4边界+25真实局部，库1627/1349。bounds首次导入因manifest
不是登记数据文件、以及构造例类型标签不合规被拒；另存classified来源和import，原
预期、失败草稿与Run不覆盖。未新增盲测/全文gold。下一按顺序完成显式关系，弱and/
逗号仍不授权推序；名词动作内部方向另列，不夹带。
