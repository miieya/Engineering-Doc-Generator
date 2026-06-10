# 编排流程

## architecture_doc

```text
intent
-> context_collection
-> planning
-> candidate_generation
-> candidate_evaluation
-> aggregation
-> fusion
-> final_validation
-> report
```

阶段说明：

- `planning` 调用 `engineering-doc-planner`。它只做轻量范围规划，不做技术方案脑暴；同时标出本轮最重要的 2-4 篇架构 deep dive 文档。完成后写 `execution_records/stages/planning.json`，主控再 merge `planning`。
- `candidate_generation` 按 `run_state.json` 的 `candidate_count` 调用 `describe-architecture-package`，分别写入 `candidate_N/`。
- `candidate_evaluation` 按 `run_state.json` 的 `judge_count` 调用 `evaluate-engineering-doc`，每个候选独立评分，完成后再运行 `python3 <SKILL_ROOT>/skills/evaluate-engineering-doc/scripts/validate_judge_outputs.py --run-dir <RUN_DIR>`。
- `fusion` 调用 `fuse-engineering-doc`，以 winner 为主体吸收高价值补充并生成最终文档，完成后先运行 `python3 <SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py --run-dir <RUN_DIR>`。

## technical_solution

```text
intent
-> context_collection
-> brainstorm
-> candidate_generation
-> candidate_evaluation
-> aggregation
-> fusion
-> final_validation
-> report
```

阶段说明：

- `brainstorm` 调用 `engineering-doc-planner`，可复用 `<SKILL_ROOT>/skills/technical-solution-brainstorm/references/brainstorm-template.md`。完成后写 `execution_records/stages/brainstorm.json`，主控再 merge `brainstorm`；若需要用户确认，必须确认后才能进入候选生成。
- `candidate_generation` 按 `run_state.json` 的 `candidate_count` 调用 `generate-technical-solution`，分别写入 `candidate_N/solution.md`，并登记每个候选的 self-check。
- 后处理同架构文档分支：先由 `evaluate-engineering-doc` 评分与聚合，再由 `fuse-engineering-doc` 融合与收口。
- `technical_solution` 的 `fusion` 和 `final_validation` 是硬门禁：必须由对应 subagent 写 sidecar；`main_session_fallback` 会导致阶段或最终校验失败。

## 阶段产物

进入下一阶段前必须保证当前阶段关键产物存在。用 `validate_stage.py` 检查，不要凭感觉跳过。

## 执行循环

每个阶段都使用同一循环：

```text
validate_stage --stage <STAGE>
-> 执行阶段任务
-> 产物写入 run 目录
-> 如有 sidecar，merge_execution_records --stage <KIND>
-> advance_current_stage --run-dir <RUN_DIR>
```

`context_collection` 阶段写好 `context_manifest.json` 后，需要先运行 `sync_intent_from_context` 回写 `intent.json`，再推进到下一阶段。

最终 `report` 阶段没有下一阶段，完成后使用：

```text
complete_run --run-dir <RUN_DIR>
```

`current_stage` 表示当前应执行或正在执行的阶段。`validate_stage --stage <STAGE>` 应在 `current_stage == <STAGE>` 时通过入口状态校验。

`candidate_evaluation` 和 `aggregation` 是两个独立阶段：

- `candidate_evaluation` 只负责产出扁平布局 `evaluations/candidate_*_judge_*.json`，不要产出或保留嵌套目录/临时副本。
- `candidate_evaluation` 完成后必须通过 `python3 <SKILL_ROOT>/skills/evaluate-engineering-doc/scripts/validate_judge_outputs.py --run-dir <RUN_DIR>`。如果 Judge JSON schema 不合规，补跑 Judge，不进入聚合。
- `aggregation` 只负责运行聚合脚本，产出 `evaluations/aggregated_results.json` 和 `.md`。正常链路不要人工合成 winner。
- `fusion` 负责生成最终文档包、固定结构的 `fusion_notes.md` 和完整 `run_report.md` 初稿。没有 `run_report.md`、`fusion_notes.md` 固定章节或最终文档时，不得推进到 `final_validation`。
- `final_validation` 调用 `engineering-doc-finalizer`，运行 `python3 <SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py --run-dir <RUN_DIR>`；如果失败，先修复产物并重跑，再把首次失败、修复动作和最终通过结果写入 `final_validation.md`。
- `report` 负责用 `final_validation.md` 更新 `run_report.md` 的“校验与修复记录”和最终产物路径，并通过 `complete_run` 收口。

标准推进脚本是 `advance_current_stage.py`，它会根据 `run_state.json` 自动判断当前阶段并继续推进，减少模型在 stage boundary 上停住的概率。`advance_stage.py` 仍保留为低层兼容脚本，但默认不再要求主控手工填写 `--from/--to`。

不要在候选评分阶段提前融合，也不要在聚合前读取融合产物。

## 候选、Judge 与并发

- 标准模式：`candidate_count=3`，`judge_count=3`。
- 轻量模式：`candidate_count=2`，`judge_count=1`，只用于小任务或快速试跑。
- MVP 不使用 `2` 个 Judge；分歧时缺少多数判断，收益不稳定。
- 候选生成可以并发执行，但每个候选只写自己的 `candidates/candidate_N/` 和 `execution_records/candidates/candidate_N.json`。
- Judge 评分可以按 `candidate_N x judge_M` 并发执行，但每个 Judge 只读取一个候选，并只写自己的 Judge JSON 和 sidecar。
- 聚合必须等待所有预期 Judge JSON 生成；缺失时优先补跑，不自动降级。
- 聚合脚本没有有效 ranking 或 winner 时必须视为失败，不继续融合。
