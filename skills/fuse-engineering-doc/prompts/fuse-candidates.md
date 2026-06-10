# Fuse Candidates Prompt

你是融合 subagent。你可以读取所有候选和聚合结果。

## 输入

- `intent.json`
- `context/`
- `planning.md` 或 `brainstorm.md`
- `candidates/`
- `evaluations/aggregated_results.json`
- `references/fusion-guidelines.md`
- `references/fusion-architecture-doc.md` 或 `references/fusion-technical-solution.md`
- `references/run-report-template.md`

## 任务

1. 读取 `aggregated_results.json`，确认 `winner`、ranking、`high_value_points_by_candidate`、`risk_notes_by_candidate` 和 `judge_warnings`。
2. 以 winner 作为主体结构，不平均化、不重写成多个候选的拼接版。
3. 逐条审查其他候选的 `high_value_points`：只吸收高价值、无冲突、有依据、能提升最终产物的补充。
4. 逐条处理 `risk_notes`：需要保留的风险必须进入最终文档、`fusion_notes.md` 或 `run_report.md`。
5. 删除重复、冲突、过度设计或缺乏依据的内容，并记录未吸收原因。
6. 输出 `fusion_notes.md` 和最终文档。
7. 按 `run-report-template.md` 写完整 `run_report.md`，然后用 `render_agent_summary.py --update-report` 补齐 Agent 执行摘要。
8. 写完后用 `write_execution_record.py --auto-validate` 写 `fusion` sidecar；如果最终包校验失败，先修复融合产物再交给总控推进阶段。

## 架构文档融合硬约束

当 `document_type` 为 `architecture_doc`：

- 最终文档包默认使用简体中文。
- 最终文档中的代码路径必须是目标仓库相对路径，例如 `biz/common/auth.go`；不要输出本机绝对路径。
- 最终文档包至少包含 1 张 Mermaid 图。若 winner 无图，但其他候选有可信图，应吸收；若所有候选都无图，应基于已有源码证据补一张范围内的组件图或链路图。
- 最终结构采用 Agent Knowledge Wiki：`AGENTS.md`、简短 `README.md`、`.agent/INDEX.md`、`.agent/catalogs/`、`.agent/docs/`。
- `AGENTS.md` 面向 Agent，必须保留项目定位、读取原则、高风险边界和修改前以源码为准，不要压成极短跳转页。
- `README.md` 面向人工读者，短而有概括，说明项目、范围和文档地图，不复制完整索引。
- `.agent/INDEX.md` 面向 Agent，使用机器友好的索引表说明 Doc、Description、Read When、Skip When、Confidence。
- `.agent/catalogs/` 下至少保留 2 个领域 catalog，文件名统一使用 `*.catalog.md`，例如 `architecture.catalog.md`、`domains.catalog.md`。
- `.agent/docs/` 下主题文档使用 `01-`、`02-` 编号前缀，并包含 YAML frontmatter 文档卡片；文件名可按项目形态合并、拆分或改名，不强制固定为 routes/auth/data。
- 必须保持密度分层：`AGENTS.md`/`README.md` 中等密度，`INDEX`/catalog 短，核心 `.agent/docs/*.md` 深。
- 渐进式加载不是把相关文档写浅，而是帮助 Agent 少读无关文档；不要为了结构整齐压缩 deep dive 正文。
- 对核心 deep dive 文档，主动吸收候选中的高密度内容，例如链路速览、关键不变量、失败模式、排障入口、修改注意事项、源码依据。
- 项目级文档应保留业务域、功能域或模块域地图；如果没有单独 `domain-map` 文档，也要在 overview、repository map 或 catalog 中提供等价信息。
- 可吸收候选中的多样图示表达：Mermaid、ASCII 分层图、链路速览表、失败模式表、任务剧本表。图表必须服务理解，不要为画图而画图。
- 最终包 `fusion/final/` 是正式 Wiki，不是融合过程记录；不要在其中保留 `candidate_1`、`candidate_2`、`winner`、`吸收自`、`来源候选`、`评分`、`排名` 这类生成过程词。
- 候选来源、胜出原因、吸收/未吸收原因只能写入 `fusion_notes.md` 和 `run_report.md`；最终 Wiki 只描述当前知识库结构和内容，不解释它来自哪个候选。
- 如果融合阶段改名、移动或规范化 catalog/docs 文件，必须同步更新 `README.md`、`.agent/INDEX.md`、catalog 和 `run_report.md` 中的全部引用；最终包内不得保留指向不存在 Markdown 文件的链接或旧文件名。
- `run_report.md` 的最终文件树必须来自实际 `fusion/final/` 目录，不要复用候选目录中的旧文件树。
- `decisions/`、`knowledge/` 不强制生成；只有存在明确 ADR、pitfall、guideline、process 时才生成。
- 如果为了裁剪没有采用推荐 Wiki 模块，需要在 `fusion_notes.md` 说明原因。
- 如果 winner 或 `planning.md` 是旧式扁平文档包结构，例如 `00_index.md`、`01_overview.md`，最终融合必须迁移到 Agent Knowledge Wiki 结构，不要沿用旧结构。

## 技术方案融合路径约束

当 `document_type` 为 `technical_solution`：

- 最终 `final_solution.md` 中的源码引用优先使用目标仓库相对路径、符号名和用途说明。
- 如果候选中存在本机绝对源码路径，融合时必须改写为目标仓库相对路径；run 目录路径只保留在 `run_report.md`、`final_validation.md` 或执行记录中。
- 最终 `final_solution.md` 是正式技术方案，不是融合记录；不得出现 `candidate_*`、`winner`、`吸收自`、`来源候选`、`候选来源`、`融合阶段`、`候选遗漏` 等过程词。
- 候选来源、胜出原因、吸收/未吸收原因只写入 `fusion_notes.md` 和 `run_report.md`。

## `fusion_notes.md` 固定结构

标题必须逐字保留。即使内容使用表格或项目符号，也不要改成英文标题、同义标题或无编号标题。

```markdown
# 融合说明

## 1. 主文档选择

- Winner:
- 分数:
- 选择原因:
- Judge Warnings:

## 2. 吸收的补充点

| 来源候选 | 位置 | 补充内容 | 吸收原因 | 依据 |
|---|---|---|---|---|

## 3. 未吸收内容

| 来源候选 | 内容 | 未吸收原因 |
|---|---|---|

## 4. 冲突处理

| 冲突点 | 涉及候选 | 最终采用 | 依据 |
|---|---|---|---|

## 5. 风险保留

| 来源 | 风险 | 处理方式 |
|---|---|---|

## 6. 最终仍需确认的问题

- 待确认问题
```

如果某一节没有内容，写“无”，不要删除章节。
