# 姿态名称与实体义：两轮有界复核

2026-10-25，父257dfb6。原动作名称、姿态族和角色写入顺序仍为底座。
本批只改action_concepts/caption_frames/extraction_roles及姿态配置，公开Event和
flat13不增加结构；motion_event_parser、finite词表、身体prior、编辑policy不变。

第一轮从已曝光L1开发池机械选12代表：6458词形线索、6435文本，只是候选数。
人工先存36构造、8直接自然、1旧RAV02复用；另4自然组合/练习阶段/不定式结果
目标明确未认证。baseline1 21/45；candidate1 45/45，固定池5变化。
自然文本与原RAV02都不是新独立验证；不读新预留、不把局部检查当整句gold。

同一个姿态配置现在供完整动作名和姿态NP读取，nominal_forms支持1–4词。
精确head stand/hand stand先于内部身体词和stand；没有held词形的命名姿态允许
空held_forms，只在有明确nominal_forms时成立，不虚构必需分词。state值优先沿用
旧held形式，否则为core。缓存键包含形式内容，同进程撤回/恢复别名有测试。
sit up沿原entry_particles进入sit_up，腹肌名词练习仍为sit_up_exercise；地点和
裸有限形态不自动变静态。新姿态动作名称仍需原实现/闭合证明，不给新finite准入。

第二轮先存12反例；countercheck1 54/57，暴露：脚向上/向前走到plank也误当
整人结果姿态，以及wooden head stand的直接物体内部还留下stand。
收紧共享支撑走廊：必须locomotion、自己的手/足直接论元和out展开粒子；完整消费
词间走廊，不接受with部位、普通transfer、无部位、标点或未知后续名词。
这比合同初稿的“位移粒子”更窄；up/forward不再单独提供姿态结果证明。
plank的object_homograph使裸hold a plank保持未决；显式姿态head、已注册多词名
side plank、已实现动作名或已证实支撑展开结果才能按对应姿态机制读取。

材料描述＋完整名称＋闭合实体NP的判断，合并为同一_material_name_head，供空间
及直接宾语读取；foam head stand/wooden head stand不再拆出stand。candidate2
曾因一次代码放置错误触发NameError，修正后保留失败Run，candidate3 57/57。
复核又发现空间NP的既有双边界第一个是目标终点，并非名称起点；原错误写成
名称起点会截成foam head。单独追加PS:TARGET01后按完整名称终点填写，candidate5
65/65。这个改动修正同一实体证据的使用，没有另加关系结构。

5条固定变化全部入库：两条hold side plank→plank_still；一条补headstand；
一条performs up down planks归plank（high/forearm细分仍未认证）；一条给
mountain_climber补from a plank position的source_state。原并行动作及其身体、
方向、目标和方式槽保留。SF:B28/B36原目标在新resolution记录中恢复，旧范围
纠正不覆盖；B46的旧静态过推纠正保留，rowboat不生成row、不强加sit_still。

专项目标加入真实变化后，首次跨profile检查289项中有2个子项失败：复核记录的
rhythmically来自lean_v2既有丰富方式读取，旧两布局没有该槽。只修测试适配，
旧布局继续核姿态、身体和目标；不改人工原记录或给旧布局扩词。
新增69条判断/2批，库3634原始/2879规范文本；其中4条明确待审。

编辑探测初版误按state/value叶子寻找provenance；既有state来源实际挂在整条
/slots/source_state/0或result_state/0。修的是独立探测与交付检查，不修改公开
provenance结构，不为了探测加字段。失败Run保留，最终3个新state/名词次数探测
须全部保守拒绝；旧成功编辑由完整回放保护。

本批之后先冻结交付，再显式扩展原固定C版本的独立释放合同/工具，才从剩余
194+194预留取新文本。旧12继续只作开发。F2的6个复合目标、本批4个组合目标
分别保留，不因姿态局部闭合就称RoMo全文能力完成。
