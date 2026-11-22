# EXPRESSION-SCOPE-01.v1：修饰范围与名词短语边界

2026-10-25，父c30eaa3，运行父3da5c6a，tag expression-scope-01-v1。
完成凭据是本版acceptance与final_gate的COMPLETE。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def parse(text):
    return parse_motion_text_events_traced(text, **options)

text = "A person performs a slow controlled pirouette then waves with her left hand."
ctx = parse(text)
assert all(g.event["verb"] != "control" for g in ctx.grounded_events)
wave = next(g for g in ctx.grounded_events if g.event["verb"] == "wave")
assert wave.event["slots"]["body_parts"] == ["left_hand"]
assert "manner" not in wave.event["slots"]
edit = rewrite_slot(ctx, wave.event_ref, "/slots/body_parts/0", "right_hand", policy="compact_side_v1")
assert edit.status == "success" and edit.rewritten_caption == text.replace("left", "right")
assert len(edit.replacements) == 1
assert parse("A person performs a breaststroke kick underwater.").grounded_events[0].event["verb"] == "kick"
assert parse("A person holds a headstand outdoors.").grounded_events[0].event["verb"] == "headstand_still"
assert all(g.event["verb"] != "box" for g in parse("A person holds a blue box.").grounded_events)
assert any(g.event["verb"] == "wave" for g in parse("A person performs a quick waving motion.").grounded_events)
assert any(g.event["verb"] == "control" for g in parse("A person controls a puppet.").grounded_events)
```

本版把语法范围与语义权限分清。明确限定词、已有形容/分词前缀、有界名词组成和
闭合边界可以保护controlled、focused等修饰词，即使具体名称尚未知；不能据此
输出control/focus动作。这个证据只保护形容位置，不把已有dance/waving等名词
动作成分强行当成修饰，不自动新建pirouette核心，也不强补空泛perform。

原动作名/别名、名词头、实体复合宾语与后续语义认证继续优先。原复合宾语reader
可复用形容范围，但单个controlled stretch不能只凭这段语法就被认证为普通对象。
语法范围按原blocked阻止slow等流向后续wave；新的内部receipt不是公开业务槽，
Event、13业务slot、provenance、event_ref及rewrite接口没有新增字段或policy。

underwater、underground、indoors、outdoors、overhead按处所状语提供NP后边界证据。
要求其后闭合或合法连接；未知实体名词尾不放行。状语保持在trigger/name之外，
保留于raw_local_text，不加入manner或运动direction。前置overhead squats不会
因为词表成员而被认成后置边界；indoor/outdoor也未混入本类。

范围判断沿用有界规则和原内部逗号限制，不宣称完整英语NP识别。肯定的具体
动作身份、主体事实性、身体归属和编辑权限仍各自需要原正证据。未知具体名称
或不能可靠成Event的片段，消费方应保留原caption；不能把“未提取”当“没有动作”。
本次kick可保留，不等于breaststroke具体类型已提取；pirouette身份仍未认证。

63个局部目标通过，4个本批目标与旧F2六/姿态四合计14条待办，开发回放输出
不变，原目标仍未认证。本批70人工判断/5批已入库，库3722原始/2953规范文本。
初版实体/gerund回归、首次完整验收失败、元数据拒绝与rolling ball反例均保存。
固定池现代五布局各2条文本变化：controlled伪control退休且roll保留原文前缀；
quick waving motion前缀归回wave，旧三个布局把slow从伪control归给roll、quick从raise归给wave。

原文窗口与语义触发范围分开：仅在NP名词区有唯一已保留核心、载体不另作核心
时，在语义绑定完成后补raw local前缀，不变更trigger span或核心准入。roll保留
performs a slow, controlled roll；wave保留performs a quick waving motion...，
raise窗口收至raises their right arm。v2两个布局不新填slow/quick，各布局都不因此授予perform语义。
一条旧成功event_local编辑现在返回raises their left arm，旧窗口尾部的下一动作
前缀被移除；原right→left绝对位置22:27、核心、其他槽及可重建整句完全相同。
此迁移有单独人工记录和严格检查器，未放松caption模式原拒绝或其他编辑检查。

旧编辑沿原policy/capability使用。3个新程序探测含2个字面left→right成功和1个
新次数来源拒绝；它们不等于独立人工反事实质量证明，也未定义最终HVP。新语法
来源不授权编辑未知名称或新造slot。默认旧workflow、旧方向/侧别/方式补丁由
验收保护；升级必须重建context/ref/plan/export/cache和局部坐标，不能跨版复用。

建议使用以上完整caption与slot_lean_v2选项；原文用caption/raw_local_text，源
文本导出沿§41。原部署库及正式下游输出没有自动更新。动作名称、词形及姿态
资源与父版相同，本版没有扩身体prior、编辑、继承传播或公开谓词图。

后续按Cycle03处理维护框架/分词状态、动作名词与活动短语家族及词形知识。
lunge stretch、with身体状态、对象attached、firing→fir和右转遗漏仍需后续工作。
回退c30eaa3可保留原运行版与本次之前验证工具；人工/曝光/失败历史应继续保留。
预留累计28曝光，剩186+186，旧库存7，本批没有再释放预留。

开发合同、复核和状态见EXPRESSION_SCOPE_CONTRACT/REVIEW/STATUS；最小运行包随
本handoff、使用指南及版本清单。不要以局部63通过宣称动作概念主线已经完成。
