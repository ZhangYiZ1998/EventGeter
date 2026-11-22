# 修饰走廊首轮反思：again不总是独立尾词

2026-10-18，已看candidate_v1和feedback_replay_v1后的判断，非独立gold。

36构造预期全部满足，旧38保持；582回放旧274成功保持，新增13成功、另1拒因变化。
逐条查看14变化后，7个新成功是独立方式（quickly/straight/suddenly）且局部单词替换符合；
另6个新成功涉及again和已出现过的同核心动作，不能据事件/来源一致就确认重复关系不变。
例如turns left ... turns left again，改后一处为right again可能不再重复前述方向；
jogs left then right then jogs left again的again也可能更换指向，不能自动重解释其前项。

选择收窄，而非开始一般共指/路线/传播：again尾词若存在同caption更早同canonical core，
返回overlapping_slot_dependencies/unmodeled_repeat_dependency。不造前项图，也不声称已识别
真正指代；有可疑前项即拒绝。原单句/首个核心的again正例保留，过去未明确说明的方向不猜。
这不是对原gold的修改；原先验24/边界12和旧输出保留，新增反例与本次输出后判断另存。

暂不扩长主语、重复person、逗号谓词或未知whole类；这些需实际谓词/主体来源独立下一批。
本批先完成有界source→corridor→现有predicate/attachment→事务验证的共用，不拿更大词表
或总体成功率掩盖语义依赖。又遇跨族问题时先复审范围，不无限追加规则。
