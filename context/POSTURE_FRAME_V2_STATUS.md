# POSTURE-FRAME-02.v1：第二轮第3批，有界姿态用途

2026-10-16；父e4b76fa/NOMINAL-FRAME-01.v1，第二轮3/5。仅工作副本；原部署SLOT-EDIT-02.v1、
两端冻结6717271均未更新。不改模型、训练目标、正式指标或历史gold。
原契约POSTURE_FRAME_V2_CONTRACT与中途REVIEW已作人工来源，保留不回写。

## 机制与结构

仅extraction_roles.py一个运行模块变化。原姿态处理的内部闭合NP读取提为共同
posture_expression，复用原六族注册/realization/身体NP及RolePlan/Fact生命周期，
由表达与实际governor共同确定源、结果或维持用途，再共同控制候选、窗口、槽与来源。
不增加业务slot、公开附属谓词图、renderer或编辑权限，slot_lean_v2仍13类稀疏槽。

- 明确已实现人物动作后，from闭合姿态可作source_state；补punch等非起身动作，
  或经短自指/明确身体NP的来源，不从大窗口扫任意from。主体/引号/否定/意图保护沿用原框架。
- 结果继续要求具体governor证据：stop/end/finish、显式get…up、已审somersault/cartwheel、
  lower-self/own-body进入姿态；in对lower另要求down。普通对象/it/单手lower不证明整人进入姿态。
  in本身不等于结果；原to/into转换与已认证源后地点PP兼容保留。
- 主体明确的in-姿态NP、前置in-PP保留注册静态核心；独立remain/stay闭合姿态碎片也维持。
  动作后的普通in-姿态附加内容进入manner_state，不再重复发姿态事件。
  whilst-still held姿态和有界系词＋still/程度＋过去姿态共享静态投影；进行式反复进入不据此判静。
- 给定/维持姿态不意味着整条caption所有时刻不变，也不证明未提及肢体不动。这里没有新增
  弱parallel/and关系或持续时间推断。after/before真动作、进入粒子、原动作名类型/次数均保护。

例子：

| 输入 | 当前验证范围 |
|---|---|
| punches from a crouched position | punch.source_state=crouching，不发独立crouch |
| stops in a standing position | stop.result_state=standing |
| lowers themselves into a seated position | lower.result_state=sitting；不是lower任意对象都许可 |
| person in a squatting position raises… | squat_still＋raise；不另把相同姿态复制进raise状态槽 |
| waves in a lying position | wave.manner_state=lying，无独立lie |
| is still crouched down | crouch_still，不是crouch_down |
| still kneeling down repeatedly | 不据still强造kneel_still |

所有新状态来源保持可追溯，仍blocked；不开放状态value/新身体来源/方向编辑或继承传播。
闭合短语之外的go from standing to kneeling、from sitting on…等裸形式仍明确暂缓，
不强制归一新转换核心。不承诺反馈348桶全部消除。

## 反例、修订与失败留痕

证据前缀artifacts/posture_frame_v2_20261016_：

- baseline_v1：36局部原目标13符合，固定1218零变化。candidate_v1为35/36、4真实变化。
  原C13 ends with a sitting position drawing要求end，但父版本也没有end；器物复合核心
  超出本批，不新增drawing/end黑名单。原预期不改，新增命名单测expectedFailure保留目标。
  初次完整测试1278中4失败断言均来自这一目标（单项＋三profile）；该次终端stdout未封存，
  原基线/候选/人工记录保留，不伪造独立完整日志。
- countercheck_v1：追加10反例后43/45；B05 is still crouched down仍误为进入，已通过共同
  系词held框架修复。B03原要求negated stop必须出事件是不恰当测试假设，另存B03a修订，
  改为所有输出均不可获新姿态状态，不靠缺失stop的空断言验证安全。原B03/失败不覆盖。
- candidate_v2：当前45硬条件全过。原36目标为35满足＋C13暂缓；原10边界中B03更正、其余
  9满足，再加更正后的B03a共45。不能说46个原目标全部通过或把人工修订伪装成Parser收益。
- 完整acceptance_v1/source_freeze_v1：60源码/配置/测试文件冻结；1463项运行、1457通过，
  6项expectedFailure＝原5项＋本次新登记的旧C13缺口，不是新增语义回归被默默忽略。

## 真实回放与编辑兼容

- 固定1218七布局：legacy/macro零变；五个role/lean布局各同4原文变化，不相加作20个样本。
  v2 modifier事件3213→3211。两条补源状态、两条改静态核心；此池没有新增结果状态命中，
  结果族收益当前主要是明确构造回归，不能据此估计总体语料覆盖。
- 4条局部变化已全部入库复核。lower herself的旧hand-only部位先验、后续left-arm fall的
  路由及look.target=twice等原有残差另外注明；不把局部姿态修正称作全文/部位全正确。
  旧M000628完整gold仍保留parallel crouch；新source角色判断另存，不改gold/原评分。
- 两profile各1165整句侧别请求/61成功，状态/原因/成功文本/实际补丁保持；局部1165/157
  同样保持，0请求变化。方式133/42、原速度57/23保持；E1 5941零变化，原部署14文件SHA保持。
- legacy_replay_v1/legacy_diff_v1：旧1218解析/评分字节不变。全程只读既有文本，不读motion。

人工库新增52/5batch：36初始构造（26输出前、10发现后）、10输出前边界、1输出后预期修订、
4真实输出后局部复核、1C13暂缓记录。库1965判断/1600规范化独立文本，不是新盲测或全文gold。
final_gate_v1复核60源码、同4变化集合、4个已有文档示例及人工来源，不重复增加判断。

## 版本与后续

标签posture-frame-02-v1，检查点20261016_posture_frame_v2_v1。入口/槽schema/default不变，
运行module指纹已变，需重建context/ref/cache；普通local_text仍规范化，编辑只按原文来源。
接入示例见USAGE/USAGE_zh §28；旧文档中的“尚未开放”按其历史批次解读。

下一第4批仅审明确using/its/粒子后/on-body新身体来源的event_local同部位侧别认证；
第5批再做跨族联合验证和整理。不是直接解除337来源blocked；caption守护、原库/两端冻结不动。
本批不继续追全部裸姿态、器物NP、共指、弱关系或部位先验；已知缺口留有证据可后续归并。
