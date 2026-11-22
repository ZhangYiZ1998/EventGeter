# 共享表达归属：复核与两轮反思

28个构造目标先入库，再跑父版本。baseline1有5项测试表示错误：人工使用part/side
分量，compact schema实际合成left_hand等；只修比较器，原人工记录与失败Run保留。
baseline2为18/28，不借后续规范化修正改写历史成绩。

第一轮candidate1为27/28，固定池14处变化。to后缺少名词证据的思路有效，但最初
仅查身体表漏face（它并非body_parts成员），且误屏蔽to shoulder height/head level。
共享既有有限词形知识、名词载体和身体词，明确限定NP/实体NP/身体度量head优先，
无需给hand、face、head逐词设动作分支。此处不改变既有肩高等目标的历史粒度。

从已曝光475595开发文本按4类线索机械选8条，8175线索出现/8155文本；先人审，
未运行Parser。另6反例与4条旧独立后验复核，共46目标。countercheck1为45/46，
余例to perform a figure 4 stretch中perform不在有限动作词形表；它已有名词carrier
知识，复用该来源而非新建谓词白名单。候选v2为46/46。用途尚未成为独立动作时，
不能向前文捐献空间目标；这一点也覆盖get attention/how to use/give a treat等。

第二轮固定变化全审：10处next to从to/goal转为next_to/reference，4处用途伪目标
移除，共14条后验局部批准入库。没有新HumanML固定变化。leash next to puppy的
实体附着、static lunge整体身份仍有不确定，只批准本条空间角色修正，不冒充全文gold。
新60目标均通过；父同60条局部对照27不变、33有变，不以变化数当正确率。

全Parser诊断2259项发现8个失败（含同一问题在不同profile的子测），11原EF保留：
新的补充认领覆盖了已有工具/用途receipt，造成use leash to play tug of war多use；
修为已有完整证据优先。另2项是本测试误要求旧profile具备v2前置gently能力，只缩小
跨profile比较范围，原人工记录未改。失效快照与日志保留parser_probe_v1；不把失败
说成最终验收。真正selected子动作的后续论元也不进入前文未决mask，保护generic
core替换时不会把mask带到新核心。旧spread legs、face left结果、真正to NP均保留。

最终candidate_v5有60/60目标，含新增14固定变化；candidate_v3亦60/60。
v4只避免不存在重复轻载体时的额外语法扫描，未改变预期语义。工具/名词/状态旧
回归须经完整acceptance与final_gate确认。全工具依赖树纳入本次源冻结，包含新增
独立释放/隔离/比较工具，避免旧108文件清单无法复现当前全部工具测试。

不继续追非人主体、任意purpose事实性或所有属性协调。自然body upright and relaxed
只声明upright局部目标，relaxed完整归属仍未认证；用户允许的低优先场景问题继续记录。
名词次数、具体活动身份和plank主线按下一轮计划展开，不用扩词掩盖归属错误。

关闭前第三项是技术追溯检查，不扩英语规则：gate_precheck_v1发现25条LR替换只有
source_ref从op0等移到op1，位置/文本/结果均同。逐条确认新增用途scope与这些Event
local窗口交集全空；原unresolved writer没有像manner/orphaned一样裁剪窗口。
统一裁剪所有未决来源，真实窗口内的未决仍保留；新增1技术测试。最终candidate5
仍60/60，LR582与前后2172连replacements也逐字段相同，完整重新验收，不放宽
门禁忽略source_ref。acceptance/source_freeze最终v2、249源；v1与预检查记录保留。
