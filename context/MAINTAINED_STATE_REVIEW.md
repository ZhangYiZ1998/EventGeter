# MAINTAINED-STATE-01.v1：局部判定与两轮反例回看

2026-10-19，父46898c1。人工判断来源，完成后不回写；不是完整事件gold。

复用旧库的keep-hand-down、keep-knees-bent、hold-cup-with-hand-down等判断。新29条件先
登记再跑基线，18满足；不是对29条新的未见自然文本进行盲验。包含上批独立失败的
burpees/planted原句，该句本批已见，只检查维护部分，不撤销原burpee漏提目标。

统一点：维护族的论元类型知识由caption_frames共享。配置writer继续负责状态/身体/
来源/候选生命周期；不是在最终Event列表末尾按plant/clasp黑名单删除。keep/maintain
有完整身体补语时投影maintain_pose，hold旧核心保留。未知状态保留分词原词，旧raised→up
等归一照旧。新来源带maintenance_state receipt，不获编辑或后续代词身体继承许可。

首29：planted/clasped/locked/clenched、维护族maintain、旧bent/extended、pressed together、
on-floor/against-chest、walk-while维护、多事件独立wave；真plant、and/then、-ing运动、
颜色、hold-cup-with-hand-down、maintain-balance、remain-seated、否定/引语/更高NP等。

首轮10反例：真过去式planted；同句维护planted后真plants；目的to-plant弃权；while与
together尾；逗号后clenched动作；复合NP尾；moving运动；未来will；wooden平台参考与
未知platform-edge。全部满足局部判断，不把no_new_source说成整句解析正确。

次轮8：elbows flexed换关节/换词；后续waves it不继承；多head共享分词弃权；不跨cup；
painted red未知尾弃权；beside them代词参考弃权；balance非身体宾语；arm folded against
chest闭合。全部满足。没有反例要求引入通用主体/宾语分析，本轮停止扩句法覆盖。

固定1218唯一变化：躺卧flutter-kick句中keeping upper body lifted，将旧keep+lift合并为
maintain_pose＋上身lifted状态；lie/kick保持。单独以RoMo/输出后局部判断登记MS:REAL01。
这1条不是新独立泛化样本，也不证明全部lie/姿态槽正确。48已见控制隔离父版比较30条
Event相同、18条有变化，保存原输出对照。

候选v1/v2因新测试误用两个scope不同的结果属性而中断；是测试适配错误，不修改gold，
两个失败Run保留。v3首29过；counter1为39/39，counter2及candidate4为48/48。运行实现
没有在两轮反例后追加新例外。普通解析/traced/重解析和来源字符回切均检查。

保留不足：未知/不完整NP、共享多head分词、任意-irregular/-ing、无维护词的未知配置、
一般否定/引语断言不是本批新许可；旧fallback未全修。hold brush、keeps squat旧目标与
burpee命名漏提仍独立存在。不开放新状态编辑，不用本批成功率代替语义/动作准确率。
