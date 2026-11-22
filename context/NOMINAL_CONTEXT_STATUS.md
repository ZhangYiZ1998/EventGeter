# NOMINAL-CONTEXT-01.v1：验证与剩余范围

2026-10-24；父5503727；tag nominal-context-01-v1。
完成以acceptance_v2/final_gate_v1 COMPLETE/summary为准，不以本文声明代替。

- 修改3个运行文件：caption_frames.py、extraction_roles.py、posture_concepts_v1.json。
  复用实体NP、候选退休、prefix_starts、姿态静态/源/结束/方式与count token mask。
  名词物体exercise ball/plant有正向域；with名词前描述不作独立动词；新增姿态
  家族lunge和已有stand载体角色；时间惯用语不作次数。无新公开slot/图、编辑policy、
  身体prior、finite词形库、manner词库或传播。
- baseline_v2 13/33；candidate1 32/33，candidate2 33/33。额外机制选8自然＋5反例，
  countercheck1 45/46、最终candidate3 46/46。固定1218七布局0变化；真实变更
  批准清单为空，不当新人工批次。旧来源/身体绑定和编辑回放应逐项保持，以门禁为准。
- 专项47测试（46目标＋3profile复核）含在Parser；完整验收2530 run/2519 pass/
  11原有EF、108冻结源，全部通过，详见实际summary。人工+46/3批，库3263原始/2564规范，
  不是独立总体gold。
- 新自然8来自已机器曝光开发池，3731出现/3710独立文本富集，不是随机总体准确率；
  source-normalized副本隔离持续保持。400新预留/7旧库存本批不读、不释放。
- 38文件隔离-S、篡改拒、3文档例、继承source-text export 8布局和raw/traced视图
  随final gate确认；原库SLOT-EDIT-02.v1与正式6717271不部署/重导，不改模型/指标。
- 局部修饰文本仍可能保留with、stand in等载体；应取raw_local_text作自然原文。
  once in a while原local窗口可能在while前截断，本批只解决次数误读，未声称全部
  时间分句重构或全英语断言/主体/指代理解完成；未知动作名也未自动新增。
- C冻结后独立释放12条，两层各6，现各剩194；局部结果和未满足目标见单独的
  ROMO_ACTION_VALIDATION_REPORT.md及ROMO_ACTION_NEXT_CYCLE_PLAN.md。来源运行包v1
  指纹保留，交付清单v2只更新文档/验证指针，Parser与资源不变；后续这些12条不再
  作未见，也不制定最终Human Validation Protocol或宣称全库覆盖。

artifacts/nominal_context_20261024_：reaudit1、baseline1（测试错误保留）/baseline2、
candidate1～3（3最终）、countercheck1、natural_queue1，其余acceptance/source_freeze/
local/manner/feedback/legacy_direction/legacy_replay/legacy_diff/parent/delivery/final_gate
均v1；acceptance/source_freeze最终v2，v1历史夹具失败保留。回退5503727，不抹旧gold、人审、失败或曝光。

复核source ID与规范M0行的桥接见artifacts/nominal_context_20261024_source_mapping_v1，
只补来源身份，不增加人工判断/曝光。

独立验证后的文档与指针修订见romo-action-validation-01-v1；delivery_v2替代当前
清单，但C实现的final_gate_v1保留其释放前400/0曝光的原结论。释放后最新隔离和
交付检查见artifacts/romo_action_validation_20261024_post_gate_v1。
