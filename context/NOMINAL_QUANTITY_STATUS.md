# NOMINAL-QUANTITY-01.v1：验证状态

2026-10-24；父3cd0b86，tag nominal-quantity-01-v1。
完成以acceptance_v1/final_gate_v1的COMPLETE/summary为准，不以本文替代。

- 最终candidate_v4为50/50局部目标：28初始、10机械选自然、1复用、7反例、3共享
  边界与1后验物体角色。另1英文数词样式修订独立保存；人工+51/7批，库3389原始/
  2671规范文本，不是全独立gold。
- baseline1 15/28，baseline2 23/39；candidate1 38/39，追加修订后candidate2 39/39；
  countercheck1 45/46，candidate3 48/49，最终candidate4 50/50。旧spec/失败均保留。
- 完整2657 run/2646 pass/11原EF：Parser2325、基础60、工具272。252源冻结，包含
  全工具Python依赖。相关历史专项234通过，完整验收是正式凭据。
- 七布局各1218文本逐字段0变化，lean_v2仍3194 Event；真实固定变化清单为空。
  50目标父对照27不变/23有变，不把开发变化数当正确率。
- caption side每profile1204/61/0，local1204/158/0，manner133/44/0；speed57/25保留
  （2项历史来源迁移）；LR582、前后2172包括patch逐字段同，E15941默认兼容回放同。
  新数量2合法替换请求均拒绝，显式body旧守卫仍拒绝，legacy三次→四次成功。
- 38文件隔离-S、篡改拒、3doc例、原文导出8布局及3194 raw/traced窗口以final_gate
  为准。原库14hash与正式6717271不部署/不重导，动作模型/评价指标不变。
- 只改caption_frames/extraction_roles/motion_event_parser；无新Event/flat13槽、
  动作名、身体prior、姿态家族、manner词库、编辑policy或传播。新数量来源located
  仍blocked；原legacy count_times renderer不变，现代profile不继承该权限。
- 预留累计释放12，本批新增0，两层各194，旧库存7；新自然来自已曝光开发池。
  208条数量线索经5类各2选取，不是数量覆盖率或总体准确率。
- 未实现全部英语数词/计量/零次断言、全部物体/支撑/主体或数量层级理解；未决槽
  缺省不等于0或1。多层集合可能超出local窗口，须解析整句，不把local重解析当等价。
- 自然in a row的row伪核心、one-arm rows/pull-ups身份等仍需下一语义族批次审查；
  pushdown/accordion/layup具体化与plank姿态/物体仍待做，不称全库覆盖或最终HVP。

artifacts/nominal_quantity_20261024_：baseline1/2、candidate1–4（4最终）、countercheck1、
natural_queue1、source_freeze/acceptance/local/manner/feedback/legacy_direction/legacy_replay/
legacy_diff/parent_comparison/new_edit_probes/delivery/final_gate均v1。完整说明见HANDOFF/REVIEW。
回退3cd0b86不抹旧gold、人审、失败或曝光。
