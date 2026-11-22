# MANNER-NP-01.v1：共同方式NP与来源窗口

2026-10-14，工作副本有界接受；基线97b678b，Parser基线MANNER-ROLE-01.v1。
标签manner-np-01-v1，检查点20261014_manner_np_v1；原部署仍SLOT-EDIT-02.v1。

## 本次实现

- 只显式slot_lean_v2；仍13个业务slot，不增公开图、附属谓词或编辑策略。
- 同一个nominal_expressions判定闭合NP：in ... manner/way、at ... pace/speed、
  with抽象质量名词。表面形容词/程度/协调与实际名词头和介词兼容共同决定，不按-ed
  或control黑名单过滤。本批新增的high/low限定只用于energy质量名词结构，既有
  at high speed等保持，不将high/low全局直接写入manner。
- RolePlan创建facts前复用这份NP证据去除内部伪core；最终核心后复用同一表达确认
  owner/投影，未确认不强绑，也不把已删核心的任意论元转送给邻居。
- 旧窗口规则会在NP内部逗号或前置with处再次裁掉确认来源；最终裁剪后保护同一
  manner_expression Fact，不越过下一core。这不是新增语义事实/编辑许可。
- phrase仍小写token形式，raw/provenance保留原标点和字符span。例如原文
  `at a slow, controlled pace` → manner=`at a slow controlled pace`；完整来源可定位于
  local_text，controlled不再独立作为control。完整phrase编辑仍blocked。

## 试验收窄与原目标

首24构造预期13/24；广义rhythm/tempo试验23/24、固定1218有27变化。但完整回看发现
旧strokes/drums对象名伪core获新槽，以及骑行节奏是否属于lean的歧义。不用样本ID/
词黑名单硬挡，整族先不准入；广义audit_v1/controls_v1、所有原预期及27局部判断保留。

最终33自然构造原目标28满足；4条rhythm/tempo目标暂缓，1条逗号后controls原已漏提。
这些目标未改写为“应当不提取”，测试保留原断言并明确expectedFailure；另2机械测试
检查来源保护不跨下一core、不接受未知Fact角色。不是声称33/33或完整语言能力完成。

## 实际验证

完整证据前缀`artifacts/manner_np_20261014_`：baseline_v1、controls_v1、audit_v1（广义
试验，未接受）、audit_v2（最终）、side_v1_v1/side_v2_v1、legacy_replay_v1、
source_freeze_v1、acceptance_v1。全部不可覆盖，冻结51源码/测试/配置/工具文件。

- 995测试运行＝823 Parser＋60底座＋112工具；990通过、5已知未实现目标，非995全通过。
- 旧1218默认输出/评分逐字节一致；role_bound_v1、slot_lean_v1及其separate模式各1218
  输出保持。旧E1 side5941匹配/状态/成功文本无变化，原部署14SHA保持，未部署。
- 新v2只有5条变化，全部局部人工复核：两个control伪核心移除、3个完整方式补充；
  4条窗口变化含2条旧有pace完整来源恢复。保留core的非manner槽/关系不变；
  3237→3235事件、224→227方式值、33→36词型、226可定位，只是覆盖/结构计数。
- 原57速度请求status/reason/成功文本保持，仍23成功。两compact profile各1153侧别
  请求按源ID＋实际core token anchor＋slot/value对齐，状态/原因/来源能力/实际patch
  保持，各59成功。v2有2条请求因伪core移除从event2变event1，不宣称旧序号/ref稳定。
- 两generic mode的最终5变化目标输出一致。ordinary/traced/iter/reparse及旧manner/
  body/方向编辑边界由完整测试保护。未扩WordNet运行词型、反义词对或writer许可。
- +66判断＝33构造预期＋27真实试验局部＋1旧失败边界＋5最终真实局部；4个新batch，
  库1322判断/1088独立文本。无新留出、全文gold、语料准确率或动作负例结论。

## 下一步与反思

本批收益来自共同NP证据与生命周期，不是增加副词表；一次广义试验足以暴露新owner
问题，故及时收窄，未继续追到完整英语并列/词义消歧工程。slow circle/slow rhythmic
motion、rhythm/tempo整体及controlled roll等仍有残差；当前仍可用于筛选式分析/伪标注，
不需要把所有残差修完才启动下游，也不把缺槽作否定。

下一词汇准入可先从已有WordNet审查中选择少量有明确谓语归属的副词，独立验证表面
义项/句法正反例与旧行为，避免等完整句法系统才做覆盖。rhythm/tempo保持单独未决，
之后集中研究“明确谓语、协调宾语、动作单位名”的共同核心证据，不按反馈逐词修补。
若需要容忍已有正确能力退化或扩大事件粒度/编辑权限，再请求负责人裁决。
