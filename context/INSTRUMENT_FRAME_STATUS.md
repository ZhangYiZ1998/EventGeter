# INSTRUMENT-FRAME-01.v1：工具连接与身体目的动作

2026-10-18；父c218b90 / NOMINAL-USE-01.v1，tag instrument-frame-01-v1。
仅工作副本；原库SLOT-EDIT-02.v1与两端正式6717271未更新。仍扁平Event、13业务槽、原API与
编辑policy；默认legacy_v1及macro输出保持，没有新增附属谓词/公开图/传播。

## 本批为什么做、改了什么

前批确认using的原词连接识别不等于退出use核心，导致窗口、方式和身体归属连锁出错；
unknown base的plant也与同一use-body-to框架有关。故先于复杂body-PP姿态继续扩规则，
处理共同候选生命周期，而不是分别给use、plant、sculpt加词表补丁。

只有extraction_roles与manner_expressions两个运行模块修改：

1. RolePlan在最终窗口/槽writer之前收集有界instrument receipt。实际前动作＋闭合工具/
   身体NP的using可退出独立core；独立uses/is using、新主体、未知compound不因此合并。
   工具沿用实体描述词与动作名保护；前核心到using只允许已知方式/方向走廊，不跳过任意NP。
2. use＋完整身体NP＋to＋实际核心共用receipt，决定carrier退出、窗口前界及逐head身体归属。
   旧代码只拿第一head、不保留普通复数，现复用body_np，保持左右手/腿区分。
3. 未准入基形仅在强身体purpose＋紧接限定词宾语中有界补入，不新增plant名单/通用to规则。
   词类/作用域守护沿用已有知识，否定/引用/条件/提及、工具purpose及复杂修饰不新认证。
4. manner区分actual core与using carrier的窗口起点，不因前界相邻就把前动作slowly抢给后项；
   独立前缀证据仍按原规则处理。未分类框架保留旧fallback，不强制删核心。

## 验证

- 1720测试运行、1708通过、12既有expectedFailure：parser1545、foundation60、tools115。
  NU:B08旧using方式目标恢复，仅撤wrapper，不改gold；其余旧目标不偷改成已解决。
- 29初始＋12首轮反例＋10次轮边界共51局部预期通过。基线22/29，candidate_v1 28/29；
  v2 29/29但后续R03暴露方式错归，v3最终51/51。初Run与失败全部保留，详见REVIEW。
- 固定1218：legacy/macro及原评分零变；五role/lean布局各16文本变化，逐条人工局部记录。
  14为显式复数/多个身体head恢复，2为mold/demonstrate强目的核心补入；v2 Events3204→3206。
  demonstrate内部动作、guide dog对象语义、maintain balance粒度不称全解决。
- caption侧别两版各1199请求/61成功；local1199/158。各新34请求全拒绝，旧1165行为/成功
  patch保持；复数身体投影不提供可独立编辑的侧词，未扩编辑权限。manner133/42、speed57/23、
  E1 5941和原14SHA保持。旧前后2172、LR582状态/原因/文本/patch逐条保持；LR仍281成功/
  299拒绝/2对齐排除，不只比较成功总数。
- 隔离冻结父版对51条已注册开发文本比较，39 Event完全相同。旧plant、using方式及
  walk slowly using…to…目标恢复；不是新盲验、总体语义率或动作真值。
- 人工+101/5batch，原始库2447/1967规范化文本，含旧16元错误历史及修订，不当全有效独立
  gold。新控制/反例/16差异/34新拒绝均入库；未读未释放池，累计永久释放仍80。

证据前缀artifacts/instrument_frame_20261018_：baseline_v1、candidate_v1–v3、countercheck_v1/v2、
source_freeze_v1/acceptance_v1（67源码）、local/manner/feedback_replay_v1、legacy_direction/
legacy_replay/legacy_diff_v1、parent_inputs/comparison_v1、delivery_v1、final_gate_v1。
CONTRACT/REVIEW与人工batch不可回写；旧版本统计保留历史，不回填“已修复”。

## 边界与下一优先级

工具purpose、前置using、未知compound/复杂held NP、裸hold brush、keeps squat、复杂body-PP
源姿态和一般主体/断言仍有缺口。未知核心已补不等于target/方式/编辑全开；using-to两动作
关系未新认证为parallel，不私自调换身体状态或推断未提及部位静止。

建议下一批回到已见复杂body-PP源姿态，共看完整表达范围、核心、修饰和身体归属；先冻结
对照再判断是否扩。这是可调整优先级，不是无限加规则承诺。升级须重建context/ref/plan/
export/cache、重启worker；回滚代码不回滚人工/曝光。部署原库或下游仍需另授权。
