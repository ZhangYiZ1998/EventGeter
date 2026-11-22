# MAINTAINED-NOMINAL-01.v1：维护名词姿态与对象边界

2026-10-19，父cf468f4。实施前局部人工判断来源，入库后不改写为验收结论。

复用维护族valence、动作名receipt、六族姿态registry和闭合姿态NP。新许可仅已实现的
keep/hold/maintain＋直接完整姿态NP，投影registry的static_core，核心anchor仍是姿态名。
不额外增加一个maintain_pose或同义manner_state副本；本批不开放编辑/继承/传播/parallel。

1. 提取共享姿态NP头部识别，供原介词姿态表达与新维护名词共用；原介词的闭合/主语/
   归属约束保持。显式standing/kneeling/seated/lying/crouched/squatting＋pose/position/
   posture/stance覆盖整个配置族，不仅squat。
2. 裸名词不能从动词词根一律生成。hold a stand/lie常为物体或谎言，不是人物站/卧。
   registry增加可选nominal_forms，初仅已审squat/crouch；省略时不准裸名词。旧registry
   结构兼容，新成员/别名验证冲突；无新运行时WordNet/LLM。普通动作carrier沿用原知识。
3. 新维护NP要完整闭合，不能吞普通对象、另一个主体、未知compound或数量化练习。
   未分类不等于物体；holds a stretch原动作保留，holds a brush旧裸持物目标仍待正证据。
   本批不会再次以“没在动作名表里”删brush/stretch。描述明确的wooden/red等旧对象路径保留。
4. 旧NU:C05的require=squat混淆动静标签。保留原gold/EF及失败历史，新增明确修订目标
   squat_still，依据用户宏观动静设计而非顺应运行输出；不声称旧字面目标恢复通过。

先冻结局部正反例再基线，两轮反例，固定1218所有变化局部判断。保持默认/legacy/macro、
13槽及旧成功编辑/E1/LR582逐条/前后2172；新局部来源无新增授权。冻源审计期间不改源码。
若引出通用词义/主体/宾语工程则收窄；不通过枚举brush黑名单或只补burpee冒充结构修复。
原库/正式6717271不动，最后commit/tag，所有gold/人工/Run/曝光不回写或回滚。不新读留出池。
