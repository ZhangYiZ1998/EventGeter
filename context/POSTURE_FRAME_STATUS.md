# POSTURE-FRAME-01.v1：强姿态语义与用途首批

2026-10-14接受；父版e40132a / BODY-FRAME-01.v1。标签`posture-frame-01-v1`，检查点
`20261014_posture_frame_v1`。只工作副本，不部署/切默认/改模型。冻结设计见
POSTURE_FRAME_CONTRACT.md（作为人工判断来源保留原设计时状态，不回写）。

## 一处判定、现有输出

RolePlan在最终核心裁剪与窗口前，复用姿态注册集合、闭合NP、已实现框架和来源记录，
先定源/终点/维持用途，再保留或退役候选。只改extraction_roles.py运行逻辑，不增加
Event/slot/附属谓词图或编辑策略。role_bound_v1与slot_lean_v1/v2共享；旧macro/default保持。

| 原文 | 新输出关键部分 |
|---|---|
| stays in a squatting position | 单个squat_still，不另保留stay |
| stands almost completely still | stand_still，保留程度原文 |
| starts crouched down | crouch_still，不凭down推一次进入；独立初始配置用既有静态核心 |
| a sitting person sits very still | 同主体同族仅一个sit_still，锚在实际sits谓语 |
| From a standing position, the person jumps forward | jump.source_state=standing；direction=forward |
| returns to a standing position | return.result_state=standing，不另造stand动作 |
| rises from a kneeling position on the grass to a standing posture | rise具有source_state与result_state |

静态核心只表示给定/维持姿态，不表示全身或未提及部位静止。对六族共用规则，不是
stand/kneel各写特例；未来按原注册表新增族仍须提供词形/语义与反例，不自动猜新词。
source/result继续使用已有状态value，如seated→sitting、crouched→crouching；raw来源保留原词。
位置/程度等未覆盖信息仍留原文；不声称完整状态schema或持续时间语义已解决。

源NP允许无逗号后接明确人物主语，也可修饰reach/throw等肢体动作，不把全人姿态当
它的执行部位。结果NP仅有界整人转换/返回框架，无普通对象/新核心跨越；可经已拥有
的source_state及短地点PP，不用任意大窗口搜索。to+裸动词不定式、重复练习、perfect
与否定/意图/引用不据此新增静态/已实现终点。同主体去重不跨句、不合并不同姿态族。

来源在原caption中准确定位；新source/result状态仍blocked，不直接可编辑。其他旧
编辑按原策略和每请求守护执行；“无新策略”不等于承诺所有未来新文本的结果永远相同。
event_local、继承传播、manner有向边及弱关系政策尚未开放。

## 验证证据与边界

不可变产物前缀`artifacts/posture_frame_20261014_`：

- baseline_v1：最初22控制10符合；controls_v1为22中20符合，保留失败。
- countercheck_v1：34/34。audit_v1在固定1218七种profile/mode均零变化；因此只能证明
  兼容性，不假称真实语料已提高。realcheck_v1保存4个真实代表仍未满足的结果。
- selection_v1：仅扫描已曝光7088规范化独立文本，结构命中source-front 5/endpoint853，
  其他三类0；每类按SHA排序至多取2，合计4条（HML2/RoMo2）。不是错误数、频率总体
  或随机验收。源/终点间地点PP及无逗号显式主语在同一归属机制中处理，不按ID修复。
- 最终audit_v2：46/46（42构造+4已见真实局部）。固定1218全部七布局仍零变化。
  4条结构代表与父版比较均发生预期局部变化，完整before/after存acceptance_v1；
  不把sanding拼写、后续部位未知、grass参考等范围外部分称全文修复。
- source_freeze_v1/acceptance_v1：54文件冻结；954 Parser+60基础+115工具=1129运行，
  1124通过、5既有expectedFailure保留。普通/traced、重解析、三profile与来源span验证。
- legacy_replay_v1：原1218默认输出/评分字节保持；side_v1_v1/side_v2_v1各1163请求，
  状态/原因/文本/实际patch与父版逐条保持，各59成功。速度57请求/23成功保持。
- E1 5941逐条行为保持；原部署14文件SHA保持，仍SLOT-EDIT-02.v1。只读文本，无motion。

## 新随机检查：不把局部通过包装成全文正确

候选audit_v2所有源码冻结后，经正式流程释放5条未见随机L1（seed2026101406）；先登记
曝光、冻结局部预期，再读输出。实际可释放32→27。候选源码此后未改；5条预设的核心
保留/不污染direction条件通过，但没有命中新闭合姿态框架，不证明本批目标族的泛化准确率。

输出后另存3条残差判断：backflip漏核心、bind them目的被当目标、exercise ball伪exercise
核心。fresh_parent_v1证实5条ordinary Event均与父版一致，属于旧残差，不以改真值/调候选
来美化结果。原5条局部判断和新残差记录并存，不能称5句全文解析全对。这些文本现均为已见。

接受时人工库1490/1237，后追加3条残差为当前1493/1237。本批共+54判断/6批：42构造、
4已见真实局部、5独立局部、3输出后残差；无新全文gold或动作真值，不混为54独立语料。
原gold/已完成Run/失败目标不覆盖，曝光访问不能随代码回滚撤销。

## 停点与下一步

强证据首批达到停点；一般裸姿态、全部source/result、复杂主体/对象结果、循环练习核心
和关系推断仍未穷尽。维护现有简洁输出，不扩成完整句法工程。下一按已批准路线实现
显式event_local侧别事务与同head同属性投影闭包，保留旧caption安全门；本批发现的
动作名/器物复合/目的残差先归档，不抢占既定优先级或在本次提交里搭车修。

复现：从库根目录以固定Python/后端运行；输出目录必须全新。

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools python tools/study_posture_frames.py \
  --output artifacts/<new-audit> --pool \
  --baseline artifacts/posture_frame_20261014_baseline_v1 --require-controls
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools python tools/accept_posture_frames.py \
  --output artifacts/<new-acceptance> --freeze artifacts/<new-freeze>
```

accept工具保护候选与原audit_v2源码相同；将来继续开发后应立新批/新冻结，不修改旧证据来绕过。
