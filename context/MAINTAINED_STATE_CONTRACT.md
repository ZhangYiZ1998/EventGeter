# MAINTAINED-STATE-01.v1：维护谓词的身体分词补语

2026-10-19，父46898c1。本文件是实施前局部人工设计来源，入库后不回写为验收结论。

问题：keep/hold + 完整身体NP + planted/clasped等闭合补语，表达保持该身体配置，不是另
一次plant/clasp动作。已有配置writer能处理up/bent等，但用已知value表作唯一入口，漏掉
有明确维护句法证据的新分词。复用原配置路径及body_np，不新增附属谓词或另一图。

计划：

1. 汇总既有维护族知识，普通对象保护和身体补语判定共享；区分可带身体宾语的keep/hold/
   maintain与remain/stay维持表达，不按动词部位先验认身体。hold持物/既有核心不批量改名。
2. 新补语需已实现的维护谓词、紧邻且完整的单head身体NP、无标点跨越、原词-ed分词、
   完整闭合；或沿用旧已知CONFIGURATIONS。-ing运动不纳入新静态补语，颜色词不凭词尾准入。
   未知-ed值保留原词planted/clasped，不把plant词根充状态；既有up/down等归一不变。
3. 只有被同一完整表达认领的分词候选退出；真实plant过去式/独立and分句/目的动作必须
   保留。新状态与局部文本/来源/身体一起由同一writer产生，未明尾/复合/另一主体不强猜。
4. 新来源只增强提取：状态和身体组件标记同一新来源规则，默认、caption、event_local均不
   获得新编辑/继承许可。保持keep的既有maintain_pose概念、hold旧实义核心；不创造新slot。

普通对象hold brush、名词姿态keeps squat、动作名burpee、无维护词的所有未知身体状态和
任意-irregular/-ing补语不本批清零；旧gold及独立失败保留。先冻结对照，至少两轮反例，
固定1218变化全局部看、旧所有成功编辑/LR582/前后2172/E1/原14SHA回放，冻源期间不改源码。
只工作副本显式role/lean；legacy/macro/13槽/既有policy/原库/正式6717271不变。版本commit/tag，
旧人工/Run/曝光不回写或回滚；若反例引出一般主体/宾语工程，两轮后反思收窄。
