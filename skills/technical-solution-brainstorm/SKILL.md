---
name: technical-solution-brainstorm
description: >-
  技术方案分支的轻量脑暴 Skill。基于 PRD、需求、会议结论、上下文和代码初判，
  生成 brainstorm.md，帮助后续候选方案明确目标、非目标、约束、假设、风险和方案评价重点。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Technical Solution Brainstorm

这是 planner 级能力，只服务 `technical_solution` 分支。目标是把需求整理成后续候选方案可直接消费的 `brainstorm.md`，而不是直接写技术方案。

## 输入

读取：

- `intent.json`
- `context/`
- 必要源码或项目规范
- `references/brainstorm-template.md`

如果主需求来自飞书/外部链接，优先用 `lark-cli` 读取并保存可用的完整正文；若只能获得摘要或局部内容，必须在 `brainstorm.md` 的输入摘要、Assumption Grill 和待确认问题中明确标注“需求正文未完整保留”，并降低对字段、口径和接口边界的确定性表达。

## 输出

写入：

```text
docs/engineering-doc-runs/<RUN_ID>/brainstorm.md
```

主控现在优先使用 `engineering-doc-planner` 来承载这一步；本 skill 保留为可复用参考入口。

## 内部流程

1. **Context Intake**：读取需求、PRD、会议结论、`context/` 和必要项目规范，识别输入来源和缺口。
2. **Requirement Framing**：提炼目标、非目标、验收点、业务规则、数据口径和权限边界。
3. **Decomposition Check**：判断需求是否包含多个独立子需求；如过大，建议拆分并标出优先顺序。
4. **Engineering Impact Scan**：初判接口、数据、权限、配置、异常、测试、上线和项目规范影响。
5. **Assumption Grill**：主动挑战会改变方案方向的假设，区分阻塞问题、可继续假设和可通过代码调研解决的问题。
6. **Confirmation Gate**：如果存在会改变技术路线、接口边界、数据语义、权限安全或实施范围的问题，必须先向用户提出 1-3 个问题；如果判断可以继续，必须写明为什么不需要提问。
7. **Option Sketching**：给出 1-3 个可行方向、适用条件、取舍和推荐方向；不要人为制造 Plan A/B/C 风格候选。
8. **Generation Brief**：产出后续 `generate-technical-solution` 必须覆盖的重点、待调研代码、关键决策和风险。

## 原则

- 不是固定问卷。
- 信息足够时自动生成脑暴结果。
- 信息不足但不阻塞时写入 assumptions 并继续。
- 缺失信息会明显改变技术路线、接口边界、数据语义、权限安全或实施范围时，最多追问 1-3 个问题。
- 如已追问并获得用户回复，必须先把回复摘要写回 `brainstorm.md` 的“已获得的用户回复摘要”，再写 `execution_records/stages/brainstorm.json`。
- 是否追问先写入 `execution_records/stages/brainstorm.json`，再由主控合并进 `execution_manifest.json`：`confirmation_required`、`asked_user`、`questions`、`user_response_summary` 或 `rationale`。三处口径必须一致。
- 脑暴结论要服务后续候选生成和评分，不要写成散乱想法。
- 能从代码或上下文判断的问题先调研，不要转嫁给用户。
- 可行方向用于明确取舍和关注点，不用于给候选生成器分配固定角色。

## 追问策略

必须追问的阻塞问题：

- 需求目标、验收标准或业务规则相互冲突。
- 接口边界、数据口径、权限范围会决定完全不同方案。
- 上线范围、兼容要求或回滚约束不明确且影响技术路线。

不追问，写入 assumptions 后继续：

- 不影响主方案方向的小细节。
- 可在实现前二次确认的问题。
- 可以通过代码调研或项目规范推断的问题。
