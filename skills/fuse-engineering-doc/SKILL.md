---
name: fuse-engineering-doc
description: >-
  工程文档融合与报告 Skill。读取候选、评分聚合结果和高价值补充点，生成最终多文件
  架构文档包或最终技术方案，以及 run_report。只负责融合，不负责候选评分。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Fuse Engineering Doc

你只负责融合、生成最终产物和生成 run_report 初稿，不负责评分，也不负责推进 run_state。

## 输入

读取：

- `intent.json`
- `context/`
- `planning.md` 或 `brainstorm.md`
- `candidates/`
- `evaluations/aggregated_results.json`
- `references/fusion-architecture-doc.md` 或 `references/fusion-technical-solution.md`
- `references/fusion-guidelines.md`
- `references/run-report-template.md`
- `prompts/fuse-candidates.md`

## 标准流程

1. 读取聚合结果，确认 winner。
2. 读取所有候选、`high_value_points_by_candidate`、`risk_notes_by_candidate` 和 `judge_warnings`。
3. 以 winner 为主体，吸收高价值、无冲突、有依据的补充，并记录未吸收原因。
4. 输出固定结构的 `fusion_notes.md` 和最终文档到 `fusion/final/`。
5. 按 `run-report-template.md` 生成完整 `run_report.md` 初稿；随后用 `render_agent_summary.py --update-report` 补齐 Agent 执行摘要。
6. 对最终包做自检并运行 `python3 <SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py --run-dir <RUN_DIR>`。如果失败，先修复 `fusion_notes.md`、`run_report.md`、`fusion/final/`、内部 `.md` 引用、catalog 文件名或报告文件树。
7. 自检通过后写 stage sidecar：

   ```bash
   python3 <SKILL_ROOT>/scripts/write_execution_record.py \
     --run-dir <RUN_DIR> \
     --kind stage \
     --stage-name fusion \
     --execution-mode subagent \
     --agent fuse-engineering-doc \
     --auto-validate \
     --notes "<简短融合与自检结论>"
   ```

8. 交回总控推进；后续 `engineering-doc-finalizer` 会复跑同一脚本并把结果写入 `final_validation.md`。

## 融合约束

- 以 winner 为主体。
- 只吸收高价值、无冲突、有依据的补充。
- 不拼接、不平均化所有候选。
- 保留并处理 `risk_notes`；有 `judge_warnings` 时必须写入报告。
- `fusion_notes.md` 必须按 `prompts/fuse-candidates.md` 的固定结构逐字保留 6 个二级标题，并记录主文档选择、吸收点、未吸收内容、冲突处理、风险保留和待确认问题。
- `run_report.md` 必须完整保留 `run-report-template.md` 的 9 个标准二级章节，并额外包含 `## Agent 执行摘要`；融合阶段就要写初稿。
- `Agent 执行摘要` 以 `render_agent_summary.py` 为准，主控会在 finalization/complete_run 时刷新。
- 架构文档最终仍保持多文件包。
- 架构文档融合时必须保持 Catalog/Docs 分工：Catalog 做领域选择器，Docs 做深度解释，并保留 `.agent/INDEX.md` 的 Coverage Matrix。
- 技术方案最终保持单个自包含文件，正文不得出现 `candidate_*`、`winner`、`吸收自`、`来源候选`、`融合阶段`、`候选遗漏` 等生成过程词；候选来源和吸收理由只写入 `fusion_notes.md`、`run_report.md`。
- 后续 `final_validation` 阶段由 `engineering-doc-finalizer` 处理；`report` 阶段只根据该记录更新 `run_report.md` 的校验与修复记录、确认最终产物路径，不重新融合。
- `run_report.md` 初稿可以保留“待 final_validation 阶段更新”，但不得遗漏 9 个标准章节和 `Agent 执行摘要`；后续 finalizer 会清除占位状态。
