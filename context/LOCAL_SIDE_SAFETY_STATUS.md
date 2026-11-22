# LOCAL-SIDE-SAFETY-01.v1：第二轮第一批

2026-10-15；父运行版6717271，规划提交ee05a05。只工作副本，第二轮五批完成第1批。
契约LOCAL_SIDE_SAFETY_CONTRACT、反例回看LOCAL_SIDE_SAFETY_BOUNDARY_REVIEW保留原文，
没有覆盖旧gold/Run。后续为动作名核心与内部修饰，不在本批解决全部第二轮反馈。

## 机制与实际边界

仅一个运行模块compact_rewrite.py变化：沿既有compact管线、在patch前检查选中事件原始窗口
中的关系性侧词。未确认的省略参照返回ambiguous_grounding/unverified_lateral_reference，
diagnostics保留原字符位置/短语及side token；不补造body head或共指，不宣称实际必然是另一肢体。
同一局部保护用于compact caption/event_local，caption既有全句守护不放松；旧legacy严格编辑不改。

使用既有方向归属、明确身体head，以及同一PP的target/target_role来源区分真实方向/目标；
不是全句left/right共现封锁。代指one/ones/it等仍不算独立名词head。所有旧断言、来源、投影闭包、
重解析和单token守护继续执行，无新业务slot/公开图/renderer/编辑来源授权，提取路径未改。

| 原表达/请求 | 当前表现 |
|---|---|
| crosses his left arm over right；left_arm→right_arm | 拒绝，未确认省略参照；不输出改写文本 |
| crosses his left arm over his right；同上 | 同样拒绝，不靠物主词猜部位 |
| crosses his left hand over the right one；left_hand→right_hand | 拒绝；target=one不等于已解共指 |
| crosses his left arm over his right arm；left_arm→right_arm | 保持原完整同部位冲突拒绝 |
| waves his left hand to the right；left_hand→right_hand | 只改手的left，已拥有的right方向保留 |
| raises his left arm with his right leg forward；left_arm→right_arm | 只改arm侧别，leg及其配置不换状态 |
| waves his left hand over the right wall；left_hand→right_hand | 完整wall目标来源可区分，保留right wall |
| waves using their right hand | 来源仍blocked，本批没有借安全修正开放新来源编辑 |

仍是有界拒绝门，不是完整省略、主体、目标或运动学证明。不同明确部位的物理耦合等R5长尾
并未全部解决，不能宣布下游约3%的问题全部消除。来源candidate也不是编辑授权。
原规范化local_text/窗口等已知问题没有修改；局部结果不冒充全文，不传播，不交换左右状态。

## 验证与保留的失败

证据前缀artifacts/local_side_safety_20261015_：

- baseline_v1测试适配器错误假定所有动作部位在root；rub真实字面部位在target，Run失败保留。
  只修测试路径适配，没有改提取或原人工预期；baseline_v2完成，18控制10符合，8个不安全例错误成功。
- candidate_v1：18/18，1165已见局部请求行为保持；新增自然反例暴露wall/door被误拒。
- candidate_v2：复用目标来源后，right one被误放；新24控制23符合，单元3个失败断言均涉及同一例。
  原失败运行完整保留，不改原S06预期。回看后明确“真实名词head”不含代指，避免把端点齐全当语义证明。
- candidate_v3：24/24目标/反例，28项该模块单测通过；1165局部请求状态/原因/文本/Event及实际patch
  保持，156成功。初始18条在两种scope的8例错误成功均已收住；另2个边界拒绝不称原始语料增益。
- manner_audit_v1：76控制全部通过，133请求/42成功，和父版状态/原因/整句改写保持。
- acceptance_v1/source_freeze_v1：1367运行、1362通过、5既有expectedFailure；1192解析/60基础/115工具。
  固定1218的七布局零提取变化；两profile各1165整句请求/61成功且旧行为保持；57旧速度/23成功保持；
  E1 5941状态/原因/成功文本保持。原部署14文件SHA保持，无下游/模型/正式评价改动。
- candidate_v4补齐既有局部审计布局所需unified_events快照；运行模块未改，24/24及1165请求行为与v3一致。
- legacy_replay_v1/legacy_diff_v2：默认1218输出与原评分保持，diff零；初次diff把目录当文件、继而误写
  scores.json后缀，调用错误与失败diff_v1保留，修正为parsed.jsonl/scores.jsonl，没有改规则或基准。
  skip-tests仅跳过此工具的重复旧测试，
  不表示跳过以上完整验收套件。候选冻结后运行模块未再改动。

人工库本批新增24个构造局部判断，先查库；10条已在发现时看过，3条输出后边界检查，11条新预期
先于对应输出。当前1805判断/1495规范化独立文本；不是24条全文gold/未见语料，不是准确率。
本批未读新语料/动作数组、未释放留出；输入是既有回放和显式构造反例。

## 版本与下一步

接受标签local-side-safety-01-v1；检查点20261015_local_side_safety_v1。
运行源码主文件SHA未变，但compact编辑模块指纹改变，旧context/ref必须重解析，不按旧ref跨版编辑。
两端正式数据继续固定6717271，原部署仍SLOT-EDIT-02.v1；未自动部署。

下一批按原计划先动作名/实义对象/承载词共同归属，再内部方向，之后强姿态和新来源局部认证。
不立即顺带放开337个来源，不重做全部方向、裸姿态、共指或词形视图。
