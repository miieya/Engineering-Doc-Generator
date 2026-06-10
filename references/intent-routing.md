# 目标识别

判断用户最终要的交付物，而不是只看输入材料名称。

## 类型

| document_type | 适用场景 | 输出 |
|---|---|---|
| `architecture_doc` | 用户想理解现有系统、项目、模块、链路或代码结构。 | 多文件架构文档包。 |
| `technical_solution` | 用户想基于需求、PRD、会议结论或改造目标设计后续实现。 | 技术方案文档。 |
| `needs_clarification` | 无法判断最终交付物。 | 追问一个关键问题。 |

## 判断原则

- “现有系统如何工作”优先判为 `architecture_doc`。
- “未来如何实现/改造/落地”优先判为 `technical_solution`。
- 同时包含现状理解和改造目标时，看最终交付物。如果最终要评审实现方案，判为 `technical_solution`，并在方案中包含轻量现状分析。
- 如果当前仓库和目标范围明确，架构文档分支不要追问 PRD 或会议纪要。

## intent.json

输出到 run 根目录：

```json
{
  "run_id": "<RUN_ID>",
  "document_type": "architecture_doc",
  "confidence": "high",
  "reason": "用户要求解释现有项目架构",
  "minimum_context_ready": true,
  "missing_context": [],
  "assumptions": [],
  "next_stage": "context_collection"
}
```
