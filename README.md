# EventGeter：动作文本语义解析器

将英文动作描述解析为扁平Event序列，提取动作概念、局部文本、身体部位、方向、方式、目标、次数和姿态状态；按需启用原文来源定位与受控文本编辑。

**仓库整理版2026.11.22；运行语义版本PURPOSE-ARGUMENT-01.v1。**
源码取自已验收提交`30f1350b28fad7c51dec0e5b700cfaec0b8f2750`，未增加解析规则。
完整姿态候选`23f92abb`只归档为补丁，没有启用。

## 安装和启动

Python≥3.10；核心使用标准库，无需LLM、NLTK、动作数组或权重。历史LFS语料不是运行依赖。

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone git@github.com:ZhangYiZ1998/EventGeter.git
cd EventGeter
python -m pip install .
python examples/basic_usage.py
```

不安装时沿用原布局：

```bash
export PYTHONPATH="$PWD/modified_tree/datasets:$PWD/modified_tree/common/data_utils${PYTHONPATH:+:$PYTHONPATH}"
python examples/basic_usage.py
```

## 解析入口

```python
from newproj.data.motion_event_parser import parse_motion_text_events

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
record, events = parse_motion_text_events(
    "A person waves slowly using their right hand.", **options)
rows = [event.to_dict() for event in events]
```

接受caption或HumanML3D原始记录；RoMo输入L1文本。新接入显式选择`slot_lean_v2`；旧调用默认仍为`legacy_v1`。
Event包含verb、触发位置、local_text、token范围、relation_to_prev、parts_hint与slots。
token索引零基且包含两端；local_text可能归一化，原词编辑应使用traced接口。

新profile保留13类稀疏业务槽：

| 类别 | 槽 |
|---|---|
| 动作修饰 | body_parts、direction、path_relation、manner |
| 目标/环境 | target、target_relation、target_role、terrain |
| 重复 | repeat_count、repeat_text |
| 状态 | source_state、result_state、manner_state |

manner合并旧style；身体侧别放入如right_hand的部位值，避免另设重复side/effector业务槽。
明确进入动作与保持姿态分别处理，如stand_up和stand_still；状态保留所属部位、姿态和修饰。
经过登记与上下文认证的动作名、别名和轻动词搭配也可以成为核心，不限于动词词性。

## 来源与受控编辑

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot

ctx = parse_motion_text_events_traced(
    "A person waves slowly using their right hand.", **options)
event = ctx.grounded_events[0]
result = rewrite_slot(ctx, event.event_ref, "/slots/manner/0", "quickly",
                      policy="manner_literal_v1")
assert result.status == "success"
print(result.rewritten_caption)
# A person waves quickly using their right hand.
```

provenance包含规范值、原文片段、字符范围、归属、依赖及能力信号；Unicode字符范围左闭右开。
capability=candidate不是编辑许可。编辑需通过来源、依赖及重解析检查，失败返回明确原因。

| 编辑内容 | 支持边界 |
|---|---|
| 身体侧别 | compact_side_v1/v2；整句受严格限制，scope="event_local"只认证局部结果 |
| 方式 | manner_literal_v1；只支持已登记的有向边及正确义项 |
| 整体左右方向 | slot_lean_v2 + semantic_direction_lr_v1；不包括普通位置或身体侧别 |
| 前后方向 | legacy_v1 + semantic_atomic_v1的有界支持，不直接迁移到新profile |
| 次数 | 旧strict_fields_v1接口的有界支持，不是所有profile均可编辑 |

继承传播、任意部位互换和状态替换未普遍开放；新动作名不会自动获得编辑权限。
详细矩阵、来源字段、失败原因及示例见[中文说明](USAGE_zh.md)和[English guide](USAGE.md)。

## 导出和知识配置

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir /path/to/texts --output /path/to/new_export/events.jsonl \
  --event-profile slot_lean_v2 --include-source-text
```

导出使用新路径；换版后重启worker并重建缓存/ref，不覆盖冻结训练或评价产物。
配置目录为modified_tree/common/event_processing/configs：

| 文件 | 用途 |
|---|---|
| action_names_v1.json | 动作名、别名、载体、活动及维护型姿态 |
| posture_concepts_v1.json | 姿态族及动静区分 |
| lexical_forms_v1.json | 确定性词形与概念 |
| manner_edit_edges_v1.json | 方式词有向编辑边 |

新增知识需同时检查实体、提及、否定与真实后续动作等反例。本次只整理已有成果，持续优化已暂停。

## 检查和版本

```bash
python tools/run_portable_tests.py
python tools/verify_candidate.py
python examples/basic_usage.py
```

portable测试不需要本地语料；verify_candidate检查小型运行包及API正反例，不扫描数据集。
本次实际结果见[整理检查](releases/parser-20261122/packaging_checks.json)。
历史开发验收为3790项（3778通过、12项已知expected failure），不是本次重新执行的数量或语义准确率。
完整开发测试需要原本地实验资产，portable测试不替代整套验收。
版本和回滚见[CHANGELOG](CHANGELOG.md)、[发布范围](docs/RELEASE_SCOPE.md)、[维护交接](SEMANTIC_PARSER_HANDOFF.md)。

## 边界和历史文件

已验收后端为local_heuristics；不要通过安装可选NLTK改变生产解析环境。
parts_hint是粗粒度文本语义提示；未提及部位不等于静止，重解析一致不证明自然语言语义必然正确。
复杂指代、隐含论元、活动粒度和空间/状态归属仍有限。
旧artifacts、训练脚本、quality工具及[历史README](README.history.md)保留原版本含义。
本次不新增整库caption、人工标注正文、未释放留出样本、动作或模型权重。
论文冻结版6717271留出评估不代表本次运行版本的表现。许可证沿用[MIT](LICENSE)。
