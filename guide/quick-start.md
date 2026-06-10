# Quick Start

本页用于使用者快速跑通 `engineering-doc-generator`。

## Read This First

本文档提供快速入口，可能滞后于实际实现。若命令、阶段或校验结果与本文不一致，以当前 Skill 包内脚本输出为准。

## 1. Locate Skill Root

先确认当前 Skill 根目录。下文统一写作 `<SKILL_ROOT>`，例如：

```text
<agent-skill-root>/engineering-doc-generator
```

如果你安装在其他目录，也只需要替换 `<SKILL_ROOT>`。

## 2. Choose A Usage Mode

有两种推荐使用方式：

- 方式一：运行脚本生成请求模板，适合希望模板随当前实现自动更新的场景。
- 方式二：直接复制下面的技术方案或架构文档输入模板，适合快速发给 LLM。

## 3. Choose A Run Mode

| 模式 | 配置 | 适合场景 |
|---|---:|---|
| `lightweight` | 2 个候选，每个候选 1 个 Judge | 快速试跑、小范围需求、验证链路是否能跑通 |
| `standard` | 3 个候选，每个候选 3 个 Judge | 正式产出、复杂需求、希望有更充分的独立方案和评分交叉验证 |

不确定时，第一次试用建议选 `lightweight`；准备沉淀给评审或组内 Wiki 时建议选 `standard`。

## 4. Option A: Print Request Template

技术方案：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type technical_solution \
  --mode lightweight
```

架构文档：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type architecture_doc \
  --mode lightweight
```

轻量模式适合试跑；正式使用建议标准模式：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type technical_solution \
  --mode standard
```

## 5. Option B: Copy Request Template

技术方案输入模板：

```text
请使用 engineering-doc-generator 帮我生成一轮技术方案。

RUN_ID: <run-tech-xxx>
文档类型: technical_solution
模式: lightweight 或 standard
主需求来源: <PRD、需求描述、会议结论或链接>
主项目: <目标仓库或模块>
范围: <需要覆盖的功能/模块>
输出目录: docs/engineering-doc-runs/<RUN_ID>
额外约束:<可参考下述内容>
- 按 stage loop 执行，尽量一次对话跑到 completed。
- 如果主需求来源是飞书文档，请使用 lark-cli 读取并尽量完整保存正文到 context/prd.md。
- 阶段恢复和 agent 补跑以 next_action.py 输出为准。
- 技术方案中的源码引用优先使用目标仓库相对路径，不使用本机绝对路径。
```

架构文档输入模板：

```text
请使用 engineering-doc-generator 帮我生成一轮架构文档。

RUN_ID: <run-arch-xxx>
文档类型: architecture_doc
模式: lightweight 或 standard
主项目: <目标仓库或模块>
范围: <需要解释的项目、模块、链路或代码区域>
希望重点解释的模块/链路: <可选>
输出目录: docs/engineering-doc-runs/<RUN_ID>
额外约束:<可参考下述内容>
- 按 stage loop 执行，尽量一次对话跑到 completed。
- Catalog 只做领域/任务选择器，Docs 承载链路解释、边界、失败模式、修改入口和验证方式。
- `.agent/INDEX.md` 必须包含 Coverage Matrix。
- 所有源码引用使用目标仓库相对路径，不使用本机绝对路径。
- 阶段恢复和 agent 补跑以 next_action.py 输出为准。
```

把其中的占位内容补齐后，直接发给 LLM 即可。轻量模式适合试跑，标准模式适合正式产出。

## 6. Check Result

跑完后重点看：

```text
<RUN_DIR>/fusion/final/
<RUN_DIR>/run_report.md
<RUN_DIR>/final_validation.md
```

技术方案最终正文通常是：

```text
<RUN_DIR>/fusion/final/final_solution.md
```

架构文档最终包通常包含：

```text
<RUN_DIR>/fusion/final/AGENTS.md
<RUN_DIR>/fusion/final/README.md
<RUN_DIR>/fusion/final/.agent/INDEX.md
<RUN_DIR>/fusion/final/.agent/catalogs/
<RUN_DIR>/fusion/final/.agent/docs/
```

## 7. Validate Run

最终校验命令：

```bash
python3 <SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py \
  --run-dir <RUN_DIR>
```

通过时会输出：

```text
run valid
```

## 8. Resume Interrupted Run

如果 LLM 上下文压缩、中断或不知道下一步，先运行：

```bash
python3 <SKILL_ROOT>/scripts/next_action.py \
  --run-dir <RUN_DIR>
```

按输出补产物、补 sidecar 或继续当前阶段。不要直接手改 `run_state.json`。
