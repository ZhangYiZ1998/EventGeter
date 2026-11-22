# NAMED-EXPRESSION-01.v1：两轮反思、实例及回归

2026-10-23。先30局部目标（5已见RoMo/25构造）冻结入库，baseline14/30；
只重构表面形式编译/匹配、未增知识时migration仍14/30，固定1218 v2无变化。
不是用当前Parser输出生成gold或修改旧判断。

第一批准入pushup、crunch、mime、lunge、curtsy lunge、block，共6主name/5
正向nominal核心（lunge/block原弱路径已有），同一配置不建并列动作表。
candidate1为29/30。P07裸复数slow, controlled blocks被旧确定词限制挡住；
先声明5边界对照（包括真controls a ball），countercheck33/35，再凭已知复数head
认证同一描述NP，candidate2为35/35。不得把control全局禁用或任意逗号都放行。

固定回放最初7变化中有一条真实回归：head on a block的物体义因动作name guard
丢失，原head配置被拆出block。这不是可接受的新动作收益。先记录该自然判断和
5对象/工具/真blocking对照（objectcheck36/41），复用原ENTITY_NP_USES的物体
语法域补足block词义，candidate3为41/41且回归行完全恢复。不是删掉问题统计。

匹配现在最多4次查表，内部只复制需要的知识，实际185相关测试由30.4s降至16.1s；
这只是本机该调用的观察，不是通用性能基准。核心认领补全name_span的实际token，
push ups的ups不能重复进入modifier_text；6固定自然变化全部post-output入库。
candidate5为47/47。

继续从已有475595开发曝光的4920线索/4915独立文本中，按新增forms差异、概念轮询、
新拼写/载体、频次和hash选12个未入人工库文本；未先给Parser。不能把机械seed=mime
强当真值：mime dance routine按dance显式head保mime类型原文，不另发mime。
其余明确命名动作及完整限定已先人工记录；12中11满足，defensive arm blocks的
部位名词许可尚缺。反思后不发明新body规则，用原body_carriers登记block三载体；
左臂/右腿/左手/物体/两谓词6对照先入库，确保不是词面看到block就推双手。
SCOPE_REVIEW明确补充初始“暂不扩body许可”的范围，原CONTRACT证据保持。

candidate7为65/65，原名词body类技术测试继续检查所有已许可head都有实际部位用例；
与旧10头合并审新block，不降低断言。原绑定118、12alias/6take逐字段保护；新name
独立测试。旧两项weak-lunge技术测试在未注册强名fixture下保留原前提，强名当前行为
另受新控制验证。

完整首验Parser2091跑完，仅旧NB:B07/S01失败：两条明确要求routine未知，本轮
已受审泛头。保留old gold，在原unknown umbrella fixture下检查；新增当前生产
G01（after_parser_output）验证同句完整已知NP。candidate8最终66/66，完整验收
v1及freeze1失败保留，v2重新冻结；没有把失败变EF或暗改原gold。

固定最终6变化均RoMo：P7c/L590新增crunch并收回lie旧窗口；9Qo/WuM/mZG新增push_up，
rSG原push ups替换成push_up，后面真正push back up保留。mZG balance与新增活动
parallel来自while，其余旧全字段按人审兼容约束保护；不是全65/66全文gold。

人审共+66/7batch→3149原始/2464规范文本，含构造、已有文本重复判断和post-output，
不是66个新独立自然样本。机制选择的12自然文本/固定6变化也不当总体覆盖率。
已知残差保持登记：lunge静姿态、exaggerated/植物/器材NP、特殊姿态名词及活动类型
的细分；B/C还需完成，不在本批为每个修饰词补一条规则。
