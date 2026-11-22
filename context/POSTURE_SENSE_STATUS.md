# POSTURE-SENSE-01.v1：验证状态

2026-10-25，父257dfb6，tag posture-sense-01-v1。
以artifacts/posture_sense_20261025_acceptance_v1及final_gate_v1的COMPLETE为凭据。

- 姿态族7→10，新增plank/headstand/handstand；完整1–4词名称复用同一配置与
  动作/姿态NP，允许名词型姿态无held词形；sit up→sit_up，与腹肌练习分开。
  无公开Event/13业务槽/谓词图/finite base/身体prior/编辑policy扩张。
- object_homograph、材料实体、闭合完整名称与支撑展开结果联合裁决；裸hold a
  plank、普通walk to、move hands to、脚up/forward都不强加结果姿态。原state槽
  承接source/result/manner，实体目标保留foam head stand，不拆内部stand。
- 自然12机械代表来自6458线索/6435已曝光开发文本，8局部目标、4明确待审。
  36构造+8自然+1旧复用：baseline1 21/45、candidate1 45/45。追加12反例后
  countercheck1 54/57；candidate2代码位置错误失败保留；修正后candidate3 57/57。
  +5固定变化复核/+2旧目标恢复后candidate4 64；目标边界复核后candidate5 65/65。
- 完整2911 run/2900 pass/11旧EF：Parser2567、基础60、工具284；262源冻结，
  含全tools Python树。专项294通过；跨profile测试适配保留旧丰富manner差异。
- 固定七布局各1218：legacy/macro0变，现代五布局各5变；lean_v2为3196 Event。
  5变全部入库复核，原并行动作身体/方向/目标/方式保持。旧SF:B28/B36目标
  恢复，新resolution不覆盖旧范围纠正；B46只保留不由地点推静态的纠正。
- caption side每profile1204/62、local1204/159，变化均0；manner133/44、speed57/25。
  原2速度绑定及F1速度局部坐标证明继续继承，本批无新绑定/坐标迁移。
  LR582与前后2172含source_ref补丁逐字段保持；E1默认5941回放不变。
- 新3state/名词次数编辑全部拒绝；原状态provenance按整条/0记录读取，不新加
  /value叶子。new_edit_probes1寻错路径失败保留，2为最终；无编辑扩权。
- 69人工判断/2批→3634原始/2879规范文本，4条待审不算通过目标或整句gold。
  F2另6个复合目标继续未认证。无新预留释放，累计12，仍194+194，旧库存7。
- 38文件最小包、-S隔离/篡改拒/3文档例、8导出布局及3196 raw/traced窗，由
  final_gate核实。原库14hash与正式6717271未部署重导，不改模型/指标/最终HVP。

Runs posture_sense_20261025_：natural_queue1、baseline1、countercheck1、candidate1–5
（5最终，2失败）；freeze/acceptance1；local_safety/manner_safety/feedback/legacy_direction/
legacy_replay/legacy_diff/parent_comparison/direction_patch_check均v1；new_edit_probes最终2
（1失败）；delivery/final_gate1。失败和基线完整保留，不当新独立率。

下一先扩展独立释放工具/合同的版本冻结，再从剩余预留释放新文本；旧12不再
充当未见。回退257dfb6保留人工/曝光/失败尝试及历史gold。
