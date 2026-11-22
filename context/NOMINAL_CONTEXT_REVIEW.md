# NOMINAL-CONTEXT：复用判断与两轮反思

reaudit_v1复用6条已见局部判断：controlled/alternating伪核心已随A/B解决；其余
exercise ball/potted plant/exaggerated gestures、in a lunge及at once仍有问题。
不重标整句、不为已修两词再建规则。27构造先固定，再与6复核一起baseline。

baseline_v1因测试分词regex转义错误中断并保留；仅测试修正后baseline_v2为13/33。
candidate1为32/33，固定1218为0变化。once in a while被旧while分句裁开，因此不能
只看local_tokens；改用整句完整短语＋标点闭合证明后candidate2为33/33。该修正只
mask次数位置，不伪造时间槽或重写整句分句机制。

新机械筛选只读已登记曝光的RoMo开发文本：3731线索出现/3710规范文本，四机制各2，
共8个完整caption，排除已有人工文本；不跑Parser就先做局部人审。加5反例后共46，
countercheck1为45/46：自然单数controlled movement等原流程已覆盖，无需再发明
mass名词规则；只剩around an exercise ball的正向物体域缺口，补入既有空间介词集
后candidate3最终46/46，固定仍0。新自然8条全部符合各自局部目标，非全文gold。
N01有两处exercise，物体内anchor8禁、真实pike exercise不全词禁止。
未知pike等活动粒度不在本批自动准入；不为提高“正确率”把所有exercise删除。

有限exercises/plants/pots/controls、真实lunge、perform lunges、stand up入姿态、
from/into/in状态以及标点两侧once均有对照。with raised hands保留原身体模块，
不猜另一侧静止。未知-ed只在完整受审头证明修饰位置时退休；不作全词黑名单。
原宏观姿态测试保留初始6家族作为必含集合，以符合可扩配置；新lunge有独立行为测试。

父46局部对照20同26变。人工+46/3批，3263原始/2564规范，开发库非全独立gold。
fixed真实变更清单为空，因此real_controls是空批准清单，不制造额外“人工批次”。
无新编辑策略或词形/身体prior；原编辑及默认接口随完整验收/最终门禁确认。
两轮反思后停止扩表/扩英语结构，单独进入冻结候选的小批独立验证。

acceptance_v1保留两个历史weak-lunge夹具失败：新姿态配置也能提供强身份，旧夹具
只移除动作名表已不足。夹具同时还原该姿态前提；生产源码未改，当前C另有新行为
控制。6条复用复核的source_record_id为先前review编号，规范RoMo来源已逐字符核对
并列于source_mapping_v1/source_mapping.jsonl，新增判断/曝光均0，原gold未覆盖。
