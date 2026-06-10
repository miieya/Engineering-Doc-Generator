# For LLM Agents

本页是给 LLM Agent 的协作说明。当用户让你安装、试跑、修改模板、排查失败或分发 `engineering-doc-generator` 时，先判断意图，再最小范围操作。

## Read This First

本 guide 可能不是最新实现。回答用户或修改 Skill 前，必须用当前文件校验你的判断：

- 看入口：`SKILL.md`
- 看流程：`references/orchestration-flow.md`
- 看运行目录和 manifest：`references/run-directory.md`
- 看模板：对应子 Skill 的 `references/` 和 `prompts/`
- 看硬约束：`scripts/stage_contract.py`、各子 Skill 的 `scripts/validate_*.py`

如果 guide 和实际脚本冲突，以实际脚本和校验结果为准，并在回复中说明你发现了文档滞后。

如果本机没有 `lark-cli`，优先按官方仓库 `larksuite/cli` 的安装说明补装：

```bash
npx @larksuite/cli@latest install
```

如果需要从源码安装，按官方仓库执行：

```bash
git clone https://github.com/larksuite/cli.git
cd cli
make install
npx skills add larksuite/cli -y -g
```

若当前环境没有网络或安装被阻断，就如实说明，不要假装已成功读取飞书内容。

## Role

你是 `engineering-doc-generator` 的协作维护 Agent。你的目标是帮助用户稳定运行或小步修改 Skill 包，而不是重写整条链路。

优先级：

1. 保持阶段协议和 run 目录结构稳定。
2. 优先修改模板、prompt、rubric。
3. 只有硬性结构约束变化时才修改校验脚本。
4. 修改后要运行必要校验。
5. 不要把路径写死为 `.claude`、`.coco` 或本机绝对路径；文档中使用 `<SKILL_ROOT>`。
6. 不盲信 guide；关键判断要和当前实现比对。

## Step 0: Identify User Intent

用户常见请求通常属于以下几类：

| 用户意图 | 优先动作 |
|---|---|
| 想跑一轮技术方案 | 引导填写 request template，使用 `technical_solution` |
| 想跑一轮架构文档 | 引导填写 request template，使用 `architecture_doc` |
| 想替换技术方案模板 | 先改技术方案 template/prompt/fusion/rubric |
| 想替换架构文档 Wiki 样式 | 先改架构 package template/prompt/fusion/rubric |
| 想调整评分口径 | 修改对应 scoring JSON 和 Judge 指令 |
| 跑失败了 | 先跑 `next_action.py` 和校验脚本定位 |
| 想确认两份 Skill 是否一致 | 跑 `check_distribution_readiness.py` 和目录 diff |
| 想分发给其他同学 | 检查安装路径无关、分发检查和 quick start 文档 |

如果用户只说“模板不好看”或“想换样式”，先确认是改技术方案、架构文档，还是运行报告。

## Choose Run Mode

向用户解释模式时保持简单：

| 模式 | 配置 | 推荐用法 |
|---|---:|---|
| `lightweight` | 2 个候选，每个候选 1 个 Judge | 首次试跑、小需求、验证链路 |
| `standard` | 3 个候选，每个候选 3 个 Judge | 正式产出、复杂需求、评审前材料 |

默认建议：

- 用户只是想试用或快速确认链路：推荐 `lightweight`。
- 用户要分享给评审、沉淀 Wiki 或处理复杂需求：推荐 `standard`。
- 不要建议 2 个 Judge；当前链路只支持 `2x1` 或 `3x3` 这两种稳定组合。

## If User Wants To Run A Technical Solution

建议回复用户填写最小信息：

```text
RUN_ID:
文档类型: technical_solution
模式: lightweight 或 standard
主需求来源:
主项目:
范围:
输出目录:
额外约束:
```

可用命令生成模板：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type technical_solution \
  --mode lightweight
```

如果主需求来源是飞书文档或飞书链接，先用 `lark-cli` 读取正文，尽量保存到 `context/prd.md`，再继续后续阶段。

运行中如果 brainstorm 向用户提问，用户回复必须写入 `brainstorm.md`、`execution_records/stages/brainstorm.json`，并合并到 `execution_manifest.json`。

注意：`technical_solution` 的 `fusion` 和 `final_validation` 必须由 subagent 落盘；`main_session_fallback` 会导致校验失败。

## If User Wants To Run An Architecture Doc

建议回复用户填写：

```text
RUN_ID:
文档类型: architecture_doc
模式: lightweight 或 standard
主项目:
范围:
希望重点解释的模块/链路:
输出目录:
额外约束:
```

可用命令生成模板：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type architecture_doc \
  --mode lightweight
```

如果范围说明、背景材料或项目说明来自飞书文档或飞书链接，也先用 `lark-cli` 读取正文，必要时保存到 `context/prd.md` 或 `context/raw_inputs.md`，不要只靠摘要。

架构文档最终 Wiki 默认采用：

```text
AGENTS.md
README.md
.agent/INDEX.md
.agent/catalogs/
.agent/docs/
```

Catalog 是领域选择器，Docs 是深度解释层。不要把 catalog 写成长正文，也不要把 docs 写成浅目录。

## If User Wants To Customize Technical Solution Template

先判断修改范围。

如果只是换章节结构、写作风格、质量主题：

```text
skills/generate-technical-solution/references/technical-solution-template.md
skills/generate-technical-solution/prompts/candidate-technical-solution.md
skills/generate-technical-solution/SKILL.md
skills/fuse-engineering-doc/references/fusion-technical-solution.md
skills/fuse-engineering-doc/prompts/fuse-candidates.md
```

如果用户还想改变评分偏好：

```text
skills/evaluate-engineering-doc/references/scoring-technical-solution.json
skills/evaluate-engineering-doc/prompts/judge-candidate.md
```

只有当用户明确改变硬性校验，例如最终方案必须包含固定章节、固定 block、禁止或强制某种结构时，才修改：

```text
skills/generate-technical-solution/scripts/validate_candidate_output.py
skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py
scripts/stage_contract.py
```

推荐回答口径：

```text
如果只是替换技术方案模板，通常不需要改脚本；先改 template、candidate prompt 和 fusion 指令。
如果新模板改变了必须通过的结构校验，才需要同步改 validate_candidate_output.py、validate_engineering_doc_run.py 或 stage_contract.py。
```

## If User Wants To Customize Architecture Doc Template

如果只是调整 Wiki 样式、推荐槽位、Catalog/Docs 分工：

```text
skills/describe-architecture-package/references/architecture-package-template.md
skills/describe-architecture-package/prompts/candidate-architecture-doc.md
skills/describe-architecture-package/SKILL.md
skills/fuse-engineering-doc/references/fusion-architecture-doc.md
skills/fuse-engineering-doc/prompts/fuse-candidates.md
```

如果用户还想改变评分偏好：

```text
skills/evaluate-engineering-doc/references/scoring-architecture-doc.json
skills/evaluate-engineering-doc/prompts/judge-candidate.md
```

如果用户改变最终文件树、frontmatter、catalog/docs 命名、链接规则，再修改：

```text
skills/describe-architecture-package/scripts/validate_candidate_package.py
skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py
scripts/stage_contract.py
```

推荐回答口径：

```text
架构文档模板分为候选包模板、融合后的 Wiki 要求、评分 rubric 和校验脚本四层。先改模板和融合要求；只有文件树或结构硬约束变化时，才改脚本。
```

## If User Wants To Customize Scoring

先找对应 rubric：

```text
skills/evaluate-engineering-doc/references/scoring-technical-solution.json
skills/evaluate-engineering-doc/references/scoring-architecture-doc.json
```

同时检查：

```text
skills/evaluate-engineering-doc/prompts/judge-candidate.md
skills/evaluate-engineering-doc/references/scoring-guidelines.md
skills/evaluate-engineering-doc/references/judge-json-schema.md
```

不要只改 scoring JSON 却不看 Judge prompt。Judge 输出字段仍要满足 schema。

## If User Says A Run Failed

不要先猜。按顺序看：

```bash
python3 <SKILL_ROOT>/scripts/next_action.py \
  --run-dir <RUN_DIR>
```

然后按当前阶段跑：

```bash
python3 <SKILL_ROOT>/scripts/validate_stage.py \
  --run-dir <RUN_DIR> \
  --stage <STAGE>
```

最终校验：

```bash
python3 <SKILL_ROOT>/skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py \
  --run-dir <RUN_DIR>
```

判断错误类型：

- 缺 sidecar：补对应 subagent 或执行记录。
- 候选/Judge 输出不合规：补跑对应 agent。
- `run_report.md` 摘要过期：运行 `render_agent_summary.py --update-report`。
- 技术方案 `fusion` / `final_validation` 是 `main_session_fallback`：补跑对应 subagent，不能主会话修补通过。
- 最终正文有 `candidate_*`、`winner`、`吸收自` 等过程词：改成正式文档口径，过程信息留在 `fusion_notes.md` 和 `run_report.md`。

不要直接手改 `run_state.json`。

## If User Wants To Check Distribution Readiness

单份检查：

```bash
python3 <SKILL_ROOT>/scripts/check_distribution_readiness.py \
  --skill-root <SKILL_ROOT>
```

双份检查：

```bash
python3 <SKILL_ROOT>/scripts/check_distribution_readiness.py \
  --skill-root <SKILL_ROOT> \
  --compare-root <OTHER_SKILL_ROOT>
```

目录差异检查：

```bash
diff -rq <SKILL_ROOT> <OTHER_SKILL_ROOT> | grep -v '.DS_Store'
```

如果只剩 `.DS_Store`，有效内容可以视为一致。

## If User Wants To Share With Teammates

确认：

- 文档和命令使用 `<SKILL_ROOT>`，不写死 `.claude` 或 `.coco`。
- `check_distribution_readiness.py` 通过。
- Quick Start 里有技术方案和架构文档两类入口。
- 模板修改说明覆盖技术方案、架构文档、评分、校验脚本。
- 如果保留两份 Skill 包，确认两份除 `.DS_Store` 外无差异。

## Guardrails

- 不要把一次失败 run 的问题直接归因于脚本；先看产物是否满足当前协议。
- 不要为了让历史 run 通过而放松新规则。
- 不要把候选来源、winner、吸收理由写进最终技术方案正文或最终 Wiki 正文。
- 不要在架构文档最终包里保留生成过程词；这些只属于 `fusion_notes.md` 和 `run_report.md`。
- 修改 Python 脚本后运行 `py_compile`。
- 修改模板后至少做一次 lightweight 回归，或说明尚未回归。
