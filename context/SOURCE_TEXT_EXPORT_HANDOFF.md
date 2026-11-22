# SOURCE-TEXT-EXPORT-01.v1 使用与增量交接

2026-10-22，代码父f9508cc，tag `source-text-export-01-v1`。
这是导出组件更新，抽取运行仍NOMINAL-SPAN-01.v1，CURRENT不换；不是原库/正式6717271
部署。完整说明USAGE/USAGE_zh §41，验收与残留看SOURCE_TEXT_EXPORT_STATUS。
先在新进程执行`python -S tools/verify_candidate.py --root .`核37文件/实际导入来源，
返回`source_text_export_checked=true`和本组件版本。整个候选文件清单一起复制，不能只
复制exporter到旧Parser目录。其私有对齐helper受清单hash及运行fingerprint共同固定。

## 开关及输出

```bash
python tools/export_humanml3d_text_events.py \
  --texts-dir /path/to/HumanML3D/texts \
  --output /path/to/new_exports/events_source_v1.jsonl \
  --event-profile slot_lean_v2 --generic-body-motion modifier --include-source-text
```

API为`export_dataset(..., include_source_text=True)`，默认False。默认JSONL与冻结父
导出器逐字节相同，不附新字段，schema不变。新模式schema为原值加`.source_text.v1`，
lean v2即`humanml3d.text_events.slot_lean.v2.source_text.v1`，不是把slot schema改了。

记录级新增`source_text_alignment`：

- `status`: `aligned`或`unaligned`；
- `reason_code`: `caption_token_alignment_verified`或`caption_token_alignment_failed`。

每个导出Event只新增两个traced同名字段：

- `raw_local_text`: 原caption窗口字符串；无法对齐为None/JSON null；
- `raw_local_caption_span`: caption内Unicode码点半开`[start,end)`；无法对齐为None。

`local_text`仍是规范化token视图。`local_start/end`及trigger_local_*仍token闭区间，
不能把它们拿到raw字符串直接定位；不增加normalized_local_text别名、slot或新图。
例：caption `A person holds walking sticks.`，local_text=`hold walk sticks`，
raw_local_text=`holds walking sticks`，raw span=`[9,29]`。原wordform/标点/空格原样
回切，但窗口边缘标点不保证包含；不是独立完整句、论元自足或可编辑许可证明。

manifest的`source_text.schema=motion.event_source_text.v1`，声明基础schema、两视图/
坐标字段、不可对齐行为、对齐/located计数及组件版本；parser_settings显式记录True，
parser_runtime与slot_provenance.py源hash一起保存。只做一次普通Parser解析，复用
traced的_alignment；不输出全部provenance/context/ref。导出中的e0编号不是可直接
传给rewrite_slot的event_ref，也不是跨版本稳定标识；编辑须重建完整traced context。

## 可运行API示例（仅临时构造fixture）

导入环境须含`tools`、`modified_tree/datasets`、`modified_tree/common/data_utils`。

```python
import json
from pathlib import Path
import tempfile
from export_humanml3d_text_events import export_dataset

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    texts = root / "texts"
    texts.mkdir()
    (texts / "000001.txt").write_text("A person holds walking sticks.\n", encoding="utf-8")
    output = root / "events.jsonl"
    manifest = export_dataset(
        texts_dir=texts, output_path=output, manifest_path=root / "events.manifest.json",
        open_vocab=True, use_caption_nlp=True, dataset_version="demo", limit=None, force=False,
        event_profile="slot_lean_v2", generic_body_motion="modifier", include_source_text=True)
    row = json.loads(output.read_text(encoding="utf-8"))
    event = row["events"][0]
    assert event["local_text"] == "hold walk sticks"
    assert event["raw_local_text"] == "holds walking sticks"
    a, b = event["raw_local_caption_span"]
    assert row["caption"][a:b] == event["raw_local_text"]
    assert manifest["source_text"]["schema"] == "motion.event_source_text.v1"
```

## 拒绝与使用边界

不对齐保留null，不用规范化串冒充原文。合法外部tags只在legacy原支持模式使用；
role/macro/lean仍要求caption NLP，空caption+tags非法时原理由不变。没有新通用输入
许可、语义修复或人工准确率承诺。运行Parser的Event.to_dict及traced返回结构均未变。

正负同时选择raw或normalized，不混配。side的event_local成功：raw负例取
`result.rewritten_local_text`，normalized负例取`result.local_event['local_text']`。
manner_literal_v1按原caption接口成功：分别取`result.updated_event.raw_local_text`
与`result.updated_event.event['local_text']`；不新开放manner的event_local。先检查status，
失败不可拼造负例。caption模式也适用于原已授权side；本组件不改变任何编辑policy。

新模式任何profile都拒`--force`、已有输出/manifest/临时文件、重合路径及输入目录内
输出。默认manifest为output旁的`<stem>.manifest.json`。输出必须在源目录外且选新路径。
同目录hardlink发布不覆盖晚到目标；不支持hardlink的文件系统会明确失败，不退回覆盖。
两个文件不是跨文件原子事务；若manifest发布冲突/中断，可能留一个完整数据文件，
但不能作为完成导出。消费者先检查manifest存在、解析成功、output sha256匹配；失败
保留现场，换一组新路径，不覆盖/清理他人文件。本组件不修改源caption或正式库。

需要完整原始行（含前后空白/外部tags）时按source_file/source_line_idx/source_line_sha256
回源，不能认为caption包含整行；caption已strip。需要完整自然句/精确语义仍需原caption
和独立验证。重复词按span而非find定位，编辑后重建context/ref/span，不复用旧坐标。

升级要显式选择新导出目录、重建相关cache/context/ref并重启worker；正式冻结实验用旧
视图不等于自动无效，不能单边更换负文本。候选接入不等于下游已升级，部署另议。
回退代码可用f9508cc或text-fidelity-study-01-v1；人工/gold/曝光/Run记录不随代码回滚。
