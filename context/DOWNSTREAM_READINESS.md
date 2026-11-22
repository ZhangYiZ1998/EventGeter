# 当前解析器的下游使用边界

2026-10-15，LOCAL-SIDE-SAFETY-01.v1。是工程使用建议，不是正式Human Validation Protocol或质量认证。
用户已授权Parser能力更新；没有授权修改动作模型、训练目标、Evaluator或再次部署原库。

当前仅收紧compact侧别的有界省略参照风险，见LOCAL_SIDE_SAFETY_STATUS/USAGE§26；提取及来源许可不变。
两端本次正式实验仍固定6717271，本工作候选不自动替换。不存在“新增来源located即可以编辑”的变化。
下游另已全量复计原列475项为0，仅其统计范围；本地上一批“未复计”保留为当时事实。
以下PREDICATE-ROLE的历史覆盖说明仍适用，不将本轮安全拒绝称为全部R5或所有伪词已解决。

新增伪谓词修正使用现有槽，见USAGE§25/PREDICATE_ROLE_STATUS；新profile窗口/核心会
变化，按版本重建输出与缓存。约475反馈未全量复计，不能声称无伪动词。旧default与原
部署不自动迁移；新增词形/身体配置不自动授权编辑。上轮5L1现为已见回归9/9，而非新盲测。

## 可以现在开始的工作

- 文本分析/批量事件提取：可以。新工作推荐显式slot_lean_v2，open_vocab=True、
  use_caption_nlp=True、allowed_verbs=None，generic_body_motion先固定modifier。
  输出普通Event；local_text保留上下文，13类slot强调已提取语义，来源按需traced读取。
- 训练伪标注和小规模实验：可以在筛选后开始，不必无限等解析器“完美”。将其明确标为
  Parser伪标注，不等同人工gold；保留caption、来源ID、版本/profile/mode/backend及未决信息。
- 文本反事实候选：只消费status=success的正式返回字段，不使用失败日志中的proposed_text；
  原文不覆盖。成功仅证明预先冻结的程序约束，不证明新文本与动作必构成负例。

## 还不能直接宣称的能力

- 不能把全部输出当独立人工真值、穷尽动作/身体标签或正式评价标准。
- slot缺失是未提取/未知，不是语义不存在；parts_hint/mask不证明未提及肢体静止。
  stand_still不是关节全静止；parallel不证明完整时间段等长。
- 一般actor/assertion/共指/对象结果/复杂NP、多空间关系/具体动作去重仍有覆盖边界。
  本版移除stands…and slowly demonstrates/practices的错误方式，但未恢复漏掉的核心；
  共同方式NP已覆盖部分slow/controlled pace等旧缺口，briskly/cautiously已单独准入；
  强姿态闭合源/结果/维持首批已覆盖，普通裸姿态、rhythm/tempo、一般协调/目的/意图
  仍不完整，旧残差不一概称全修复。新随机样本也有backflip漏提/exercise ball伪核心，
  不是只有罕见句式有问题，必须按任务筛选和独立抽检。
  不把同Parser重解析一致作为独立语义评估，不能沿用旧严格分数为新schema背书。

## 接入前的必要检查

1. 冻结commit、event_profile、generic_body_motion和实际NLP backend，按这些条件分开数据/
   缓存；不要训练期间滚动换解析器/回填旧标签。版本变化重新提取，不跨版本复用event_ref。
2. 审查下游标签/loader是否支持*_still、*_up/down、开放核心及新槽路径；不能悄悄把动静
   合回旧stand，也不能把未知槽补0作为负标签。保留原文，缺失字段按未知处理。
3. 对任务关心的核心/槽作独立人工抽检和可复现的数据检查后再扩大；不自行假设固定置信
   分数阈值，因为Parser没有校准语义准确率。构造测试、开发回放和新未见检查分别报告。
4. 若用于hard negative，除文字编辑是否局部之外，另判断与对应动作是否真的不匹配。
   人工最终标准/运动学评价由后续独立工作确定，本批不修改正式指标。

本批恢复using/its/粒子后明确身体NP，旧默认及旧编辑行为保持。新增身体执行来源
provenance capability=blocked，不能因普通slots有值或grounding=located就当可编辑。
现支持显式event_local侧别（USAGE§22），只返回独立局部文本/Event，不返回新caption/
context；不能将其冒充整句连续编辑结果。仍无传播或任意方式反义替换。实际支持矩阵见USAGE开头，验证范围见
BODY_FRAME_STATUS与POSTURE_FRAME_STATUS；姿态新状态仍blocked，USAGE§21有使用示例。
方式新增42原词，11条有向边另按sense/core限定；不靠粗词族授权。显式同时关系按
闭合双核心恢复，不把and/comma当弱seq；USAGE§23–24及REMAINING_THREE_STATUS为当前范围。
冻结后随机5L1的9局部检查8过，器物stand伪core等已知残差未修；训练侧仍需任务抽检。
原库未部署此版，其他项目不会自动获得新能力。

## 已实查的旧入口风险

longtext_event_normalizer.parse_and_normalize目前仍调用旧默认，不会自动启用slot_lean_v2；
motion_event_cache构建仍以旧动作标注簇/allowed_verbs解析并对齐，不是新profile训练数据
构建器。profile/mode的显式signature隔离不等于cache构建已经迁移。文本export支持
slot_lean_v2新schema/new路径，但实际训练pipeline仍需独立接入检查，不在本批改模型。

## 推荐推进顺序

先固定新版本做任务级小批提取和伪标注训练试验→独立抽检并记录失效结构→冻结正式数据
版本再扩大。当前无需为了开始分析继续无止境加规则；优先修任务真正遇到的共同缺口。
旧训练/原部署若正在使用旧接口，继续保持，迁移采用新输出目录和显式适配，不原地覆盖。
