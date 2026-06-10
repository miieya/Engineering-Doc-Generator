# 运行目录

所有中间产物和最终产物保留在同一个 run 目录。用户显式指定目录时以用户目录为准；相对路径按当前工作目录解析。

默认目录：

```text
docs/engineering-doc-runs/<RUN_ID>/
├── intent.json
├── run_state.json
├── agent_plan.json
├── execution_manifest.json
├── context/
│   └── context_manifest.json
├── planning.md                  # architecture_doc
├── brainstorm.md                # technical_solution
├── candidates/
│   ├── candidate_1/
│   ├── candidate_2/
│   └── candidate_3/
├── evaluations/
│   ├── candidate_1_judge_1.json
│   ├── aggregated_results.json
│   └── aggregated_results.md
├── execution_records/
│   ├── candidates/
│   │   └── candidate_1.json
│   ├── judges/
│   │   └── candidate_1_judge_1.json
│   ├── stages/
│   │   ├── planning.json
│   │   └── brainstorm.json
│   └── fallback_events.jsonl
├── fusion/
│   ├── fusion_notes.md
│   └── final/
├── final_validation.md
└── run_report.md
```

`execution_manifest.json` 是 canonical 审计文件。Subagent 不直接修改它，而是写 `execution_records/` sidecar；主控运行 `merge_execution_records.py` 后，阶段校验才读取 canonical manifest。

`agent_plan.json` 是调度计划，说明每个阶段应该由谁执行、启动多少个 agent、需要哪些 sidecar。它不替代 `execution_manifest.json`。

## context_manifest.json

只记录来源索引和最小上下文状态：

- `minimum_context_ready`
- `sources[]`：每个来源至少包含 `type`、`title`、`description`
- `missing_context[]`
- `assumptions[]`
- `conflicts[]`

如果 `conflicts[].needs_user_confirmation = true`，不要继续推进。

## run_state.json

记录阶段状态和恢复执行信息：

- `current_stage` / `next_stage`
- `stage_status`
- `completed_stages`
- `stage_artifacts`
- `stage_started_at` / `stage_completed_at`
- `candidate_count` / `judge_count`
- `warnings` / `last_error`

恢复执行时运行 `next_action.py --run-dir <RUN_DIR>`。
如果输出提示继续推进，标准完成命令是 `advance_current_stage.py --run-dir <RUN_DIR>`，而不是手工拼 `--from/--to`。

## agent_plan.json

新建 run 会生成 v1 agent plan：

- `mode`：`standard` 或 `lightweight`
- `candidate_count` / `judge_count`
- `stages[]`
  - `stage`
  - `executor_type`
  - `skill`
  - `agent_count`
  - `agent_ids`
  - `parallelizable`
  - `required_sidecars`
  - `fallback_allowed`

`validate_stage.py` 在推进到后续阶段前会检查已完成阶段的 `required_sidecars`。缺失时不能推进，除非 `execution_manifest.json` 已有对应 `main_session_fallback` 且包含 `fallback_reason`。

恢复执行时用 `next_action.py` 查看当前阶段要启动的 agent 清单和缺失 sidecar。

## execution_records/

Sidecar 记录是 subagent 的唯一写入目标：

- 候选：`execution_records/candidates/candidate_N.json`
- Judge：`execution_records/judges/candidate_N_judge_M.json`
- Planner：`execution_records/stages/planning.json` 或 `brainstorm.json`
- Fusion：`execution_records/stages/fusion.json`
- Finalizer：`execution_records/stages/final_validation.json`
- Report：`execution_records/stages/report.json`
- fallback：`execution_records/fallback_events.jsonl`

写入推荐使用：

```bash
python3 <SKILL_ROOT>/scripts/write_execution_record.py ...
```

合并推荐使用：

```bash
python3 <SKILL_ROOT>/scripts/merge_execution_records.py \
  --run-dir <RUN_DIR> \
  --stage <candidate_generation|candidate_evaluation|brainstorm|planning|fusion|final_validation|report|fallback_events|all>
```

## execution_manifest.json

当前新建 run 使用 v3 schema；v2 历史 run 仍兼容：

- `brainstorm`
- `candidate_generation.expected[]`
- `candidate_generation.runs[]`
- `candidate_evaluation.expected[]`
- `candidate_evaluation.runs[]`
- `fallback_events[]`
- `stage_records{}`：v3 起记录 `planning/brainstorm/fusion/final_validation/report` 等阶段执行者与自检信息

`validate_stage.py` 和 `validate_engineering_doc_run.py` 只信 `execution_manifest.json`，不直接读取 sidecar。

## final_validation.md

由 `engineering-doc-finalizer` 生成，记录：

- 最终校验命令。
- 首次失败摘要；无失败写“无”。
- 修复动作；无修复写“无”。
- 最终重跑结果。

`run_report.md` 的「校验与修复记录」必须与它一致。
