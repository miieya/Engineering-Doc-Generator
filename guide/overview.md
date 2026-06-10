# Engineering Doc Generator Overview

`engineering-doc-generator` 是一个用于生成工程文档的 Skill 包。它把一次文档生成拆成多个可审计阶段：收集上下文、生成候选、独立评分、聚合、融合、最终校验和报告收口。

## Read This First

本文档是使用指南，可能滞后于实际实现。修改、排查或分发前，请以当前 Skill 包中的 `SKILL.md`、`references/`、`prompts/` 和 `scripts/` 为准，并用校验脚本确认。

## What It Generates

- `technical_solution`：基于 PRD、需求、会议结论或变更目标，生成可评审、可落地的技术方案。
- `architecture_doc`：基于现有项目、模块、链路或代码结构，生成适合沉淀为 Wiki 的架构文档包。

默认输出目录：

```text
docs/engineering-doc-runs/<RUN_ID>/
```

最终产物通常在：

```text
<RUN_DIR>/fusion/final/
<RUN_DIR>/run_report.md
<RUN_DIR>/final_validation.md
```

## How It Works

总流程：

```mermaid
flowchart TD
    U["User Request"] --> I["Intent Routing"]
    I --> C["Context Collection"]
    C --> P{"Document Type"}

    P -->|technical_solution| B["Brainstorm\nengineering-doc-planner subagent"]
    P -->|architecture_doc| PL["Planning\nengineering-doc-planner subagent"]

    B --> CG["Candidate Generation\nN candidate subagents"]
    PL --> CG

    CG --> CE["Candidate Evaluation\nN x M Judge subagents"]
    CE --> A["Aggregation\norchestrator script"]
    A --> F["Fusion\nfuse-engineering-doc subagent"]
    F --> V["Final Validation\nengineering-doc-finalizer subagent"]
    V --> R["Run Report + Completed Run"]

    CG -. sidecars .-> M["execution_manifest.json"]
    CE -. sidecars .-> M
    F -. stage record .-> M
    V -. stage record .-> M
    R --> O["fusion/final/\nrun_report.md\nfinal_validation.md"]
```

技术方案链路：

```mermaid
flowchart LR
    I["intent"] --> C["context_collection"]
    C --> B["brainstorm"]
    B --> CG["candidate_generation"]
    CG --> CE["candidate_evaluation"]
    CE --> A["aggregation"]
    A --> F["fusion"]
    F --> V["final_validation"]
    V --> R["report"]

    B -. "planner subagent" .-> BR["brainstorm.md"]
    CG -. "generate-technical-solution subagents" .-> CS["candidates/candidate_N/solution.md"]
    CE -. "Judge subagents" .-> JS["evaluations/candidate_N_judge_M.json"]
    F -. "fusion subagent" .-> FS["fusion/final/final_solution.md"]
    V -. "finalizer subagent" .-> FV["final_validation.md"]
```

架构文档链路：

```mermaid
flowchart LR
    I["intent"] --> C["context_collection"]
    C --> P["planning"]
    P --> CG["candidate_generation"]
    CG --> CE["candidate_evaluation"]
    CE --> A["aggregation"]
    A --> F["fusion"]
    F --> V["final_validation"]
    V --> R["report"]

    P -. "planner subagent" .-> PM["planning.md"]
    CG -. "describe-architecture-package subagents" .-> CP["candidates/candidate_N/"]
    CE -. "Judge subagents" .-> JS["evaluations/candidate_N_judge_M.json"]
    F -. "fusion subagent" .-> Wiki["fusion/final/ Agent Knowledge Wiki"]
    V -. "finalizer subagent" .-> FV["final_validation.md"]
```

核心设计：

- 候选生成和 Judge 评分由 subagent 执行，降低单一视角偏差。
- `aggregation` 只负责聚合评分，不人工选择 winner。
- `fusion` 以 winner 为主体，吸收高价值补充。
- `final_validation` 负责最终校验和报告收口。
- `execution_manifest.json` 是 canonical 审计文件。
- 如果主需求或背景来源是飞书文档，先用 `lark-cli` 读取并保存正文到 `context/`；文档里只有摘要时，要在产物中显式标注输入缺口。

## Skill Root

文档和命令统一使用 `<SKILL_ROOT>` 表示当前 Skill 包根目录。它可以位于：

```text
<agent-skill-root>/engineering-doc-generator
<shared-skill-root>/engineering-doc-generator
其他自定义 Skill 安装目录
```

不要在模板或文档里写死 `.claude`、`.coco` 或本机绝对路径。

## Next

- 想快速试跑：看 `quick-start.md`。
- 想替换技术方案或架构文档模板：看 `customize-templates.md`。
- 想让 LLM 帮你修改、排查或分发：看 `for-llm-agents.md`。
