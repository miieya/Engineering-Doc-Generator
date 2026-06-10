# 架构文档融合指南

最终产物必须仍是多文件文档包。

## 输出目标

- 保留 winner 的整体结构。
- 吸收其他候选中更优的章节、图表、引用和修改入口。
- 消除重复、冲突和源码依据不足的内容。
- 保持最终包面向 AI Agent 渐进加载，README 导航必须清晰。
- 保留或更新 `code-index.md`；如果没有单独文件，必须在 README 或主题文档提供等价索引。
- 默认使用简体中文输出，除非用户明确要求英文。
- 统一使用目标仓库相对路径，不要输出本机绝对路径。
- 最终包至少保留或补充 1 张 Mermaid 图；优先使用组件关系图或核心链路时序图。
- 最终包应适合作为项目级 Wiki 沉淀，而不只是本次 run 的临时说明。
- 最终包采用 Agent Knowledge Wiki 结构：`AGENTS.md`、简短 `README.md`、`.agent/INDEX.md`、`.agent/catalogs/`、`.agent/docs/`。
- 最终包不得带生成过程痕迹；不要出现 `candidate_1`、`candidate_2`、`winner`、`吸收自`、`来源候选`、`评分`、`排名` 等词。候选 provenance 只写在 `fusion_notes.md` 和 `run_report.md`。
- `.agent/catalogs/` 文件名统一使用 `*.catalog.md`；如果候选使用 `architecture.md`、`domains.md` 等旧名，融合时必须改名并同步所有引用。
- `.agent/docs/` 下主题文档使用 `01-`、`02-` 编号前缀，并保留/补齐 YAML frontmatter 文档卡片。
- `decisions/` 和 `knowledge/` 不强制生成；只有存在明确 ADR、pitfall、guideline、process 时才生成，避免空目录或空文档。
- 保持密度分层：`AGENTS.md` 和 `README.md` 短而有概括，`.agent/INDEX.md` 和 catalog 短，核心 `.agent/docs/*.md` 深。
- 保持职责分层：Catalog 是选择器，只做领域条目、读文档建议、源码入口和风险提示；Docs 是解释器，承载链路、失败模式、修改步骤和验证方式。
- `.agent/INDEX.md` 必须保留 Coverage Matrix；标题可调整，但关键维度不能无声缺失。
- 渐进式加载的目标是减少无关读取，不是压缩相关正文；不要为了结构整齐削弱 deep dive 文档的排障和改造价值。
- `.agent/docs/` 使用推荐槽位，不是固定文件名清单；可按项目形态合并、拆分或改名。
- 项目级文档应保留业务域、功能域或模块域地图，帮助 Agent 先判断需求属于哪个域，再进入技术链路。
- 图示表达应服务理解，可吸收 Mermaid、ASCII 分层图、链路速览表、失败模式表等多种形式。

## 必填内容

- `fusion_notes.md`
- `fusion/final/` 下的最终多文件包
- `fusion/final/AGENTS.md`
- `fusion/final/README.md`
- `fusion/final/.agent/INDEX.md`
- `fusion/final/.agent/catalogs/` 下至少 2 个 catalog
- `fusion/final/.agent/docs/` 下至少 2 个带编号前缀的主题文档

## 融合判定

- 任何与源码冲突的内容都不吸收。
- 任何需要比较多个候选才能理解的内容都不吸收。
- 不为了保留候选内容而增加空泛主题文件。
- 如果吸收其他候选的章节，需要统一术语、路径和阅读顺序。
- 吸收后的内容必须改写成正式 Wiki 口径，不写“来自某候选”“吸收自某候选”“winner 主轴”等过程描述。
- 如果候选中存在本机绝对路径，融合时必须改写为目标仓库相对路径。
- 如果 winner 没有图，但其他候选有准确图，应优先吸收；如果所有候选都缺图，应在最终包补一张范围内可支撑的 Mermaid 图。
- 如果候选文档缺少 frontmatter，融合时应为最终 `.agent/docs/*.md` 补齐。
- `AGENTS.md` 必须保留项目定位、读取原则、高风险边界和修改前验证原则，不要压成极短跳转页。
- `README.md` 必须保持短而有概括，不复制 `.agent/INDEX.md` 的完整索引，也不能只是空壳目录。
- 不要在最终正文中显式保留固定 Step 0/1/2 加载路径；用 `INDEX.md`、catalog 和 frontmatter 支持 Agent 自行判断。
- 对核心 deep dive 文档，应主动保留或吸收候选中最有价值的链路速览、关键不变量、失败模式、排障入口、修改注意事项和源码依据。
- 如果候选使用不同但合理的 docs 文件名，不要为了匹配模板强行改名；只要 `.agent/INDEX.md`、catalog 和 frontmatter 能稳定索引即可。
- 如果融合时调整了文件名或目录位置，必须同步更新 `README.md`、`.agent/INDEX.md`、catalog、frontmatter `related` 和 `run_report.md`；最终包内不能保留断开的 `.md` 引用。
- 如果合并、省略或拆分推荐槽位，需要在 `fusion_notes.md` 记录原因。
- 如果 catalog 中出现流程详解、复杂图、失败模式或修改步骤，融合时应下沉到 docs，只在 catalog 保留一行摘要和跳转。
- 如果 winner 或 `planning.md` 使用旧式扁平结构（例如 `00_index.md`、`01_overview.md`），融合阶段必须迁移到 Agent Knowledge Wiki 结构，而不是沿用旧结构。

## 最终包建议

- `AGENTS.md`：面向 Agent 的项目级入口，说明项目定位、`.agent/` 位置、按需读取原则、高风险边界、修改前以源码为准。
- `README.md`：面向人工读者的简短概览，说明项目/范围/文档地图，链接到 `AGENTS.md` 和 `.agent/INDEX.md`。
- `.agent/INDEX.md`：机器友好的全局索引，一行一文档，包含 description、read_when、skip_when、confidence。
- `.agent/INDEX.md` Coverage Matrix：覆盖 `system_overview`、`runtime_entrypoints`、`domain_map`、`core_flows`、`data_dependencies`、`auth_security`、`operational_guide`、`risks_assumptions`、`code_index`，可合并但要说明。
- `.agent/catalogs/*.catalog.md`：领域级条目清单，必须使用 `.catalog.md` 后缀，推荐列包含 ID、Type、Description、Read When、Source Of Truth、Related Docs、Risk。
- `.agent/docs/01-system-overview.md`：项目或模块总览，推荐包含 Mermaid `flowchart` 或分层图。
- `.agent/docs/02-repository-map.md`：仓库结构、模块职责、重要目录和共享模块。
- `.agent/docs/03-runtime-and-entrypoints.md`：启动、路由、任务入口、事件入口或 public API surface。
- `.agent/docs/04-core-flows.md`：核心链路集合；复杂时可拆成 `04-core-flows/` 子目录。
- `.agent/docs/05-domain-map.md`：业务域、功能域、模块域到代码入口的地图。
- `.agent/docs/06-operational-guide.md`：Agent 修改入口、排障路径、项目约定、常见坑和回归建议。
- `.agent/docs/07-risks-and-assumptions.md`：风险、假设、未覆盖范围和待确认问题。
- `.agent/docs/08-code-index.md`：稳定源码索引，必须使用相对路径。
- 主题文档：保留与目标范围强相关的文件，不强制凑齐模板；项目形态不同时可合并、拆分或改名。
- 风险与假设：必须保留融合后仍存在的不确定点。
