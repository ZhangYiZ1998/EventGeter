# NOMINAL-BODY-01.v1：T3已存在动作名内部的身体NP

2026-10-14，接原EXTRACTION_STRUCTURE_AUDIT.md §7；只更新工作副本role_bound_v1/
slot_lean_v1。默认legacy_v1、macro_core_v1和原部署保持，无新业务slot/公共图、编辑或
继承权限，不改下游模型/Judge/Evaluator目标与指标。本批是有界接受，不是完整NP解析。

## 联合因果与范围

固定已见1218的机制正则筛出60条身体词后接gesture/circle/movement的文本，包含
to-verb等误命中，不是60个错误或总体频次。复用旧库hand gestures、arms circles与
arm movements：前两类已有具体核心，但前置身体NP被切到上一事件，造成来源、窗口、
部位与路由共同遗漏；后一类还牵涉泛称动作名/方式与组成粒度。本批只修**已存在具体
动作候选**内部的身体NP，不新增Event、movement→move别名或假动词，也不按动词先验
补身体。真实circle的lower先验由明确arms纠正，而不是提前把circle设为手类。

## 共用机制与简化边界

- RolePlan._nominal_body复用原body_np/逐head Fact、最终生命周期复核、槽/parts投影。
  先确认名词形式、紧邻完整身体NP、受许可的carrier/with框架和无更高名词中心词，再
  记录身体/侧别并把原短语窗口归回具体核心。不会最后删掉上一事件错槽再补另一套输出。
- NOMINAL_BODY_ACTIONS初10个具体动作名：circle/gesture/nod/wave/swing/lift/raise/kick/
  punch/tap。它是动作名用途知识，不是verb允许表/身体部位表；10个头都有正例。未知
  名称及泛称movement/motion保留待审，不能用“词形像动词”代替动作名语义知识。
- 载体与名称联合许可：do/perform/repeat支持这10个；make先支持circle/gesture/nod/wave，
  use先只确认gesture，with先只确认gesture/nod/wave。其他组合不是断言错误，只是不在
  本批认证范围。`uses hand taps to cut threads`说明use可接工具，不能因tap也是动作就
  断言手在tap；`performs left hand taps`仍正常。不是tap黑名单或caption ID例外。
- 身体NP复用限定词/侧别/并列/上下部位识别；small/large/expressive/rhythmic和原TYPES
  仅补正边界、保留文字，不造新manner/style槽。单数类别hand/arm不标both；明确arms
  经原both投影为左右臂，混合左手右腿逐head保留，不能概括双手。parts_hint是粗路由，
  不是所有部位活动真值，更不能断言未提及另一肢体静止。
- 原caption/token/形态来源不改。候选与anchor不新增；carrier/身体NP作为同短语开始，
  上一Event窗口不再吞它。核心组成仍只取实际动作/载体，不把身体词作为verb核心。
  名词提及、否定、意图、另一主体和更高NP中心词保守拒绝新认证；不是通用scope/actor
  分类器，一些可行宽语境会遗漏。普通有限谓语与旧use-body-to-verb不走此名词绑定。
- 新来源role仍如实为effector，rule_id=role_bound_nominal_effector；没有另造身体角色。
  compact消费原来源，side_edit_source不把这一批提取当编辑许可，located仍可blocked。
  editor的通用拒绝码可能仍是no_unique_explicit_side_component，不能据此反推无字面
  证据；看grounding_status/evidence及capability。新名词身体也不作未确认it/them继承根。
- 旧schema/slots不变；有值/边界/路由变化的opt-in输出须重新traced解析并隔离runtime缓存，
  不把旧local_text/路径/Event引用强套新版。默认和原部署未切换。

典型结果slot_lean_v1：

`does arm circles` → circle，body_parts=[arm]，parts_hint=[lhand,rhand]，侧别未知。

`performs left knee lifts` → lift，body_parts=[left_knee]，parts_hint=[lower]，不是手。

`uses left hand gestures` → gesture，body_parts=[left_hand]，来源located但编辑blocked。

`does left hand and right leg circles` → [left_hand,right_leg]，不是双手。

## 正反例、回看与验证

- 先冻结18原目标，baseline_v1为7/18：10条缺名词身体绑定；最后一条旧use-body-to-wave
  自然编辑目标在改Parser前就被protected_trigger_expression拒绝。原目标及失败保留，
  另记bounds只要求身体提取与旧拒绝保持，不为其放宽editor。运行控制替换这项范围，
  不能声称原18语义/编辑目标全满足。
- candidate_v1含原18及bounds共19，18通过、原编辑目标失败；v2为26/26。初完整工程
  acceptance_v1为783测试，但回看弱carrier时新3对照仅2过（hand taps工具被误认证），
  因此拒绝该候选。COMPLETE只是执行完成，不代表语义接受。
- 工作流§10.1：两轮后不继续找tap/saw等词黑名单；改为载体/名称联合许可，收窄use/
  make/with，而非把具体动作名知识当普遍执行许可。候选v3共29控制、acceptance_v2共786
  测试通过；封版补查常用否定缩写时2条仅1过，isn't绕过了独立not保护，因此此中间
  接受门final_gate_v1/检查点v1在交付前被替代，原证据与旧gate工具源码完整保留。
  同一否定保护补充通用n't形式，不扩新规则族；最终candidate_v4为31/31，acceptance_v3
  共788=655解析+60底座+73工具。原93控制、37跨槽、原来源/注册模拟、
  35旧编辑和26旧方向事务保持。
- 最终源码默认1218 parsed/scores字节一致，legacy_diff_v2为0；E1 5941旧side结果
  保持，原部署14SHA一致。role/lean固定1218/3249有20记录变化、18规范化独立文本，
  核心与anchor/事件数保持。19手势记录补hand，1条HML补arms；原direction/target/
  状态/重复字段保持，圈手臂的lower粗先验被明确身体纠正。只允许相应窗口、身体投影
  及路由变化；18文本全作局部判断，38/38，不称完整句子gold或20条独立泛化样本。
- 新21个身体叶都可定位且编辑blocked。compact审计1153请求=原1151逐条保持+HML
  双臂的2个blocked请求；59成功、128歧义、944无可编辑来源、22重叠，0重解析失败。
  无renderer扩权。新构造也覆盖单侧、混合部位、接触目标、显式下个部位/代词、器物/
  食物、否定/提及/意图/多主体及作用域边界。
- 本批未释放新留出、没有新独立盲验。上一批随机5条仅已见回放14/14，不能重新称未见。
  复杂NP/多actor/完整assertion、generic movement/motion粒度、purpose-to误作goal、
  背景狗/boxing ring伪动作、cross-legged坏词形仍保留，不称这些问题已整体修复。

人工库新增50判断=32构造（18原＋1旧编辑边界＋8交互＋3载体＋2否定拼写）＋18真实局部；
共1085/901，6个nominal_body前缀不可变batch。多副本同句只作1个新局部判断；20源ID
映射保留。已释放总60不变，后续仍须重算最新曝光闭包，不因回滚恢复未见。

## 证据、复现与下一步

证据artifacts/nominal_body_20261014_*：baseline_v1、candidate_v1–v4、carrier/polarity_countercheck_v1、
acceptance_v1–v3/source_freeze_v1–v3、legacy_replay_v1–v3/diff_v1–v3、edit_audit_v1–v3、
real_review_v1–v3、prior_random_replay_v1–v3、gate_tool_freeze_v1、final_gate_v1–v2。
原预期/被拒候选不覆盖。最终检查点20261014_nominal_body_v2（v1中间记录保留），
标签nominal-body-01-v1；仅本地工作副本，不部署。

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:modified_tree/datasets:modified_tree/common/data_utils \
  ../miniconda3/envs/TCLenv/bin/python tools/study_slot_lean.py \
  --nominal-body --require-controls --output artifacts/<new-controls>
```

完整accept_role_bound.py原全参数增加--nominal-body；finalize_nominal_body.py --output
artifacts/<new-gate>复核冻结证据。始终用不存在的输出目录，不覆盖原Run。

下一回原T3，在旧库比较generic arm movements/motion与具体动作名/方式状态/并行组成，
先定共同动作粒度和证据边界，不直接给movement加move别名或扩动作名集合。不继续堆
carrier/NP形容词/renderer；需要改变生成事件粒度时，用最小真实对照请负责人判断。
