# COMPLETE-POSTURE-01：C2c1候选状态与交接

2026-10-30，候选 COMPLETE-POSTURE-01.candidate.v1。工作父 `07ce8398`，运行父
`30f1350b` / PURPOSE-ARGUMENT-01.v1。Git标签 `complete-posture-01-candidate-v1`。

本批候选实现、反例及完整测试已完成；正式编辑/反馈/E1回放与隔离交付验收待做。
CURRENT/CANDIDATE继续指向已验收的PURPOSE-ARGUMENT-01.v1；工作树运行源码已经改变，
它的哈希与旧包不匹配是预期情况。下游继续使用原正式包，待正式验收再切换。
原部署14文件SHA、正式下游6717271及预留曝光保持。

## 共同机制与实现范围

只改4个运行Python模块（action_concepts、caption_frames、extraction_roles、
motion_event_parser）和action_names_v1.json。公开13槽、身体prior、编辑许可、有限动词
词形表不变（382 base）。具体姿态族仍从原posture_concepts定义读取，原10族不复制。

1. 同一个完整NP/head先决定范围与用途。pose/posture/stance为强姿态head；position
   需要已审名称/姿态族，不把first/second position一律当人物姿态。只沿既有pose.forms
   增加sprint start position、tabletop position。更高的diagram/model等器物head仍优先。
   next to等已登记复合关系先整体识别；数量短语不能压成单个未知姿态。
2. 从已有pose及maintenance定义派生幂等的内部generic身份视图；已认证具体族或已有
   动作receipt优先，通用pose不能覆盖stand/kneel/lunge等。早期候选、名义表达和状态
   写入共用范围；描述、否定、意图只保护短语，不因此认证动作事实。明确进入动作仍
   保stand_up等核心；源/结束/方式状态保完整原文证据。

源姿态可复用共同名词读者，跨过一个已闭合位置PP；必须先有显式控制自身body/torso/hip
的证据，不把普通对象或身体prior当人物控制证明。不跨未知词尾、第二个位置PP或目的
守护范围。未认证的非转换动作不能从from-X-to-Y凭空获得一对人物姿态。

默认现代布局的实际例子（局部输出；原文及provenance均保留）：

| 原文 | 核心与相关槽 |
| --- | --- |
| A person demonstrates a riding posture. | pose；manner=[riding]；无独立ride |
| A person describes a riding posture. | 无已认证执行事件 |
| A person kneels in a wide stance. | kneel；manner_state=[{value:pose, qualifier:wide}] |
| A person stands in a wide stance. | stand_still；相同完整方式状态 |
| A person stands up in an athletic stance. | stand_up；result_state=[{value:pose, qualifier:athletic}] |
| A person holds a wooden posture model. | hold；器物不变成maintain_pose |
| A person lowers her torso down to the mat from a cobra pose. | lower；target=mat；direction=down；source_state含cobra |
| A person lowers a doll to the mat from a cobra pose. | lower；人物/玩偶姿态归属未明，不填actor源姿态 |

新增状态来源仍遵守原编辑guard；能定位不代表可编辑。`riding`等姿态类型也不会自动获得
速度/方式字面替换权限；未提及部位不推断为静止。

## 验证与计量边界

[合同](COMPLETE_POSTURE_CONTRACT.md)先绑定基线及范围，原CP判断、Q01更正和分母保留。
主对照75条（12自然、36构造、10旧复用、9反思、8实现控制），三现代布局×两body模式：
本批108局部目标从76提升到108，六配置均满足且无旧满足丢失。原完整121目标仍全部输出：
默认配置原始108/121；按既有Q01精确更正为109/121。12项残错仍保留，不能将108/108说成
整句准确率或全库准确率。显式递延的13目标中有1项已满足，未把它们删出完整报告。

另31条事后固定池/反思记录72目标：slot_lean_v2两模式均31→72/72；原始锚点视图71/72。
Q02仅将CPI:F22的jab核心锚点窗口从jab改为完整throws a single jab，因为原EA:P01已经明确
实际carrier为throw。原标注、原失败、raw_before/raw_after和72分母保留；该更正不算新样本。
较旧role_bound_v1/slot_lean_v1两模式均31→70/72，无旧满足丢失；两项原有target边界残错是
用途to demonstrate与mat from cobra pose，未宣称旧布局也72/72。

固定1218×7：legacy/macro各0变，role29、lean26、unified27、separate26、separate_v2 27；
共30条变化文本，29条新固定局部判断加复用CPI:LEGACY01全部覆盖。原开发122/124、独立
58/66、C0 84/87、NH自然26/27保持，所有回放配置无旧满足丢失。

新鲜完整测试3903项：3892通过、11项保留的已知expected failure；Parser 3453、
foundation 60、tools 390，三套均成功退出。早期编译、endpoint、固定
交互、旧from/to保守反例及full_tests_v1等失败和当时源均保留，不以最终通过覆盖诊断。
本批修复CA:N01原目标后才撤其expected-failure标记；原gold未改。NA:REAL01业务快照、
EA:P01及RA:F11的静态粒度分别按精确旧文本/原完整annotation提供已审迁移视图，其余
原语义条件继续必验；未用宽松匹配掩盖回退，并有篡改拒绝测试。

人工库本批追加41记录/5批：40局部判断、1锚点schema更正；累计4676原始记录、3690规范
文本。同文不同policy/scope为不同判断，不增加独立样本数。这些都是已见开发/事后判断，
不称盲测。仅使用旧曝光475595 RoMo L1/固定池/旧人审；无新reserve或动作数据读取。
400预留仍曝光44、两层各余178、原旧未曝光7。

## 残错与下一步

- C2c2：adjustment(s)等动作名词的共同carrier/head/core贯穿用途准入和显式身体绑定。
- 原N02的伪str、N06泛motion、N08根身体模式、C23/C34及R06/R09等原缺口保留。
- child's pose撇号形式、shift legs into pigeon pose的身体patient与全身结果归属仍缺充分
  证明；boxing defensive arm movement、重复throw/control、部分空间target旧问题继续留单。
- 下一先正式回放编辑/反馈/E1、源码冻结、38文件隔离包/导出与文档验收，再更新正式指针；
  之后实施C2c2，随后C3方式与D复合粒度，不新增第三套语法或为低收益个例堆补丁。

代码回滚到工作父/候选tag时，人工库、失败、曝光账本按append-only保留。当前候选验证
通过后不重复全测，只有源码新改、失败或未解风险才重测。

## 证据与复现

主对照：[candidate_v7](../artifacts/complete_posture_impl_20261030_candidate_v7/summary.json)，基线baseline_v1。
补充：[supplements_v2](../artifacts/complete_posture_impl_20261030_supplements_v2/summary.json)，含冻结父隔离子进程及raw/更正两视图。
固定：[fixed_v4](../artifacts/complete_posture_impl_20261030_fixed_v4/summary.json)，旧目标developer_replay_v1/semantic_replay_v1。
完整：[full_tests_v2](../artifacts/complete_posture_impl_20261030_full_tests_v2/summary.json)，审计candidate_audit_v1，收口candidate_closure_v1。
所有Run目录不可覆盖；复现须选新输出目录。工具为tools/check_complete_posture.py和
check_complete_posture_supplements.py；聚焦及完整运行脚本、失败日志保存在审计history目录。
