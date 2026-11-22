# ACTION-NAMES-01.v1：实例、反例和两轮反思

2026-10-23。局部判断，不是全文Event gold。首25条中11条来自刚才已看输出的
构造probe，时间after_discovery_output；其余14条在本轮输出前声明。
首入库因constructed与post_output_review类型不匹配被拒，v2修成构造判断并保留
11条时间；N04 token锚点在第一次本轮输出前由10纠正为8。失败源未覆盖。

## 先验证整理本身

旧118绑定/32核心/12phrase全部迁入一份静态配置。migration_v1仍18/25，通过数
与baseline1相同；migration_gate1逐字段核对七布局各1218、0变化。姿态名单从原
配置派生、legacy take仍6别名，身体许可和lexical identity保持分工。

## 第一轮：只增加已确认缺口burpee

新增3搭配do/perform/repeat。candidate1为24/25：单数/复数/集合及器材头、未知
carrier、身体权限、mention等通过；“describes burpee, then performs burpee”
仍只有perform。不是burpee词本身特殊，而是nominal_realization的describe前缀
跨已闭合mention作用域，已知cartwheel的弱路径会掩盖这个问题。

继续前先声明4条：描述后two burpees、plan控制、while真正执行、两次纯提及。
countercheck1为25/29，再修共享realization：只有已确认完整mention receipt之后
的and/then/while/whilst可使那个mention carrier不再阻挡后续；其余guards保持。
candidate2为29/29；无新动作专用判断或全句放行。此轮反思后停止扩主体/通用
断言、PP/协调，不另造一套句法图。

## 固定自然变化的局部人工判断

全部变化来自已见RoMo固定池，两条：

1. 8D60lXS53425gr6eJbKP3_segment_11：
   “the man performs a full burpee, dropping to the floor for a pushup before jumping back up.”
   完整burpee应作为具体命名活动，显式drop6/jump14全部原字段保护。pushup部分
   不在本批新准入/审核范围；不把旧无提取当它不是动作，也不立即展开新一轮补词。
2. XwdEqIp2BDAVS_E-D9AJM_segment_1：
   “the man performs a series of burpees, dropping to the floor and jumping back up.”
   同一新动作名复用集合边界；drop7/jump12原字段保护。没有可靠部位prior时保持
   空parts_hint，不从宏观动作知识猜下游路由或肢体是否静止。

这些是post-output局部审核，另2条入库；真实审核第一次因evidence指向manifest
不被admit_file接受而未入库，v2改指已哈希changes.jsonl，判断未改变。
最后candidate3为31/31。全部31人工判断/3成功batch已入库，不重复计拒绝导入。
父31局部输入18同13变，含重复/构造范围，不能称自然总体增益。

## 历史控制的知识前提

AU:B08、CN:B12以前专门以“burpee尚未知”为前提判断无mention/collection receipt。
现在生产准入后这个知识前提改变。保留原spec/gold，用shared
historical_name_knowledge fixture只在这两个历史scope中移除新注册；生产当前行为
另有新spec验证，不悄悄覆盖旧判断或增加EF。完整运行必须两者都过。

完整验收首轮Parser2020/基础60通过，tools两例揭示旧previous_parser只加载少量
依赖，不能支持新的顶层知识模块。acceptance1/91源freeze1失败证据保留。修复工具
在新Parser入口下从指定Git版本物化完整data/config依赖，不回落当前配置；补充
配套配置确实生效、缺配置拒绝、archive主文件hash匹配等检查，原旧单文件/旧helper
路径仍支持。新冻结v2纳入工具及专项，共93源；Parser运行源不因该工具问题再改。

## 容忍的残差和阶段边界

新知识不等于finite verb/OOV、body、编辑许可。waltz/tai chi/器乐活动、一般多词名、
不规则复数、未闭合PP/引语/协调、一般actor/assertion及宏观活动与组成动作的粒度
仍未完整解决。全部有归处：命名活动覆盖进入RoMo新主线，其余按影响留账；
不因pushup等新线索继续延迟本轮收尾。不声称31/31是独立盲测或RoMo召回率。
