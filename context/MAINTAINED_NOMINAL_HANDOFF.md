# 接入增量：MAINTAINED-NOMINAL-01.v1

2026-10-19，父cf468f4，tag maintained-nominal-01-v1。只工作候选，原库及两端正式6717271未更新。
仍同一Parser/API、扁平Event、13稀疏业务槽；完整接口看USAGE/USAGE_zh，本页是增量。

复制CANDIDATE_VERSION.json全部37配套文件，保留datasets/newproj软链接；新进程运行
python tools/verify_candidate.py（可-S），核SHA/runtime/实际导入/API。不能只换parser：本批
运行改动为action_concepts/extraction_roles/compact_slots及posture_concepts_v1.json。
重启worker，重建context/ref/plan/export/cache，不跨版套旧ref/序号/local_text/plan；以
原句＋实际trigger anchor/core＋版本选项对齐，原文和正式训练/实验导出不覆盖。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
held = parse_motion_text_events_traced("A person keeps a squat.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["squat_still"]
assert held.grounded_events[0].event["slots"] == {}
named = parse_motion_text_events_traced("A person holds a kneeling posture.", **options)
assert [g.event["verb"] for g in named.grounded_events] == ["kneel_still"]
dynamic = parse_motion_text_events_traced("A person performs a squat.", **options)
assert [g.event["verb"] for g in dynamic.grounded_events] == ["squat"]
safe = parse_motion_text_events_traced("A person holds a standing pose with their left hand up.", **options)
g = safe.grounded_events[0]; path = "/slots/manner_state/0/body_parts/0"
assert g.slot_provenance[path]["capability"] == "blocked"
for scope in ("caption", "event_local"):
    assert rewrite_slot(safe, g.event_ref, path, "right_hand", policy="compact_side_v2", scope=scope).status != "success"
```

六姿态族显式pose/position/posture/stance头共用NP识别；原介词框架的闭合/actor/归属条件
不被共同head帮助函数替代。维护名词需已实现keep/hold/maintain＋直接完整NP，归static_core，
不拆出hold/keep核心或同义状态副本。其他情况仍可为动态/进入核心，不把-ing统归静态。

registry可选nominal_forms声明裸姿态名词，初仅squat/crouch；缺省为空，不从所有动词
词根猜名词，防a stand/a lie。旧三字段合法，新字段非法/重复/跨族冲突拒绝。扩展定义
须配正反例、重冻版本/runtime，不是热更新；MN:B08只测试附加lunge定义，不是生产增词。

生成侧可用*_still核心强调维持姿态，程度等仍在local_text，不必再制造同义state slot。
它不证明所有关节静止，不从parts_hint推显式身体身份；身体配置如左手up仍可以独立存在。
Judge侧区分squat_still与squat/squat_down，不再把保持姿态当再次动作；旧标签须重建导出。
new body证据role_bound_maintenance_nominal_component不提供新编辑/代词继承权限，旧基础
编辑保持原policy检查；精确编辑用traced原文，不能按规范化local_text搜索替换。

裸holds a brush未解决，holds a stretch受保护；未知compound/数量/主体/断言不猜，burpee
等命名覆盖也未扩展。旧NU:C05 require=squat及其EF保留，另记squat_still概念修订，不声称
旧字面gold恢复。46局部条件（45生产＋1附加配置）和两轮反例过，无新盲验/总体准确率。
详[结果/限制](MAINTAINED_NOMINAL_STATUS.md)，部署须另行授权。
