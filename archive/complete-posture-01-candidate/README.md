# 未启用的完整姿态候选

source.patch保留30f1350b→23f92abb在modified_tree中的原始差异，包含5个运行/配置文件以及开发测试变化。
默认发行代码仍来自30f1350b。候选的正式编辑、反馈/E1回放和隔离发行未完成，不能将其当作已发布功能。
STATUS.md是原开发记录，里面的相对实验链接只适用于原工作区，本包不提供这些实验夹具。

需要恢复候选时，应在新的开发工作树中保留稳定基线，结合原完整开发档案应用并验收。
仅核对运行补丁可用：

```bash
git apply --check --include='modified_tree/common/event_processing/data/*' \
  --include='modified_tree/common/event_processing/configs/*' \
  archive/complete-posture-01-candidate/source.patch
```

完整patch中的开发测试依赖原工作区资产，不应在精简发行包中直接应用并视为已验收。
