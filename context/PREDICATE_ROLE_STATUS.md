# PREDICATE-ROLE-01.v1：伪谓词联合修正

2026-10-15，父版d82b57b / EXPLICIT-RELATION-01.v1。根据用户补充的模型侧反馈§5，
只工作副本role_bound_v1/slot_lean_v1/v2；旧default/macro、原部署不变，不改模型。
继承原13业务槽、扁平Event、既有编辑policy，没有新增附属谓词或公开图。

## 实际机制

1. 词形身份：冻结词形基形369→374，移除错误outstretche、确认outstretch及alternate/
   continue/drive/complete/angle，补drove/driven已审形式。继续保留共享token和原文，
   canonical_lemma单独记录；不是把原token流全部写成新词干。未知词仍开放，不猜附近词。
2. 词的用途：颜色、方向副词、during不因ed/ing/s外形成为事件。别名先处理，只有新
   role路径使用此准入；不影响forward roll等已知动作短语或真正drive/angle等谓语。
3. 名词属性：复用既有名词动作归属，动作类型/分词/身体名可组成同一被执行NP。
   doing alternating arm raises保留raise、修饰alternating；standing alternating punch
   中standing保留状态，alternating保留方式，punch为核心。普通alternates、独立
   alternating his feet仍可作动作。闭合with alternating feet/rhythm才认领普通方式，
   不偷取with alternating arm raises中属于后续动作名的修饰；泛化with动作名仍暂缓。
4. 身体配置：已有manner_state通路扩到前置outstretched、后置outstretched/angled与
   明确逗号附加静态分词；保留arms extend/are extending、主动outstretches。
   身体状态占有完整表达，forward等不再漏进walk/lie的direction。
5. 器物NP：同一个闭合、明确描述词+名词head的空间PP范围，在早期约束候选、后期
   约束target。raised stand/gymnastic rings/wooden plyometric box不是stand/ring/box
   动作；target保留完整原词短语。不是介词后全删，也不是按stand/ring黑名单过滤。

配置替代旧伪core后，仅在相邻、唯一、明确复数身体来源及紧接and[/then]+them时保留
身体指代，如arms outstretched and brings them。竞争复数NP/另主体/硬边界/单数it
不猜。来源标inherited、指向原manner_state，绝不编造本事件literal span，不授权编辑
传播。这是保留重分类前已明说的referent，不是新增通用共指系统。

## 实例与兼容

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
def events(text):
    return [g.event for g in parse_motion_text_events_traced(text, open_vocab=True,
        use_caption_nlp=True, event_profile="slot_lean_v2").grounded_events]
assert [e["verb"] for e in events("A person is driving a race car.")] == ["drive"]
e = events("A person walks with outstretched arms.")[0]
assert e["verb"] == "walk"
assert e["slots"]["manner_state"][0]["value"] == "extended"
assert events("A person places a bowl into a raised stand.")[0]["slots"]["target"] == "raised stand"
```

接口/slot schema不变，但新profile的动词、归属、窗口和target值会正确变化。原caption/
raw_local_text与字符来源保留，local_text仍是既有规范化token视图。更新后须重解析、
重启worker/隔离cache与ref；不能按旧事件序号跨版拼接。新增alternating等修饰不自动
拥有writer，11条有向manner边与compact侧别策略保持，只消费正式success字段。

## 验收与反例

前缀artifacts/predicate_role_20261015_：baseline20/50；candidate_v1 44/50（含2个style
类型测试适配问题、2个extended误写straight的作者预期、末尾前置身体属性覆盖与不规则
过去式缺口）。原预期保留，追加标签更正，不改旧gold。candidate_v2 54/54、v3 59/59；
v4 62/63暴露toward空间NP入口漏接，v5 63/63。范围回看后补名词框架闭合反例，最终
v6 64/64，不继续铺开一般NP/全量词典；过程见PREDICATE_ROLE_REVIEW。

最终acceptance_v2/source_freeze_v2：1339运行、1334通过、5既有expectedFailure。
固定1218七布局：default/macro零变，五role/lean布局各30变化，v2事件3235→3215；
30条真实变化逐条做局部复核，不称全文gold。原shape仍有界；不拿净少20个事件当准确率。
默认legacy_replay/diff_v2的输出与原评分字节保持；E1 5941行为不变。

两profile旧59整句侧别成功全部保持；现1165请求/61成功，两个新增右手/右臂替换均文本
复核。按真实anchor对齐，13新增叶/11退役叶/1旧失败转成功，不用失效序号比较。局部
旧155成功及绝对单token补丁保持，现1165/156；指向distant red rocks的1个局部窗口
恢复完整目标，所以局部新文本较旧截断窗口变长，不能误算编辑器多改词。初终验的全文
局部字节相等假设失败已存local_window_review_v1，修正的是检验口径，未为此改运行规则。
旧速度57/23、有向方式133/42及状态/原因/全文字面改写保持；旧6联合检查通过。

上轮5随机L1现为已见回归，原9局部预期9/9；原raised stand失败恢复，但不是新盲验，
不覆盖/改绿历史8/9结果。无新留出释放，库最终1781/1472，本批+99判断（含旧预期、
更正、30真实差异、2编辑与1局部窗口审查）。均为单人有界开发参考，不是动作真值。

## 保留的边界

反馈约475为下游原导出统计，本批未重跑全量非镜像导出，不能宣称475全清。weighted
sled→sl、geographic rock face、with steady alternating strokes更复杂名词归属及此前
腿部cross漏提仍有残差。无需继续为这批加新黑名单或扩一般英语解析。本批达有界停点，
不自动部署原库或改Judge/训练目标。rollback标签predicate-role-01-v1。

词形正确不等于高具体度动作概念；complete等轻动词的语义粒度仍需结合完整local文本，
本批不把规范化成功当作Judge强核心认证。最终证据final_gate_v4；v2/v3为增加闭合反例前
的校验保留，acceptance_v1/原窗口审查失败与作者更正同样保留。v5与v6固定输出完全一致，
此前30条变化复核继续适用；最终闭合保护只增加构造反例，未为真实计分调结果。
