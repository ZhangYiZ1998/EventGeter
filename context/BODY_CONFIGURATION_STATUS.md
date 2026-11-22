# BODY-CONFIGURATION-01.v1：结果与限制

2026-10-21，代码父0cf3e31，运行父c4b9e37，tag body-configuration-01-v1。工作候选；
原库SLOT-EDIT-02.v1和两端正式6717271不动。设计/实施判断在CONTRACT、REVIEW；接入见
[HANDOFF](BODY_CONFIGURATION_HANDOFF.md)、USAGE/USAGE_zh §39。

## 共用设计

完整身体NP＋闭合配置＋维护/with/配置并列归属共同出证据，再通过既有Fact/reservation
统一约束state、direction、target，不在最终Event上删错槽。复用body_np并增加仅配置用
的身体表面视图；palm不成为全局hand别名。out保留未定轴，掌面采用palm_facing_*，与
hand的位置up/down分开；relation/reference保留在现有manner_state。没有新增业务槽/图。

新配置组件不开放独立编辑/继承/传播。已授权根部位编辑通过现有闭包验证同Event同head/
组件/跨度及父状态，同步其新状态投影，保持单token patch，不是顺便交换或改写其他部位。
直接选择新状态仍拒绝；复杂未知共享、or备选弃权；动态raise/move/hold up及持物保持。

## 验证与保留证据

- 首24目标基线12通过；最终45局部条件全部通过，不是45份全文gold。两轮10＋8反例，
  2固定变化审查、1闭合反思例；另6局部编辑变化逐项复核。
- 1935测试运行、1923通过、12既有expectedFailure，不增加EF掩盖新目标。71源码冻结。
- 固定1218五role/lean布局各2文本变化：RoMo arms-out/palms-up的错误direction/target
  回到两个身体配置；HML005306:l002增加右臂out状态、右腿kick不变。Event数量3204不变；
  默认legacy/macro及旧评分零变。
- caption侧别两布局各1204/61，较父新增5状态请求全拒；旧成功文本/patch保持。
  local1204/158，6变化=5新拒＋1旧成功返回Event补充同源状态，旧文本/patch不变。
  manner133/42、speed57/23保持；LR582逐项281成功/299拒/2排除、旧前后2172、E15941
  及原库14文件SHA保持。不能只按成功数声称兼容，gate比较状态/原因/文本/patch。
- 45已见输入在隔离父版对照，20 Event全同；其余均为此次局部变化/边界，不是无偏覆盖率。
  没有新留出，永久释放仍85，剩余池未读。
- 人工库原始2726条/2157规范化文本。新增99行含3次24行导入的元数据更正历史、反例、
  重复真实复核和编辑记录，不是99独立新gold；初v1/v2误标及旧16错误历史均保留，最终
  v3正确区分HML R22/RoMo R23。只追加，不改旧人工语义预期。

证据前缀artifacts/body_configuration_20261021_：baseline1；candidate1–7（7最终）；
countercheck1/2；local1–4（4最终）；manner/feedback/legacy_direction/legacy_replay均2最终；
legacy_diff1传错scores参数失败保留、2/3保留（3对应最终runtime）；parent_comparison1/2
（2最终）；source_freeze1/acceptance1主动中断后另建freeze2/acceptance2；delivery/final_gate1。
首候选P09/P12测试误读provenance.value而非normalized_value，语义目标没改。首轮C08/C09
暴露共享方向尾被抢作静态，C06暴露新维护配置的继承许可，均保留原失败并在共用机制修复。
旧成功编辑误撤恢复后，闭合代码复核收紧or，先停止审计才修改，不在冻结Run中更新源。

最终gate含3文档示例、37文件隔离-S标准库运行、manifest篡改拒绝及全量旧patch比较。
完整结果：acceptance（原工作区研究记录：`../artifacts/body_configuration_20261021_acceptance_v2/summary.json`，本次不打包）、
gate（原工作区研究记录：`../artifacts/body_configuration_20261021_final_gate_v1/summary.json`，本次不打包）。

## 未完成与下一步

复杂共享身体配置、任意表面/朝向词、新配置独立编辑、通用主体/断言/代词工程仍不完整。
反例中的no_new_configuration只检查不新增错误静态认领，不保证旧fallback的direction/
path_relation归属正确，例如palms up and down的复杂动态范围仍需后续共同归属证据。
`out of a window/out for help`本批弃权，原文保留不等于结构完整。旧裸holds-brush和burpee
命名覆盖仍待；旧NU:C05动态squat字面EF不改，静态概念修订已在上批解决。

下一做完整器物NP及非Event governor的用途证据，合看trekking poles伪trek和find holds
伪hold/using身体归属，不仅修两个词，也不无界扩英语NP。再评估离线正向词义/动作名
知识是否值得引入。保持结构做减法、先分用途再填槽、旧人工复用、先反例后定规则。
原库和下游部署需另行安排，不自动覆盖。回退代码不回退gold/人工/Run/曝光。
