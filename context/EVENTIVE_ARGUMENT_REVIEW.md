# 词汇载体、动作名角色和数量：两轮有界复核

2026-10-25，父ce6712f。合同先冻结；原配置lexical_carrier同时承担动词锚点和
对象数量禁止，导致shoot two layups不能与play two flutes分别处理。新增配置
nominal_role(action/argument)，缺省按旧成员保守保持；载体兼容、语法与角色各自证明。
旧6载体之外只允许本条声明的已知lexical base，不全局新增轻动词或finite base。
4名称layup/jump shot/jab/uppercut覆盖shoot/throw和原轻载体；身体/编辑许可不自动新增。

已曝光L1用16个机械代表覆盖4名称，各4；392个有界线索/387文本仅候选，非错误率。
先人工审16：10个直接表达进入局部目标，6个组合/嵌套/drill/用途另存DEFERRED，
仍记录输出，不塞进通过分母；这些未认证目标须后续复核，不称全文正确或独立率。
34构造、10自然、1旧RAV05开发复用，baseline1为22/45；candidate1为44/45。
真实throw/shoot锚点保留，轻载体按原名词锚点；role action复用原mention/数量writer，
role argument保留器乐NP内部修饰归属及不计动作量。NP内容起点用于副词与数量，
已识别NP中的slowly不吞进数字量；多层数量仍未决，不推a=1，不扩数量编辑。

第二轮9反例先存再输出：countercheck1 51/54。shot过去式缺失；two handed中的
handed被旧词形规范化为身体hand，既挡动作NP又会混淆动作数量。用共享的数量性
身体形容词类(handed/footed/legged/armed)提供语法证据，不再把它作执行身体名词，
也不将其数字计成动作次数；不赋新身体slot、侧别或身体编辑许可。

candidate2尝试在原reviewed_irregular_forms登记shot→shoot，52/54；shot glass名词
反例失败，固定池又新增splash shot伪shoot。立即撤回全局映射，原lexical_forms
字节恢复父版本，失败Run保留。反思：词形知识需要其证据的作用域，不能把与动作
名共现的载体形式当成任意位置的有限谓词。用原action_names可选carrier_forms
共享声明shot→shoot，只有闭合、兼容的已认证命名表达才可调用；不改变一般
finite规范化/准入，也不复制到各个动作名称。candidate3为54/54，固定仅1变化。
这是对最初合同“保持finite词库”的实现补充，不是宣称处理全部shoot过去式语境。
shot a basketball等未匹配命名框架的普通文本仍保持父版；当前新形式只获有界许可。

唯一固定变化：throws a single jab with his left hand，原throw/jab重复变为一个jab，
真实throw锚点8，旧jab锚点11退休；左手语义槽、stand原字段保持，不新推其他手状态。
逐字段复核EA:P01入库。side_probe1显示旧caption/local皆unverified_predicate_binding，
新真实载体绑定可沿原policy只改left→right。EA:EDIT01单列复核原失败→新成功，
不移动旧成功、不变更policy；两个低层变化(旧身份退休、新身份加入)配对成1项迁移。
验收helper须核明示同一source、old/new anchor、原槽/核心、实际throw、唯一left的
绝对字符67..71、局部切片、只一次right替换、全句/局部结果及更新后的其余槽。
caption两profile与local分别验；6项负向测试拒绝旧成功迁移、错身份/字节/额外槽等。

F1的旧速度坐标复核继承而非复制批准，仍逐一验证；不会把新样本纳入旧例外。
人工累计+62/3批，库3565原始/2823规范文本；其中6条明确待审，不作完整gold。
后续plank姿态/物体及旧姿态问题，再重新冻结版本后独立释放验证；本批不读388
预留，不重用旧12当独立，不部署原库、不重导正式下游或更改模型/指标。

封版复核：acceptance1本体全过，gate_precheck1确认旧LR582及前后2172的绝对补丁
逐字段保持。closing descriptor对manner坐标迁移误沿F1的发生次数：F2的manner父版
已包含该迁移，本轮为0；speed仍比较早期基线，保留1。只修封版预期并重冻，
acceptance2用于确认所有冻结源一致，不改解析规则。

最终底座自查又确认新依赖：动作名编译现在校验词形词库中的carrier，但旧缓存键
仅动作名内容/姿态键，词形配置改动后可能沿用旧校验。须将词形配置内容纳入同一
编译缓存键，并补同进程撤销/恢复shoot base的测试。这里改的是依赖一致性，不是
扩大语法规则；运行中的冻结输入保持不动，待acceptance2退出再改并重新验收。

缓存修正已补：_action_name_tables包装器采集两份配置内容，编译缓存键同时含动作名、
姿态键和词形表内容，编译使用同一份内容快照。新同进程撤销/恢复shoot base测试通过，
无语法/公开输出扩张。最终candidate5/验收3需重新绑定该源指纹；旧1/2及旧审计保持。
