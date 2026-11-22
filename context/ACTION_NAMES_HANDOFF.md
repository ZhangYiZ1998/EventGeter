# ACTION-NAMES-01.v1：知识整合收尾交接

2026-10-23，父2227cba，tag action-names-01-v1。仅工作候选，原库仍
SLOT-EDIT-02.v1，正式下游仍6717271；不自动部署或重导训练输出。

## 接口与例子

Event、slot布局和编辑接口不变。现代role/lean配置继续显式启用。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person performs a series of burpees.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["burpee"]
assert ctx.grounded_events[0].raw_local_text == "performs a series of burpees"
assert ctx.grounded_events[0].event["parts_hint"] == []

ctx = parse_motion_text_events_traced(
    "A person describes a burpee, then performs a burpee.", **options)
assert [(g.event["verb"], g.event["trigger_idx"])
        for g in ctx.grounded_events] == [("burpee", 8)]
assert not parse_motion_text_events_traced(
    "A person mentions a burpee.", **options).grounded_events
```

verb是动作概念；trigger_lemma仍是词级身份，未知名词的burpees可能保留复数，
这不改变verb=burpee。自然语言使用raw_local_text/原caption；local_text仍是既有
规范化视图。parts_hint空表示没有可靠路由先验，不能据此推人物不运动或某肢体静止。
原文导出和正负同视图规则见USAGE §41；升级重建context/ref/plan/export/cache。

## 一处维护，多种职责

新配置：modified_tree/common/event_processing/configs/action_names_v1.json，
schema motion.action_names.v1；读取入口action_concepts.action_name_tables()。
action_nominal_knowledge继续是共享正向carrier/name视图，原用途、NP闭合、身体
writer和候选生命周期共用。不是新增公开图/附属谓词/slot或第二个动作本体。

- nominal_names：表面名到core、carriers（do/perform/repeat/take/make）、body_carriers。
  身体许可独立，不由动作名、词形或verb2parts自动赋予。use/with只可作为已有
  身体修饰框架的许可，不是自动动作carrier。burpee的body_carriers为空。
- posture_carriers：从原posture_concepts_v1.json成员动态派生，不复制姿态家族。
- phrases：原12个两token别名、核心、既有style及open_vocab_only原样迁移；
  这是表达身份，不能代替carrier/主体/断言证据。不是任意长度活动短语匹配器。
- legacy_take=true只保留原6个take名词别名。新成员默认不改变legacy/macro。

新名增加一个条目即可，例如本轮burpee：
```json
{"core":"burpee","carriers":["do","perform","repeat"],"body_carriers":[]}
```

条目登记不是充分语义证据，仍需正例/反例和验收再发布。不得自动抄WordNet noun、
将piano物体单独当动作、复制部位prior为本体或为新core猜身体/编辑权限。
当前名词形式只沿用原base/base+s/base+es匹配；不声称不规则复数或任意多词名已解决。
后续扩展见ROMO_ACTION_CONCEPT_MAINLINE.md。

读取按配置内容缓存并返回独立副本；同进程配置变化会刷新运行读取及runtime hash。
旧常量兼容视图为导入时快照，维护工具应使用action_name_tables而非改这些字典。
配置变更使旧context失效，不能热改后复用旧编辑引用；不要把缓存存在当版本不变。
校验拒绝未知carrier、错误类型、名词拼写归属冲突、姿态名冲突及重复phrase。
一token nominal与两token alias是本轮维护范围，不是最终活动概念表示方案。

## 行为与迁移

不扩词迁移：118绑定、32核心、12phrase及6个take别名原样，固定1218七布局0delta。
之后仅新增burpee的3个carrier绑定，库存121绑定/33核心，lexical_forms与部位prior
不变。此前describe的全句前缀会挡住后续新名；现在只在“已认证完整提及NP＋已有
协调边界”后解除该处mention carrier的阻挡，不卸掉plan/否定/模态等约束。
未闭合topic、一般指代/主体/断言/引语仍不声称完整解决。

历史AU:B08、CN:B12专门测试“未注册burpee时弃权”，原人工判断保留，用未注册
配置fixture验证其原前提；本批N02/P13分别验证生产已注册的同类场景。不是改旧gold
或把失败改成EF。首次构造入库metadata错误与真实审核evidence指向manifest的失败
已保留，新revision纠正后入库；不算额外人工条数。

固定1218中2条RoMo新增burpee，显式drop/jump全部原字段保持；umbrella与组成动作
并存是旧粒度政策，本批不将其宣称相互独立或改变child结构。两条新概念均已人工
局部复核；全部31例及各回放见STATUS/REVIEW及COMPLETE/summary。
旧编辑权限保持：提取burpee不代表能编辑该动作或它的身体/姿态。不新增反义动作
替换或跨事件传播。交付新增配置，最小bundle由37变38文件，必须整套核验。

## 收尾与下阶段

既有三步顺序现闭合：动作名用途统一→集合NP窗口→正向知识维护/有限准入。
下一主线是RoMo L1的具体活动名与多词表达发现，按ROMO_ACTION_CONCEPT_MAINLINE.md
先做索引/曝光/留出隔离，再做机械候选普查和小批审核；HumanML3D保留兼容回归。
本轮未读新全集/新留出，不把2个富集真实变化或31例通过率当总体准确率。
回退2227cba或collection-np-01-v1，人工、旧gold、失败Run和曝光记录只追加保留。
