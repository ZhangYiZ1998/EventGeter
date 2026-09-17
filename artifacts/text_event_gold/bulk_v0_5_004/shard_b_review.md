# Shard B 独立复核

- record: `humanml3d:v1:000008:l000`
  - event: none
  - 旧→新: none
  - 理由: `performs` 仅框定动作名词 `squat`；`while` 明确把下蹲与抬臂置于并行关系，现有事件粒度、身体部位角色及并行组一致。
  - 保留歧义: none

- record: `humanml3d:v1:000025:l002`
  - event: none
  - 旧→新: none
  - 理由: `performs` 与 `practices` 均为框架谓词，实际事件分别由动作名词 `jabs` 和嵌入谓词 `protecting` 承载；第一个 plain `and` 不支持关系标签，`then` 只支持 protect 相对 jab 的后续关系；`punches` 是防护来源而非已实现的新动作。
  - 保留歧义: `e2.review_flags=["ambiguous_active_parts"]`；文本明确防护部位而未明确防护姿势或具体执行肢体，以双手作侧别未知覆盖仍有不确定性。

- record: `humanml3d:v1:000328:l000`
  - event: none
  - 旧→新: none
  - 理由: `performs` 仅框定动作名词短语 `waving motion`；plain `and` 不证明先后或重叠。wave 的局部证据只写 `their hand`，未显式给出侧别，双手通道按侧别未知覆盖处理，不表示双侧同时挥动。
  - 保留歧义: none

- record: `humanml3d:v1:000081:l002`
  - event: none
  - 旧→新: none
  - 理由: `uses` 是执行方式框架，不另立事件；`pick something up` 按规范归一为 `pick_up`，`then` 明确支持 set 的后续关系。
  - 保留歧义: none

- record: `humanml3d:v1:000166:l001`
  - event: none
  - 旧→新: none
  - 理由: `uses` 是执行方式框架；right hand 是 tilt 的执行部位，`towards their head` 将 head 表达为物体倾斜所指向的目标，而不是描述执行肢体自身构形的姿态参照，现有 effector/target 区分成立。
  - 保留歧义: none

- record: `humanml3d:v1:000171:l002`
  - event: none
  - 旧→新: none
  - 理由: `uses` 是执行方式框架；left hand 是显式施力部位，left leg 是被拉伸目标且其构形变化构成 stretch 事件，因此两者均属构成性 active parts，角色区分保持 effector/target。
  - 保留歧义: none

- record: `humanml3d:v1:000010:l001`
  - event: none
  - 旧→新: none
  - 理由: 首个 `uses` 是 tap 的执行方式框架；`like he's using...` 是类比说明且未增加独立可观察动作，故不另立 use 事件。right hand 为执行部位，腕部为 tap 目标。
  - 保留歧义: `e0.review_flags=["ambiguous_body_part"]`；`the wrist of his left wrist` 含两个腕部词项且结构异常，无法无歧义确定二者是否意指同一左腕。

- record: `humanml3d:v1:000197:l001`
  - event: none
  - 旧→新: none
  - 理由: 各逗号连接的是动作完成、牵拉和复位构成的明确连续程序，支持 `seq`；两个 `then` 分别明确支持后续关系。pull 中一手施力、对侧腕及其肢体被牵动，两侧通道都是事件的构成部分，显式角色仍区分 target 与 effector。
  - 保留歧义: none

- record: `humanml3d:v1:000006:l003`
  - event: none
  - 旧→新: none
  - 理由: 前三处 plain comma 位于明确的动作推进序列中，支持 `seq`；`while` 只明确连接 put 与其后的 squatting，现有 pg0 范围正确；末尾 `then` 和 `again` 分别正确编码后续关系与无固定数值的重复。
  - 保留歧义: none

- record: `humanml3d:v1:009080:l000`
  - event: none
  - 旧→新: none
  - 理由: `beinging` 在该句法位置及 `them back down` 语境中可唯一恢复为 `bring` 的拼写噪声，trigger 仍须保留原文；`A before B` 使文本后出现的 bring 相对 spread 标为 `after`。
  - 保留歧义: none；该拼写噪声不造成 lemma 的竞争性解释，故不添加 `ambiguous_lemma`。
