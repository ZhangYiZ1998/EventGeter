# ROLE-ARBITRATION-01.v1：表达归属先于槽写入

2026-10-24，父5bc2ee9（运行14c46ea/NOMINAL-CONTEXT-01.v1），
候选tag role-arbitration-01-v1。完成凭据是acceptance/final_gate的COMPLETE与summary。
原库、正式下游导出、模型与指标不自动更新。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
def events(text):
    return [g.event for g in parse_motion_text_events_traced(text, **options).grounded_events]

purpose = events("A person extends his right arm to hand money to someone.")[0]
assert purpose["slots"] == {"body_parts": ["right_arm"]}
noun = events("A person brings a cup to his left hand.")[0]
assert noun["slots"]["target"] == "left_hand"
location = events("A person walks next to a wooden post.")[0]
assert location["slots"]["target_relation"] == "next_to"
assert location["slots"]["target_role"] == "location"
held = events("A person keeps his upper body upright and arms bent.")
assert [e["verb"] for e in held] == ["maintain_pose"]
assert len(held[0]["slots"]["manner_state"]) == 2
assert [e["verb"] for e in events("A person bends his arms.")] == ["bend"]
drink = events("A person reaches for a bottle to take a drink.")
assert [e["verb"] for e in drink] == ["reach", "drink"]
```

共享RolePlan复用名词NP、nominal_frames、blocked/unresolved、Fact及候选生命周期：

- 已有词形知识中的原形、身体同形词或受审名词载体紧接to，但缺乏名词用途证明时，
  前一个核心不能把该用途当空间目标。已有确定NP、to his hand/to his face和身体
  名词+height/level/length仍保留。不因识别用途就新建动作或断言它已执行。
- next to整体写target_relation=next_to；步行等既有移动类为location，其余沿既有
  reference政策。它不写direction，也不把内部to当goal；完整关系不跨标点。
  target_role=reference仍不是动作主体/实体附着已经完整解决的证明。
- 同一已登记carrier/name表达已有核心候选时，只补原表达的认领并退休重复载体，
  不新增核心。之前建立的完整工具/用途证据优先；相邻提及载体+动作名词gerund只
  认领其闭合范围，不能吞掉后续真正有限动作。用途事实性仍未完整建模。
- keep等完整身体补语可用同一保持状态机制容纳标量属性upright，协调arms bent
  沿既有manner_state归属；不另发bend，不创造附属谓词。真正bend arms仍是动作。

未决来源的追溯也必须与当前Event的local窗口相交，窗口外范围不制造认领或操作记录。

只改caption_frames.py与extraction_roles.py。Event/flat13槽数量不变；next_to是既有
target_relation的新增取值。没有新动作名、身体prior、姿态家族、方式库、编辑policy
或继承传播。新upright保持来源明确blocked，提取不自动授权编辑；旧编辑工作流照常
按provenance/capability和请求结果判断。role/lean profiles共享本批归属，v2独有方式
词不要求较旧profile补齐；默认legacy/macro维持原行为。

原文继续caption/raw_local_text，不能用规范化local_text替代。升级必须重建context、
event_ref、plan、导出和cache；无跨版本稳定event_ref。正式导出/正负原文同视图见
USAGE §41。具体实例、失败和已知限制见REVIEW/STATUS（完整开发资料不属最小运行包）。
本批60个局部开发目标含8条机械选RoMo文本；旧独立12自此均为开发，不再称未见。
剩余预留两层各194，本批不释放；原100库存仍7。后续继续动作名数量、语义族具体化
和plank物体/姿态仲裁，不把本批当RoMo全覆盖或最终Human Validation Protocol。
回退5bc2ee9不回滚旧gold、人工、失败或曝光记录。
