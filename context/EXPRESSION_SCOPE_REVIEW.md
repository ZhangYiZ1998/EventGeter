# 名词范围、语义身份与后续状语：两轮复核

2026-10-25，父c30eaa3（运行父3da5c6a）。本批不增加动作词/别名/姿态成员，也不
更改Event、13业务槽、身体prior或编辑policy。实现只改caption_frames、
extraction_roles及motion_event_parser三源。

先在已曝光L1按处所词与-ed线索机械选择12代表，5165线索/5042文本只作候选数。
其中9局部目标，3为对象attached、未知forward fold、复合skateboard trick而待审。
线索不等于真实词性/句法：overhead squats为前置用法，attached是后置修饰；
选样不依赖Parser成功/失败。原RAV2:05/07只复用kick保留、controlled非核心的
子目标，具体名称及右转原目标不因此称解决。

32预存构造、9自然、2旧复用，baseline1 27/43，candidate1 43/43。但固定1218
回放有4变化：一条正确去controlled伪control；两条wooden/blue box突然发box；
一条原有quick waving motion丢wave，修饰又错流到raise。局部43通过不能代替
真实兼容回放。3条回归均单独入库，不批准坏变化；加10正常反例，countercheck1
50/56。修正后candidate2 56/56；唯一实际变化另审后candidate3最终57/57。

反思一：语法范围与语义分类不是同一权限。首版把unlicensed_nominal的有界范围
也算classified_nominal_tokens，并把其head加入原object reader的protected集合，
结果恰好抢走旧实体/弱名词动作的判断路径。现在modifier_only_nominal明确不具
这些语义权限：不阻挡原实体识别、不阻挡旧gerund头、不阻挡后续真正语义认证；
只在候选准入前保护modifier_span，沿原blocked阻止它流向其他动作。

反思二：全量acceptance1又暴露历史NB:S01。其测试把routine设为未知，首修仍
将dance routine中的dance当compound修饰退休。这说明即使保护了已知umbrella，
语法范围仍不能决定一个名词成分是否提供动作概念。最终modifier_span只保护
形容前缀；原有名词动作路径保留，名词compound交给原语义/实体reader。原复合
宾语reader复用这段形容范围和原动作名/通用头知识；单个controlled stretch不
因形容范围而获得普通对象许可。没有为dance加单词特判。

NB:S01原unknown-routine配置与人工注释不改；技术测试把“无语义receipt”与新的
modifier-only语法记录区分，仍核dance存在、没有跨逗号的载体语义许可。补入
XS:L01/L02两条生命周期判断，candidate4 59/59；candidate5仅修人工元数据后重冻
测试来源，仍59/59。已知动作/别名的原准入与身体/编辑规则不由语法范围替代。

acceptance1失败保留，failure_archive1只是完整归档、不是通过验收。生命周期
人工导入先因引用失败Run未被接纳，再因构造文本误用post_output_review类型被
拒。分别归档拒绝来源；lifecycle_controls/import v2只修kind/证据路径，语义判断
和原v1均保留，第二人工批用v2，不放宽库的校验规则。

处所状语underwater/underground/indoors/outdoors/overhead成为共享NP后边界证据，
用于原动作名、维护姿态/姿态NP。需要其后闭合或合法连接，不是看见尾词就放行。
adverb仍在trigger/name表达之外，保留于raw_local_text；不加入manner或方向词。
室内外形容词indoor/outdoor未混入这个类。真正实体名词尾与不同主体/finite动词
由反例保护；原句内controlled与真实controls不是全局词黑名单。

未知pirouette等仍不因语法证据而得到具体核心；弱头已有的准入路径保留，不强
补perform。语法范围可在用途/提及结构内保护修饰，但不授予事件事实性、身体
归属或编辑。各语义writer仍需原正证据。保持语法先后顺序不等于完整英语覆盖。

唯一固定变化逐条审为XS:P01：slow controlled roll退休control，原roll/fly/shift/
turn和shift的body槽保留。本批不宣称slow已结构化，不因副词或名词邻近就扩大
writer；完整原文、实际核心、其他槽及原成功编辑分别验收。

人工新增62条/2批，库3714原始/2950规范文本。3本批待审与F2六项、姿态四项
仍单列，旧13条合并作开发回放，不把已曝光文本再当独立率。后续按Cycle03
处理维护/分词状态，再按家族推进动作名词/活动短语知识及词形；fire、未知具体
名称与右转遗漏仍不能冒称本批已解决。

最终13个旧待办开发回放相对3da5c6a全部输出不变，明确仍未认证原目标，不凭本批59通过将其抹去。

七布局集成又核出原文窗口遗漏：roll虽不再有伪control，其形容前缀不应丢失；
quick waving motion不该把前缀留在raise。复用prefix_starts，仅在finalize语义
收集后给唯一已保留名词核心补原文起点。既不扩大trigger span，也不新授manner。
candidate6为64目标63通过：W04 rolling ball仍误发roll。保留原判断并显式待审，
不借本批扩成分词状态全修；raw_controls v2只规定当前4目标/1待办的验收范围，
v1不覆盖。candidate7为63/63，固定池两条全审；现代旧布局的quick→raise归属
也随共享范围保护修正。旧NB跨逗号语义边界仍过。

局部侧别1204请求有1条原成功窗口迁移：raise不再携带下一动作前缀；同一绝对
right→left补丁、原核心/其他槽/重建整句均严格相同。人工WINEDIT01和接受专用
validate_local逐项核旧/新原文切片、局部字符坐标、canonical文字及槽、单一绝对
补丁与冻结权限；5个测试覆盖伪文本、错窗、改槽、额外补丁及偷开传播/整句输出。
这不是runtime编辑放宽，也不把新local_text硬塞进旧gold。

最终70判断/5批→3722原始/2953规范。14待办开发回放14/14不变，原目标不认证。
完整验收与最小交付见STATUS；下一批集中维护框架/身体和对象分词状态，再做
具体动作名词/活动家族和词形知识。两机制已到边界，不继续无界追加新修饰规则。

acceptance3全量2990/2979/11旧EF通过。之后只补跨布局人工判断/测试和交付触发跨度探测，修正最终gate对局部文字迁移的统计措辞；runtime不变。最终acceptance4再冻结268源、2991测试。旧三布局slow/quick通过原reader归回roll/wave；v2不新增这两个值，不把布局差异称完全相同。追加两条布局判断后本批70条/5批，3722原始/2953规范。
