# SOURCE-TEXT-EXPORT-01.v1 验收与限制

2026-10-22，父f9508cc，tag source-text-export-01-v1。Parser抽取/编辑运行仍
NOMINAL-SPAN-01.v1；CURRENT/72冻结源/22个runtime源hash不动。新交付清单显式
component_release，版本不是假装抽取规则又变了一版。不部署原库或正式6717271。

默认导出完全保留。opt-in新增schema后缀/两原文字段/记录对齐状态/manifest契约，
单次Parser＋复用traced对齐；无新slot、结构图、LLM/NLP依赖、传播或编辑许可。
看SOURCE_TEXT_EXPORT_HANDOFF及USAGE两语言§41。新模式只写新路径，两个文件非跨文件
原子事务，完成由manifest/output hash共同确认；失败不覆盖源数据或晚到他人文件。

## 实际验证

最终candidate_v5：28专项通过；完整Parser1796运行1784过12既有EF，foundation60过，
tools177过；不重复计专项，总2033运行2021过12既有EF。既有12EF未回写、没有新增EF。
这次重跑了全部测试，不沿用旧1989数字。后续final_gate独立验证交付/docs/完整性。

与本批前冻结父导出器比较8种合法布局（legacy/macro各1，role/lean各两generic模式）：
legacy18构造行，其余17行，默认JSONL逐字节一致；source模式剥除新增字段/后缀后旧
字段逐项一致。空caption+外部tags对macro/role/lean原本非法，另外开关×profile验证原
拒绝不变，不混进合法对比。默认不调用traced对齐；新模式每条输入仅一次Parser。

固定已见1218（1000RoMo L1、218HumanML3D）/3201Event字段回放：旧Event零变化，
与完整traced的raw文本/span零差异，3201/3201回切。只字段回放，不将RoMo伪称正式
HumanML导出，不读motion/原始全集/新留出。留出累计仍85，本批无新释放或盲测准确率。

覆盖TF:P01–12旧构造对照/TF:R01–12既有真实局部判断；新增STE:C01–06局部预期、
STE:R01残留解释共7人工行/2有效batch。库原始2807/2214规范化文本，不等于全部有效
独立gold，旧错误/更正均保留。C01纯场景box仍伪动作，人工“应无Event”目标不改；
导出不引入也不修复此旧问题，6条不宣称语义全过。详细说明SOURCE_TEXT_EXPORT_REVIEW。

side局部raw/normalized正负对与manner caption正负对门禁通过；manner_local仍拒。
Unicode、重复词、空白/标点、名词动作/器物、姿态、无事件、多事件、合法/不匹配外部
tags、输入不可变、输出/临时文件碰撞/别名、晚到目标、失败不发布均有针对性测试。
hardlink成对发布冲突可能剩完整单输出，测试明确保留此非事务边界，不能冒充完成。

## 记录与后续

artifacts/source_text_export_20261022_：baseline_v1；candidate_v1–5（5最终），旧失败
全保留：1错误manner local测试假设；2旧box人工目标不满足；3非法跨profilefixture；
4不同profile拒绝码不相同的测试假设。运行Parser未为这些测试修改。
残留人工首导入引用failed Run被安全拒绝，v2引用最终COMPLETE但误标构造来源的kind被
拒，v3只更正kind，review_timing仍after_discovery。旧描述保留，没有重复入库。
delivery_v1/final_gate_v1保存完整候选及隔离-S/篡改证据。

后续从宏观词法用途证据与现有窗口问题分布继续收敛：box场景、rock face、裸brush、
burpee等不能全当同一个问题，更不能只加词黑名单。先复用人工库，合看概念命名/
普通名词/实际述谓证据，再评离线静态正向知识。窗口自足/指代/断言和词形保真分开，
不无限扩NP/主体工程；新实现另冻结反例。原库、下游正式重导仍需单独安排。
