# POSTURE-USE-01.v1 增量接入

2026-10-22，父9c412e2，tag posture-use-01-v1；只工作候选，不部署原库或正式6717271。
完整接口见USAGE/USAGE_zh，本页对应§43。升级核`python tools/verify_candidate.py --root .`
的37文件SHA、实际导入路径、全部继承feature和source-text-export；重启worker并重建
context/event_ref/plan/export/cache，不混用旧ref，不覆盖原始或正式冻结训练数据。

## 核心变化

不新增姿态slot或谓词图。原有registry.nominal_forms现在也供完整介词姿态表达使用，
同一已登记名字再由已有规则决定source_state、result_state、manner_state或独立静态核心。
动态进入和实际训练动作不因“是姿态词”被统一删掉。默认词表未扩：仅已有crouch/squat
登记独立名词形态，其他四族仍保留原held_form＋position/pose等表达，不自动将所有bare
core或-ing用作名词姿态。

```python
from newproj.data.slot_provenance import parse_motion_text_events_traced

options = dict(open_vocab=True, use_caption_nlp=True, allowed_verbs=None,
               event_profile="slot_lean_v2", generic_body_motion="modifier")
ctx = parse_motion_text_events_traced("A person walks forward in a crouch.", **options)
assert [g.event["verb"] for g in ctx.grounded_events] == ["walk"]
assert ctx.grounded_events[0].event["slots"] == {
    "direction": "forward", "manner_state": [{"value": "crouching"}]}
held = parse_motion_text_events_traced("A person remains in a squat.", **options)
assert [g.event["verb"] for g in held.grounded_events] == ["squat_still"]
dynamic = parse_motion_text_events_traced("A person crouches down.", **options)
assert [g.event["verb"] for g in dynamic.grounded_events] == ["crouch_down"]
```

## 判断边界与扩展

新增名词路径要求明确限定词、已有有限qualifier、登记nominal_form和完整闭合；人物
主体/真实谓词、反身或完整身体通路、引语/标点、高层NP尾及from-X-to-Y的原护栏保持。
`squat rack`不能凭内部squat变成人物姿态。维护carrier存在而普通verb候选缺失时，使用
显式登记语义head和实际remain/stay来建核心，再进入旧layout；不是虚构任意verb。

可在`modified_tree/common/event_processing/configs/posture_concepts_v1.json`的已有family
增加`nominal_forms`独立名词写法，或按原契约增family；这是需要正反例和新版本的静态
配置，不是热更新API。不要把所有词典noun义项或全部held_forms自动复制进去。一个受控
测试将recline显式登记到lie族，证明同一用途流程可复用；默认生产配置没有该项，不声称
默认recline覆盖。完整名词＋position/pose等组合仍按原core/held-form识别，不外推别名全覆盖。

flat13、普通Event/traced接口、编辑policy与权限均不变；新source/result状态仍不可独立
编辑，manner_state不自动取得权限，未提及身体不推断静止。SOURCE-TEXT-EXPORT-01.v1
原文组件继续独立opt-in；local_text仍规范化视图，训练/自然语言编辑需原caption或raw，
正负文本用同一视图。少量Event内容/窗口跨版本会变，不保证JSONL逐字节同。

23局部条目（含1显式配置专用）过，固定1218五个role/lean布局各1条已审变化；默认legacy/
macro保持。完整验收/失败与限制见STATUS/REVIEW，不当总体语义或动作准确率。本批不
解决LU:R09的普通宾语＋次数跨越，不用跳词启发式给throw硬绑source；下一与普通NP及
论元归属一起审。回退9c412e2或nominal-boundary-01-v1，人工/gold/Run/曝光不随代码回滚。
