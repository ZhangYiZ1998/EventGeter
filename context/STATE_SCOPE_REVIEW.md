# STATE-SCOPE-01.v1：实现复核与反例

2026-10-26，实施合同为STATE_SCOPE_CONTRACT，原研究目标和gold保持不变。

本批落实PARTICIPLE_OWNERSHIP_IMPLEMENTATION_PLAN的A：先认完整身体补语，再退休
已证明的非核心候选，最后绑定owner/身体/状态。不是在最终slot字典删除direction，
也不是为elevate/extend/clasp逐词设例外。只改caption_frames、extraction_roles、
compact_slots三份runtime源码；动作名/别名、词形、姿态资源与运行父版相同。

caption_frames共用body_reference_at/body_complement_end，复用原身体NP、关系和
有界对象引用。旧维护闭合沿legacy模式保留权限；新完整范围用同一证据。RolePlan
新增一个瞬时configuration_scopes表，在论元绑定前处理static/process/attribute；
不写入公开Event，不构造新的长期关联图。已认证静态才占有补语、退休候选；being
过程绑定实际子核心并阻止同一身体泄漏给walk。未知前置属性只保护词位，不填姿态。
compact_slots明确阻止新process来源自动进入侧别writer。

正反对照包括：

| 配置/语法证据 | 反例与期望 |
|---|---|
| with right leg elevated on a box and arms extended | 实际elevates/extends保留；第二身体不归伪elevate |
| keeps hands clasped in front of chest | keeps hands clasped together旧来源规则保持 |
| folded left arm | folded the left arm是实际动作 |
| gloved hands | 不强填gloved为姿态；真实gloved-hands文本不回归 |
| focused/controlled hand movements | hand不是最终head，不伪造解剖配置 |
| with hands clasped, then jumps | jump保留；否定/外部施事不给新静态许可 |
| left arm being extended | extend及left_arm/forward保留，walk无该身体 |
| foot followed by foot | 已认证合成kick/tap核心保留，不被表面分词吞掉 |

第一次candidate1为35/38，固定池7变化中5正确、2回归：gloved错误姿态及followed by
合成kick被退休。未接收这两条为新gold。前者改为语法属性模式，后者保护非字面
语义实现的既有core receipt；维护旧规则误标为新来源也已修正。candidate2为38/38，
补5真实变化和3回归目标后candidate3/4为46/46。candidate4包含最终编辑拒绝检查。
历史输出与源码均保留，不把Run COMPLETE说成每个中间目标通过。

固定5变化全部有局部人工判断；stand+squat、dog/spin等原残余未在本批重标为正确。
不同布局的状态/body编码按既有语义对照，旧gold不改。新51判断由20旧目标复用、
18预存反例、8输出后实际/回归、5拒绝清单构成，均按时序/来源入库；4批3829/3023。

编辑请求池变化单独审查。退休12个旧根部位或重复核心请求，新增10个状态身体
组成请求；1204→1202，22delta均为no_editable_span/no_unique_explicit_side_component。
refused_inventory_migrations只接受逐项列明的键/caption/owner/状态值/身体和derived
双侧来源，要求没有补丁或新文本；原成功、额外delta、错绑定/原文均拒绝。6个工具
测试防止把它用作通用验收豁免。原159局部/62整句成功无变化。

原56研究判断逐条开发回放，不改93/22/7/2分母：主目标61→77/93，反例11→21/22，
输出后1→1/7，绑定1→2/2，无已满足目标丢失。身体31/31不等于所有真实复杂状态
已解：RAV2:09的stretch owner尚未认证，A不跨进C的活动身份判定；对象17/19、
维护10/14、旧复用6/13仍有缺口。原14待办与父版输出相同，仍保留其原期望。

最大两项共享机制和两轮反思边界已到；停止A加规则，B处理object NP head及内部
修饰/引用，C处理维护型活动、名词动作家族及词形知识。未知语义、其他主体和复杂
被动不强猜。没有释放新预留或重复报告独立准确率，没有扩大编辑权限。

完整验收与最终隔离交付以STATUS列出的COMPLETE Run为准；本复核不是最终HVP。
