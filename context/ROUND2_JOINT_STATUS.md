# ROUND2-JOINT-01.v1：第二轮5/5，供独立复测的候选

2026-10-16；父b7c92c6/LOCAL-BODY-SOURCE-01.v1。范围完成不等于反馈清零。
原库SLOT-EDIT-02.v1、两端正式6717271均未动；不自动部署、不改模型/训练目标/正式指标。
接入与迁移看[ROUND2_HANDOFF](ROUND2_HANDOFF.md)，API看USAGE_zh §30。

## 结构收口与本批修正

沿用同一表达/实际谓词起点/身体head/角色/投影/编辑许可的职责链，仍13稀疏槽、扁平Event。
没有新增谓词图、业务slot、动作词表、编辑策略或传播。

三个运行模块有界变化：

1. extraction_roles：姿态realization的身体主语检查改用实际predicate起点，与同一realization
   一致；动作名内部left arm不再冒充整个谓词的主语。真实The left arm waves仍受保护。
2. manner_expressions：闭合判断复用instrumental_marker(lemma,surface)，slowly using their
   right hand不因using旧token为use而漏方式；finite uses不是using连接器。
3. compact_rewrite：新来源的未闭合窗口尾界复用RELATION_OPENERS，拒绝…right hand from
   等截断产物，不再维护漏项的介词子表；caption与旧来源许可不扩大。

重复职责审查：以上两处集合/判定已复用。不强删未分类nominal/take fallback与legacy分支，
因为并未证明全部被receipt覆盖，四/五个组合残差也证明职责仍未迁移完全。不是“清理未做”
或“代码越少越好”；删除需与覆盖/失败证据一起单独立批。

## 验收和真实未满足目标

证据前缀artifacts/round2_joint_20261016_：

| 检查 | 结果/边界 |
|---|---|
| 初始24原目标 | 初测17符合；最终19符合、1人工纠正、4暂缓，不称24全过 |
| 当前联合硬条件 | 24/24，包含22原/边界满足项与2显式人工修订；另27项本模块单测 |
| 暂缓组合诊断 | 5项原目标仍未满足，单独保留unmet_goals.jsonl，不算硬条件通过 |
| 完整acceptance_v1 | 1534运行、1528通过、6保留expectedFailure；Parser1359/基础60/工具115 |
| source_freeze_v1 | 62源码/配置/测试冻结；仅上述3运行模块变化 |
| 固定1218七布局 | 各1218，提取/核心/窗口/槽/关系/部位全保持；旧默认评分保持 |
| 两版caption侧别 | 各1165/61，状态/原因/文本/patch保持 |
| event_local/方式/速度 | 1165/158、133/42、57/23，全部旧请求行为保持 |
| 旧E1/原库 | 5941保持、原14SHA保持 |
| 普通/traced/iter/export | 3profile×2mode×24=144记录一致；reparse保留选项，缓存签名区分profile/mode |

所有人工预期、错误假设、失败候选与修订保留：原ROUND2_JOINT_CONTRACT/REVIEW及
FINAL_REVIEW不可回写。controls_v1为17/24；candidate_v1为22/25；candidate_v2为24/24。
J17动作名NP外with its已合法获许可；BOUND02有限uses不等于必须发轻动词use核心，均另存
修订，不能算Parser收益。完整中间测试日志未单独封存，未伪造；失败控制与候选源码已保存。

5项暂缓：J13/J19复杂instrumental身体NP到from姿态桥接；J18描述动作名仍残留旧fallback；
J24 take普通器物/跨度；BOUND03 using器物NP仍有独立use核心/方式错归。这些父版本即有，
未新增开放编辑或为24句继续扩句法。source、状态、方向/所有者一般语义覆盖仍不完整。

## 冻结后独立局部检查

source_freeze完成后，seed2026101605从正式入口均匀释放5条未见RoMo L1，先登记曝光，
人工20项局部预期先于输出入库。eligible22→17，永久已见累计75，未打印未释放文本。
结果18/20局部条件满足、3/5整条局部检查全满足。两条失败是场景cups→cup、a stack of
wooden planks→stack伪动作；point/gesture身体与方向的成功不抵消错误。另已见surround场景
关系值得审查，但不事后增加先验检查数。本批冻结后不再调规则。

这是单审阅者、5文本、20局部条件，不是全文gold/总体准确率/动作负例真值。独立检查没有
覆盖所有目标框架，更不能以18/20证明全语料90%正确。失败及输出后分析都入库。

人工库当前原始2075条/1678去重文本；本批+38/5批（含原预期及显式修订），不算独立38样本。
保留上一批16条错误元数据历史及修订链，不能据原始总量当全是有效先验/新构造。完整验收
发生时库为2068/1673；独立预期与输出后残差后到，不回写acceptance历史。

## 交付与后续优先级

CANDIDATE_VERSION.json与tools/verify_candidate.py用于独立副本的全文件/指纹/导入来源与
最小编辑检查，不访问动作数组。原输出、缓存、refs必须隔离重建，不只替换parser单文件。
旧normalizer/motion-cache仍legacy入口，不能自动接新13槽；state/动作名新core需要消费端审查。

下一独立优化优先共同的“未分类名词NP—候选动作—归属生命周期”：cup/stack、take器物、
using器物和描述动作名一起审，不用各自黑名单。其次再考虑复杂body-PP源姿态桥接。
裸姿态静动、弱时间关系、传播和全部direction改写仍不搭车。该顺序是后续建议，不是本批继续实施。

候选接受标签round2-joint-01-v1；检查点20261016_round2_joint_v1。回退上一候选用
local-body-source-01-v1/b7c92c6的新副本，人工库/曝光/既有证据不要随代码回滚。
