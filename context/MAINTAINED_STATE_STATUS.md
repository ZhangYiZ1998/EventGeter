# MAINTAINED-STATE-01.v1：结果与限制

2026-10-19，父46898c1 / POSTURE-CORRIDOR-01.v1，计划tag maintained-state-01-v1。
只工作候选，原库SLOT-EDIT-02.v1和两端正式6717271保持；不是问题清零或正式训练升级。

设计来源：[CONTRACT](MAINTAINED_STATE_CONTRACT.md)、[两轮反例回看](MAINTAINED_STATE_REVIEW.md)。
接口增量：[HANDOFF](MAINTAINED_STATE_HANDOFF.md)、USAGE/USAGE_zh §37。

## 结构变化

维护谓词的论元类型知识共享于普通对象保护与身体补语。新状态复用原配置writer，维护＋
完整身体NP＋闭合分词联合决定归属/槽/候选退出，不按plant/clasp动词特判，不增另一图。
旧已知归一保留；新状态保留planted/clasped/flexed等原词；keep/maintain用maintain_pose，
hold旧核心不全批重命名。新身体来源明确标记且两scope拒绝编辑，不自动传给后续代词。
仍扁平Event/13槽，不改default/legacy/macro，不新增policy、传播、parallel或运行时词典。

## 验证证据

- 初29局部目标先冻结，基线18满足；最终48/48，包含首轮10反例、次轮8边界、1真实变化。
  不是48个完整事件gold；no_new_source只说明不新增此许可，不代表旧fallback正确。
- 三组测试合计1820运行、1808通过、12既有expectedFailure；没有新增EF掩盖本批目标。
- 固定1218：五role/lean布局各1条局部变化，旧keep+lift归为维护上身lifted；lie/kick保持。
  单独以RoMo/输出后局部判断MS:REAL01入库；legacy/macro及原评分零变。
- caption侧别两布局各1199请求/61成功，local1199/158，manner133/42，speed57/23。
  旧结果、原因、文本、补丁保持；无新编辑成功或授权。
- LR582逐条状态/原因/文本/补丁保持（281成功/299拒绝/2对齐排除），旧前后2172保持。
- 48已见输入隔离父版30条Event相同；原planted伪核心在开发重放恢复，但burpee漏核心仍在。
- 人工新48/4batch，原始库2549/2055规范化独立文本，旧16元数据错误历史及更正保留；
  原始记录数不等于独立/有效gold数。不新释放留出，累计永久释放85，剩余池不读。

证据前缀artifacts/maintained_state_20261019_：baseline_v1；candidate_v1/v2测试适配中断保留，
v3首29过，v4最终48过；countercheck_v1/v2；source_freeze_v1冻结69源码；acceptance_v1；
local/manner/feedback/legacy_direction/legacy_replay/legacy_diff/parent_inputs/parent_comparison均v1。
最终交付核验用delivery_v1/final_gate_v1，包括3文档示例、37文件隔离标准库运行与篡改拒绝。
完整验收结果和E1兼容计数见summary（原工作区研究记录：`../artifacts/maintained_state_20261019_acceptance_v1/summary.json`，本次不打包）。

## 未完成与后续判断

原上批独立5文本12/14局部结果不回写，本批已见修复不称新盲验/总体准确率/动作真值。
burpee命名、keeps squat名词维护、hold brush歧义、复杂/未知NP及一般主体断言仍未解决。
未知共享分词/目的/颜色尾、无维护词的任意配置、新状态编辑等未开放，宁可不新增认证。

下一批先审已有维护族的名词动作/姿态补语和普通对象分类，联合旧keeps squat、hold brush
反例，复用carrier/action-name receipt，判断是否值得改变。burpee属于命名动作知识覆盖，
另评估可扩展registry及离线候选机制，不在本批只补一词。不将两类当一个规则强行解决。
若继续引出通用主体/宾语工程，先回看收窄。本批完成后停止扩覆盖。

回退用父46898c1或既有posture-corridor-01-v1；旧gold/人工/曝光/完成或失败Run不随代码回滚。
接入先核全部配套SHA并重建context/ref/plan/export/cache，不覆盖原文/正式冻结输出；部署另议。
