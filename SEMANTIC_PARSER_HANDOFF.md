# 语义解析器维护交接

2026-11-22整理；仓库ZhangYiZ1998/EventGeter。
先读README、USAGE_zh.md和docs/RELEASE_SCOPE.md。

## 当前版本

- 整理版2026.11.22，发行tag为parser-20261122。
- 运行语义PURPOSE-ARGUMENT-01.v1，来源30f1350b，完成过正式编辑与隔离交付验收。
- 默认仍为legacy_v1；新接入显式采用slot_lean_v2、generic_body_motion="modifier"。
- 根CANDIDATE_VERSION.json沿用历史文件名；原清单在releases/parser-20261122/source_manifest.json。
- 完整姿态候选23f92abb仅归档，未完成正式发行；不能误认其新能力已经启用。
- 用户已暂停持续优化，本次只整理和上传，不重启RoMo候选发现或新增规则。

## 入口与维护边界

```python
from newproj.data.motion_event_parser import parse_motion_text_events
from newproj.data.slot_provenance import parse_motion_text_events_traced
from newproj.data.slot_rewrite import rewrite_slot
```

保留newproj命名空间，可pip安装或使用两个原PYTHONPATH目录。
新profile使用扁平Event和13类稀疏业务槽；来源定位及编辑需独立启用。
local_text可能归一化，原词位置以raw_local_text和Unicode字符范围为准。

1. 确定性纯文本流程，不调用LLM，不读取动作、填时长或改变模型目标。
2. 开发前复用原完整档案中的判断、失败和曝光记录；本精简包没有完整开发数据。
3. 动作名、别名、轻动词和姿态知识沿共同配置维护，不为几个例子堆分支。
4. 编辑按policy、scope、来源与依赖决定；candidate不是许可，新知识不自动获得编辑权限。
5. 换版须重解析、重启worker并隔离缓存/ref，不覆盖历史导出，不自动同步其他项目。
6. 独立留出与开发隔离；论文留出文本不用于改规则。评估汇报按用户决定只展示归一后指标。

## 检查和回滚

```bash
python tools/run_portable_tests.py
python tools/verify_candidate.py
python examples/basic_usage.py
```

历史开发验收为3790项（3778通过、12项expected failure），不是本次重跑数。
本次检查实际结果见releases/parser-20261122/packaging_checks.json。
原10月1日交接留在archive/SEMANTIC_PARSER_HANDOFF_20261001.md供追溯。

用parser-20261122固定本次版本；用before-parser-20261122检出原远端版本。
请在另一目录准备切换，避免覆盖原开发台账和在用安装；原snapshot和论文冻结版本次均未修改。
