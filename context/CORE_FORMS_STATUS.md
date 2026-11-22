# CORE-FORMS-01.v1：T3词形身份与动作/身体职责分离

2026-10-13启动、2026-10-14完成，接续EXTRACTION_STRUCTURE_AUDIT.md §7的T3，不另起总体计划。
只在工作副本role_bound_v1/slot_lean_v1启用；默认legacy_v1、macro_core_v1与原部署保持。
本批不增加业务slot、公共图、身体先验、renderer权限或下游模型改动。

## 因果与收敛选择

smiling→smil、drilling→dril并非两个独立caption特例：旧候选部分以verb2parts作词形
词典，开放词又盲截后缀/重复字母。press/cross在已有realized exercise框架内再次截尾，
也会丢具体核心。动作名/身体NP判断需要可靠词形，但可靠词形不证明谓词用途或身体归属。

初候选把词形写回共享token，在工程测试通过后，真实回放发现两类退化：未知shovels
被相近shove词干误挡，合法scrubbing被错误长度条件挡；随后还发现名词beginning变成
begin，丢失回返目标，以及doing的二次处理造成额外warm/up事件。两次工程全绿候选
均拒绝；COMPLETE只表示Run执行完毕，非语义接受。原输出、预期和拒绝判断全部保留。

工作流§10.1回看后收窄为**候选词形证据，不改共享token流**。不修一个beginning例外，
不加shovel路由来掩盖词形错误，也不扩完整英语形态学。NP/作用域仍使用原输入token；
具体核心识别消费独立词形提示。动作名与身体NP的通用绑定留下一批，不搭车推部位。

## 实际机制和边界

- configs/lexical_forms_v1.json冻结369个字母基形，独立于当前verb2parts。种子来自旧部位
  词表、开放先验/排除词、旧不规则/拼写知识，另人工确认drill/smile；不是369词均重新
  人工认证的词典，旧outstretche/streche等历史拼写资产仍有残差。
- lexical_forms.py提供正向基形→s/ed/ing受控形式；保留原生ll/ss，处理单元音CVC双写、
  silent-e、y/ie及final-l双写/非双写对照。显式不规则和真实保留的WordNet lemma优先。
  正向拼写是有界启发式，非完整音节/重音/地区规范。未知词保持旧开放路径，不通过
  附近可截词干拒绝；已知输入lemma但无确认词形或有多候选，不强选。
- token、caption、local_text及原跨度不被本批新词形规范化改写。Event.verb使用确认
  核心；trigger_lemma仍可为原预处理形式。其他角色/属性过滤必须继续成立，词典命中
  不直接授权事件。名词器物drill/drills和主体定语smiling person控制保持。
- _generic_exercise_cores复用原realized carrier/更高NP/否定/actor保护，只用新的词形
  身份替换重复截尾；press/cross/drill exercise不重复产生泛称exercise。
- RolePlan共享词形查询，确认核心组成，不改变身体Fact/先验/继承/编辑守护。
  smile/drill没有新增parts_hint/body_parts。未知核心路由仍会挡跨事件编辑，这是明确
  保留的覆盖损失；词名改正确不等于知道哪些部位活动或不活动。
- traced source_context.actual_nlp增加lexical_policy、lexical_normalizations。
  每项有token_index、surface、input_lemma、canonical_lemma、candidates、status、
  rule_id、basis。它是词形来源证据，**不是新增slot provenance/谓词/编辑授权**。
  共享token.lemma不改，canonical_lemma单独说明；未知词无认证receipt。普通接口也
  用同一实际backend信息与私有hints。模拟WordNet测试不是声称本机安装了WordNet；
  当前回放实际backend为local_heuristics。独立extract接口无backend sidechannel时只用
  注册形式，不能伪称使用了原WordNet证据。
- module和JSON进入runtime fingerprint，缓存按内容隔离；扩词须同时给形式正反例和
  NP/属性控制。旧default/macro不加此metadata，旧缓存/事件引用须按runtime重新建立。

实际例子slot_lean_v1：`A person is drilling a board.` → verb=drill，
trigger_lemma=drilling、local_text=`drilling a board`、parts_hint=[]、slots={}；
词形receipt为surface=drilling/input_lemma=drilling/canonical_lemma=drill/token_index=3。
原caption的[12,20)仍精确定位drilling。`holds a drill`只有hold，不造drill动作。

## 验证、独立检查与不覆盖的残差

- 初18控制baseline10通过；candidate_v1/v2/v3均18通过。工程acceptance_v1共749测试，
  v2共753；首版49变化/3247事件，次版46变化/3250事件，都不能接受。真实regression
  三条局部core恢复6/6；新增两条旧HML局部范围判断、两个拼写控制均先归档。
- 最终candidate_v4为22/22，acceptance_v3为755=622解析+60底座+73工具；93原控制、
  37跨槽条件、2来源边界、原注册模拟/35旧编辑/26旧方向事务全部通过。
- 最终源码下默认1218 parsed/scores字节一致，legacy_diff_v2零变化；E1 5941旧side
  匹配/status/reason/text/Event保持，原部署14SHA一致。旧原标注保持，不按新输出改gold。
- role/lean固定1218/3249仅5变化，逐Event除了verb:smil→smile完全相同；5条全部
  局部人工复核10/10。不是5条全句gold、全语料收益或自然语言准确率。
- compact编辑仍1151请求（root1047/state93/target11），59成功、128歧义、942无来源、
  22重叠，0重解析失败。相对上一BODY-SUPPORT版请求集合/status/reason/文本/前后Event/
  替换记录/event_map等逐条不变；新词形不解除smile未知路由对旧hold请求的安全拒绝。
- 最终freeze_v3校验后才读取新5条随机L1；先冻结14局部条件再读输出，14/14、5条均
  局部通过。释放seed2026101304在freeze_v2后，开发收窄在输入/输出读取之前；最终
  独立检查之后Parser未调参。不是最终人工Validation Protocol或全句准确率。
- 上批原独立5文本已见回放14/14，原drill预期保留并恢复；不能把它当本批新盲测。
  未注册whittle仍走旧启发式；手势/arm circles等身体NP遗漏、outstretche、背景实体、
  裸stand动静、共指/意图/多PP仍有界，不声称这些问题整体解决。

新增35判断：20构造（18原控制+2拼写）、5新独立局部、10输出后（3拒绝首候选+2拒绝
共享token回归+5最终变化）；库1035/855。释放累计60，本次释放时37→32，今后须重算
最新seen全副本视频闭包。所有失败/访问/旧gold不可随回滚恢复未见或改绿。

证据artifacts/core_forms_20261013_*：baseline_v1、candidate_v1–v4、acceptance_v1–v3/
source_freeze_v1–v3、legacy_replay_v1–v2/diff_v1–v2、edit_audit_v1、independent_review_v1、
prior_independent_replay_v1、real_review_v1、regression_review_v1、final_gate_v1。
检查点20261013_core_forms_v1，接受标签core-forms-01-v1；不部署、不切默认。

## 下一步

回原T3，复用新增随机及旧库的`using hand gestures`、`doing arms circles`、
`rhythmic arm movements`对照动作载体、器物宾语和身体NP。先确定“核心动作名称与明确
身体中心词是否同一被执行短语”，再统一候选组成与逐head绑定；不从动词部位先验倒推
字面论元。事件粒度若需新政策，携最小真实对照请负责人裁决；不继续扩词表/renderer。

复现请用不存在的新输出路径：

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:modified_tree/datasets:modified_tree/common/data_utils \
  ../miniconda3/envs/TCLenv/bin/python tools/study_slot_lean.py \
  --spec artifacts/human_review_library/review_specs/core_forms_20261013_v1.json \
  --spec artifacts/human_review_library/review_specs/core_form_scope_20261013_v1.json \
  --lexical-forms --require-controls --output artifacts/<new-study>
```

完整工程验收accept_role_bound.py原全部参数增加--core-forms；最终语义门
finalize_core_forms.py --output artifacts/<new-final-gate>复核已冻结证据，不重新调参/部署。
