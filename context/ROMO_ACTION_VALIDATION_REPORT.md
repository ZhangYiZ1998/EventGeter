# RoMo 动作概念优化：冻结版本的首次独立局部验证

2026-10-24。候选运行版NOMINAL-CONTEXT-01.v1 / 14c46ea，
来源CANDIDATE_VERSION.json sha256
ca2325fdc4624fa5ea8815f83bde013518fd20dcdc5f543badfee5f04f493fcd。
后续交付清单v2只更新文档/验证指针，Parser源、资源与运行指纹不变。

## 取得的进展与实际边界

A/B/C已实现并回归：受审1–4token动作名表达、活动论元与词法载体分离、完整
tap_dance身份、名词/姿态语境及次数惯用语。独立样本中的does a pushup成功形成
push_up，take a sip可形成sip；手部walk、向后slowly和已知静态站姿也能保留。

但具体名称覆盖仍不完整。这12条事先声明的23个动作目标中，22个能对齐到相应
类别核心，19个同时满足选定的数量/身体/状态条件；3个具体化目标均未满足。
这不等于整体准确率：目标权重不同、样本少、站姿等重复概念较多，并非全文gold。

| 冻结的M0层 | 文本 | 已声明局部目标满足 | 动作及所选条件 | 名词角色 | 具体化目标 |
| --- | ---: | ---: | ---: | ---: | ---: |
| carrier_hint | 6 | 11/16 | 9/12 | 2/2 | 0/2 |
| other | 6 | 12/14 | 10/11 | 2/2 | 0/1 |

carrier_hint有2条、other有4条满足各自全部已声明局部目标；不能把它当“整句6/12
正确率”。每层各3条预先记录了用途事实性、状态附着等不确定，未被偷偷判为通过。
命名动作/器乐粒度是可扩入口已建立而知识覆盖仍有限，不能宣称泛化已经完成。

## 清楚的未满足目标

- tricep pushdown：只剩perform和双臂信息，漏了实际下压活动及其具体名。
- hand-walk to a plank：walk及双手正确，但plank被填成target，而非所期望的结果姿态。
- ten mini squats：squat识别正确，repeat_count=10漏填；两步的step计数仍正确。
- layup：只保留shoot，没有命名核心或结构化layup类型。
- accordion：只保留play，没有具体器乐核心或结构化类型。
- extends right arm to hand money：右臂正确，却把用途里的动词hand填成身体目标hand。

以上是预先固定的目标，7个未满足条件分布在6条文本。原始比较逐条保留；未修改
Parser再重测这12条。用途to take a drink是否已发生、末尾walk back up等保持原人工
不确定，没有强迫解析器输出唯一事件序列。

另3条输出后复核单独入库，不计入上述独立目标分母：
RAV:03 arms bent被发成动态bend；RAV:04同一take a drink出现空泛take及drink重叠；
RAV:08 next to被拆成to目标关系。它们提示共享角色/作用域优先级仍需改进，不应靠
为pushdown、hand或stand分别设置临时规则解决。guide dog的forward仍作为未强判
语义保留；没有为狗/整体画面制造新fallback。

## 隔离、顺序与复现

- 从原400身份预留按原两互斥层各随机6个规范文本，seed2026102401；选择时两层
  各200合格，未读caption。没有按新Parser表现或本轮新增词选择。
- select Run先封存；release只允许选中gid视图读caption，禁止直接读整表caption。
  12条已登记全部副本/视频族曝光，再展示人工；人工12条冻结入库后才运行Parser。
- 释放后两层各194合格，直接/同族曝光均12，原100池剩余仍7。文本抽样不等于
  独立视频，不能把这两层合成总体语义准确率。
- 当前人工库3278条原始记录/2576个规范文本，确数亦见post_gate；本批12个前置局部判断及3个输出后判断分别保存，
  不把后3条冒充先验目标。历史判断/失败Run/源代码版本均保留。
- 程序一致性：普通/traced结果相同，运行指纹在比较前后与冻结候选相同；不读动作、
  不改其他文本level、不部署原库/不重导正式训练集、不改模型或正式指标。
- 新读取保护4测试和目标对齐4测试；完整工具测试及最终交付/隔离结果见post_gate。
  这不是最终Human Validation Protocol，后续修正后的这12条只能算开发回归样本。

运行证据：
selection_v1、tools_v1、comparison_source_v1、comparison_v1、post_gate_v1位于
artifacts/romo_action_validation_20261024_*；
释放在artifacts/romo_action_releases/validation_20261024_v1。
source_archive保留首次比较的确切代码，比较按人工表达范围对齐，允许play等实际
载体锚点在具体动作名之前，禁止拿范围外同名Event充数。

下一轮工作按[联合改进顺序](ROMO_ACTION_NEXT_CYCLE_PLAN.md)推进，当前冻结版本保留
这些已确认缺口；不将首轮机制落地与有限独立验证描述为全库已覆盖。
