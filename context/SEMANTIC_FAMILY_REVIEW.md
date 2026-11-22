# 语义族扩展：选择、归属及两轮复核

2026-10-24，父75f7beb。先冻结SEMANTIC_FAMILY_CANDIDATES与CONTRACT，复用已曝光
RoMo L1普查；不重新扫描原Parquet，不接触未释放预留、其他level或motion。
机械队列按概念轮转、形式/载体多样性、单元频次、文本hash选26条，覆盖20族。
4752候选出现/4746文本只是载体+形式线索，不是错误分母或语义覆盖率。

首批50构造+26自然在Parser前存人工判断，baseline1为18/76。所有原文和期望
原样保留；新名字复用action_names，9练习族和11器乐族，不扩finite词库或身体prior。
练习名词用原动作NP数量许可，器乐对象沿play_guitar投影机制，不把物体数量当次数。
形态粒度：curl不按bicep/leg/设备分新core；drum/drums/hand drums/drum kit同一play_drum；
sit_up_exercise区别腹肌动作与既有sit姿态/起身，裸sit up不新增名词许可。

第一轮统一NP归属：精确注册名称内部的身体同形词是名称组成，外部身体前缀仍
走原body_carriers门控；没有把所有带hand/head的复合词都授权。器乐论元NP认领
完整范围，形容词不写play的style/manner/身体部位。动作副词在NP外仍可独立提取。
完整副词短语在名词型伪核心和空间writer前保留；in a row不发row，也不全局禁row。
时间副词表复用原count idiom知识，依完整短语和闭合边界，不拿后缀/最近动词猜。
候选1为70/76：simultaneously缺少NP尾边界，NP前slowly缺少同一已认证论元的
闭合证明；复用receipt补齐，而不是给flute另开manner规则。

另3个原目标暴露本批范围越界，scope_corrections追加保存而不改旧gold：
SF:B28的sit up仍为sit+direction=up，未统一成sit_up；SF:B36的head stand在父版已
有stand伪核心；SF:B46没有显式静态证据却预期sit_still。本批只检查不被练习名覆盖、
不新增未经许可的普通stand名词frame和rowboat不变成row。原3目标明确留给姿态
批，不把范围收窄说成原目标已解决。行使现有知识不等于解决所有姿态/断言。

第二轮追加12反例和7已曝光RAV/NQ复用，区分动作、物体、器乐数量、集合、
完整时间短语；between two rows of chairs用空间介词+明确复数集合/of名词证明，
不是row黑名单，也不擦performs rows。in a row of chairs/in a long row不能被当
完整in a row副词吞掉；此处仅审没有误认副词，不称其全文物体角色已完整。
候选2为95/95局部检查（含上述3项范围修订），原3姿态目标继续未完成。

固定1218逐字段15变化全审入库：11 RoMo、4 HumanML3D。补sit-up/deadlift/pull-up、
perform→mountain_climber、play→accordion/flute；6处jumping_jack身份/锚点不变，
只把载体并入表达、名称从modifier去除；1处既有TRX row扩闭合范围；1处删除
排列木板的in a row伪row，place原槽保持且窗口保全短语。所有其他实际字段已核对。
旧steady/point及plank source等未变问题明确不当新gold。最终candidate3为110局部
检查通过；其中3为收窄后的兼容边界，原107局部目标及3项原始姿态待办分别保留。

专项401测试第一次失败4项，记录parser_probe1（观察日志摘要，不冒充完整日志或
当时整份源冻结）：两个role_bound_v1测试codec把both arms误比成side=left，另外
两个把lean_v2的fast manner扩展要求加到旧profile。修本批检查适配，保持原人工
语义期望、现有profile边界和所有runtime代码；没有因此放松当前lean_v2检查。
完整回归结果由acceptance与STATUS另列，不能把这个失败摘要当通过凭据。

新编辑5探测沿原policy：名词count拒绝，双臂不能任选一个组件侧换；显式with left
hand和后置slowly可替换，字节范围以成功patch核对。plays slowly a flute虽可提取，
原编辑guard仍按protected_trigger_expression拒绝；不为提高成功率放松范围保护。

人工+113/4批：初76、范围修订3、追加19、固定差异15；库3502原始/2764规范文本。
不是独立总体准确率。两轮到此停止扩例；下一专批审layup载体与动作数量单位，
之后plank姿态/物体及本批记录的姿态待办。旧12复用不重当独立；预留194+194保持。

完整acceptance1的Parser2436测试保留5个失败/11旧EF：旧AN:P09在piano尚未注册时
要求generic play；另一个内容刷新技术fixture只改jumping_jack别名core、未改新加入的
同族名词core，导致fixture内身份矛盾。原AN:P09 gold不改，用已有historical_name_knowledge
按历史未知piano知识测试；当前play_piano另有本批正例。技术fixture整体改同一动作
身份的所有名词/别名再验证刷新与mention guard；不放松生产判断或改变runtime。
最终须重新冻结source_freeze2与acceptance2，失败1完整保留。另legacy_diff1仅因
命令误用scores.json扩展失败，修命令为scores.jsonl生成diff2；不是Parser差异。

acceptance2的Parser2436/11旧EF和基础60通过；工具272中3个旧jumping_jack表述前提
失败，完整日志保留。词法诊断的“无nominal frame但已有alias”测试显式使用未注册
该名词的历史fixture，保留原诊断断言；导出测试按已审的新窗口期待does jumping jacks，
仍逐字保留jumping；text fidelity按现在已认证完整名称检查组成词in_declared_core_indices
为真，同时保留原文roundtrip及“不凭表示差异判断语义错误”的检查。无导出接口或
解析runtime修改。最终source_freeze/acceptance改为v3，前两份不覆盖。

最终知识表核对：182个carrier/name绑定、61个名词core；13个lexical-argument名称
（含原guitar/tug-of-war及新11器乐）。body许可仍为11个原head，未因知识扩展增加。
数量/编辑来源权限也未由新名称自动授予；这组数量是配置规模，不是文本覆盖率。

2026-10-25续：acceptance3在所有测试和两profile caption侧别通过后，旧57 speed门禁
发现012033的local_span由[14,20)变[19,25)；绝对[25,31)、slowly→quickly、全文结果、
核心/其余slot完全同。新闭合表达纳入does，局部窗口起点由11变6，5字符偏移正确。
speed_diagnostic1保存全部57，扣除原2项绑定迁移后只有这一项坐标差；同一来源也在
133 directed-manner中出现。没有改runtime去伪造旧偏移，也没有泛化忽略local_span。
新增SF:EDIT01人工坐标复核，逐一核原/新窗口token与字符起点、两局部切片、同一
绝对patch、单次替换、全文结果、核心和未改槽；只有提供明确复核的来源允许这类
坐标变化。shared acceptance helper由speed/manner共用，未审变化仍失败；6项负向
测试拒绝换词、绝对范围、局部坐标、窗口、核心/额外slot、额外patch等破坏。
Parser新1例与6工具测试通过；candidate4增加该检查为111，原3姿态目标的范围状态
不变。原先“全部旧patch同”应读为绝对caption patch及行为保持；这一项local坐标
显式迁移，不能继续声称它逐字段相同。最终source_freeze/acceptance v4，旧3完整保留。
人工累计+114/5批，库3503原始/2764规范文本；仍无新增预留曝光或独立准确率。
