# Subagent 隔离规则

隔离目标：候选保持独立，Judge 保持单候选评价，主控不长期持有候选/Judge 细节。

## 候选生成

允许读取：

```text
intent.json
context/
planning.md 或 brainstorm.md
对应分支模板和质量要求
指定 candidate 输出目录
必要源码
```

禁止读取：

```text
candidates/<other_candidate_id>/
evaluations/
fusion/
run_report.md
```

输出：

```text
candidates/candidate_N/
execution_records/candidates/candidate_N.json
```

候选自检通过后，用 `write_execution_record.py --kind candidate` 写 sidecar；`output` 可以不传，由脚本按文档类型推导。不要直接修改 `execution_manifest.json`。

## Judge 评分

允许读取：

```text
intent.json
context/
planning.md 或 brainstorm.md
candidates/<candidate_id>/
评分标准
必要源码
```

禁止读取：

```text
candidates/<other_candidate_id>/
evaluations/<other files>
aggregated_results.*
fusion/
run_report.md
```

输出：

```text
evaluations/candidate_N_judge_M.json
execution_records/judges/candidate_N_judge_M.json
```

Judge 自检通过后，用 `write_execution_record.py --kind judge` 写 sidecar；`output` 可以不传，由脚本按候选和 Judge 推导。不要直接修改 `execution_manifest.json`。

## Planner

`engineering-doc-planner` 只能读取公共上下文和必要源码，不读取候选、评分或融合产物。

输出：

```text
planning.md 或 brainstorm.md
execution_records/stages/planning.json 或 brainstorm.json
```

## Fusion

融合阶段隔离结束，可以读取所有候选和聚合结果。它仍不推进 `run_state.json`。

技术方案分支中，`fusion` 必须由 `fuse-engineering-doc` subagent 产出并写入 `execution_records/stages/fusion.json`；主会话 fallback 不视为有效收口。

## Finalizer

`engineering-doc-finalizer` 可以读取完整 run，用于最终校验、结构修复、`final_validation.md` 和 `run_report.md` 校验记录同步。它不改 winner、不改聚合结果。

技术方案分支中，`final_validation` 必须由 `engineering-doc-finalizer` subagent 产出并写入 `execution_records/stages/final_validation.json`；主会话 fallback 不视为有效收口。
