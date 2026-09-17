# Shard A 独立复核

- `humanml3d:v1:005832:l002`
  - `e0`：none。`standing` 明确支持 `stand`；静态站姿最小 active parts 为脊柱与双腿。
  - `e1`：none。无动词词面的 `straight out` 直接断言双臂伸展姿态，支持 `extend`；`with` 支持与站姿并行。
  - 保留歧义：none。

- `humanml3d:v1:007868:l000`
  - `e0`：none。`sitting down` 支持 `sit`，坐姿由脊柱与双腿构成。
  - `e1`：none。`straight out` 支持静态 `extend`；单数、未给侧别的 `arm` 用双手通道作侧别未知覆盖；`with` 支持并行。
  - 保留歧义：none。

- `humanml3d:v1:009299:l002`
  - `e0`：none。站姿及其最小 active parts 正确。
  - `e1`：none。`straight out` 支持双臂静态伸展，`with` 明示其与站姿重叠。
  - `e2`：none。双臂是 `drop` 的显式效应部位；逗号串联在语义上清楚呈现后续动作，使用 `seq`。
  - `e3`：none。`then` 明示后续，左右观看只需 `orientation`。
  - 保留歧义：none。

- `humanml3d:v1:005386:l000`
  - `e0`：none。名词性 `squat position` 直接断言可观察的静态蹲姿，支持 `squat`。
  - `e1`：none。`straight out` 支持双臂 `extend`，`with` 支持与蹲姿并行。
  - `e2`：none。`lets` 是框架成分，实际身体事件由 `fall` 表达；仅左臂为最小 active part。
  - `e3`：none。`it` 可唯一回指左臂，`then` 明示顺序。
  - 保留歧义：none。

- `humanml3d:v1:011673:l000`
  - `e0`：none。首个坐姿事件及其最小 active parts 正确。
  - `e1`：none。将拼写异常 `feat` 按上下文映射为双脚，但保留 `ambiguous_body_part`；首个坐姿与脚部伸展之间无可靠关系词，保留 `ambiguous_relation` 且不强建并行组。
  - `e2`：`trigger_text`：`stands` → `stands straight up`。语义 lemma 已规范为 `stand_up`，其最短连续谓词证据需包含被 `straight` 分隔的 `up`。
  - `e3`：none。第二次坐下由 `then` 明示为后续事件。
  - `e4`：none。`straight out` 支持脚部伸展；`again` 正确记录非数值重复；`with` 支持与坐姿并行。
  - 保留歧义：2（`e1` 的 `ambiguous_body_part`、`ambiguous_relation`）。

- `humanml3d:v1:001660:l001`
  - `e0`：none。`doing something` 是由显式右手执行、且未被具体谓词替换的独立泛化身体动作，不是 pro-form 重复。
  - `e1`：none。行走的最小 active parts 为双腿与轨迹；`while` 支持两事件并行。
  - 保留歧义：none。

- `humanml3d:v1:000947:l002`
  - `e0`：none。`holding something` 独立断言持物事件。
  - `e1`：none。`doing something with it` 独立断言第二个泛化动作，并非重复前项的 pro-form；未说明侧别，双手通道作侧别未知覆盖。动作具体实现仍不明，保留 `ambiguous_active_parts`。
  - 保留歧义：1（`e1` 的 `ambiguous_active_parts`）。

- `humanml3d:v1:000018:l001`
  - `e0`：none。右腿来回摆动是单个 `wiggle` 谓词出现，未给可转换为整数的重复次数。
  - `e1`：none。`then` 明示转移到左腿发生在首事件之后；转移体重需脊柱与双腿。
  - `e2`：`repeat_text`：`null` → `the same motion`。`does the same motion` 是可恢复 pro-form，凭左腿语境可唯一恢复先前的 `wiggle`，同时其重复词面应显式保存；与 `shift` 的相继由语义明确但无专属关系词，保留 `seq`/`null`。
  - 保留歧义：none。

- `humanml3d:v1:002835:l001`
  - `e0`：none。`leans over` 独立断言躯干倾斜。
  - `e1`：none。`grabs something` 是独立抓取事件；未给手侧，双手通道表示侧别未知覆盖。
  - `e2`：`repeat_text`：`null` → `the same`；`explicit_body_parts[0].text`：`hand` → `other hand`。`does the same` 由 `with his other hand` 唯一恢复为再次 `grab`，并应保存重复词面；身体词面取包含关系修饰语的完整最小名词短语。两次抓取语义上相继，但普通 `and` 不作关系 cue。
  - 保留歧义：none。

- `humanml3d:v1:003571:l000`
  - `e0`：none。显式右手画大圈是单个 `move` 事件。
  - `e1`：`repeat_text`：`null` → `the same`。`does the same` 可唯一恢复前一 `move`，`their left` 又明确其 active part 为左手；`then` 明示顺序。
  - 保留歧义：none。

汇总：共 5 处字段级修改，涉及 4 个事件；保留 3 个歧义标记。
