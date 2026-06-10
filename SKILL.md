---
name: engineering-doc-generator
description: >-
  工程文档生成总控 Skill。作为短上下文调度器运行架构文档或技术方案链路：
  初始化 run、推进阶段、启动 planner/candidate/judge/fusion/finalizer subagent、
  合并 sidecar execution records、运行校验和收口。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Engineering Doc Generator

这是唯一推荐入口。你的首要职责是作为主控负责调度，不是长时间持有模板、候选正文或 Judge 细节。本包所有子 Skill 统一位于 `skills/` 子目录下。

下文中的 `<SKILL_ROOT>` 指当前正在运行的 `engineering-doc-generator` Skill 根目录。它可以位于不同客户端或工具的 Skill 安装目录；不要把命令示例改写成固定安装路径。

如果主需求来源是飞书文档或飞书链接，先用 `lark-cli` 读取原文，尽量完整保存到 `context/prd.md`；不要只把摘要当作完整需求。

## 推荐输入格式

非熟练用户优先直接运行：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type <technical_solution|architecture_doc> \
  --mode <standard|lightweight>
```

或者复制 `references/run-request-template.md` 的最小模板，只需要填写：

```text
RUN_ID
文档类型: technical_solution 或 architecture_doc
模式: 标准模式 3x3 或 轻量模式 2x1
主需求来源
主项目
范围
输出目录
额外约束
```

高级用户仍可用自由文本；信息缺失时只问必要问题。用户没有特别指定时，标准模式使用 `candidate_count=3, judge_count=3`，轻量试跑使用 `candidate_count=2, judge_count=1`。

## 默认输出

用户指定目录优先。相对路径按当前工作目录解析；多项目工作区不要擅自改写到项目子目录。

默认目录：

```text
docs/engineering-doc-runs/<RUN_ID>/
```

未提供 `RUN_ID` 时使用 `run-<YYYYMMDD-HHmmss>`。

## 文档类型

- `architecture_doc`：解释现有项目、模块、链路或代码结构。
- `technical_solution`：基于 PRD、需求、会议结论或变更目标生成实现方案。

无法判断时只问一个必要问题。

## 初始化

```bash
python3 <SKILL_ROOT>/scripts/prepare_run_dir.py \
  --run-dir <RUN_DIR> \
  --document-type <DOCUMENT_TYPE> \
  --run-id <RUN_ID> \
  --candidate-count 3 \
  --judge-count 3
```

轻量试跑使用 `--candidate-count 2 --judge-count 1`。MVP 不使用 2 个 Judge。

初始化后必须读取 `agent_plan.json`。它是本轮的显式执行计划，记录每个阶段的执行者、数量、sidecar 和 fallback 策略；不要只凭 prompt 记忆要启动几个 subagent。

## 阶段顺序

`architecture_doc`：

```text
intent -> context_collection -> planning -> candidate_generation -> candidate_evaluation
-> aggregation -> fusion -> final_validation -> report
```

`technical_solution`：

```text
intent -> context_collection -> brainstorm -> candidate_generation -> candidate_evaluation
-> aggregation -> fusion -> final_validation -> report
```

## Stage Loop

每个阶段都按这个循环：

```text
validate_stage.py --stage <STAGE>
-> 执行阶段
-> 必要时 merge_execution_records.py --stage <STAGE_OR_KIND>
-> advance_current_stage.py --run-dir <RUN_DIR>
```

最终 `report` 阶段不用 advance，运行：

```bash
python3 <SKILL_ROOT>/scripts/write_execution_record.py \
  --run-dir <RUN_DIR> \
  --kind stage \
  --stage-name report \
  --execution-mode orchestrator \
  --agent engineering-doc-generator \
  --notes "run_report.md finalized"

python3 <SKILL_ROOT>/scripts/complete_run.py \
  --run-dir <RUN_DIR>
```

恢复执行时先运行：

```bash
python3 <SKILL_ROOT>/scripts/next_action.py \
  --run-dir <RUN_DIR>
```

上下文压缩或中断恢复后优先看 `next_action.py --format json`；它会输出当前阶段的 Required agents、agent ids、缺失 sidecar 和下一条推进命令。

## 各阶段职责

| 阶段 | 执行者 | 关键产物 | 必跑动作 |
|---|---|---|---|
| `intent` | 主控 | `intent.json` | 判断类型，初始化或读取 run |
| `context_collection` | 主控 | `context/context_manifest.json` | 更新上下文后运行 `sync_intent_from_context.py` |
| `planning` | `engineering-doc-planner` subagent | `planning.md`, `execution_records/stages/planning.json` | merge `planning` |
| `brainstorm` | `engineering-doc-planner` subagent | `brainstorm.md`, `execution_records/stages/brainstorm.json` | merge `brainstorm`；如需用户确认则先停下 |
| `candidate_generation` | N 个候选 subagent | `candidates/candidate_N/`, `execution_records/candidates/*.json` | merge `candidate_generation` |
| `candidate_evaluation` | N x M 个 Judge subagent | `evaluations/candidate_N_judge_M.json`, `execution_records/judges/*.json` | merge `candidate_evaluation`；再跑 Judge 整目录校验 |
| `aggregation` | 主控脚本 | `evaluations/aggregated_results.json/md` | 只跑聚合脚本，不人工算 winner |
| `fusion` | `fuse-engineering-doc` subagent | `fusion/fusion_notes.md`, `fusion/final/`, `run_report.md` 初稿, `execution_records/stages/fusion.json` | 融合 subagent 自检最终包 |
| `final_validation` | `engineering-doc-finalizer` subagent | `final_validation.md`, 更新后的 `run_report.md`, `execution_records/stages/final_validation.json` | 运行最终校验，失败则修复并重跑 |
| `report` | 主控 | `run_report.md`, `execution_records/stages/report.json` | `complete_run.py` 收口 |

新 run 由 `agent_plan.json` 严格阻断：进入下一阶段前，所有计划内 sidecar 必须已存在并合并，或者 canonical manifest 中已记录允许的 `main_session_fallback` 且包含 `fallback_reason`。`technical_solution` 的 `fusion` 和 `final_validation` 不接受主会话兜底，必须由对应 subagent 写 sidecar。

## Sidecar Execution Records

Subagent 不直接改 `execution_manifest.json`。候选、Judge、planner 只写 sidecar：

```text
execution_records/candidates/candidate_N.json
execution_records/judges/candidate_N_judge_M.json
execution_records/stages/planning.json
execution_records/stages/brainstorm.json
execution_records/stages/fusion.json
execution_records/stages/final_validation.json
execution_records/stages/report.json
execution_records/fallback_events.jsonl
```

主控在阶段结束后合并：

```bash
python3 <SKILL_ROOT>/scripts/merge_execution_records.py \
  --run-dir <RUN_DIR> \
  --stage candidate_generation
```

`execution_manifest.json` 仍是 canonical 审计文件；`validate_stage.py` 和最终校验只信它。

## 必须遵守

- 标准模式连续跑到 `completed`，除非用户确认、权限/工具阻塞或用户要求暂停。
- 候选和 Judge 可以并发；聚合必须等所有预期 Judge JSON 和 sidecar 合并完成。
- 缺候选或 Judge 时补跑缺失项，不自动降级数量。
- subagent 失败可主会话兜底，但必须写 sidecar fallback 记录，并在报告说明隔离性和 winner 可信度影响；`technical_solution` 的 `fusion`、`final_validation` 例外，失败时应补跑 subagent，不主会话收口。
- 不跳阶段，不手改 `run_state.json`。
- 阶段完成后优先运行 `advance_current_stage.py`，不要手工拼 `--from/--to`；脚本会根据 `run_state.json` 自动读取当前阶段并继续推进。
- `advance_current_stage.py` 会先自动 merge 当前阶段 sidecar；如果 merge 或下一阶段 preflight 失败，修复 sidecar/产物后重跑同一命令。
- 新 run 的 canonical manifest 会校验 `fusion` 和 `final_validation` 的 subagent stage record；技术方案分支中这两个阶段必须是 `execution_mode=subagent`。
- `run_report.md` 必须包含 `## Agent 执行摘要`，按 `agent_plan.json` 汇总计划数量、实际 subagent 数量、fallback 数量和影响。
- 模板细节按各子 Skill references 执行；主控不要默认读完整模板。

## 需要时读取

- 路由：`references/intent-routing.md`
- 上下文契约：`references/context-contract.md`
- 目录结构：`references/run-directory.md`
- 阶段流程：`references/orchestration-flow.md`
- 隔离规则：`references/subagent-isolation.md`
- 执行保障：`references/execution-guardrails.md`
- 输入模板：`references/run-request-template.md`
