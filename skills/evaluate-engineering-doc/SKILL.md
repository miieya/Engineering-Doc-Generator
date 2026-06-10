---
name: evaluate-engineering-doc
description: >-
  工程文档候选评分 Skill。只负责对单个候选做结构化 rubric 评分、输出 Judge JSON，
  以及对多个 Judge 结果做校验和聚合。适用于架构文档和技术方案两类候选。
  标准模式每候选 3 个 Judge，轻量模式每候选 1 个 Judge；leaf 使用 1-5 分制。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Evaluate Engineering Doc

你只负责单候选评分、Judge 校验和聚合，不负责融合，也不负责写 `execution_manifest.json`。

## 输入

读取：

- `intent.json`
- `context/`
- `planning.md` 或 `brainstorm.md`
- `candidates/<candidate_id>/`
- `references/scoring-guidelines.md`
- `references/scoring-architecture-doc.json` 或 `references/scoring-technical-solution.json`
- `references/judge-json-schema.md`
- `prompts/judge-candidate.md`
- 必要源码

## 标准流程

1. 单候选 Judge 读取对应 rubric，输出 `rubric_scores`。
2. Judge subagent 只写自己的 `evaluations/candidate_N_judge_M.json`，然后用 `python3 <SKILL_ROOT>/skills/evaluate-engineering-doc/scripts/validate_judge_outputs.py --run-dir <RUN_DIR> --file <JUDGE_JSON>` 自检。
3. Judge 的执行来源先写 sidecar，再由主控合并到 `execution_manifest.json`。
4. 所有 Judge 完成后，主流程运行 `python3 <SKILL_ROOT>/skills/evaluate-engineering-doc/scripts/validate_judge_outputs.py --run-dir <RUN_DIR>` 校验整目录。
5. 只有所有预期 Judge JSON 校验通过后，才运行 `aggregate_candidate_scores.py --run-dir <RUN_DIR>`。
6. 聚合脚本过滤非当前 `document_type` 的 JSON，按 `run_state.json` 的 `judge_count` 检查 Judge 数量；多个 Judge 时对同一候选的 leaf 取 median，并计算候选总分。

## 评分约束

- 每个 leaf 用 `1-5` 分，不使用 0/1。
- 节点粒度保持粗一些，让 Agent 自主判断。
- leaf 是质量维度，不要求候选使用固定模板标题；Judge 应在候选的实际目录中寻找对应内容。
- rubric 定义评价方向，不定义唯一正确写法。
- 模型不计算总分。
- 多个 Judge 时，`median` 是叶子聚合默认规则。
- `evidence` 必须非空，便于复盘和融合。
- 聚合脚本不得用默认低分掩盖缺失 leaf；缺失、错类型或结构异常应进入 `judge_warnings`。
- 如果 Judge 缺失，优先补跑缺失 Judge；不要在未说明的情况下把标准模式降级成轻量模式。
- Judge JSON 必须使用 `metadata + rubric_scores[]` 标准结构；自由格式的 `rubric`、`summary` 或人工评分表不能进入聚合。
- Judge JSON 只允许使用扁平文件名 `evaluations/candidate_N_judge_M.json`。不要输出嵌套目录 `evaluations/candidate_N/judge_M.json`，也不要保留临时兼容副本。
- 正常链路必须使用 `aggregate_candidate_scores.py` 产出 `aggregated_results.json/md`。人工聚合只允许作为异常兜底，并且不能替代后续对 schema 或脚本的修复。
- 主会话兜底的 Judge JSON 必须在 sidecar 和 canonical manifest 中都显式标记为 `main_session_fallback`。
- `execution_manifest.json` 由主控合并生成，不由 Judge 直接编辑。

## 输出

评分输出写入：

```text
docs/engineering-doc-runs/<RUN_ID>/evaluations/<candidate_id>_<judge_id>.json
docs/engineering-doc-runs/<RUN_ID>/evaluations/aggregated_results.json
docs/engineering-doc-runs/<RUN_ID>/evaluations/aggregated_results.md
```
