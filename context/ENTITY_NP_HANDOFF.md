# ENTITY-NP-01.v1 增量接入

2026-10-22，父9496fb4，tag entity-np-01-v1。仅工作副本候选，不部署原库或正式6717271。
完整接口见USAGE/USAGE_zh，本页对应§44。升级先核`python tools/verify_candidate.py --root .`
的37文件SHA、实际导入及继承feature/source-text-export；重启worker，重建context/ref/
plan/export/cache，不覆盖原始caption或正式冻结训练数据。

## 机制与例子

caption_frames.ENTITY_NP_USES是4写法的正向名词用途知识：hammer/brush工具义、drum kit
器物义、rock face地形义，各有限定的对象/工具/空间/路径语法域。它不是非动词名单。
实体义、限定词/有限描述、完整复合头/闭合、实际谓词/工具governor或空间/路径valence
必须共同成立。未选为Event的use也能提供语法范围。旧object_nps receipt共用头/内部候选
生命周期与target写入；未知高层NP/of补语/引语/已许可动作名仍弃权，无新公开图/slot。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
held = parse_motion_text_events_traced("A person holds a brush.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["hold"]
true = parse_motion_text_events_traced("A person brushes their left hand with a brush.", **options)
assert [g.event["verb"] for g in true.grounded_events].count("brush") == 1
climb = parse_motion_text_events_traced("A person climbs up the rock face slowly.", **options)
assert [g.event["verb"] for g in climb.grounded_events] == ["climb"]
assert climb.grounded_events[0].event["slots"] == {"direction": "up", "manner": ["slowly"]}
```

新成员应在同一表声明正向词义、完整写法和许可域，附真谓词/动作名/compound反例及版本
冻结；不要批量复制WordNet的noun存在性，更不能全局按词删除。没有运行时WordNet/NLP
依赖或新动作allowlist。未登记名词保守保留旧路径，hold stretch仍有动作语义核心。

工具NP退出而`to nail down...`目的词未选为Event时，复用同一个
role_bound_unselected_purpose_scope隔离范围，不把down/方式/身体猜给前一事件；不强制
生成nail或通用模板。已选的tap/wipe等仍保留。一般未知目的词/NP协调和主体不承诺完整。

## 兼容、迁移与限制

flat13、Event/traced API、编辑policy/renderer/传播均不变；legacy/macro固定输出不变。
SOURCE-TEXT-EXPORT-01.v1继续独立opt-in，raw/local同视图规则仍按§41。跨版本Event数量/
窗口会变，旧event_ref和ordinal不可复用，不要按verb/local_text模糊套用。

固定1218变化9源行（7独立文本），全部局部人工记录。9个伪核心退出，lean v2 Event
3199→3190。2条climb的slowly归属纠正后，旧失败的slowly→quickly请求按原policy成功；
directed manner133/42→44、speed57/23→25。另2条slowly→rapidly仍拒绝。不是新的编辑
权限，也不能声称所有旧请求身份/结果不变：4个manner工作项绑定迁移，2个speed镜像。
验收以同一原caption token/字符证据和显式复核清单核对，所有旧成功文本/patch保持。

37局部条件过，不是全文gold或总体准确率；NU:D05原hold-brush目标恢复，既有EF12→11，
旧gold未改。完整验收以STATUS及COMPLETE为准。原caption/local侧别、LR582/前后2172/E15941
保持；原库14hash不动，未部署正式下游或重导。

仍未解决：throws something twice from seated的普通指代/actor归属；纯场景box、未知动作名
burpee、协调drums、into place/roofing等局部残留、一般主体/断言/指代/窗口。不能把noun
receipt当actor姿态许可，或为提高覆盖跳过未知词。回退9496fb4或posture-use-01-v1；人工/
gold/失败Run/曝光不回滚。下一优先有界论元及次数范围，再扩正向动作名知识。
