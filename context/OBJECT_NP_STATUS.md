# OBJECT-NP-01.v1：空间NP候选生命周期第一层

2026-10-18；父7bccf3f / DIRECTION-LR-02.v1，tag object-np-01-v1。
仅工作副本；原SLOT-EDIT-02和两端正式6717271不动。13稀疏业务槽/扁平Event/default/
编辑policy不变；不是通用NP/POS/actor/coreference解析器。

## 实际改动与判断

只有caption_frames.py、extraction_roles.py两个运行模块。复用object_nps同一receipt：
head认证只排除其伪core；新范围的end=None，不截断完整target或改变其原规范化writer。
新增on/under/over/behind/beside/near/by/between/among确定空间NP，以及接在已认证head
后的of复数；冠词/所有格、已有实体描述词、有限复数证据+闭合尾界，不靠verb部位先验。
保护已审动作名、姿态族、身体、方向和现有LOCOMOTION族；名词语法不是非动作语义证明。

两轮反例真实改变了方案：先修复完整of补语被截断、数量of误删jab、未知compound错闭合；
再撤回from/to/into/in/with的新排除许可，另at也不扩，保护into a spin、begins with a
stretch、ends with a roll、from a spin to a jump。复用LOCOMOTION保守保护goes on a
run/march；不是把run单独放黑名单。不把新许可未命中当成否定旧fallback。旧描述NP保持。
完整过程见不可回写的CONTRACT/REVIEW；当前scope以本STATUS/USAGE §33为准。

## 验证结果

- 1601运行/1590通过/11 expectedFailure：parser1426、foundation60、tools115。
  原6项保留，另5项是在冻结父版同样失败的原目标，本轮新登记而不是新回归。
- 51当前局部硬条件通过；原29预期按原标注24满足/4未满足/1Schema更正，另B09未满足。
  未满足N10 at-stack、N11 from-rock、N12 to-rock、N15直接宾语boxes、B09复杂源姿态/目标。
  都以原预期保留expectedFailure；N24原Schema错误另存S24，不改gold。
- 1218七布局：legacy/macro零变化；五role/lean布局各3文本变化（退出2个场景rock、1个支撑
  block），v2事件3211→3208。3变化全部人工局部复核；head on block恢复既有manner_state。
  old默认parsed/scores完全不变；补语edge/base/center/side-of-body保护。
- caption侧别两版各1165请求/61成功；event_local1165/158、方式133/42、速度57/23均保持；
  旧前后方向2172请求状态/原因/文本/patch保持；E1 5941条零行为变化；原14文件SHA保持。
- Judge LR582请求仍281成功/299拒绝/2对齐排除，全部旧状态/原因/patch/文本保持；不借提取
  修复开放编辑、不把程序一致性当动作或自然语言真值。
- 隔离父版57个已见控制比较47 Event完全相同；五个原未满足目标父版与本版均失败；阶段
  spin/stretch/roll四反例恢复且Event与父版相同。不是独立测试或全文gold。
- 三个上轮已见真实残差：over a stack、by red cups、between rocks的伪core退出。
  种植句仍漏plant；surround环境事件仍存在；不把局部修复回写成上轮独立目标全通过。
- 新增68人工局部记录/6个成功batch，库原始2270条/1845规范化独立文本；旧16条错误元历史
  及修订链保持，并非全部有效独立gold。新构造先登记，已见真实与输出后审核如实标after。
  两次导入失败（标签/错误manifest证据路径）与v1原文件保留，修订v2；无新未释放池访问。

证据前缀artifacts/object_np_20261018_：baseline_v1、candidate_v1–v5、countercheck_v1，
最终candidate_v5/source_freeze_v1/acceptance_v1、local/manner_replay_v2，
feedback/legacy_direction/legacy_replay/legacy_diff_v1、parent_comparison_v2，
delivery_v1/final_gate_v1。旧失败、试验和人工来源不覆盖；冻结65源码后不改运行文件。
本批没有新独立留出；累计永久释放80，下一取样须经曝光闭包重新计算，不能直接读池。

## 下一步及停止线

优先合看普通直接宾语/动作名/阶段载体及其实际realization，复用候选生命周期，不单独给
box/spin/stretch等打补丁或只扩词表。之后处理unknown base目的动作plant的准入（不是NP
排除能解决），再做using-body-PP到源/结果姿态桥接。长/重复主体及方向过拒仍未消失。
本次停止扩大NP语义域，不创建通用实体图、传播或新编辑兜底。语义/动作准确率未估计。
交接见OBJECT_NP_HANDOFF；升级重建context/ref/plan/export/cache，原序号可能变化。
代码可回退7bccf3f的独立副本，但人工库/曝光/完成和失败Run不回滚。部署仍需用户另授权。
