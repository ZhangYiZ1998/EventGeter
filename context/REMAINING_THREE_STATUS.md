# 剩余三阶段：已按顺序完成

2026-10-15。父版POSTURE-FRAME-01.v1 /03ac807；当前EXPLICIT-RELATION-01.v1。
只改semantic_event_parser_working_20261004，原部署库仍SLOT-EDIT-02.v1，未再次同步。

| 阶段 | 已交付 | 证据与回滚点 |
|---|---|---|
| 1 event_local | 显式局部侧别编辑；同head同侧别root/state投影同步；不返回新全文/context | EVENT_LOCAL_EDIT_STATUS.md；2b6886d / event-local-edit-01-v1 |
| 2 manner_directed | 42新原词副词；独立11条有向许可边；词义/core/限定/冲突守护 | MANNER_DIRECTED_STATUS.md；592da33 / manner-directed-01-v1 |
| 3 explicit_relation | 最终双核心上的强同时线索；不把裸and/comma推弱seq | EXPLICIT_RELATION_STATUS.md；explicit-relation-01-v1 |

三者复用现有RolePlan/来源/事务路径，未新增业务slot/公开图；推荐显式slot_lean_v2+
modifier，默认legacy_v1保持。每阶段源码冻结、测试、已见固定池差异、旧编辑/E1/
原部署hash独立验收。各中间失败Run、错误预期及后续更正均保留，不回写旧人工gold。

最终1275运行1270通过5既有expectedFailure。固定1218：v2新增6条manner、role/lean
恢复1条显式关系，其他核心/窗口/slot保持；default/macro默认评分和提取不变。侧别
caption各1163/59，局部1163/155；有向方式133/42（原速度23、新19文本复核成功），
不是可靠motion负例产量。E1原5941状态/原因/成功文本保持。6联合交互例全过。

5新随机L1在候选冻结后释放，先局部判断后输出，9检查8通过；未通过的是raised stand
器物伪core。另归档arms extended配置误立动作、gymnastic rings器物伪core及腿部cross
漏提等残差。本轮不为美化结果调参。它们指向下一共同问题：名词/身体配置的核心
生命周期与来源归属，而不是继续为stand/ring逐词加黑名单。没有承诺整个Parser已完美。

仍暂缓：无明确线索的弱时序、全量共指/继承传播、任意身体部位互换、广义力度/情绪
反义、完整WSD、名词动作内部方向子任务。不扩模型/训练目标/正式评价指标。本轮
需求完成后不自动开启这些新批次，也不自动部署原库。

人工库本轮合计新增189判断，1493→1682；1389规范化独立文本。源记录、local原文、
backend/options、配置SHA及编辑日志继续保存。接入入口USAGE.md / USAGE_zh.md顶部
矩阵与§22–24，版本入口CURRENT_PARSER_VERSION.json；各组件旧统计仍为历史接受口径。
