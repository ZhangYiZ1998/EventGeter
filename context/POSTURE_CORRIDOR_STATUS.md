# POSTURE-CORRIDOR-01.v1：身体通路与人物姿态归属

2026-10-19；父a8fde22 / INSTRUMENT-FRAME-01.v1，tag posture-corridor-01-v1。
仅工作副本；原库SLOT-EDIT-02.v1、正式下游6717271未更新。仍扁平Event/13业务槽，不增
附属谓词、图、编辑policy、传播或自动parallel；默认legacy/macro保持。

## 共同修复

运行只改extraction_roles与compact_rewrite：

1. 既有姿态actor_gap从“最多5词/简单身体”改为完整消费通路：已知修饰/粒子、至多一个
   直接身体或自指NP、至多一个with/using身体工具NP。复用body_np和已有instrument receipt，
   不跳过未知词/普通对象/新主体/任意PP。六族姿态表达、realization和源/结果/方式分流不另造。
2. 已归属整个人物的source/result/manner_state完整范围，不再由配置writer重复读成手部
   位置。例如punch with right hand in standing position保留punch的右手和一个人物站姿，
   不生成“手位于standing position”。真实hand-on-hip、arms-down配置及独立进入动作保护。
3. 窗口恢复不等于编辑授权：既有新局部身体来源guard遇整人姿态，仍拒绝跨姿态编辑，原因
   unverified_local_body_posture_dependency。仅该需额外认证的event_local来源；旧caption/
   直接身体来源不批量关闭。源/结果状态本身未开放编辑。

独立stand_still/kneel_down、身体主语、引用/否定/条件及另一人物边界均保留原政策。
普通器物take a cup from kneeling原目标仍未修，不借本批新桥接强判对象或改旧gold。

## 验证与边界

- 1771测试运行/1759通过/12既有expectedFailure：parser1596、foundation60、tools115。
  J13/J19原目标恢复硬测试；BOUND03上批已恢复，此次也恢复测试wrapper；所有gold不改。
- 47局部条件：24初始、10首轮、10次轮、3已曝光HML兼容。基线15/24；v1 24/24，首轮
  33/34暴露双重认领；v2修复。完整测试又发现旧R2J:BOUND01意外编辑放行，经安全收口后
  v3为47/47。全部旧Run、失败和人工判断保留，详REVIEW，不只报告最终通过数。
- 固定1218七布局、默认评分零变；本批在该池无新增覆盖证据，不把构造收益冒称真实全量
  改善。47已见对照与隔离冻结父版比较29 Event完全相同；这是局部开发对照，不是准确率。
- caption两版各1199/61成功，local1199/158、manner133/42、speed57/23保持；所有旧请求
  状态/原因/文本/patch保持。旧前后2172、LR582逐条保持，LR仍281成功/299拒绝/2排除。
  E1 5941零变化，原部署14SHA保持。没有默许新side/姿态编辑能力。
- 冻结68源码后独立随机5L1：先登记/人工14目标再解析，12满足、4文本满足其局部条件。
  一句burpees漏命名核心、hands planted伪plant，原预期和失败保留，不调参；隔离父版5条
  Event全部相同，确认旧残差。不是全文gold/总体语义率，也不证明新增姿态桥接覆盖。
- 人工+54/6batch，原始库2501/2012规范化文本，含旧16错误元历史及修订，不当全有效独立
  gold。未见池重算12→7、此次11全副本家族、累计永久释放85；只读选中的L1，不读动作。

证据artifacts/posture_corridor_20261019_：baseline_v1、candidate_v1–v3、countercheck_v1/v2、
source_freeze_v1/acceptance_v1、local/manner/feedback_replay_v1、legacy_direction/replay/diff_v1、
parent_inputs/comparison_v1、holdout_check/holdout_parent_v1、delivery/final_gate_v1。
独立文本及原始判断见holdout_releases/posture_corridor_20261019_v1与人工库对应batch。
CONTRACT/REVIEW/INDEPENDENT_REVIEW为不可回写来源；旧gold/Run/曝光不能覆盖或回滚。

## 下一步判断

不继续无界扩本批：普通对象/工具与复杂身体配置后的姿态、完整主体/断言等仍单列。
独立抽查提示下一优先评估“维护谓词＋身体补语＋分词状态”的共同用途判定，联系keep/
hold的旧歧义，保护真实plant，不设planted黑名单；命名动作burpee覆盖另作知识边界问题。
先查证据/频次、冻结对照反例再决定，不承诺每个残差都继续修。

接入见HANDOFF和USAGE §36；重启worker、重建context/ref/plan/export/cache，保留原文及
正式冻结输出。代码可回父a8fde22，但人工/曝光不回滚；原库或下游部署需单独授权。
