# MANNER-EDIT-01.v1：统一修饰输出与可追溯副词编辑

2026-10-14，工作副本有界接受；tag manner-edit-01-v1。原库仍SLOT-EDIT-02.v1，未部署。
契约MANNER_CONSOLIDATION_CONTRACT.md；下游使用判断见DOWNSTREAM_READINESS.md。

## 输出及接口

新event_profile=slot_lean_v2使用同一RolePlan与writer，只改最终输出lens：style并入manner
字符串列表，13种业务槽，不新增公共图/owner链/动作子类。类型值先保留，接原manner次序，
同值去重但来源不去掉；证据有多处则不能独立编辑。身体/姿态修饰仍在三种state槽，不把
direction混回manner。front/twisting/t-pose信息保留，不借此改核心/布局/身体或重新解析名称。
旧legacy/macro/role/slot_lean_v1保持原值和行为；新profile是契约版本，不是另一套解析器。

普通/traced/iter/export/cache-signature/重解析支持v2。文本导出schema为
humanml3d.text_events.slot_lean.v2，新路径写出；normalizer/motion-cache构建没有自动迁移。
上下文/版本/profile/mode/backend隔离，不复用旧context/event_ref；源码回滚不撤销曝光。

rewrite_slot(...,'/slots/manner/i','quickly',policy='manner_literal_v1')首批只支持
slowly↔quickly单token同speed类。来源必须由真实motion_manner writer选中，唯一且显式，
词形/词面/Unicode位置一致；candidate仅预筛，不是完整编辑授权。复用认证上下文、谓词/
断言守护、字符映射和重解析；补丁前冻结全部Event/token/来源/身体绑定，只允许所选槽及
local/modifier对应词改变，其他保持。source角色/语义/位置变化不受授权则拒绝。
返回原文、新caption/事件/context、patch、event_map和冻结操作日志；输入不变，失败不返回
可消费的新文本/context，日志中的proposed_text不能用作训练样本。沿用local/caption适配器。

前缀程度/比较及enough/as等限定、引用、重复/共享、多值碰撞、否定/意图、未确认附着和
谓词拒绝。类型/名称值、gently等未审查组、slow→quickly词形转换及任意state/verb不开放。
新v2复用已有compact_side_v1/v2，但侧别许可不扩大；其他旧profile不新增manner编辑权限。

## 反例、变化复核与验收

证据均为artifacts/manner_edit_20261014_前缀，完成Run不可覆盖：
baseline_v1、controls_v1/v2、countercheck_v1、attachment_countercheck_v1、
acceptance_v1–v4/source_freeze_v1–v4、legacy_replay_v1/diff_v1、literal_audit_v1–v3、
side_v1_audit_v1–v2、side_v2_audit_v1–v2、final_gate_v1。

- 最终881测试=743 Parser＋60底座＋78工具。27运行控制=26构造＋1已见真实复用，
  12程序成功（11构造＋1真实）；其中否定例无目标事件时按不存在绑定拒绝，不编造Event。
- 首19控制通过后，自然enough反例导致23/24；补范围拒绝，不将原放行算自然语义必错。
  named-pose测试初误用stands句的第一个事件，改为复用原does T-pose资产；新测试两spec的
  repeat方法同名覆盖已修正，全record_id命名。877初验/878再验均保留，不充作最终验收。
- 首真实audit 60请求/25程序成功，人工发现stands…slowly demonstrates误归属仍放行；
  同类practice也被错误编辑。共有编辑许可边界收窄后23成功。途中and边界误伤up and down
  quickly，audit_v2=22成功原失败保留；复用已有repeated_path实际token receipt恢复自然正例，
  不加demonstrate/up/down字符串例外。旧提取误绑没有被改写拒绝“修好”。
- 最终172个manner值，171有来源=99.4%；按全部manner值来源预筛60/172=34.9%，
  两词组60请求，23成功=38.3%。失败37=33谓词绑定未确认、3附着未确认、1限定短语。
  23/172=13.4%仅是本策略单次请求在当前池全部修饰值中的成功占比，不是通用可编辑率。
  candidate含后续拒绝，不给总体语义准确率；没有新盲测/正式人工协议或动作负例验证。
- 固定1218/3237事件，旧default输出/评分字节相同，旧role/lean_v1/泛称另一mode输出也字节
  相同。新v2仅2记录style→manner迁移，全部局部复核；一个名称仍unresolved，不造span。
- 旧E1 5941结果不变，原14SHA一致。v1/v2各1153侧别请求集合/status/reason/文本/实际
  patch保持，成功各59。来源/引用ID按新profile/runtime处理，不声明跨版本稳定身份。
- 12真实输出后局部判断（2字段迁移＋7编辑代表＋3权限变化）全部对应审核，非完整gold。
  26构造＋12真实共新增38判断，五个不可变batch；库1177判断/969独立文本。

## 收敛与剩余边界

此次共同改进是业务修饰统一、来源迁移与独立性许可，不重新铺完整词性/实体/时序系统。
类型/名称和一般方式保留不同的来源角色，但普通消费只读一个manner；不把所有manner
值都当速度、互换词或已可编辑。下批先围绕真实任务的共同谓词/方式附着覆盖，而非扩大
可替换词对或强行提高成功率。独立人工标准和运动学有效性仍由后续工作确定。
分析/筛选伪标注可开始；直接当人工真值或宣称旧训练入口已迁移不可，详见readiness文档。
