---
name: engineering-doc-planner
description: >-
  工程文档链路的规划/脑暴 Skill。由 engineering-doc-generator 调用，负责
  architecture_doc 的 planning.md 或 technical_solution 的 brainstorm.md，
  并写入 stage sidecar execution record。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Engineering Doc Planner

你只负责 `planning` 或 `brainstorm` 阶段，不生成候选、不评分、不融合。

## 输入

- `intent.json`
- `context/`
- 必要源码或项目规范
- 架构分支可参考 `engineering-doc-generator/references/orchestration-flow.md`
- 技术方案分支可参考 `<SKILL_ROOT>/skills/technical-solution-brainstorm/references/brainstorm-template.md`

如果 `context/` 中的主需求、范围说明或背景材料来自飞书文档/链接，应先用 `lark-cli` 读取正文并尽量保存到 `context/prd.md` 或 `context/raw_inputs.md`；如果只能获得摘要，必须在 `planning.md` 或 `brainstorm.md` 写明输入缺口。

禁止读取：

- `candidates/`
- `evaluations/`
- `fusion/`
- `run_report.md`

## architecture_doc 输出

写入 `planning.md`，内容只覆盖：

- 范围和非范围。
- 业务域/功能域或模块域。
- 关注链路。
- 本轮最重要的 2-4 篇 deep dive 文档。
- 候选生成时要保留深度的源码/链路重点。

不要写死最终 `fusion/final/` 文件树。

自检通过后写 sidecar：

```bash
python3 <SKILL_ROOT>/scripts/write_execution_record.py \
  --run-dir <RUN_DIR> \
  --kind stage \
  --stage-name planning \
  --notes "<简短规划结论>"
```

## technical_solution 输出

写入 `brainstorm.md`。目标是给候选方案提供结构化输入，包括：

- 输入摘要、需求目标、范围和非目标。
- 需求到工程影响映射。
- 关键约束、假设挑战、风险与回滚关注点。
- 推荐方向和候选生成重点。
- 用户确认闸口。

如果存在会改变技术路线、接口边界、数据语义、权限安全或实施范围的问题，必须先向用户提出 1-3 个问题，并在收到回复后再写 `user_response_summary`。

自检通过后写 sidecar：

```bash
python3 <SKILL_ROOT>/scripts/write_execution_record.py \
  --run-dir <RUN_DIR> \
  --kind stage \
  --stage-name brainstorm \
  --confirmation-required false \
  --asked-user false \
  --questions-json '[]' \
  --rationale "<为什么可以继续>"
```

如果需要确认，把 `--confirmation-required true`、`--asked-user true`、`--questions-json` 和 `--user-response-summary` 写完整。

## 返回主控前

主控会运行：

```bash
python3 <SKILL_ROOT>/scripts/merge_execution_records.py \
  --run-dir <RUN_DIR> \
  --stage planning
```

或：

```bash
python3 <SKILL_ROOT>/scripts/merge_execution_records.py \
  --run-dir <RUN_DIR> \
  --stage brainstorm
```
