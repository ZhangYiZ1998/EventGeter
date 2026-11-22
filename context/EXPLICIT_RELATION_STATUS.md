# EXPLICIT-RELATION-01.v1

2026-10-14开始、10-15收尾，剩余三阶段第3阶段；父版592da33 / MANNER-DIRECTED-01.v1。
只工作副本，不部署、不切默认、不改模型。三阶段总结见REMAINING_THREE_STATUS.md。

## 设计与范围

RolePlan.explicit_pair_relation在最终核心上识别闭合的`at the same time`与
`simultaneously`。支持前置、协调间与后置线索，只投影原有relation_to_prev=parallel。
原gap关系/身体伴随/姿态转换机制保留；明确新线索在同一位置统一决定是否覆盖其推断。
不新增slot、弱seq枚举、公开关系图或全局并行组。legacy_v1/macro_core_v1不走此分支。

有界条件：同一硬分句、两个最终核心、and协调、一个未被引用/否定/近似/条件限定的
闭合线索；then/while等可在前方开启独立小组。后置线索不任意跨next core/时间边界，
不跨句号/分号、不把`same time of day`当闭合同时表达。三连无界协调不猜组；普通
and/逗号、裸静态姿态+动作仍不新增关系。未验证concurrently等其他词。

闭合同时线索与同一对的then/before/after冲突时保留None；不悄悄按扫描先后选择。
这不是自动证明时间段等长，更不是现实动作同时性。relation_to_prev是“当前动作相对
前一表面事件”的关系，不是复制提示词：waves before kicking中kick相对wave是after。

```python
from newproj.data.motion_event_parser import parse_motion_text_events
_, events = parse_motion_text_events(
    "A person waves and kicks at the same time.", open_vocab=True,
    use_caption_nlp=True, event_profile="slot_lean_v2")
assert events[0].relation_to_prev is None
assert events[1].relation_to_prev == "parallel"
```

## 验证

前缀`artifacts/explicit_relation_20261014_`。baseline_v1原预期16/31；candidate_v1
29/31，两个差异来自作者将before/after提示词误抄为关系值。追加bounds更正，不改原
gold或旧关系定义；另加6作用域反例。candidate_v2最终37/37，三个profile/两mode均
验证普通/traced一致。原31预期/失败保留，现行37=原31减2错误预期加2更正加6新例。

acceptance_v1/source_freeze_v1：1275运行、1270通过、5既有expectedFailure；37关系
控制+1机械测试。固定1218仅1HML文本在五个role/lean布局各增加swing的parallel，
其他全部Event字段保持；原default/macro及默认评分字节保持（legacy_replay/diff_v1）。
两profile各1163 caption侧别/59成功、原57速度/23成功、E1 5941状态/原因/成功文本、
原部署14SHA保持。提取变化已有历史gold依据，仍另存输出后局部判断，不称整句gold。

联合gate另测6交互例全过；最终局部侧别池仍1163/155。冻结后5新随机L1预先登记
9个局部检查，8/9、4/5文本符合；器物raised stand伪core失败未调规则，其他NP/body
配置残差单列。该小样本没有命中本阶段显式同时线索，不证明目标族泛化或全文准确率。

接受Run时库1666/1380；后续联合6、随机5、残差/变化5追加后1682/1389。本阶段及
联合新增55判断；无动作真值/正式人工协议。样本永久已见，留出累计70，本次27→22，
下一必须重算全部拷贝/video-family闭包。没有新规则调参后重复冒称盲测。
