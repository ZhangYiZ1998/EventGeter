# NOMINAL-FRAME-01.v1：第二轮第2批验收

2026-10-16；父5cd1380 / LOCAL-SIDE-SAFETY-01.v1。第二轮完成2/5批，只工作副本。
原库仍SLOT-EDIT-02.v1，两端正式数据仍冻结6717271；未改模型、训练目标或正式指标。
契约NOMINAL_FRAME_CONTRACT及中途NOMINAL_FRAME_REVIEW已作人工来源，保留原文；本文件记录最终边界。

## 共同机制与减法

只改两个运行模块：motion_event_parser.py与extraction_roles.py。
受审的carrier×动作名知识配合闭合名词表达，在核心检测前生成内部receipt；同一receipt决定
核心、carrier范围、重复候选退役和内部方向/类型/方式，再交已有RolePlan/Fact生命周期。
不新增公开谓词图或业务槽；slot_lean_v2仍是13类稀疏槽和扁平Event。

- take复用原seat/step/bow/hop/jump/leap知识，补drink/turn/sit/stride/sidestep/walk/jog/look/swing/ride。
  do/perform/repeat复用既有10个身体动作名、take动作名、六族姿态注册及somersault/cartwheel/turn/dance；
  make维持较窄的已审动作集合。知识不是verb2parts全集，也不从动词路由推未提及部位。
- 共用原realized_nominal_frame否定/意图保护。发现阶段另允许句首碎片、同硬分句人物前缀下
  的有限式carrier；不把这些发现线索当一般人物/断言或编辑认证。引用继续复用现有来源守护。
- 受控冠词/数量/修饰、身体head、标点和高层名词边界共同约束表达；强carrier可保留至多两个
  非谓词/关系词的未知类型修饰，如pistol squat。make/take不据此放开chair turn等使动/器物歧义。
- turn内部left/right、明确顺逆时针及变体绑定turn，不重新扫整句侧词。与后置方向共同检查，
  相互冲突时留未知，不让最后writer覆盖。U/180 turn不强造四向值或角度slot，不开放新方向编辑。
- 动作类型front/high/side与alternating质量、原step次数、身体配置/来源与完整local text须保留。
  新名词身体来源仍blocked，提取可定位不等于可编辑或可继承。

最终相对原契约做了明确收窄：只有被receipt覆盖并分类的NP退役旧“附近有carrier即动作名”
准入，匹配的新take框架走receipt；未分类结构暂保留原弱准入、take扫描和跨度兼容。
不能声称已经全面移除旧nearby-carrier规则。原因不是把未命中当正确，而是不以不完整正许可表
作为否定证据，误删旧squat/bow或次数。后续逐族迁移，不另加caption-ID特判或无限裸词fallback。

## 例子与自然反例

| 文本 | 本批验证的范围 |
|---|---|
| takes a drink / takes a few strides | 只发drink/stride，不再叠加take |
| makes a left turn | turn，direction=left；来源是真实left，capability仍blocked |
| takes a cup / takes a jump rope / takes a seat belt | 不因附近take把器物内部词认证为动作名；保留实义take |
| makes a chair turn | 不套take/make动作名合并；不假定使动对象为人物动作 |
| performs a somersault | 恢复名词动作核心；不是靠stand结果槽掩盖漏核心 |
| performs a front/high kick | 保留动作类型，不误作实际前向/高度方向 |
| performs a standing alternating punch | punch保留standing配置和alternating修饰，不丢旧质量信息 |
| makes a left turn with his right arm raised | left归turn方向，right arm raised归身体方式状态，不串槽 |

46个运行控制含原36及后追加10个交互边界。既有库先查后复用；反馈/早期已看过的例子
按发现后时序记录，不把构造预期或开发差异称为独立语料盲测。7个文档例子的端到端检查单列。

## 回看与保留的失败

证据前缀artifacts/nominal_frame_20261015_、nominal_frame_20261016_：

1. baseline_v1原36目标仅16符合；candidate_v1为34/36、31真实变化，look-around尾界和seat-belt未妥。
2. candidate_v2为36/36、34变化，但完整测试及真实差异暴露front/high类型、squat/bow核心、
   step次数和旧窗口损失，拒绝接受。34条原型局部判断单独入库，含未确认范围，不当最终gold。
3. candidate_v3–v5恢复已验证知识/跨度与闭合边界；36控制通过，真实变化逐渐收敛至18。
   v4仍丢wave、误分dance move，v5修正；不以更少事件数直接当更好。
4. candidate_v6新增10个常见反例后46/46、18变化，但完整解析测试1240项中仍有一处旧N04失败：
   standing alternating punch的alternating被新框架消费后漏投影。失败在终端发现，未独立封存该次
   完整测试stdout；v6源码、既有gold、输出后质量复核及最终重跑证据保留，不伪造历史日志。
5. candidate_v7从同receipt保留原质量，46/46、仍18变化。此前机械参数签名错误和调试输出字段
   错误不计作语义试验。人工导入v1误把manifest本身作登记artifact，导入拒绝且未建立batch；
   v2引用Run内已登记changes/sources，原导入spec保留，不改人工判断。

## 完整验证结果

最终acceptance_v1/source_freeze_v1：59源码/配置/测试文件冻结，1415项测试运行，1410通过，
5项既有expectedFailure；其中解析1240、基础60、工具115。无新增忽略/改写旧gold来变绿。

- 固定1218：legacy/macro零变；五个role/lean布局各18条变化（同一18原文，不能相加成90样本）。
  v2 modifier事件3215→3213。18条已见变化全部做局部复核，主要为carrier/完整类型窗口，
  两条同表达去重；一条wave恢复arm，一条step恢复side类型。不声称18条全文都正确。
  原动作、次数、非本批方向/状态槽保持；不同profile仅沿用既有style/manner及身体编码投影。
- 两profile各1165整句侧别请求仍61成功，所有旧成功文本和实际补丁保持；仅一条拒绝原因变化。
  performed pistol squat on right leg现在能确认谓词，但整句另有left-leg extension，继续拒绝为
  replacement_conflicts_with_existing_mention。不是新增整句成功或放松跨事件守护。
- 1165局部请求：旧156成功保持，新增1成功。所选squat窗口恢复后，仅把其中right换成left，
  返回performs a pistol squat on his left leg；另一事件不交换、不传播，不返回全文认证。
  此变化按明确局部scope单独入库批准，不能拿它当整句自然语义/动作负例正确证明。
- 方式133/42、原速度57/23的状态/原因/成功文本保持；E1 5941零变化；原部署14文件SHA保持。
- legacy_replay_v1/legacy_diff_v1：1218旧解析与评分字节保持、差异为0。输入仅既有文本，不读动作数组。

人工库本批8个batch新增108判断：36初始构造、10交互构造、34原型输出后复核、18最终真实
局部复核、局部编辑1、整句拒绝1、旧质量回归1、文档构造7。共1913/1556规范化独立文本；
程序验收时为1906/1551，文档检查后追加7。两种计数均保留，不覆盖历史gold或失败。
final_gate_v1复核59源码指纹、同18变化集合、7文档例子及完整人工来源。无新留出或总体准确率。

## 剩余与下一批

这不是全部动作名语法或通用实体理解。未分类弱carrier、hip-hop名称/复杂协调泛称、exercise残留、
bare stand动静、keep/lift静态构成及部分step-left方向等仍有已知残差；频率未重新全量估计。
普通local_text仍可能是规范化词形，字符编辑仍用原caption/raw_local_text/已认证来源，不能直接替换规范化词。

接受标签nominal-frame-01-v1，检查点20261016_nominal_frame_v1；重建context/ref/cache，勿跨版按序号挂接。
下一按原五批安排进入第3批强姿态源/结果/维持框架，复用确认后的动作核心，不继续扩本批词表或
提前开放337新来源/方向编辑。第4批再审明确身体新来源的局部认证，第5批联合验证与收口。
