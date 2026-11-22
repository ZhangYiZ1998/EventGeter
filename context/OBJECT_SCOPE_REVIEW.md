# OBJECT-SCOPE-01.v1：实现与反例复核

2026-10-26，合同OBJECT_SCOPE_CONTRACT、实施前基线OBJECT_SCOPE_BASELINE_REPORT。
先存目标，再Parser；原判断/gold、独立样本及曝光边界未重写。

两项共享机制落实在caption_frames：确定NP的完整前缀/head判定、后置静态关系与
引用的完整闭合。沿现有object_nps二元边界和成员退休，使用同一blocked保留内部
方式/方向/身体引用；不加公开图/slot。原bare复数许可另保留原语义，不能拿新
确定NP语法强猜所有未知动作名是物体。lexical_forms只提取已有颜色常量，NON_
PREDICATE成员不变；词形、动作名、姿态JSON和编辑策略与父版相同。

第一次35控制34通过，固定5变化；standing split被语法误收为物体，未接受。
补6个预存反例：维护姿态/实体材料对照、clockwise spinning、filled with green
leaves及实际filled、后续quickly turns。第二轮41中40，修复颜色/完整引用后仍
有clockwise词类遗漏；固定paddling stroke被误收。补齐已有方向语法类，并保护
维护姿态及缺少实体/valence证据的既有字面动作head；不添加split/stroke例外表。
candidate3为41/41、固定4变化，新增6个实际/回归判断后candidate4为47/47。

四实际变化逐项复核：

- AvfSk…segment47与i6Wf…segment0：hold保留完整leash attached原文，退休attach；
  walk原Event含方式/方向等不变。
- PhVood…segment0：bucket filled with green leaves整体对象描述，不发fill/leave；
  stand原输出只是兼容保留，没有认证其姿态真值。
- b96U…segment0：sled为名词，sl是截断伪核心；push获得明示forward，drive/lean
  的原身体与目标保持，完整对象原文留在push窗口。

两被拒变化另存：standing split维护活动未知，不作普通对象；paddling stroke
保留已提取实意paddle。两例原输出的其他拆分/方向可能仍错，留C；不是整句gold。

首次全Parser检查2728项，2失败/11旧EF。失败是旧技术能力前提：NS:B03明确说
“本批只准复数头”，IF:C11说副词未知、不能闭合。新范围语法意在覆盖这些场景，
不能靠walking或carefully例外缩回旧边界。另存OS:H01/H02后输出审核，检查新生产
路径的对象/工具receipt、实际核心及不泄漏方式；历史检查仅在记录/策略/caption/
完整原注释都匹配时换回原bare reader，继续验证旧前提，不改原gold或全局豁免。
candidate5包含最终49控制、2待审和所有源码。初次失败完整保留。

人工总51/6批：16旧复用、20预存（18计分+2待审）、1输出后head/raw、6反例、
6实际/回归、2旧技术边界迁移。库3880原始/3053规范。预输出反例受已见开发问题
启发，不是独立验证；两条施事/其他人物目标仍不强定gold。原30/33及原研究
93/22/7/2分母分别保留，新增目标不能反填旧分母。

旧局部1202/159、manner133/44、LR582与前后2172已回放；完整冻结验收和交付以
STATUS的COMPLETE Run为准。原接口、默认布局、编辑policy和原库14SHA保护。
没有新数据曝光、动作模型/评价改动或最终人工反事实审查标准。

这次到两轮机制反思边界。下一C维护活动身份、具体动作名/活动短语家族和词形
知识；不能继续把每个活动名塞进对象语法。未知主体/事实性仍明确保留，独立
验证等待C实现冻结后再取新预留；今日文本永久归开发。

最终acceptance1已COMPLETE：3101/3090/11旧EF，274源，七布局各1218，默认0变化，
现代五各4变化，lean_v2 3185 Event。caption side1202/62两profile、local1202/159均
0请求变化；manner133/44、speed57/25，E1默认5941不变。新3程序编辑探测1旧侧别
成功、2新方向请求拒绝，context不变；不是独立人工反事实验证。

原56研究主目标77→84/93，另反例22/22、输出后1/7、绑定2/2，各分母不变且无丢失。
原14待办12输出不变，XS:R02/W04两条变化局部目标5项及raw约束在补充Run核过。
XS:R02在完整验收后另存1判断，当前总52判断/7批，库3881/3053；不回填49分母。
补充导入v1错误引用manifest（不在自身payload表）被拒，v2只换已登记summary，
人工注释不改、未创建失败批次，拒绝说明和两个spec均保留。
