# BODY-SUPPORT-01.v1：T3直接身体支撑与嵌套on归属首批

2026-10-13，接续EXTRACTION_STRUCTURE_AUDIT.md §7，不是平行计划。只在工作副本的
role_bound_v1/slot_lean_v1改提取；默认legacy_v1、macro_core_v1、旧编辑与原部署保持。
没有新增业务slot、主Event树、owner图、动作/评价模型或最终人工验证协议。

## 联合审查与选择

复用库内核心/配置/目标与L3b六条实际机制复核：literal/head能确认某个身体词，不能单独
确认它是执行、支撑、持有对象还是别的名词短语内的参照。局部词法确认早于核心/表达归属，
会连带污染目标、身体、路由、继承及编辑独立性；增加renderer无法修复这个共同问题。

| 已见族 | 共同缺口 | 本批处理 |
|---|---|---|
| balance on left leg；stand with parrot on arm | 核心框架与on短语归属未联合确认 | 选明确直接支撑＋嵌套on-body首批 |
| look at something on right hand | 跳过尚未建模的前层PP，误当后层解剖目标 | 保留原文/未决，去掉不可靠直接目标 |
| hold … side lunge stretch；make … waving motion | 动作名/类型/carrier本身归属不清 | 后续核心/身体NP审查，未借本批消除hold/stretch等 |
| holding foot against thigh；shift to leg … same motion | 受作用部位/执行及配置/回指互相耦合 | 已有局部拒绝不放宽，不扩actor/继承 |

选择依据是可区分的结构证据和有界实现成本，不是声称balance最频繁。固定已见1218文本
中实际最终变化只有4条，不是全语料收益估计。不把balance加进LOCOMOTION，否则会带来
并不成立的地形/方向/先验语义。姿态支撑仍复用动态加载的姿态集合，不只处理stand/kneel。

## 机制与边界

- RolePlan共用relation_attachment检查有界直接on身体框架和on-body目标；不跳过前层
  未归属at/with-object等PP。直接支撑要求核心之后仅有已知方式/方向修饰，不越过宾语或分句。
- 旧locomotion/姿态支撑路径同用此确认；另有BODY_SUPPORT_CORES={balance}作为已确认
  自身支撑语义类。FRAME_ADVERBS仅carefully/steadily/gently补充直接PP链接的正证据，
  不按-ly推断，jelly宾语保护。不因此新增manner槽或静态balance概念。
- 共用身体NP。leg of a chair/hand rail不据词形断言人体归属；未决on范围在写槽前保留
  unresolved receipt并阻止方向/身体扫描再认领，不事后删错槽。一般所有者/NP尚未完整。
- 支撑的确认部位进入既有body_parts，并由同一head证据投影parts_hint；不由balance手部
  先验造身体槽。未知侧别保持hand/leg，明确both共享来源，不推其他部位静止。
- 新balance支撑证据role=support，traced body_bindings可有role字段；compact来源消费
  原receipt，不反向补成effector。新支撑叶capability=blocked，未打开renderer或继承许可。
  旧已验收支撑receipt的effector标签/编辑许可保留兼容，标签不是密集活动真值；不是完整
  身体角色迁移。role_bound仍有兼容派生effector，slot_lean业务输出没有此重复字段。
- 普通Event/compact标签schema不变，但新版opt-in提取可改变slot路径/值及路由。应重新
  traced解析、隔离runtime/cache；不能把旧target路径套进新版支撑body_parts。

经典对照（slot_lean_v1）：

`balances on his left leg` → body_parts=[left_leg]、parts=[lower]，不填target。

`balances a ball on his left leg` → target=left_leg/reference/on，不断言腿支撑自身。

`stands with a bag on his left leg` → 不可靠支撑/直接目标均不填，保留原句与未决来源。

`walks forward on his left leg` → body_parts=[left_leg]、direction=forward；
`balances on his left hand with his right leg forward` → 根left_hand＋方式配置right_leg/forward，
forward不流入balance.direction。`hops on his right foot`旧侧别编辑继续正常。

## 验证与拒绝的候选

- 初18控制基线7通过，candidate_v1为17/18（carefully链接缺正证据，failure保留）；
  v2为18/18，初工程acceptance_v1为720测试，但真实47变化中包含丢失合法from…into
  目标的回归，因此不作为最终接受。不能用测试全绿掩盖语义退化。
- 工作流§10.1回看：目标是身体on归属，不是全面PP重构。原先对所有空间关系的前PP拒绝
  范围过宽，收窄到on/onto-body目标；正常源→目标关系保持。不继续补pour/attach等动词
  例外表。candidate_v3原18通过，另冻结6边界后v4为24/24（含-ly名词、from→into、
  非on身体目标、配置、跨分句、未知/共享侧别、旧编辑及不扩继承）。
- 最终acceptance_v2共726=593解析＋60底座＋73工具；原93控制/2来源边界、37跨槽、
  9复用、2注册模拟、35旧编辑、26旧方向事务通过。1218默认parsed/scores字节相同，
  diff0；E1 5941匹配/status/reason/text/Event保持；原部署14文件SHA未改。
- 新role/lean固定池4条变化，事件总数3249保持。两条balance支撑恢复，parrot/on arm
  假支撑去掉，look嵌套目标改为未决。4条全作局部人工复核12/12，其他字段/动作名未标
  全gold；look.lower先验、deadlift动作名遗漏仍在。prior_role_changes.jsonl全部保留。
- 当前编辑审计1151请求：根1047/方式93/目标11，59成功，128 ambiguous、942无可编辑
  来源、22重叠，0重解析失败。195根来源候选，新balance根叶blocked；原1046根请求只有
  1个status变化，58旧成功保持；新增1根拒绝，旧两错误身体target消失。唯一新增成功是
  hold right_hand→left_hand，balance支撑左腿完全保持，已另存人工决定及1/1局部核验。
  这是改善提取消除了错误部位耦合，不是新renderer权限，也不是59条新独立人工验证。
- 最终源码freeze_v2后，随机未见5条L1先冻结14局部条件，13通过、4条全局部条件通过。
  失败是drilling→dril，共享旧默认触发路径也复现；原drill预期不改、不加别名/事后调参。
  首独立工具run因equals/equal操作名不兼容失败；v2只修review adapter，Parser不变。
  原失败Run保留，不称14/14或全句准确率。释放在初freeze后、已见开发收窄前；任何
  释放文本/输出读取均在最终freeze后。seed2026101303，42可释放中抽5，余37（以后重算
  最新曝光闭包）。累计释放55，访问/曝光只累积。

新增35判断：24构造（5已见时序明记输出后）、5独立局部、4真实变化局部、1编辑变化及
1未决词形复核；库1000/823。6个最终真实输出后判断不是完整标注/新盲测；旧gold不覆盖。

完整证据前缀artifacts/support_frames_20261013_：baseline_v1、candidate_v1–v4、
acceptance_v1–v2/source_freeze_v1–v2、legacy_replay_v1/diff_v1、edit_audit_v1、
independent_review_v1（工具失败）/v2、real_review_v1、edit_review_v1、lemma_baseline_v1、
final_gate_v1。检查点20261013_body_support_v1；接受标签body-support-01-v1。

复现另选不存在的输出目录：

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:modified_tree/datasets:modified_tree/common/data_utils \
  ../miniconda3/envs/TCLenv/bin/python tools/study_support_frames.py \
  --output artifacts/<new-study> --require-controls
```

全量工程验收在accept_role_bound.py原参数上增加--support-frames；--prior-role指向前一
L3b acceptance_v3。编辑审计--baseline明确当前接受的lean输出，若经过审核的提取变化
导致请求集合变化，显式--allow-request-changes，保存所有新增/删除/变化，默认仍要求零。
此选项是审计机制，不绕过editor或语义审查。

## 下一步与收敛

本批不继续扩支撑动词/PP关系。回原T3联合整理两类证据：smil/dril的候选词形来源，与
hand gestures/arm movements及motion/carrier内动作名/核心身体NP。先比较共享识别/归属
资产，确认能否一处改动覆盖多类，而非添加名词/core别名补丁；政策未定的动作粒度保留。
support/held-part/actor全分类和通用多PP仍待后续证据，不声称已解决所有反馈或全英语。
默认切换、原库部署与新支撑编辑须另验收/授权。本批有界修复可回滚，曝光不能回退。
