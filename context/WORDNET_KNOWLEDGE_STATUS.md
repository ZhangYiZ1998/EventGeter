# LEXICAL-KNOWLEDGE-01.v1：离线知识底座

2026-10-14。仅接受离线工具、词义记录和研究库；Parser仍17a540b/MANNER-ROLE-01.v1，
CURRENT_PARSER_VERSION.json不改。本批标签lexical-knowledge-01-v1，检查点
20261014_lexical_knowledge_v1。契约见[WORDNET_KNOWLEDGE_CONTRACT](WORDNET_KNOWLEDGE_CONTRACT.md)。

## 结果与计数边界

固定已见1218条caption/3237个Event，未打开新留出、完整clips或动作数组。
纯标准库校验OEWN2025 gzip SHA后读取：127311个lemma key、185129个sense、107519个synset。
来源、CC-BY4.0署名和版本写入resource.json及派生库，不纳入完整XML，不引入运行时依赖。

- 154种文本词型有副词义项，135种不在当前manner词库，105种没有pertainym。
  这些包括多义词/非方式角色，**135不是漏提数**，154不是识别成功数，更不是召回率。
- 36组直接sense反义候选，从这154种词的副词义项出发；不取同义/相似传递闭包。
- 10条词汇用途审查（7条已见样本词型、3条显式资源种子），都是词义层审查，不确认
  任何具体caption采用了该义项，不写回FAMILIES，不改变Parser admission。
- 6组单独审核的反义义项对（包含显式资源种子，不是声称完成36组的全量审核），
  5个研究维度；另有4条否决/暂缓记录。所有条目edit_authorized=false，
  negative_label_guaranteed=false，必须另行确认语境义项和Parser授权。

| 研究维度 | 已审反义关系 | 主要边界 |
|---|---|---|
| motion_speed | slowly ↔ quickly | 物理执行速度，不是音乐/反应延迟/任意限定 |
| caution | carefully ↔ carelessly；cautiously ↔ incautiously | 仅谨慎义，不自动当精度/稳定/低速 |
| steadiness | steadily ↔ unsteadily | 不挪用steady-rate的另一义项 |
| rotation_direction | clockwise ↔ counterclockwise | direction而非manner，仍需旋转归属/参照系 |
| grace | gracefully ↔ gracelessly | 研究保留，风格主观性和动作可观察性未验证 |

每项保留sense/synset ID、定义、真实边及人工适用条件；反向查询返回同一关系，
但保留词典实际登记的边方向，不虚构词典的反向登记。名称相同不合并不同sense。

## 机制检查与反例

- lightly/heavily现有反义边是节制/过量享用，不是物理力度；明确否决挪用。
  lightly的轻力度sense无pertainym，仍可作结构试验候选。缺边不证明领域无对立。
- fast速度义和firmly义分开；gently渐变义/轻力度义分开；smoothly词典义包含无困难/
  外交式圆滑，不能认为同拼写的所有义项都证明身体平滑运动。
- rapidly/quickly同侧同义不作反义；quick副词的延迟义不借用quickly的速度反义关系。
- attribute只沿指定pertainym目标sense→synset，至多一层similar→attribute，不重新
  查同拼写形容词的其他sense。保留synonyms用于审查，不传播编辑/反义权限。
- 原始token、caption记录、NFKC+casefold独立文本、Event窗口、槽精确值/短语成员/
  身体qualifier共现分别计数。词汇扫描用ASCII字母及内部连字符/撇号，不冒充Parser分词。
- 查询验证完整Run、库文件登记和权限，拒绝篡改/未登记注入；无文本编辑请求，无隐式
  first-sense选择。词典无对应/未审核返回空，不声称语言中不存在反义。

## 证据与验收

`artifacts/wordnet_knowledge_20261014_`前缀：

- discovery_v1：零审核初始发现，保留不回写；其工具输入为初始代码版本。
- build_v1：最终词汇候选、原始反义候选、词义审核、研究级反义库、暂缓记录和摘要。
- rebuild_v1：同输入复构，7个数据产物逐字节一致（Run时间/CLI等元数据自然不同）。
- acceptance_v1：源代码快照、全量测试日志、12个双向查询及不变性检查。

960测试通过＝788 Parser＋60底座＋112工具（新增34）。新测试用合成词义图，
不伪装新caption人工gold。核验已接受58个冻结源码/测试文件、runtime fingerprint、
原部署14 SHA及版本指针均保持。人工caption库仍1256判断/1034独立文本，新增0条。
本批没有重跑全E1/重新人工评估提取质量，原回归依据是源码/runtime未变及完整测试；
不声称新的提取提升、自然语言编辑成功率或动作负例有效性。

## 下一步与停点反思

本批把“发现→词义审核→结构试验→运行时准入→编辑准入”分开，没有增加公共slot、
关系图或renderer。这一步解决可复现发现与关系留证，不解决句法归属/NP伪核心。
继续原MANNER-ROLE后续优先级：先共同NP/core/修饰归属缺口，再用已冻结词义候选做
小批语境正反例与规则交互试验；不要把135词直接加入白名单，也不要按词典同义簇复制
编辑权限。反义库先供研究查询；扩大编辑需单独做同维度、完整span、否定/限定、身体/
核心/其他槽不变检查，并另行人工validation。无新部署、模型/Evaluator/训练目标修改。
