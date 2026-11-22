# BODY-FRAME-01：共同词形与身体框架首批

已按BODY-FRAME-01.v1接受，最终结果/限制见BODY_FRAME_STATUS.md；下文保留设计和中间回看。

2026-10-14，父提交d096663，运行基线97146df / MANNER-VOCAB-01.v1。
落实联合反馈审查第一批S1–S3；仅工作副本，不部署/切默认/改模型或正式指标。

## 范围与一处负责

1. 共用冠词/物主限定词知识，增加its；both等模块专属语法扩展不混入通用核心。
   its不是it's，不修原文。旧默认的定语分词判断保留历史集合，扩展由新profile显式使用。
2. 工具连接共用surface-aware的with/using判断；using的lemma为use也能识别，有限
   use/uses不自动变介词。同一判断用于身体工具与后续PP连接，不新增using专用slot。
3. 直接身体宾语可以跨过经过认证的局部动作粒子；仅现有身体移动/转移框架、至多两个
   相邻粒子和同一闭合身体NP，无分句/新核心/已认领来源跨越。over/off等空间歧义不
   作为通用跳词许可；接触目标、支撑、身体状态、物体所属部位与度量必须保护。

事实仍由RolePlan/body_np/逐head配对写出，不用动词的部位先验补字面部位。新词汇
helper只有语言知识/连接判断，无新Event/slot/公开图。真实surface/token字符索引不改。
role_bound_v1、slot_lean_v1/v2共用修复；macro显式口径和legacy需独立回放，不假设相同。
新增helper纳入runtime fingerprint，旧context不得跨版本复用。

## 编辑和非目标

不新增policy/renderer/词对、event_local或传播许可；继续现有来源和请求守护。提取
恢复可能产生新的来源候选/编辑请求，不能把“策略未变”误写成“所有逐条结果必相同”。
旧成功必须保持；新增/变化请求逐条记录，小集合做局部人工复核，有争议则收窄。
名词turn方向、姿态角色、一般结果/共指、manner扩容及新局部编辑不搭车实施。

## 验收与停点

先查库并冻结新局部预期，复用联合反馈B01–B07，不重复冒称新gold。正反例覆盖
using/with/真正use、its/his/it's、粒子前后置、状态/目标/空间、计量、并列和跨核心。
先跑父版控制保留失败，再实现、二轮反例与规则交互；失败Run及原目标不覆盖。

完整测试＋固定已见1218逐记录对照，各profile/mode分开；检查core/window/槽/parts/
来源/继承和编辑，不只报新增side。默认legacy输出/评分及E1须回放保持，原部署14SHA
核验。固定变化小集合全看；新未见仅经访问流程小批释放，不将已曝光下游导出当盲测。
新源码冻结、版本指针/说明/独立commit/tag完成后停本批；不延伸成完整英语NP/实体系统。

## 第一轮差异回看

初31控制从16→31通过，完整Parser894运行/5既有expectedFailure；固定1218中旧默认/
macro零变化，五个role/lean布局各11变化。真实its手臂up in front of句揭示原身体
状态的ref长度已读3词、关系名却回落为in，新增覆盖后会产生错误新状态。
audit_v1保留、不作最终接受。补共享完整关系投影及his/its对照，不按ID或仅its分支
修复；仍不扩一般空间关系，下一同类反例/全池回看后决定是否收敛。

## 第二轮编辑回看

audit_v2的43控制过、固定12变化已局部复核。旧1153侧别请求逐条行为保持，但新增
10请求中stretch-left-arm using-right-hand被程序放行为using-left-hand；同侧宏观肢体
的执行/被操作角色无法据当前绑定保证可靠，不能仅因重解析一致算作改进。
保留两profile side_v1旧试验。复用并归并原nominal_body_heads为实际argument_frames
receipt，记录名词/新增工具/粒子/its执行论元框架；这些新来源可提取但不直接授权编辑
或代词继承。旧nominal规则名和原来源语义保持，不额外建平行owner图。重新完整验收。
