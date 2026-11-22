# COLLECTION-NP-01.v1：下游交接
2026-10-23，父6d9c4e6，tag collection-np-01-v1。只工作候选；不部署原库/正式6717271、
不重导训练数据或改模型目标/指标。原库仍SLOT-EDIT-02.v1。默认legacy/macro输出保持。

## 接口与实际例子

原接口、flat13和所有编辑policy保持；显式role/lean配置启用新名词框架能力。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "The girl performs a series of ballet steps.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["step"]
assert ctx.grounded_events[0].raw_local_text == "performs a series of ballet steps"
assert "ballet" in ctx.grounded_events[0].event["local_text"].split()

ctx = parse_motion_text_events_traced(
    "A person repeats a sequence of expressive right hand waves.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["wave"]
assert ctx.grounded_events[0].event["slots"]["body_parts"] == ["right_hand"]

ctx = parse_motion_text_events_traced(
    "A person describes a series of kicks.", **options)
assert not ctx.grounded_events
```

ballet保留在local_text/raw_local_text中，不新建ballet_step核心或新style字段。原核心
仍step；right hand走已有身体writer，不让集合of被误当身体前缀。同一集合语法仍服从
提及/执行判断。local_text继续规范化（steps可能写step），自然语言用raw视图/原caption，
原文导出SOURCE-TEXT-EXPORT-01.v1与正负同视图规则继续按USAGE §41。

## 机制、范围与迁移

既有action_nominal_frames支持“限定词＋单数series/set/sequence＋of＋已有动作名”
这一有界前缀，再走既有carrier/name兼容、语义head、有限修饰、闭合/用途/身体归属。
扫描总上限不扩大；collection_content_start只是语法位置，不独自证明动作/作用域。
COLLECTION_HEAD_FORMS与旧属性检测共享，content_start仅内部receipt坐标：防body
回扫进of，描述逗号只在正文修饰间许可。不是新Event字段/附属谓词/公开图。

ballet原例还受girl主体漏认阻挡。现在nominal_realization复用原body_grounding已有
9个actor noun知识，与原parser主体词并用；仅共享已有词类，不新增人物列表或全局修改
legacy PEOPLE_WORDS。body_grounding原9词regex顺序/行为原样，技术测试验证；没有通用
actor图/指代/断言证明。dog、机器或任意限定名词不因此获得人体主体许可。

外层多组数量/嵌套集合不支持，不计算two sets of three为6，不扩repeat_count策略。
未知动作名/未许可carrier、未知更高compound、header标点、head旁逗号、空间set-of-steps、
引语与未闭合并列topic保守弃权；弃权不证明旧残留正确。旧seated rows属性路径保留，
不因本批集合语法就自动注册row/alias/burpee或完整语义类型。描述性hip-hop、系列其他
复杂动作、对象/数量层级等仍有缺口，不是通用集合/英语解析。

原编辑policy/renderer/传播/依赖不变。提取不自动授予修改；新正文边界也不宣称每个
限定词都能改。升级重建context/ref/plan/export/cache，别跨版本套用ordinal/ref。实际
Event数/窗口可变，下游正式升级/重导另行进行，不覆盖冻结数据。

## 验证与证据

25首目标基线16过，初实现24过（girl仍阻断）；第二轮4加主体类别对照并共享已有知识，
candidate2为29/29；4条固定变化逐条局部复核后candidate3最终33/33。另2技术及三profile
检查含在专项36内。人工+33/3batch，3031原始/2368规范化文本，含重复/局部/构造非全
独立gold；无新留出，释放85不变。

完整测试2268运行/2257过/11既有EF：Parser1983、foundation60、tools225，专项36已含。
固定1218五现代布局各4行变化，lean v2 3189→3187。tap dance steps以step为head，
旧tap/dance两个内部核心退休；ballet、deep及hand-gesture限定窗口恢复，gesture新增
无侧别hand类型，未推断另一手静止或双手状态。对应其他move/maintain_pose/extend
Event逐项保护。legacy/macro与原评分保持。完整测试和旧编辑回放以acceptance_v1、
final_gate_v1 COMPLETE/summary为准；87父源＋1专项共88冻结源，37bundle继承导出组件，
8布局/固定raw对traced、隔离-S/篡改拒/3doc例和原14hash为门禁。

证据artifacts/collection_np_20261023_：baseline1/candidate1（P01未过）/countercheck1/
candidate2/candidate3（最终）；其余回放/parent_comparison/source_freeze/acceptance/
delivery/final_gate均v1。原gold/失败Run/曝光不改，代码回退6d9c4e6/action-use-01-v1，
人工和证据不回滚。下一正向命名动作/别名/carrier知识整理，先复用唯一语义入口并验证
提及/工具/数量反例，不为修burpee复制新白名单；不自行制定最终Human Validation。
