# MANNER-ROLE-01.v1：方式表达、归属与完整来源

2026-10-14，工作副本有界接受，tag manner-role-01-v1；基线b1acfd9/manner-edit-01-v1。
原部署仍SLOT-EDIT-02.v1，默认仍legacy_v1。本批没有模型/数据源/训练目标修改。

## 已实现的共同改动

- 只在显式slot_lean_v2替换普通manner剩余扫词；同一个RolePlan/Fact/writer，最终核心
  确定后识别表达并确认前置/后置归属，再参与窗口/槽投影，不新增业务slot/公开图。
- manner_expressions.py集中速度、轻柔、力度、控制、节奏、平滑性和程度的语义词族；
  同组副词/形容词用于不同结构，不表示同义、不自动归一到同值。词族是必要知识而非
  填槽许可；没有全-ly/POS自动入槽或LLM兜底，未知表达不强填。
- 普通副词、程度限定、with +质量名词、in a ... manner/way、at a ... pace/speed；
  闭合名词中心防止force sensor/fast car等混入。共用泛称运动质量，fluid arm movements
  归身体manner_state.qualifier，质量无身体限定才归全局manner；两generic mode保持。
- 核心/配置/空间已有来源优先；明确协调和未知后续谓词防串绑，非分句往复、身体NP
  及方式协调用结构证据，不将全部and视为新分句。未解析目的不回绑前驱核心。
- 既有方式中心值仍为slowly等；very slowly等完整限定来源有多token，编辑blocked。
  不是新增公开degree字段；消费方不能从中心值推断限定不存在。完整短语值保留小写
  token表达（标点由raw来源保存），例如at a slow steady pace，对应原文可含逗号。
- 认领方式后，空间投影不再将已保留方式词作为目标内容；5条非manner槽变化已局部审。
  源码/runtime包含新模块；旧context/ref须重新解析，不能复用跨版本缓存。
- 无新编辑词对/传播许可。只保留既有slowly/quickly原子来源授权路径；新词、短语、
  限定来源及未知归属不自动可编辑。ordinary/traced/iter/reparse接口保持。

## 验证与不可变证据

artifacts/manner_role_20261014_前缀：controls_v1/v2、countercheck_v1、audit_v1–v5、
acceptance_v1–v3、source_freeze_v1–v3、legacy_replay_v1、side_v1_v1/side_v2_v1、
real_review_v1、final_gate_v1。完成Run不覆盖；acceptance_v1失败日志也保留。

- 先冻结30控制，首轮通过；新增自然反例后32/37，不能沿用30/30称验收完成。
  词表补充之外发现普通介词续接误拒、形容词名词归属误放及比较限定，统一边界后恢复。
- audit_v1中存在已知速度丢失；v2收窄名词前修饰但误把逗号隔开的后续core当紧邻NP。
  v3复用身体NP/方式协调、名词头闭合与未解析目的框架，v4补空框架及or不当断言。
  再回看HML初始部位句，v5按start/begin with +身体NP恢复旧walk速度与编辑。
- 首次full acceptance因旧测试直接__new__构造RolePlan、缺新增属性而失败；兼容默认
  回退不改变语义gold。旧negative编辑测试允许已纠正的错误槽不再存在，但全部旧成功
  仍必须成功；没有改旧标注/成功预期。旧simile中心值及限定来源保留，不开放编辑。
- 最终926测试=788 Parser＋60底座＋78工具。41构造控制＋1已见真实回归；另27旧
  manner编辑控制维持。旧default/评分及role/lean_v1/separate mode固定1218字节保持，
  5941旧E1结果不变，原部署14SHA一致。
- 固定1218/3237核心verb/anchor身份零变化，新v2有119记录变化；28记录窗口随前置
  方式正确归属而变，5记录其他槽变化，不宣称所有变化都改善。172→224方式值，
  17→33种值，223/224可定位；只是开发池覆盖，不是精确率/召回率。
- 当前57速度请求：23成功、33归属/谓词未确认、1限定来源拒绝。原60请求中的3条
  错误stand/sit方式已移除，不造请求；原23成功集合及改写文本全部保持。两profile
  各1153侧别请求/status/reason/文本/实际patch保持，各59成功，不声明全JSON/refs相同。
- +79判断=41构造＋38真实局部（37首审＋1旧损失恢复），五batch，库1256判断/1034
  独立文本。真实判断只覆盖标明局部，非119条全部人工验真；没有新留出/全句gold。

## 诚实保留的缺口与收敛判断

审查代表中仍有5条明确质量信息覆盖不足：slow circle、slow repetitive rhythm、
slow controlled pace、high energy、slow rhythmic motion。若干词从错core移除但未正确
回收的nominal状态/类型同样保留为部分修复。源文本/local_text仍在，不将unknown作否定。
controlled被当core、hip hop伪core、动词词形、名词动作内部归属、协调泛称NP、一般
断言/演员等未完整解决。本批是方式表达底座和首批覆盖，不是通用句法/词义系统。

不继续为这些残差堆新的副词writer或空间补丁。下一优先审共同的“含修饰名词短语→
候选核心生命周期”缺口，判断能否复用同一NP中心证据抑制伪core并回收方式，先冻结
真实正反例再做；无须为开始分析/筛选伪标注无限优化。下游限制沿用DOWNSTREAM_READINESS。
