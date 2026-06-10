# Run Report 模板

```markdown
# 工程文档生成运行报告

## 1. 基本信息

- Run ID
- 文档类型
- 输入摘要
- 运行目录
- 最终产物路径

## 2. 阶段执行情况

| 阶段 | 状态 | 关键产物 | 备注 |
|---|---|---|---|
| 目标识别 |  | `intent.json` |  |
| 上下文准备 |  | `context/` |  |
| 规划/脑暴 |  | `planning.md` 或 `brainstorm.md` |  |
| 候选生成 |  | `candidates/` |  |
| 评分与聚合 |  | `evaluations/aggregated_results.json` |  |
| 融合 |  | `fusion/fusion_notes.md`, `fusion/final/` |  |
| 校验 |  | `final_validation.md`, `<SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py` | 记录首次失败、修复动作和最终通过结果 |
| 报告收口 |  | `run_report.md`, `fusion/final/` | 按实际最终目录更新报告，不使用旧模板文件树 |

## Agent 执行摘要

| 阶段 | 计划执行者 | 计划数量 | 实际 subagent | fallback | 说明 |
|---|---|---:|---:|---:|---|
| 规划/脑暴 | `engineering-doc-planner` | 1 |  |  |  |
| 候选生成 | `generate-technical-solution` 或 `describe-architecture-package` |  |  |  |  |
| 评分 | `evaluate-engineering-doc` |  |  |  |  |
| 融合 | `fuse-engineering-doc` | 1 |  |  |  |
| 最终校验 | `engineering-doc-finalizer` | 1 |  |  |  |

说明：

- 计划数量以 `agent_plan.json` 为准。
- 如果某阶段使用 `main_session_fallback`，必须写明原因、影响和是否建议复跑。
- 如果无 fallback，写“无主会话兜底；计划内 subagent sidecar 均已登记并合并”。

## 3. 候选结果

| Candidate | Score | Judge Count | 备注 |
|---|---:|---:|---|

## 4. Judge Warnings

如果 `aggregated_results.json` 中 `judge_warnings` 非空，必须列出；如果为空，写“无”。

如果 `execution_manifest.json` 中存在 `main_session_fallback` 或 `fallback_events`，也必须在本节列出，并说明：

- 哪些候选或 Judge 不是隔离 subagent 产物。
- fallback 原因。
- 对评分独立性、winner 可信度和后续复跑建议的影响。

## 5. Winner

- 选择结果
- 选择原因
- 分数和主要优势
- 主要短板或风险

## 6. 融合摘要

- 吸收了哪些候选的补充点。
- 哪些内容未吸收及原因。
- 候选之间的冲突如何处理。
- 风险如何保留或缓解。

## 7. 风险与待确认问题

- 来自候选或 Judge 的风险。
- 融合后仍需人工确认的问题。
- 上线、评审、维护方面的注意事项。

## 8. 校验与修复记录

- 必须记录 `validate_engineering_doc_run.py` 的最终执行结果。
- 如果曾经失败，列出失败摘要、修复动作和重跑结果。
- 如果没有失败，写“无失败；最终校验通过”。
- 不要因为最终已通过而删除中间失败记录。

## 9. 最终产物路径

- `fusion/final/`
- 技术方案：`fusion/final/final_solution.md`
- 架构文档：按实际最终目录列出 `README.md`、`AGENTS.md`、`.agent/INDEX.md`、`.agent/catalogs/*.catalog.md` 和主要主题文档；不要手写旧文件名。
```
