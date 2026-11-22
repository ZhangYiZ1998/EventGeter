# Semantic Event Parser handoff

最后核对：2026-10-01

仓库：`https://github.com/ZhangYiZ1998/EventGeter.git`

当前解析器基线提交：`aeebc12`（`Handle catenative motion event semantics`）

本文是换机器、换会话或换 agent 后继续维护语义解析器的紧凑交接。它只讨论文本语义解析器及其训练标签，不讨论 Judge、动作序列分割、生成模型或姿态数据。

## 1. 目标与不可改变的边界

输入是一条英文动作描述，或一条 HumanML3D `caption#lemma/POS...#from#to` 文本记录。输出是按文本触发位置排列的事件列表，包括：

- 开放词表核心动词；
- event-local text 与 token span；
- `then/seq/before/after/parallel` 等关系；
- 重复次数；
- body-part、side、direction、manner、target 等 slots；
- 附属于核心事件的 modifier/complement action；
- 粗粒度 `parts_hint`。

以下是稳定约束：

1. 解析必须是纯文本、确定性规则流程，不调用 LLM。
2. 不读取动作数组、关节、姿态、帧边界或 motion-derived overlap。
3. 不推测事件持续时间。导出中的 `duration` 必须保留为 `null`，等待后续动作分割阶段填充，并由后续 manifest 定义单位。
4. HumanML3D 自带 lemma/POS 经常错误，只能作为可选参考；推荐重新解析 caption。
5. 本地 POS/NLTK 同样只是证据，不是真值。默认输出必须不因“机器恰好安装了 NLTK”而改变。
6. 动词是开放词表，不受历史 74 个生成动词限制。`verb2parts` 是 fallback 和部位先验，不是可识别动词全集。
7. `parts_hint` 是文本语义提示，不表示实际运动了哪些关节。

推荐入口：

```python
from newproj.data.motion_event_parser import parse_motion_text_events

record, events = parse_motion_text_events(
    caption_or_humanml_record,
    open_vocab=True,
    use_caption_nlp=True,
)
```

运行时保留原 import 布局：

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils python ...
```

`modified_tree/datasets/newproj` 应是指向 `../common/event_processing` 的相对软链接。

## 2. 当前权威文件

| 路径 | 作用 |
|---|---|
| `modified_tree/common/event_processing/data/motion_event_parser.py` | 核心 token、触发、关系、span、slot、modifier/catenative 规则 |
| `modified_tree/common/event_processing/active_parts.py` | event 语义到固定四通道 active-part mask |
| `modified_tree/common/data_utils/common/part_assign.py` | phrase/verb 的部位先验词典 |
| `modified_tree/common/event_processing/tests/test_motion_event_parser.py` | 108 项解析器回归测试 |
| `tools/export_humanml3d_text_events.py` | 全 HumanML3D 文本导出、manifest 和 quality sidecar |
| `tools/text_event_quality_policy.py` | 自动 provenance、evidence、field mask 策略 |
| `tools/validate_text_event_quality_sidecar.py` | semantic JSONL 与 sidecar 的流式一致性验证 |
| `tools/evaluate_saved_text_event_gold.py` | 218 条冻结开发集回放与 v2 policy overlay |
| `tools/audit_catenative_event_integrity.py` | 全语料 carrier/complement 重复事件专项审计 |
| `README.md` | 对外 API、schema、安装、导出与已知限制 |

事实冲突时的权威顺序是：当前代码和测试 → 当前 `README.md` → 最新专项审计 → 冻结导出自己的 manifest/audit。历史 checkpoint 只解释设计过程，不能覆盖当前实测。

当前核心文件 SHA-256：

| 文件 | SHA-256 |
|---|---|
| `motion_event_parser.py` | `a2da2eef9dfd2b3daccd32e050d92dabf485bb3f4d4286f557d391734bdf2298` |
| `active_parts.py` | `574461c9292a876a073fb43a99f643feb2f718049d06e6b8e4a41df36fedfacb` |
| `part_assign.py` | `c9124f1391e0cf986aca7cbf07dbc351bd8068c4d5f1c80619f9c9fb4e4bc678` |
| `text_event_quality_policy.py` | `40bb83649dfeb457d8df4e3e2c05812905d01f645830f9447a79ea40a2d6e471` |
| `export_humanml3d_text_events.py` | `f59a3970cfd8d5f8556c9810f2fe805a97fe302d49263f504c409e37dcf1ced7` |

## 3. 输出语义契约

`MotionEvent.to_dict()` 的主要字段是：

- `verb`：规范化核心谓词；允许 OOV。
- `trigger_lemma` / `trigger_idx`：触发词及其全局 token 位置。
- `local_text`：只属于该事件的文本范围。
- `local_start/local_end`：包含端点的全局 token span。
- `trigger_local_start/trigger_local_end`：触发词在 `local_text` 内的包含端点 offset。
- `parts_hint`：`spine/lhand/rhand/lower` 的子集。
- `relation_to_prev`：`parallel/before/after/then/seq/null`。
- `slots`：side、manner、direction、body_parts、effector、target、repeat、aspect、modality、simulation、evidential、modifier/complement action 等结构化证据。

导出器额外加入：

```json
{
  "event_id": "e0",
  "duration": null,
  "is_parallel": false,
  "parallel_group_id": null
}
```

独立并行动作仍是多个顶层事件，并用 `relation_to_prev="parallel"` 和 group id 连接。不能仅因为两个动作共享同一身体部位就把它们合并。

部位表示不要混淆：

- `phrase2part`：`[spine,lhand,rhand,lleg,rleg,orient,traj]`；
- `verb2parts`：`[spine,hands,legs,orient,traj]`；
- 生成器 mask4：`[spine,left_hand,right_hand,lower]`。

## 4. Modifier 与 catenative 设计

核心原则不是“总取第一个动词”或“总取后一个动词”，而是按 construction 判断哪个谓词拥有独立时间事件。

### 4.1 修饰性动作

`moves the arms in a punching motion` 产生一个顶层 `move` 事件，`punch` 写入 `slots.modifier_actions`，construction 为 `in_motion`。`punch` 没有独立 duration、relation、parallel membership 或 parts label。

计数 gait unit 同样可作 modifier，例如 `walks taking two strides` 保留 `walk` 为 owner，`stride` 的 `unit_count` 属于 modifier，不能覆盖 owner 自己的重复次数。

### 4.2 同部位并行姿态的受控例外

`walks forward while squatting` 产生一个 `walk`，并以 `while_posture` 保存 `squat` modifier。该合并必须同时满足：

- owner 是 locomotion；
- subordinate 是非限定 posture（如 `squatting/crouching/crouched`）；
- 有显式 `while/whilst`；
- 两者共享 lower-body 语义；
- 没有新主语等独立从句证据。

`walk while kicking` 和 `walk while they squat` 仍保留为独立事件。共享部位本身不是合并理由。

### 4.3 后一个具体动作作核心

以下 closed/audited family 中，后面的具体动作是核心，前面的轻动词进入 slot：

- `begin/start/continue/keep/resume + V` → core `V`，保留 `aspect`；
- `attempt/intend/try + V` → core `V`，保留 `modality`；
- `pretend/simulate/mimic/practice + V` → core `V`，保留 `simulation`；
- `appear/seem + V` → core `V`，保留 `evidential`；
- `use <body part> to V` → core `V`，保留 effector/side；
- `move/lift/raise/lower/bring/extend <body part> to V` → core `V`，carrier 写入 `modifier_actions`，construction 为 `body_part_purpose_carrier`。

因此 `use right hand to rub` 的核心是 `rub`，`move legs to kick` 的核心是 `kick`。只有 anatomy-bearing carrier 才折叠；`moves forward to kick` 仍是两个事件。

嵌套 carrier 仍保持一个事件。例如 `continues to start jumping` 的核心是 `jump`，并保留 `aspect="start"` 和 `aspect_chain=["continue","start"]`。

### 4.4 终止动词作核心

`stop/finish/cease/quit V-ing` 中终止谓词本身是核心，受影响动作写入 `slots.complement_action`。因此 `stops punching` 是一个 `stop` 事件，complement 为 `punch`；`stops to wave` 是目的结构，保留两个顺序事件。

显式标点、新主语、时间连接词和 attachment boundary 必须优先阻止误折叠。carrier 或 complement 一旦折叠进 slot，就不得再次泄漏为顶层重复事件。

## 5. 多词性词与名词误触发

最近规则特别处理了高频 polyfunctional 词，而不是依赖单一 POS 标签：

- `step` 可作动词、动作单位或普通名词；counted gait unit 与独立 step 必须区分。
- `back` 可作方向、副词、名词或动词；方向性 `back` 不能成为动作或 effector。
- `place/row/circle/drink/rail` 等只在有谓词/受控 construction 证据时触发；`in one place`、`in a row`、`in circles`、`a drink`、`hand rail` 等名词框架不能产生伪事件。
- `having` 必须规范化为 `have`，不能产生 `hav`。

不要通过“把所有同形词加入黑名单”解决这类问题；必须保留真正的 `places a hand`、`rows a boat`、`circles a chair`、`takes a drink` 等动词用法。

## 6. Quality sidecar 与训练标签

语义标签、质量元数据和审计报告必须保持三层分离：

1. semantic JSONL 保存 parser 的完整事件判断；
2. caption-free quality sidecar 保存 provenance、evidence、review flags 和逐字段 Boolean training masks；
3. audit report 保存聚合质量证据，不作为训练 target。

sidecar 的 mask 包括 `inventory/eventhood/verb/local_text/parts/relation/repeat/modifier_actions`。mask 为 false 时原始标签仍保留，但对应 loss 必须为零。

自动 sidecar 的 `numeric_confidence_status` 是 `not_calibrated`。当前没有经过校准的概率置信度，不要把 high/medium/review tier 或规则来源伪装成数值概率。

自动推断且非空的 `modifier_actions` 默认关闭严格 modifier mask 与 record inventory mask，直到其语义角色经过人工审核。关系标签通常比 verb/parts/repeat 更不稳定，应最后接入训练。

训练时至少做：mask-aware、no-mask、provenance-only 三组对照，并同时报告 coverage 与 accuracy；靠大量 mask 提高 accuracy 不算改进。

## 7. 版本与冻结产物

### v1 frozen

- 87,386 records；186,691 events；16,442 parallel groups；1,012 no-event records。
- `events.jsonl` SHA-256：`cd16e1e03671c3a891a99e1b2f7bd4102bc98df823d7ce81f7b76b23515bafaf`。
- 对应的是 2026-09-16 parser，必须保持不可变。

### controlled v2 candidate

- 87,386 records；186,327 events；16,170 parallel groups；992 no-event records。
- semantic SHA-256：`20f2d445c4e11a23b3a7eba1a64ff157fcc135fabd69e4f7acfd984958375214`。
- quality SHA-256：`7aa4b72041c60ae8ab3aaf3ffcf15e5dbd3a81013e41b1e9cdd7df3c119c12cd`。
- v2 加入早期 controlled modifier policy 与 sidecar；它仍是 candidate，不是 motion ground truth。

重要：v2 导出冻结于 2026-09-21，**没有包含**提交 `e7acd33` 和 `aeebc12` 中后续的 `while_posture`、多词性防误触发和 catenative/complement 规则。不能把当前 parser 与 v2 JSONL 当成同一版本。

若要将当前解析结果用于训练，应新建 versioned v3（或新的明确版本名），同时生成 semantic JSONL、quality JSONL 和两个 manifest；不得覆盖 v1/v2 或复用旧 hash。

三个大 JSONL 由 Git LFS 管理。新机器需要先安装 Git LFS 并确认文件不是 pointer。

## 8. 已完成的质量证据

- 十轮 stateless blind/adjudicated 开发集共 218 records。冻结 checkpoint：
  - exact verb sequence：207/218；
  - relation：465/491 aligned events，186/207 records fully exact；
  - projected part set：483/491；
  - repetition：490/491。
- controlled modifier policy 改变了一个旧 gold 决策。当前 parser 直接对旧 policy 是 206/218；加 `--policy-v2` overlay 后恢复 207/218。这是显式 policy version difference，不是隐藏回归。
- 2026-10-01 catenative 全语料审计：87,386 nonempty lines；筛出 23,436 carrier-relevant lines；65,009 events；未发现 carrier leak、complement leak、仍可折叠的顶层 pair、非法 span 或非 JSON 字段。
- 当前 parser regression tests：108；quality-sidecar tests：5。

这些数字来自有意富集错误类型的开发/审计集合，不能直接宣称为全语料无偏 accuracy。

## 9. 当前验证命令

```bash
PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python modified_tree/common/event_processing/tests/test_motion_event_parser.py

python tools/tests/test_text_event_quality.py

PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python tools/evaluate_saved_text_event_gold.py --policy-v2 --expect-final-checkpoint

PYTHONPATH=modified_tree/datasets:modified_tree/common/data_utils \
python tools/audit_catenative_event_integrity.py \
  --texts-root /path/to/HumanML3D/texts
```

全量导出：

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir /path/to/HumanML3D/texts \
  --output /path/to/new_version/events.jsonl \
  --quality-output /path/to/new_version/quality.jsonl
```

默认必须使用 `open_vocab=True + use_caption_nlp=True`。只有做对照时才使用 `--trust-humanml-tags`。现有输出受覆盖保护；只有确认新目录和版本后才可使用 `--force`。

## 10. 后续改进方法

解析器已进入“受控维护”阶段，不再为少量异常无限增加规则。新规则必须同时满足：

1. 是可重复、训练相关的错误 family，不是一条 caption 特例；
2. 先做全语料检索，收集 positives 与 plausible counterexamples；
3. 在看 gold 前冻结 parser baseline；
4. 用无历史、stateless annotator/reviewer 进行小批盲审；
5. 改动应有 construction/语义依据，不能只按词表硬补；
6. 增加针对正例和反例的回归测试；
7. 回放 218 条旧 checkpoint，解释所有 policy delta；
8. 测量全语料 delta，并使其规模可人工抽检；
9. 同步更新 sidecar mask/provenance；
10. 若收益只来自关系歧义、ellipsis 或 malformed caption，应优先 mask/review，而不是继续复杂化规则。

使用子 agent 时先用少量文本校准 prompt，审查输出错误后再批量。每次 agent 调用应是 stateless，由完整规范加当前文本一次性提供；多个 agent 的文件/样本范围必须互斥。保留 blind output、annotation、review、adjudication 和 parser-after-rules，以防事后挑规则。

每一轮结束都问一次：改动是否仍服务于“稳定训练标签”，还是已经在拟合罕见异常。如果后者，停止规则扩张。

## 11. 已知限制与不应立即修的方向

- 复杂 ellipsis、代词远距离指代、严重拼写错误和 malformed run-on 仍可能失败。
- relation policy 比 event inventory 更不稳定。不要添加通用 `and/comma/back -> seq`。
- 同形动作名词有时确实表达动作；不可全局 suppress。
- open-vocabulary discovery 是保守的，不等于所有未知动词都可靠。
- `perceds ... throwing motion` 是已知稀疏歧义 typo；当前以 mask 处理，不加单条特例。
- `in/with a V-ing motion` 的 owner/modifier distinction 仍有 umbrella-verb 边缘案例，自动 strict modifier/inventory mask 已关闭。
- 事件顺序是文本触发顺序，不是完整 temporal-logic graph。
- parallel 是文本关系判断，不是由真实动作帧验证的物理重叠。

## 12. 精确续接点

优先级如下：

1. 基于当前 `aeebc12` parser 生成新的 versioned 全语料导出，不覆盖 v1/v2。
2. 对 semantic/quality 文件及 manifests 运行流式一致性验证。
3. 对 v2→新版本 delta 做分层抽检，重点看 catenative head 方向、body-part purpose carrier、termination complement、`while_posture` 与多词性名词防误触发。
4. 再把逐字段 mask 接入训练 data loader/loss，并运行 mask-aware/no-mask/provenance-only ablation。
5. 只有在训练或 delta audit 暴露高频系统性问题时才重开规则优化；否则保持 parser 冻结。

如果当前任务只是解析新文本，可以直接调用 `parse_motion_text_events` 或 exporter，不需要重新开始规则研究。

## 13. 给下一会话的最小启动提示词

> 这是 EventGeter 的纯文本语义事件解析器。先完整阅读 `SEMANTIC_PARSER_HANDOFF.md` 和 `README.md`，再核对 `git status`、当前 commit、parser hash 与测试数。不要读取动作数组或填 duration，不要限制到 74 动词，不要信任 HumanML3D 自带 POS 为真值。当前 parser 新于冻结 v2 JSONL；若生成训练标签必须新建 versioned export。任何新规则先做 corpus positives/counterexamples、小批 stateless blind review、正反回归测试、旧 gold replay 和 bounded full-corpus delta。优先推进 v3 导出与 mask-aware training integration，不要从零重开规则挖掘。
