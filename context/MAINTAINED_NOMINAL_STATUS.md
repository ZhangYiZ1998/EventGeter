# MAINTAINED-NOMINAL-01.v1：结果与限制

2026-10-19，父cf468f4 / MAINTAINED-STATE-01.v1，tag maintained-nominal-01-v1。
只工作候选；原库SLOT-EDIT-02.v1与两端正式6717271保持，不是正式训练部署或问题清零。
设计及人工来源：[CONTRACT](MAINTAINED_NOMINAL_CONTRACT.md)、[REVIEW](MAINTAINED_NOMINAL_REVIEW.md)。
增量接入：[HANDOFF](MAINTAINED_NOMINAL_HANDOFF.md)、USAGE/USAGE_zh §38。

## 共用结构

姿态NP头识别供原介词姿态及新维护名词共用；两者分别保留闭合/主体/实现条件。维护族
＋直接完整姿态NP共用已有动作名receipt和registry.static_core，消费完整carrier/NP跨度，
不新增维护事件或同义manner_state，不按squat/hold单例修补。六族明确姿态头可用；裸名词
由可选nominal_forms正许可，初仅squat/crouch，防stand/lie歧义；旧三字段registry兼容。
新身体来源无新增编辑/继承，不增slot/图/policy/传播/parallel/default或运行时NLP依赖。

## 验证

- 初27先登记再基线，14满足；最终46/46局部条件：45生产条件＋1显式附加registry测试。
  两轮反例10＋8，1真实变化复核。不称46完整gold或生产新增lunge。
- 1868运行、1856通过、12既有EF；未增加新EF掩盖目标。原NU:C05 require=squat字面gold
  与失败不改，新增squat_still概念修订通过；裸holds-brush原目标仍未满足。
- 固定1218五role/lean布局各1变化全局部看：holds low squat position原hold+squat变成
  squat_still，low/talk/gesture/明确复数手保留。v2 3205→3204，默认legacy/macro及评分零变。
- caption侧别各1199/61、local1199/158、manner133/42、speed57/23旧行为保持；没有新成功。
- LR582逐项状态/原因/文本/补丁保持：281成功/299拒/2排除；旧前后2172、E1 5941均保持。
  原库14文件SHA完好。定位不等于编辑许可，不称动作/语义正确率。
- 46已见输入用隔离父版比较，26 Event相同；B08生产registry比较不加lunge，本来不是生产
  提取目标；配置扩展另以明确测试ctx验证。不新释放留出，累计永久85，剩余池不读。
- 人工新增46/4batch，原始库2595/2095规范化独立文本；旧16元数据错误及修订历史保留，
  原始总数不等于独立/有效gold数。

证据前缀artifacts/maintained_nominal_20261019_：baseline_v1；candidate_v1–v3（v3最终）；
countercheck_v1/v2；source_freeze_v1冻结70源码；acceptance_v1；local/manner/feedback/
legacy_direction/legacy_replay/legacy_diff/parent_inputs/parent_comparison均v1；delivery/final_gate_v1。
candidate2/counter2扩展B08的旧诊断输出用了生产重解析，原证据保留；candidate3明确标注
explicit_test_registry并写实际测试ctx，不回写旧Run、不改人工目标或冻结实现。
最终gate核3文档例、37文件隔离标准库运行和篡改拒绝。完整验收见
summary（原工作区研究记录：`../artifacts/maintained_nominal_20261019_acceptance_v1/summary.json`，本次不打包）。

## 未完成与下一步

裸holds-brush词义证据不足，未知对象/动作名/复杂NP、一般主体/断言、共享多head、burpee
命名覆盖未完整；本批不对未分类内容新增静态或删除权。新维护来源也未开放编辑。保持
用户原则：状态/动作按用途分类，结构做减法，不为一个词再造规则或附属图。

下一先对已见池的维护族未分类补语做机制分布与代表样本审查，比较姿态/普通器物/动作名
需求规模，再决定是否值得离线整理正向词义/动作名知识。不要无界扩通用主体/宾语工程，
也不要仅增brush黑名单或burpee一词。不直接消费剩余留出、不自动部署，本批完成停止扩覆盖。

回退父cf468f4或tag maintained-state-01-v1；gold/人工/Run/曝光不随代码回滚。接入完整核配套
SHA，重建context/ref/plan/export/cache并重启worker，不覆盖原文/正式冻结输出，部署另议。
