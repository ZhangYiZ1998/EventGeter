# 下一轮：先角色裁决，再计数，最后按类补知识

2026-10-24，承接独立比较ROMO-ACTION-VALIDATION-01.v1。
原A/B/C与独立报告先封存；下轮以这些已曝光样本作开发回归，再从剩余194+194
预留另抽新文本验收。不得调整后仍称旧12条独立。

当前进度：第1步的有界共享归属批次已实现ROLE-ARBITRATION-01.v1，见
[复核](ROLE_ARBITRATION_REVIEW.md)、[状态](ROLE_ARBITRATION_STATUS.md)及其验收/门禁。
60局部目标、14固定变化、旧编辑保护已逐项检查；一般断言/用途事实性与主体附着
不因此宣称完整。第2步也已完成NOMINAL-QUANTITY-01.v1，见[NQ复核](NOMINAL_QUANTITY_REVIEW.md)与[NQ状态](NOMINAL_QUANTITY_STATUS.md)。
下一执行第3/4步；不再重开已闭合A/B/C/D或重做普查。
下一次独立释放前应显式扩展目前固定C版本的frozen_inputs，重新冻结当时运行与
释放合同，不能绕过版本校验；剩余预留仍194+194，不用旧12当未见。

第3步的第一批已完成SEMANTIC-FAMILY-01.v1（父75f7beb）：9练习族、11器乐族，
共同的完整名称/物体修饰/副词归属，而非逐名词分支；见SEMANTIC_FAMILY_REVIEW/STATUS。
111局部检查含3项兼容边界收窄，原SF:B28/B36/B46姿态目标仍待办；15固定差异已审。
下一第3步第二批审layup：同一动作名称可由轻载体或词汇载体实现，后者不等于物体
数量；注册知识须能区分动作名与乐器论元，保持原锚点、身体/编辑权限独立。
不要直接把shoot列为新的全局轻动词或让每个shoot后名词都成动作名。
之后做第4步plank姿态/物体仲裁，并回看本批姿态目标。B46是原注释过度推静态，
只复核注释依据，不承诺让rowboat语境变成sit_still；不重新扫描普查或旧12。

第3步第二批已完成EVENTIVE-ARGUMENT-01.v1（父ce6712f）：名词动作单位与词汇载体
实现分开，4命名活动跨shoot/throw及原轻载体、共享有界carrier_forms，不改普通
finite词库。56局部检查通过，另6个组合/drill/嵌套/用途代表明确保留未认证；见
EVENTIVE_ARGUMENT_STATUS/REVIEW。唯一固定jab重复核心合并，1条原失败侧别编辑
经同一明示来源复核沿原policy新增通过，旧成功保留，不放宽通用编辑权限。

下一按第4步统一plank姿态/木板义与此前姿态待办，之后重新冻结并用剩余预留
释放新独立文本验收。6个未认证动作名目标作为下一轮组合/活动范围候选，不能
因本批名称识别完成就当其全文已正确；也不能在旧12上调后再称独立。

## 1. 共享角色裁决与写入优先级（最高）

联合看to hand money、next to、take a drink重叠、arms bent。它们共同的问题是
在论元/用途/修饰尚未定性时就按局部词形写slot或发Event，不是某个动词词形不够。

先审现有RolePlan、nominal_frames、object_nps、instrument/purpose保留范围和
Fact的先后顺序，复用已有证据，明确谁能提前认领跨度、后续writer是否尊重认领。
to后缺乏名词NP证明时不能把身体同形词直接当target；完整关系next to应先于子串to；
已确定名词核心后轻载体应共享退休条件；保持状态中的分词不应被后续恢复成动态词。
不新增公开谓词图或再平行建一套“关系网络”。

正反例至少覆盖to his hand/to hand money、to face…/to his face、next to/to、
take an object/take a sip、bend arms/keep arms bent；先排除低频极端例，避免钻进
全英语断言或复杂指代。真实物体/用途/状态暂不能区分时保留未决，宁可少填槽。

## 2. 名词动作数量进入既有repeat_count（共用角色结论）

ten mini squats与two steps应按同一“数字修饰已认证动作名”证据处理，数量与
名词头的完整范围保留来源。复用现有nominal receipt/count writer，不新设计数槽。
重要反例是play two guitars：论元物体数量不是活动重复次数。也要保护body both、
集合层级、单次时间语和不确定倍率；不为三倍快等极端例无限扩规则。

先只准入可明确归属的一个数量，未知集合乘法不计算。新计数提取不自动扩大编辑
许可，旧计数/侧别/方式改写逐项回放。

## 3. 按语义族补命名活动知识，而非逐个动词分支

复用已建action_names配置和离线候选选择，从已曝光普查聚合运动练习、器乐、
有名运动动作等结构族。pushdown、accordion、layup是本次反例，不是唯一候选。
按独立文本频次和句式差异选择代表；名词核心、统一别名、或核心+类型的粒度
需要明确且一致，不能看到一个词就造新slot或新core。

特别保护hold/carry instrument、器材名、提及/计划，以及动作名中身体词的修饰
用途。现lexical_carrier机制应能扩器乐成员，不能再写guitar/accordion专门fallback。

## 4. 姿态族扩展与物体义仲裁

plank确有姿态和木板物体义。先用第1步的实体/姿态来源裁决，而非把所有plank都
静态化。显式姿态head、材料/物体head、手部walk及具体上下文分别审查；证据不足
留歧义，不强迫target或result_state。复用同一姿态配置、动态/持续/修饰机制。
该步可与第3步共同完成，但不能靠扩表掩盖第1步的作用域问题。

每批1–2机制、两轮反思、先标注后输出、自然变化全审、旧工作流和编辑保护，
独立commit/tag和更新使用说明。没有词库分母时不报语义覆盖率；没有动作数据
核验时不称运动真值或制定最终人工Validation Protocol。

下一语义族批次补充：复核数量队列发现one-arm dumbbell rows、pull-ups的具体动作
身份，以及in a row的row伪核心。将动作名/物体义/时间语联合检查，不逐词禁用。
当前lexical_carrier数量门控只是保守许可，未来shoot/layup等动作名须另核数量
单位，不能把语法载体类别永久等同物体论元。继续以频次/结构多样性选择代表，
先存人工目标，再统一同一知识表准入；新动作名不自动增加身体、编辑或反义权限。

第4步已完成POSTURE-SENSE-01.v1（父257dfb6）：姿态族7→10、完整多词名称与材料
实体共用角色裁决，支撑部位out展开可供plank结果；sit up转换和head stand原目标
已解决，B46只保留注释纠正。65局部目标、5固定变化全审；原编辑及默认回放保持。
见POSTURE_SENSE_REVIEW/STATUS。当前1–4步骤本轮局部实现已收尾，下一进入新预留
独立验收，不再临时扩解析规则。先明确更新release_romo_action_review.frozen_inputs
固定C的限制及验证合同，冻结当前版本/运行选项/判断范围，再选择身份、登记曝光、
先人工目标后Parser比较。旧12已作开发，剩194+194；本批4个和F2六个复合目标
都单列未认证，独立结果后统一排下一轮范围/活动组合优先级。

第二次独立验证ROMO-ACTION-VALIDATION-02.v1已完成：原冻结POSTURE-SENSE-01.v1不改，
新预留两层各8文本、46局部目标分别14/22与20/24满足，具体化0/5。范围诊断见
ROMO_ACTION_VALIDATION_02_REPORT；下一依ROMO_ACTION_CYCLE_03_PLAN联合处理NP范围/
状语尾、分词状态与活动名知识，不能只补这几个新词。释放累计28，剩186+186；
新16已经永久开发曝光。旧第1–4步局部验收保留，不能替代动作概念主线完成证明。
