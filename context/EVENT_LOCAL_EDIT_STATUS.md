# EVENT-LOCAL-EDIT-01.v1：事件局部侧别事务

2026-10-14，剩余三阶段的第1阶段。父版03ac807 / POSTURE-FRAME-01.v1。
契约见REMAINING_THREE_STAGES_CONTRACT.md；只工作副本，不部署。默认scope=caption原流程保持。

## 接口与保护范围

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
ctx = parse_motion_text_events_traced(
    "A person holds their left arm up while waving their right hand.",
    open_vocab=True, use_caption_nlp=True, event_profile="slot_lean_v2")
g = ctx.grounded_events[0]
r = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "right_arm",
                 policy="compact_side_v2", scope="event_local")
assert r.status == "success"
assert r.rewritten_local_text == "holds their right arm up"
assert r.local_event["slots"]["body_parts"] == ["right_arm"]
assert r.local_event["slots"]["manner_state"][0]["body_parts"] == ["right_arm"]
assert r.local_event["slots"]["manner_state"][0]["value"] == "up"
assert r.rewritten_caption is None and r.updated_context is None
```

沿用compact_side_v1/v2和slot_lean_v1/v2，scope与属性policy分离，不新增侧别策略。
输入始终是完整、已认证的原context；局部文本不能先脱离上下文重解析来获取授权。
同一实际身体head、同一part/side原文、同一侧别属性，可同步root与manner_state叶及
认证父投影；不同head/target角色/共享both不因此放行。冻结选中事件其他槽、核心、
窗口、实际身体绑定/路由和token，然后内部重解析校验，不依靠修改后才构造预期。

不再由其他独立事件的未知身体/对侧提及/继承依赖否决选中局部；但选中事件自身的
碰撞、协调歧义、否定/条件/引用、非字面/不可靠谓词/新增未授权执行来源仍拒绝。
左右替换不会交换另一只手的状态，也不推断未提到肢体静止。其他事件根本不作为新的
已认证结果返回；其一致性、动作窗口是否独立、是否构成motion负例仍由下游验证。

成功返回LocalRewriteResult，序列化schema=`motion.local_slot_rewrite.v1`：

- original_local_text / rewritten_local_text：raw原文窗口，仅一个left/right token变化。
- local_event：更新的普通Event字典，不含可链式使用的GroundedEvent/context引用；其
  token索引仍对应内部完整caption坐标，不是独立重新解析局部字符串后的索引。
- replacements：原caption字符半开span、local_span、旧/新词、实际head与来源记录。
- validation_scope / log：只认证选中事件与冻结的侧别投影闭包，不认证全文。

无rewritten_caption/updated_context产物；对象对应属性恒为None。失败无新文本/local_event，
不在log.proposed_text中泄漏可消费全文。local结果不是新context，直接拿去连续编辑会拒绝。
既有rewrite_slot_text(scope="local")仍是“整句事务的局部视图”，没有变成event_local。

## 验证与记录

前缀`artifacts/event_local_20261014_`：baseline_v1记录API尚未存在，不当语义错误率。
首controls_v1中否定句无Event/拒绝log默认值的测试适配问题保留；新scope未降级为
caption fallback。countercheck_v1为23/24，Unicode内部引用误放行被真实反例否决；
复用既有quote守护修正，保留整句装饰引号约定。最终audit_v3为24/24。

固定1218已见文本普通Event保持。1163个局部请求155程序成功，原caption策略59成功；
新增96来自80跨事件未知、10对侧、3继承依赖、1同head共享侧别、1跨肢体耦合、1重提
核心守护。其他953无来源/8依赖/47未确认仍拒绝。不是语义准确率或有效负例产量。
按原caption失败原因分层复核9请求/7文本（3HML请求、6RoMo请求），不是96条全量人工认证。

acceptance_v1/source_freeze_v1：1159运行、1154通过、5既有expectedFailure；24局部控制
加6机械测试，原全部测试保持。七布局各1218提取零变化，原两profile各1163 caption侧别
行为/实际patch、57速度/23成功、5941 E1与原部署14SHA保持。原库仍SLOT-EDIT-02.v1。
源仅slot_rewrite.py与compact_rewrite.py变；新接口独立启用，不切默认。

人工库+33/3批（24构造+9真实输出后局部），1526判断/1260规范化独立文本；无新留出/
全文gold/动作真值。本批有界收敛，按用户顺序继续第2阶段manner准入与有向替换。
