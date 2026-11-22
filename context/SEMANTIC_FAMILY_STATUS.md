# SEMANTIC-FAMILY-01.v1：验证状态

2026-10-24启动，2026-10-25收尾；父75f7beb，tag semantic-family-01-v1。
完成须核对acceptance_v4/final_gate_v1的COMPLETE，不以本文替代。

- 最终candidate4局部检查111/111：初50构造+26机械自然、7复用、12反例、15固定变化，再加1项坐标复核。
  其中3检查按显式范围修订；sit up/head stand留姿态批复核；rowboat的静态sit预期缺少证据，只复核原注释，
  不承诺增加静态输出。
  初baseline1 18/76，candidate1 70/76，candidate2 95/95，candidate3 110/110；
  candidate4 111/111；这些局部检查不是完整语义gold或总体准确率。
- 9练习族+11器乐族复用原配置/语法。身体同形的完整名称、器乐论元内部修饰、
  闭合副词及空间复数集合分别先认领；不添加Event/flat13槽、身体prior、编辑策略。
- 完整2775 run/2764 pass/11旧EF：Parser2437、基础60、工具278；256源冻结含全工具。
  acceptance1的5个历史前提/技术fixture失败及source_freeze1保留；acceptance2的工具3个旧前提失败亦保留；acceptance3的1项local坐标差另有明确复核；修检查及加坐标验算后v4通过。
  专项401失败摘要与37个动作知识复测也保留，不拿专项代替完整回归。工具相关67项专项复测通过。
- 固定七布局各1218：legacy/macro零变化，现代5布局各15变；lean_v2 Event数以
  acceptance的profiles/unified_events.jsonl为准。15变化全审入库，旧未改问题不当新gold；lean_v2为3196 Event。
- caption side每profile1204/61/0；local1204/158/0；manner133/44/0；speed57/25
  （2历史绑定迁移、1项经审坐标迁移）；manner亦有同一局部坐标迁移。LR582、前后2172含patch逐字段同；E15941默认兼容回放同。
- 新5编辑探测2成功：显式with left hand及后置slowly；新名词count、双臂任意分量和
  动词/器乐名之间的slowly仍分别受原拒绝机制约束。没有以来源可定位代替编辑授权。
- 最小38文件、stdlib -S、篡改拒、3文档例、8导出布局及raw/traced窗口以final_gate为准。
  原库14hash及正式6717271保持；不部署重导，不改变动作模型、训练目标或指标。
- 人工+114/5批→3503原始/2764规范文本；候选4752出现/4746文本仅开发线索。
  本批新增预留曝光0，累计12、剩194+194，旧库存7；无新独立总体率或最终HVP。

artifacts/semantic_family_20261024_：natural_queue1、baseline1、candidate1–4（4最终）、
parser_probe1、source_freeze/acceptance最终v4（失败1–3保留）、local/manner/feedback/
legacy_direction/legacy_replay/new_edit_probes/delivery/final_gate均v1；parent2最终（1保留），legacy_diff2最终，
其1因命令误用scores.json失败而保留。原始spec、范围修订及所有人工批次不覆盖。

下一专批继续layup的词汇载体/动作数量身份，再plank姿态/物体、2项姿态问题及1项原注释复核。
不声称覆盖所有动作名或主体/断言/空间/支撑语义。回滚75f7beb不抹人工/失败/曝光。
