# NOMINAL-USE-01.v1：动作名、普通对象与提及用途

2026-10-18；父1778168 / OBJECT-NP-01.v1，tag nominal-use-01-v1。只工作副本，不部署原库/
正式下游6717271。扁平Event/13业务slot/旧API/default/编辑policy保留，没有公开附属谓词或图。

## 共同改动

只有motion_event_parser/caption_frames/extraction_roles三个运行模块：

1. 已有carrier×name知识抽为同一个action_nominal_knowledge，供实际动作名、对象保护与
   mention命名共同使用，未扩大实际动作名许可，不从verb2parts或部位先验推语义。
2. 明确实义谓词的冠词/所有格/数量/有限复数/实体描述对象复用object_nps head receipt，
   在窗口/槽writer之前排除伪核心，end仍可未知，不截断完整NP或另造对象slot。载体/阶段/
   意图不凭未知补语获得排除权；维护族hold/keep等需实体描述词，裸hold brush仍未修。
3. describe/discuss/mention的受审、闭合动作名属于mention用途，消费认证NP内的候选并在
   既有blocked掩码中退休修饰归属，不让clockwise/right leg等落到剩余动作。只有直接已识别
   turn方向后缀可共同闭合；后置PP/副词或未知compound不认证，保留旧未分类fallback。
4. 直接宾语不是一个s词尾就成立：裸非限定分词后没有明确NP证据时弃权；既有LOCOMOTION/
   姿态族也不能仅凭复数形状断言其后为对象，保护standing pivots、walking stumbles。
   实际is carrying brushes、holding a wooden box仍可认证，不建通用及物词表。

CONTRACT为初始计划，REVIEW与FINITE_REVIEW保留反例导致的收窄，不能只看首次31/32或
相同成功总数。内部mention用途不是新增输出结构，也不增加编辑许可/LLM重写/继承传播。

## 验证

- 1667运行/1654通过/13 expectedFailure：parser1492、foundation60、tools115。
  旧11中的ONP:N15恢复正常通过，原标注未改；另新登记3个父版已失败目标，故剩10+3=13。
- 62当前硬条件满足。原32目标30满足/2未满足，首轮16目标15满足/1未满足，次轮12全部
  满足，真实回归及构造5满足；不声称原65目标全过。D05裸hold brush、B08 using导致manner
  窗口错位、C05 keeps squat保留原目标与expectedFailure，父版也失败；未改gold。
- 固定1218：legacy/macro及旧评分零变；五role/lean布局各4文本变化，v2事件3208→3204。
  两个blue/wooden box、shift grip、move mop的名词伪核心退出，全部局部人工复核；mop实际
  主动谓词保留，路径归move，不证明人体整体往返。hold裸mop的试验修复因范围收窄撤回。
- caption侧别两版各1165请求/61成功，local1165/158、manner133/42、speed57/23保持；
  E1 5941行为零变，旧前后方向2172状态/原因/文本/patch保持，原部署14文件SHA保持。
- LR582最终281成功/299拒绝/2对齐排除，全部旧状态/原因/文本/patch逐条恢复。早期相同281
  success曾掩盖3个真实谓词丢失的伪alignment排除，候选及反馈v1/v2保留，最终feedback_v3。
- 冻结父版隔离66条已见输入（65控制+旧plant）42个Event完全相同；3新登记未满足目标父版
  同样失败，N15原stack/box→stack恢复。plant仍漏且Event与父版相同，无新独立样本或真值率。
- 人工+76/5batch，原始库2346条/1904规范化文本；含旧16元历史错误与修订，不当全有效独立
  gold。所有人工预期/真实差异/退回结果入库，不重写旧gold。未读未释放池，累计释放仍80。

证据前缀artifacts/nominal_use_20261018_：baseline_v1、candidate_v1–v6、countercheck_v1–v2；
source_freeze_v1/acceptance_v1为拒绝且主动中断的旧试验（failure保留），最终source_freeze_v2/
acceptance_v2。最终local/manner_v4、feedback_v3、legacy_direction/replay/diff_v2、
parent_comparison_v3、delivery_v1/final_gate_v1，冻结66源码；未在冻结后调候选。
根CANDIDATE_VERSION.json及verify_candidate验证配套文件、普通/trace、side/manner/LR和新
对象/mention/实际谓词smoke；隔离纯标准库拷贝与篡改拒绝、三文档示例检查通过。

## 剩余与顺序

未分类take/make/perform、裸维护补语、未知compound/后置mention PP、一般actor/assertion
仍不完整；原at/to/from a rock、复杂源姿态、surround环境谓词也没清零。下一先联合核查
using连接器/实际use和目的补语（含plant未知基形准入），再接复杂body-PP源/结果姿态。
不应仅扩大词表或把所有to后词都提为动作；凡新候选改变了窗口，必须一起查归属/编辑门。
当前停止扩本批NP/mention族；无动作模型/Evaluator修改、自由重写、任意部位/全方向编辑、
全局路线/回指保证。升级重建context/ref/plan/export/cache并重启worker，旧序号不稳定。
回退用1778168独立副本；人工/曝光/完成与失败Run不能回滚。原库与正式下游需另获部署授权。
