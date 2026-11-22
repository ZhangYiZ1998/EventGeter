# BODY-FRAME-01.v1：共同身体框架验收

2026-10-14接受；父提交d096663，Parser父版97146df / MANNER-VOCAB-01.v1。
标签`body-frame-01-v1`，检查点`20261014_body_frame_v1`。只工作副本，不部署、不切默认。
规则契约见[BODY_FRAME_CONTRACT](BODY_FRAME_CONTRACT.md)，接入见双语USAGE当前矩阵与§20。

## 改了什么、没改什么

落实联合审查S1–S3：统一冠词/物主限定词（包括its）；with/using连接保留surface与lemma
区别；直接身体宾语允许跨过至多两个受控动作粒子，仍须闭合NP和明确身体head。不是
任意向后搜身体，不由动词先验推手/腿。不增加Event、业务slot、公开图或编辑策略。
旧nominal_body_heads归并为实际argument_frames来源记录，不维护平行所有者结构。

- `raises up their left leg`：明确left_leg，不因raise先验写成双手。
- `throws something using its right hand`：恢复right_hand，using不另造use事件。
- `walks with its left hand down`：身体状态归manner_state，不把down写成walk.direction。
- `stands with its right arm up in front of itself`：完整in_front_of参照，保护his变体同规则。
- `steps forward a foot`、`pushes out the leg of a chair`、`lifts up a hand rail`：
  不把距离、器物部件或复合名词认作本批新增执行部位。

新增执行来源可定位但不直接授权编辑或代词继承。首轮真实编辑把stretch-left-arm
using-right-hand改成using-left-hand，重解析虽过，当前角色证据仍不足以可靠认证；已关闭
这项新许可，保留原失败/复核。不将其包装为普遍的物理不可能结论，也不新增词对黑名单。
旧受控编辑权限保持；event_local、跨事件传播、任意方式/身体替换不在本批开放。

## 验证结果

最终不可变证据前缀`artifacts/body_frame_20261014_`：

| 证据 | 结果 |
|---|---|
| acceptance_v2 / source_freeze_v2 | 冻结54文件，所有输入/输出SHA及库来源验证 |
| 完整测试 | Parser907 + foundation60 + tools115 = 1082运行；1077通过、5既有expectedFailure |
| 定向控制 | 43/43；36新构造、7复用联合反馈，不冒称43个新盲样本 |
| audit_v4固定池 | 1218已见文本；legacy/macro零变化；五个role/lean布局各12变化 |
| 12变化人工局部复核 | 8 RoMo L1 + 4 HML源记录；只核指定变化，不是全文gold |
| 核心/窗口/关系 | 变化记录均保持；变化仅槽/parts_hint |
| legacy_replay_v1 | 旧默认输出与评分和父版字节一致 |
| side_v1_v2 / side_v2_v2 | 各旧1153请求状态/原因/实际patch保持；现1163请求59成功，新10请求全部拒绝 |
| 速度编辑 | 原57请求/23成功，行为与文本保持 |
| E1 | 5941条原请求逐条保持；只读文本，不读motion |
| 原部署 | 14文件SHA保持，仍SLOT-EDIT-02.v1 |

v2池3235事件，根身体成员1175→1186；228方式值/227定位保持。数量不是语义准确率、
可编辑率或负例有效率。12条变化中包括限定词剥离使旧错误purpose目标字符串变短，
不称这条已语义修复；背景狗事件、意图/目的归属等残差明确保留。

运行命令（从库根目录，使用已固定的Python/后端；output必须换全新路径）：

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools \
python tools/study_body_frames.py --output artifacts/<new-audit> --pool \
  --baseline artifacts/body_frame_20261014_baseline_v1 --require-controls
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools \
python tools/accept_body_frames.py --output artifacts/<new-acceptance> \
  --freeze artifacts/<new-freeze>
```

## 失败保留与回看

baseline_v1为31目标16过；controls_v1为31过。audit_v1在新增its状态暴露既有参照
in_front_of被投影成in的问题，countercheck_v1为43目标41过；修共享关系后audit_v2
为43过/12变化。side_*_v1曾60成功但含上述不可靠新许可，不是最终接受证据。
audit_v3/v4与side_*_v2收回新来源许可，保留旧59成功，不修改旧预期/Run。

acceptance_v1因历史版本比较工具未装载新语法依赖失败；源冻结和失败日志保留。
工具现从指定Git版本加载caption_frames（缺依赖直接拒绝，不回落当前helper），
新增3个机械回归，最终acceptance_v2通过；未以弱化测试来接受解析器。

人工库本批+49判断/4批：36构造、12真实局部输出后、1真实编辑输出后；当前1439判断/
1195规范化独立文本。复用7旧控制不重复标注；没有新留出、全文gold或总体准确率。

本批已到有界停点，不继续扩通用NP/实体/共指。下一按联合路线先冻结强源/结果/维持
姿态的真实正反例及用途判定，保护独立动作/练习/意图；再做已批准的显式event_local
side事务。方向名词、显式同时关系、manner有向边各有独立验收，不混为本版已完成。
