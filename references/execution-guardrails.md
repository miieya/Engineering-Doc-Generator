# 执行保障

只保留脚本入口和恢复规则。

## 核心文件

- `run_state.json`：当前阶段。
- `agent_plan.json`：计划内 agent、数量、required sidecars、fallback 策略。
- `execution_manifest.json`：canonical 审计文件。
- `execution_records/`：sidecar 写入区。

## 恢复顺序

1. `python3 <SKILL_ROOT>/scripts/next_action.py --run-dir <RUN_DIR>`
2. 按输出补缺失 sidecar 或修复当前阶段产物
3. `python3 <SKILL_ROOT>/scripts/advance_current_stage.py --run-dir <RUN_DIR>`

## 写 sidecar

- 候选 / Judge / stage 统一用 `write_execution_record.py`
- 候选和 Judge 推荐 `--auto-validate`
- 不能直接改 `execution_manifest.json`

## 失败原则

- 标准模式优先补缺，不自动降级。
- 允许 `main_session_fallback`，但必须带 `fallback_reason` 并进入 manifest。
- `technical_solution` 的 `fusion` 和 `final_validation` 不允许 `main_session_fallback` 通过；失败时补跑对应 subagent。
- 新 run 进入下一阶段前，`agent_plan.json` 声明的 required sidecars 必须存在，或 canonical manifest 已有对应 fallback 记录。
- `next_action.py --format json` 可用于压缩上下文后的恢复。

## 报告收口

- `render_agent_summary.py --update-report` 负责同步 `run_report.md` 的 Agent 摘要。
- `complete_run.py` 在收口前会重新合并 report 并刷新摘要。
- `final_validation.md` 记录最终校验命令、首次失败、修复动作和最终结果。
