# 接入增量：DIRECTION-LR-02.v1

2026-10-18，父258b332，候选tag direction-lr-02-v1。原库、正式6717271与Judge冻结数据不动。
本版保留上一版左右方向事务，增加已有独立manner来源的共同走廊；无新policy或业务slot。
完整权限/限制看[USAGE](../USAGE_zh.md#32-已归属方式与方向认证)，统计/遗留看[STATUS](DIRECTION_MODIFIER_STATUS.md)。

复制整个候选或CANDIDATE_VERSION.json列出的37文件，保留datasets/newproj软链接；同Python
新进程运行python tools/verify_candidate.py（可-S），检查SHA、实际导入、runtime及正反例。
新增检查carefully/again和同核心前项拒绝。不能只换parser单文件；重启worker，重建context/
ref/export/cache命名空间。event_ref仍不承诺跨版本稳定，旧plan也必须重建。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.semantic_rewrite import plan_semantic_edit, execute_semantic_edit
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2")
ctx = parse_motion_text_events_traced("A person steps quickly to the left.", **options)
g = ctx.grounded_events[0]
policy = "semantic_direction_lr_v1"  # policy名不变；版本/指纹必须配套。
plan = plan_semantic_edit(ctx, g.event_ref, "/slots/direction", "right", policy=policy)
assert plan.status == "ready"
assert plan.transaction["attachment_receipt"]["neutral_modifier_sources"]
r = execute_semantic_edit(ctx, plan)
assert r.status == "success"
assert r.rewritten_caption == "A person steps quickly to the right."
assert r.updated_event.event["slots"]["manner"] == ["quickly"]
assert len(r.replacements) == 1
# 有已出现的同核心前项时不擅自解释again或传播改写。
repeat = parse_motion_text_events_traced("A person turns left then turns left again.", **options)
blocked = rewrite_slot(repeat, repeat.grounded_events[-1].event_ref,
                       "/slots/direction", "right", policy=policy)
assert blocked.reason_code == "unmodeled_repeat_dependency"
assert blocked.rewritten_caption is None
```

仍只完整句子、根direction字面left↔right、实际whole位移/转向；大小写/其他字符/所有事件/
槽/parts/关系/身体与来源归属保持。默认strict_fields、legacy前后、局部侧别和方式编辑保持。
来源预判capability/semantic_contract attachment可能仍blocked/unverified，不等于LR新policy
授权；预检用plan.ready，消费新全文只看执行success。保存原句、版本/选项、plan/result、
patches/event_map。权限和预期先冻结，执行再认证，不从失败日志取候选全文。

程序成功281/582，原274保持；只新增7个实际独立方式通路成功，不宣称其余都不能语义改写。
长/重复主体、逗号谓词、to-his提取、未知路径等仍有覆盖损失。extent（slightly/fully等）、
头/肢体、位置/目标/视线、多方向/省略、未知来源/重复前项仍拒绝；无up/down/旋转词/back/
任意部位替换/自由重写/传播。全局回返路径和动作判据需下游独立验证，再创建新版输出。
again保护仅检查选中重复动作的更早同核心，不保证修改前项后所有后文回指仍成立。
含跨事件回指的文本即使success也不能自动采纳，需保守排除或独立验证；不据本批接口
假定已有完整重复关系图。当前清单/交付验收为delivery_v2/final_gate_v2，旧v1证据保留。

1544测试运行/1538通过/6既有expectedFailure；新40＋旧38方向控制通过。冻结后5新L1仅15
局部条件13满足，plant漏提/rock场景伪core确认父版同样存在，未事后调候选。不是全文gold，
也不证明新的LR许可泛化；详STATUS。需要回退用258b332的独立副本，人工/曝光历史保留。
