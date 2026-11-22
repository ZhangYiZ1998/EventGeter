# 第二轮候选接入与迁移：ROUND2-JOINT-01.v1

2026-10-16，供Judge侧/模型侧**独立复测**，不替换正式冻结6717271，也未部署原库。
候选标签round2-joint-01-v1；上一候选b7c92c6/local-body-source-01-v1。结果/限制详
[ROUND2_JOINT_STATUS](ROUND2_JOINT_STATUS.md)，具体API详[USAGE_zh](../USAGE_zh.md)。

## 先验完整性和导入检查

将此工作副本复制到独立目录，或按根CANDIDATE_VERSION.json列出的相对文件复制，并保留
`modified_tree/datasets/newproj -> ../common/event_processing`。最小依赖为data模块、三份
顶层config、package init及data_utils/common的part_assign/init；不能只复制motion_event_parser.py。
清单同时带USAGE、此文档、验证器/文本exporter与版本信息。不含训练数据或动作数组；完整
开发测试另需仓库的测试/人工证据及PyTorch，最小文本解析/受控编辑检查可纯标准库运行。

```bash
python tools/verify_candidate.py --root /absolute/path/to/copied_parser
# 固定验收是Python3.10.13/no-NLTK。可在相同Python下检验不依赖site-packages：
python -S tools/verify_candidate.py --root /absolute/path/to/copied_parser
```

程序只读：校验清单全部SHA、parser实际导入位置、完整runtime（含config/共享先验/环境），
以及普通/traced一致、局部侧别、整句拒绝和原词方式编辑。manifest或环境不符应停，不绕过。
检查通过不代表任意文本语义正确。先新进程验证，升级后重启worker/Notebook。

## 推荐输入输出

```python
from newproj.data.motion_event_parser import parse_motion_text_events, iter_text_lines
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

OPTIONS = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced(
    "A person waves slowly using their right hand.", source_id="demo:v1", **OPTIONS)
g = ctx.grounded_events[0]
entry = g.slot_provenance["/slots/body_parts/0"]
assert entry["capability"] == "blocked"  # 旧caption来源预判；勿据此过滤所有local请求。
assert entry["scope_capabilities"]["event_local"]["capability"] == "candidate"
r = rewrite_slot(ctx, g.event_ref, "/slots/body_parts/0", "left_hand",
                 policy="compact_side_v2", scope="event_local")
assert r.status == "success"
assert r.rewritten_local_text == "waves slowly using their left hand"
assert r.rewritten_caption is None and r.updated_context is None
```

仍13类稀疏槽：body_parts、direction、path_relation、manner、source_state、result_state、
manner_state、target、target_relation、target_role、repeat_count、repeat_text、terrain。
side/effector/style不再作为v2重复槽；身体侧别在body_parts，style合并manner。parts_hint是
兼容路由而非完整身体真值，不能据缺失/先验推断另一只手不动。姿态六族可经config扩展，
新增定义须带对照并重建版本/指纹，不热改全局注册。静态core与动作名core需消费端确认词表。

local_text是规范化token视图，可能有旧词形残留；原词编辑用traced context里的caption/
raw_local_text及evidence。字符区间是Unicode code point的[start,end)，不是字节；local token
区间为含端点索引。传完整原句/context，不用local_text重建伪context，不在源数据原地替换。

## 编辑权限

| 范围 | 入口 | 边界 |
|---|---|---|
| v2根身体同部位侧别 | compact_side_v1/v2 + event_local | using/its/粒子/balance-on有界来源；只left↔right，一个token |
| 已有状态身体/解剖target侧别 | compact_side_v2 | 仅旧认证来源；第4批新来源不经这些入口顺带开放 |
| 原词方式 | manner_literal_v1，caption scope | 静态11条有向边＋义项/核心/程度守护；不能同族或WordNet自动互换 |
| 方向 | v2可提取但未迁移通用renderer | 旧legacy语义策略仅有界forward↔backward，不能当v2全部方向可编辑 |
| 继承/派生/传播/任意部位 | 关闭 | 不造span，不自由LLM重写、不跨事件调换肢体动作 |

candidate只是来源预检；检查status/reason_code后才取产物。局部产物不是可串联context，
也不保证塞回原全文仍一致；balance左脚与另一事件kick右脚的例子尤其不能当全文认证。
其他未改字符不变不等于语义反事实/文本—动作负例正确；仍需你们独立Human Validation。

## 迁移、缓存、正式版本隔离

- 新输出另命名版本/profile/mode/backend/源SHA并保存完整runtime。不要覆盖正式6717271导出或训练数据。
- event_ref随版本/options/文本变，不保证跨版本稳定；用原source ID/原文SHA＋实际trigger/span/core
  做唯一对齐，歧义或核心退役则排除，不能只按verb/local_text或旧序号强配。
- 模式可显式改为separate_event（generic body motion独立事件），会改变事件数/槽；不要同缓存混用。
- iter_text_lines和exporter已验证传递profile/mode；export使用新路径、force=False。旧supplied标签在
  use_caption_nlp=True时不会强制覆盖新分析。export只存普通Event，编辑另建traced context。
- longtext_event_normalizer.parse_and_normalize仍调用旧默认；motion_event_cache的建造/筛选还使用
  动作标注allow-list。它们不会自动切v2，即使_event_signature已有profile/mode参数；本轮未迁移。
- 用旧core训练词表（如stand/kneel、不含*_still/动作名）需独立映射审核；不能偷偷压回旧标签后
  声称使用了新结构。不要自行改Judge或模型的训练目标/评价指标。

## 已知缺口：下游应筛选，不当真值直灌

未见5句20项局部检查为18满足，发现cups/stack场景名词伪核心；复杂工具NP、普通take对象、
描述动作名fallback、复杂body-PP源姿态仍有问题。旧6个expectedFailure及5个联合诊断目标未消除。
bare stand/kneel的所有静动并未全面二分；全演员/指代/否定/时间推理不完整。in front of/身体
配置等已有保护不等于所有direction无误。337 located来源未全量复测，239继承未开放。

可用于版本隔离的提取/筛选伪标注与受控负例候选；未经审查不应充当高置信全文gold或动作真值。
两端正式切换、原库部署或新的问题族优化需要独立安排；本轮五批范围至此收口。
