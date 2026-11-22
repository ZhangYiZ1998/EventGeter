# GENERIC-MOTION-01.v1：泛称身体运动的双模式输出

2026-10-14工作副本有界接受。标签generic-motion-01-v1；契约见GENERIC_MOTION_CONTRACT.md。
不是全英语名词化解决方案，不部署原库/切legacy默认，不改模型或Evaluator。

## 实现

RolePlan在最终窗口和身体写槽前统一认领有界motion(s)/movement(s) NP。与具体名词动作
共用body_np及realized_nominal_frame；先处理名词用途、实现框架/主体/边界，再改变候选布局。
方式类别MOTION_QUALITIES只提供语义知识，不给movement全局别名、不按s词尾决定粒度。
原具体动作名及jab替代路径保留。本批没有完成一般move→wave去重、in…manner空间歧义。

新generic_body_motion=modifier / separate_event，仅role_bound_v1/slot_lean_v1支持；None默认
modifier。legacy/macro显式传值拒绝，不无声忽略。普通、traced、iter_text_lines及文本导出
均传递；options/context_ref、重解析、导出manifest和显式cache namespace隔离策略。
旧cache helper无显式参数调用的兼容签名保留；新调用应明确传策略，不复用旧cache。

with rhythmic arm movements：默认用manner_state的moving＋arm＋qualifier=rhythmic；另一
模式用move/body_parts/manner，普通relation_to_prev=parallel。不把这解释成精确全时间段
等长或新的时间图。makes/while making的身体运动在两模式下都可为move；具体gesture不吞。
原句不修改；generic来源可定位仍编辑blocked，不成为新继承根。主体未知/不实际执行/
更高NP/未确认of所有者时保留未决证据，不认证人体运动。粗parts_hint不表示未提身体不动。

## 验证与证据

均为artifacts/generic_motion_switch_20261014_前缀：baseline_v1、countercheck_v1–v2、
acceptance_v1、source_freeze_v1、legacy_replay_v1/diff_v1、real_review_v1、
prior_random_replay_v1、edit_audit_v1、final_gate_v1。完成目录/旧失败均不覆盖。

- 844测试（707 Parser＋60底座＋77工具）；23运行控制×2模式=46组，通过。
- 初17控制通过后，6自然边界追加产生40/46；of外部所有者被误绑，现共用NP闭合条件
  不认证该尾补语。有限motions另属旧NON_PHYSICAL集合缺口，原语义positive仍保留；
  一条输出后运行边界只验证原拒绝，合成候选测试验证新机制不吞该有限谓语。
  **不能称原23个自然语义目标全实现**。
- 默认1218文本输出/评分逐字节一致，旧E1 side5941匹配/状态/文本不变，原14SHA保持。
- role/lean相对NOMINAL-BODY有17变化/16独立文本，全量局部复核40/40；14条文本有局部
  方式/归属改善，另2条仅去伪谓词、身体方式仍未覆盖。不是16条完整修复或完整gold。
  modifier总3237 Event，separate_event总3239；两种模式仅2条记录不同，均复核并保存。
- 1153旧紧凑请求集合、status/reason/成功文本/能力和实际patch相同，成功59；10请求
  before_event随已审查提取更新；1成功updated_event新增rhythmic方式，不改变侧别patch。
  options改变使event_ref变化，识别顺序改变使operation source_ref变化，不称全JSON字节兼容。
- 原5随机仅已见回放14/14；本批无新留出、无总体准确率。新增40判断（24构造含1输出后
  范围记录＋16真实局部输出后），四个不可变batch；库1139判断/940独立文本。

## 回看与下一步

首轮工程全绿不直接封版；自然反例证明NP用途仍需所有者边界，已在同一闭合机制收窄，
不加robot词表。有限motion缺口需要重审旧非物理词分类，不借本批放开，符合工作流§10.1。
fluid arm movements两例仍未结构化：fluid未纳入本批已确认方式类，一例还有协调归属；
原文/未决trace保留，不称没身体运动，不为了指标加入例外。gentle, rhythmic等逗号NP、
未知方式、一般actor/assertion、of-body后置身体、全量具体说明去重仍有界/未覆盖。
下一仍回原T3审共同NP用途与具体说明去重，不继续叠加renderer/公共图/动作词别名。
回滚到nominal-body-01-v1应使用独立worktree；曝光/人工库不能回退成未见。未同步原库。
