# MANNER-VOCAB-01.v1：有界副词准入结果

2026-10-14。基线a86f34a / MANNER-NP-01.v1；只更新工作副本、显式slot_lean_v2。
契约见[MANNER_VOCAB_CONTRACT.md](MANNER_VOCAB_CONTRACT.md)。接受证据为
`artifacts/manner_vocab_20261014_acceptance_v2`，源码冻结为同前缀`source_freeze_v2`。

## 1. 改了什么，没改什么

离线WordNet关系用于选择、审查词型，准入briskly、cautiously两个副词。原词进入manner，
不改写成quickly/carefully。静态准入记录为`tools/manner_vocab_admission_20261014_v1.json`，
不在Parser运行时加载；引用已冻结OEWN2025证据及其SHA、sense和实际关系。

- briskly有brisk/energetic义项关系；放入已有force/energy粗词族只供识别，不等于赋予
  “力度”或“速度”维度，不声称briskly与forcefully同义。
- cautiously与carefully的特定谨慎义项同synset，不把所有carefully义项视为相同。
- 不自动派生brisk/cautious形容词、不复制同义簇；lightly及其他多义候选暂缓。

词汇、来源、归属、编辑是独立许可。实现复用现有RolePlan/Fact与闭合表达机制：

1. 现有PP/名词动作承载框架连接可读取同一副词集合，避免新词阻断身体论元。
2. 相邻及and连接的已识别前置修饰链共同绑定核心；区分新分句的前置链和上一核心
   的后置修饰，不把crouches low and rapidly moves中的low交给move。
3. 句内引号中的词或短语不直接生成manner；普通所有格/缩写撇号不当引号。
   保留既有整句装饰引号约定，不破坏原Unicode速度编辑成功案例。

仍13个业务槽；默认legacy_v1、其他旧profiles、两个泛称组织mode的政策不变。
无运行时WordNet/NLTK/下载，无新编辑词对、schema、公共图、模型或Evaluator改动。
主Parser文件SHA保持7add6b363845fee996b8573ad9fcda007192ce29050e03c48bcbd8bfd75c6bf0；
共同角色和方式模块已变，不能据主文件SHA推断整个运行版本相同。

## 2. 实例和反例

| 文本 | 本批验证范围 |
|---|---|
| A person walks briskly. | walk.manner包含briskly，来源可定位、编辑blocked |
| A person slowly and cautiously walks forward. | 两方式同属walk，direction仍forward；不增加速度编辑权限 |
| A person cautiously makes left arm movements. | move保留left_arm，新增方式不阻断承载框架 |
| A person walks cautiously with his left hand down at his side. | cautiously属walk，down留身体状态，不串入direction |
| A person crouches low and rapidly walks forward. | low属crouch；rapidly属walk |
| A person walks with a sign that says "briskly". | 引用词不当walk方式 |
| “A person walks briskly.” | 按既有整句包装约定提取briskly，仍不可编辑 |

程度短语保留完整来源，例如very briskly/more cautiously；一个中心值不等于能独立换词。
新词located但capability=blocked。manner_literal_v1仍仅原守护下slowly↔quickly；
并列链恢复不扩writer许可。构造引用例只检方式，不声称已消除引用中的所有伪core。

## 3. 验收与兼容

最终1033项运行：Parser861（含5项既有expectedFailure）、底座60、工具112；
1028通过，5未实现目标仍保留，未修改旧gold。36个冻结局部控制全过：34构造＋2已见
HumanML3D文本；另2项机械检查保证新词不进编辑组、恢复链不开放新速度编辑。

固定已见1218文本、3235 Event逐记录对照前版：只有1条变化：

```
a person is walking straight forward briskly.
walk.manner: [straight] → [straight, briskly]
```

核心身份、窗口与其他槽零变化。manner值227→228、不同值36→37、可定位226→227，
只是固定池覆盖统计。该池没有cautiously，另外复用已见库内含cautiously的文本做定向
控制，不把构造成功或单条补提当语料召回率。旧profile/default与评分字节保持。

- 5941条既有E1 side回放零变化。
- 原57速度请求：23成功、33归属未确认、1无可编辑span；状态/原因/成功文本逐条保持。
- 两profile各1153侧别请求、各59成功；请求集合/状态/原因/来源能力/实际patch保持。
- 原部署14文件SHA一致；没有部署，原库仍SLOT-EDIT-02.v1。
- 最终冻结51个源码/配置/测试/工具文件，并记录15份新人工判断spec作为冻结输入。

复现须使用新目录，不能覆盖已完成或失败Run：

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools \
  ../miniconda3/envs/TCLenv/bin/python tools/accept_manner_vocab.py \
  --output artifacts/<new-acceptance> --freeze artifacts/<new-source-freeze>
```

工具复用本批已冻结audit_v3、legacy_replay_v2及side_v1/v2_v2；会重跑全测试、局部控制
与E1。固定池重建用`tools/study_manner_np.py --help`选择test_manner_vocab和前版基线。

## 4. 失败、人工记录与回看

完整保留baseline_v1（8/26）、只扩词表words_only_v1（21/26）、controls_v1（26/26）、
countercheck_v1（30/31）及audit_v1/v2/v3。不把最初通过构造控制当成最终验收：
audit_v1真实low归属回归使版本被拒，新增独立判断与同类scope控制后才恢复。

acceptance_v1失败于原Unicode整句引号速度编辑；无COMPLETE、有failure.json和原测试
日志，原成功预期不改。区分包装与句内引用后，最终acceptance_v2完整通过。
两轮side/legacy与两份冻结都保留，最终只指向v2；未覆盖历史产物。

本批追加37条判断、5个不可变batch：34构造预期、2条已见HML局部、1条已见RoMo
真实回归复核。当前库1359判断/1123规范化独立文本，全部来源SHA验证通过。无新留出、
完整全文gold或独立Human Validation；词义审查仍独立于caption库保存。

共同缺口是词汇知识在现有结构接缝中未共用、链归属和来源边界，不是给两个词各加
特例。已收敛到固定池1条预期变化，此批停止扩展，不继续演变成完整引语/句法工程。
后续按明确词义/共享结构的小族继续离线准入，分别审角色与反义实验用途；不能从
词典反义直接放行改写或保证动作负例。lightly、rhythm/tempo、任意嵌套引用、主体/
断言及一般词义消歧仍未完整解决。

检查点`artifacts/version_checkpoints/20261014_manner_vocab_v1`；
不可复用标签`manner-vocab-01-v1`。回滚方法见VERSION_CONTROL；曝光与人工库不随代码撤销。
