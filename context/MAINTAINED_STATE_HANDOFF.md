# 接入增量：MAINTAINED-STATE-01.v1

2026-10-19，父46898c1，tag maintained-state-01-v1。只工作候选，原库与正式6717271不部署。
同一Parser/API、扁平Event、13稀疏业务槽，无附属谓词图。完整接口见USAGE，本页是增量。

复制CANDIDATE_VERSION.json全部配套文件，保留datasets/newproj软链接；新进程运行
python tools/verify_candidate.py（支持-S），检查所有SHA/runtime/实际导入/API。不要只换
motion_event_parser.py，本批实际修改caption_frames/extraction_roles/compact_slots三个模块。
重启worker，重建context/ref/plan/export/cache；不跨版套用旧ref/序号/local_text/plan，按
原句＋实际trigger anchor/core＋版本与选项对齐，原文与正式训练/实验导出不覆盖。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person keeps their left hand planted.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["maintain_pose"]
g = ctx.grounded_events[0]
assert g.event["slots"]["manner_state"] == [{"value": "planted", "body_parts": ["left_hand"]}]
path = "/slots/manner_state/0/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    r = rewrite_slot(ctx, g.event_ref, path, "right_hand", policy="compact_side_v2", scope=scope)
    assert r.status != "success"
real = parse_motion_text_events_traced("A person planted their left foot on the floor.", **options)
assert any(g.event["verb"] == "plant" for g in real.grounded_events)
```

维护族共享论元类型知识，不能提供身体身份：keep/hold/maintain可带直接身体补语，remain/
stay不由本批猜直接宾语。新认证还需已实现维护＋完整单head身体NP＋闭合分词（可有限
together/apart及一个已认证空间参考NP）。只退出这一个补语候选，真plant/动态-ing保留。
既有状态归一不改，未知value保留planted/flexed等原词；keep/maintain→maintain_pose，hold
核心保持hold，不擅自全批改名。新来源rule_id为role_bound_maintenance_state_component，
默认与两scope都blocked，不给后续代词新增身体继承。旧已认证编辑来源仍按原policy检查。

对生成侧：maintain_pose＋manner_state[value,body_parts]可强调对应身体配置持续保持；
不等同所有关节不动，不推断另一只手静止，不把身体状态方向放进整人direction。已有
parallel只是原时间关系输出，不是本批新建的时间证明。对Judge侧：未知分词value不是
动作词根；不得把planted再当plant动作计数。提取/检查是程序结果，不是动作真值。

未知compound/目的尾、共享多head、任意不规则或-ing状态、一般主体/否定/引语范围仍
不完整；旧fallback不全修。keeps squat、hold brush、burpee命名问题仍单列。没有新状态
编辑许可，也不支持LLM自动兜底。原独立planted失败仅在已见开发重放修复，不重算盲验。
48局部控制和两轮反例见[结果/限制](MAINTAINED_STATE_STATUS.md)，旧gold/失败/人工不可回写。
