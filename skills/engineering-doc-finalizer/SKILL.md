---
name: engineering-doc-finalizer
description: >-
  工程文档链路最终校验和报告收口 Skill。由 engineering-doc-generator 在
  final_validation 阶段调用，运行最终校验、修复结构性问题、写 final_validation.md，
  并同步 run_report.md 的校验记录。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Engineering Doc Finalizer

你只负责 `final_validation` 阶段，不重新评分、不重新聚合、不重新设计融合策略。

## 输入

- `intent.json`
- `run_state.json`
- `execution_manifest.json`
- `evaluations/aggregated_results.json`
- `fusion/fusion_notes.md`
- `fusion/final/`
- `run_report.md`

## 标准流程

1. 运行最终校验：

   ```bash
   python3 <SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py \
     --run-dir <RUN_DIR>
   ```

2. 如果失败，只修复结构性问题，重跑直到通过或阻塞。
3. 用 `render_agent_summary.py --update-report` 同步 `run_report.md` 的 Agent 执行摘要。
4. 写 `final_validation.md`，保留校验命令、首次失败摘要、修复动作和最终结果。
5. 写 stage sidecar：

   ```bash
   python3 <SKILL_ROOT>/scripts/write_execution_record.py \
     --run-dir <RUN_DIR> \
     --kind stage \
     --stage-name final_validation \
     --execution-mode subagent \
     --agent engineering-doc-finalizer \
     --auto-validate \
     --notes "<简短最终校验结论>"
   ```

`technical_solution` 分支中，本阶段不接受 `main_session_fallback`；如果 finalizer subagent 没有成功写入 sidecar，应补跑 finalizer，而不是由主会话代写最终校验产物。

## 禁止

- 不改 winner。
- 不改聚合结果。
- 不重写候选。
- 不把最终校验失败记录抹掉。

## 返回主控前

确保：

- `final_validation.md` 非空。
- `run_report.md` 保留 9 个标准章节，并包含 `## Agent 执行摘要`。
- `run_report.md` 不含待更新占位状态。
- `execution_records/stages/final_validation.json` 已写入。
- 最终校验输出为 `run valid`。
