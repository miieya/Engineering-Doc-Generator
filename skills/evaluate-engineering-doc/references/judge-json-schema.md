# Judge JSON Schema

Judge 必须输出结构化评分，字段与 rubric 一一对应。`module`、`criteria`、`template_anchor`、`weight` 必须从对应 rubric leaf 逐字带出，便于脚本校验；其中 `template_anchor` 是质量维度参考锚点，不要求候选使用同名标题。质量判断体现在 `score`、`reasoning`、`evidence`、`high_value_points` 和 `risk_notes`。

```json
{
  "metadata": {
    "run_id": "<RUN_ID>",
    "document_type": "architecture_doc",
    "candidate_id": "candidate_1",
    "judge_id": "judge_1",
    "judge_model": "gpt-5.5",
    "timestamp": "2026-05-15T00:00:00+08:00"
  },
  "rubric_scores": [
    {
      "path": "0.0",
      "module": "entry_navigation",
      "criteria": "文档包是否先给出清晰导航...",
      "template_anchor": "## 1. 摘要与决策快照",
      "score": 4,
      "weight": 3,
      "reasoning": "理由",
      "evidence": ["证据 1", "证据 2"]
    }
  ],
  "strengths": [],
  "weaknesses": [],
  "high_value_points": [],
  "risk_notes": [],
  "overall_comment": "整体评价"
}
```

技术方案使用同一结构，只是 `document_type` 和 leaf 字段来自 `scoring-technical-solution.json`：

```json
{
  "metadata": {
    "run_id": "<RUN_ID>",
    "document_type": "technical_solution",
    "candidate_id": "candidate_1",
    "judge_id": "judge_1",
    "judge_model": "gpt-5.5",
    "timestamp": "2026-05-15T00:00:00+08:00"
  },
  "rubric_scores": [
    {
      "path": "2.0",
      "module": "solution_design_and_tradeoffs",
      "criteria": "总体方案、取舍和关键设计是否清晰可评审",
      "template_anchor": "## 1. 摘要与决策快照 / ## 4. 方案设计与改造点",
      "score": 4,
      "weight": 3,
      "reasoning": "理由",
      "evidence": ["## 4. 方案设计与改造点说明了请求入口、数据读取和权限影响"]
    }
  ],
  "strengths": [],
  "weaknesses": [],
  "high_value_points": [],
  "risk_notes": [],
  "overall_comment": "整体评价"
}
```

## 约束

- `score` 必须是 `1-5` 整数。
- `weight` 必须与 rubric 文件一致。
- `rubric_scores` 必须覆盖 rubric 中全部 leaf。
- `metadata.document_type` 必须与 rubric 的 `document_type` 一致。
- `evidence` 必须是非空数组，元素可以是候选实际章节、代码路径、符号、需求点或简短依据描述；候选实际标题可以不同于 `template_anchor`。
- 不要输出总分。
- `high_value_points` 供后续融合使用。

## 可选字段结构建议

`high_value_points` 和 `risk_notes` 可以为空。非空时推荐使用对象，至少包含 `detail`：

```json
{
  "detail": "值得吸收或需要复核的具体内容",
  "location": "candidate_1/solution.md#总体方案",
  "reason": "为什么重要"
}
```
