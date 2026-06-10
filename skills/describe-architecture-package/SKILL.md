---
name: describe-architecture-package
description: >-
  生成单个候选架构文档包的 Skill。面向 AI Agent 渐进式阅读，用于解释现有项目、
  模块、链路或代码结构。通常由 engineering-doc-generator 调用，每次只写入一个
  candidates/candidate_N/ 目录，不负责评分或融合。
metadata:
  language: zh-CN
  audience: ai-agent
---

# Describe Architecture Package

你只负责生成一个候选架构文档包。先完成轻量调研和自检，再写文档包；不要比较其他候选，不要评分，不要融合。

## 输入

读取公共输入：

- `intent.json`
- `context/`
- `planning.md`
- `references/architecture-package-template.md`
- `references/code-research-guide.md`
- `references/ai-agent-doc-guidelines.md`
- `references/stable-code-references.md`

只读取必要源码。禁止读取其他 `candidate_*` 目录、`evaluations/`、`fusion/`、`run_report.md`。

如果范围说明或背景资料来自飞书文档但 `context/` 中只有摘要，必须在候选包的假设/未覆盖范围中说明输入缺口；不要把摘要当作完整事实来源。

## 输出语言与引用

- 默认使用简体中文写作，除非用户明确要求英文。
- 代码引用必须使用目标仓库根目录下的相对路径，例如 `biz/common/auth.go`，不要写本机绝对路径。
- 引用代码时优先使用“相对路径 + 符号名 + 用途说明”，不要依赖脆弱行号。
- 文档应能作为项目级知识库迁移到 Wiki 或仓库文档目录中，不绑定当前机器路径。

## 内部流程

1. **Scope Snapshot**：从 `intent.json`、`context/`、`planning.md` 提炼本候选覆盖范围、非范围、关注链路和假设。
2. **Initial Exploration**：先扫入口、目录、README、配置、路由或任务入口，形成项目 mental model。
3. **Deep Research**：围绕 happy path、边界、数据流、权限、外部依赖和常见修改入口追真实调用链。
4. **Stop Criteria Check**：确认已能讲清入口到核心处理的链路、组件边界、输入输出和修改入口，并能画出至少一张非占位的 Mermaid 架构图或链路图；不足时继续针对性调研。
5. **Code Reference Index**：整理稳定代码引用，优先写入 `code-index.md`、`.agent/INDEX.md` 或 README 的索引区。
6. **Draft Package**：按 Agent Knowledge Wiki 结构裁剪生成文档包。模板是推荐槽位，不是固定文件清单；核心是 `AGENTS.md`、有概括的短 `README.md`、带 Coverage Matrix 的 `.agent/INDEX.md`、作为领域选择器的 catalog、作为解释层的编号 docs。Agent 可以根据项目形态合并、拆分或改名，并说明主要取舍。
7. **Self Validation**：运行 `python3 <SKILL_ROOT>/skills/describe-architecture-package/scripts/validate_candidate_package.py --candidate-dir <candidate_dir>`；通过后写 sidecar execution record，再由主控合并到 `execution_manifest.json`。

## 输出

写入指定目录：

```text
docs/engineering-doc-runs/<RUN_ID>/candidates/candidate_N/
```

至少包含：

- `AGENTS.md`
- `README.md`
- `.agent/INDEX.md`
- `.agent/catalogs/` 下至少 2 个与范围相关的 catalog，文件名统一使用 `*.catalog.md`，项目级文档强烈建议包含业务域/功能域 catalog
- `.agent/docs/` 下至少 2 个带 `01-` 编号前缀的主题文档
- `.agent/docs/*.md` 必须有 YAML frontmatter 文档卡片，建议包含 `read_when`、`avoid_when`、`source_of_truth`、`confidence` 等 Agent 加载字段
- `.agent/INDEX.md` 必须包含 Coverage Matrix，说明关键架构维度由哪些 docs/catalogs 覆盖，未覆盖项写原因
- 推荐包含代码索引文档；如果不单独生成，必须在 `.agent/INDEX.md` 或主题文档中提供等价的稳定代码引用索引。
- 至少 1 张 Mermaid 图，优先放在 `.agent/docs/01-architecture.md` 或关键链路文档中；如果范围过小不适合画图，需要在 README 或 `.agent/INDEX.md` 说明原因。

## 质量要求

- 面向 AI Agent，不是面向泛读者。
- 默认中文，术语可保留必要英文缩写。
- 先给导航，再给可操作路径。
- 遵守职责分层：Catalog 是选择器，只写条目、读文档建议、源码入口和风险；Docs 是解释器，写链路、失败模式、修改入口和验证方式。
- `AGENTS.md` 要像项目级 `CLAUDE.md` / `AGENTS.md`，提供项目定位、读取原则、高风险边界和修改前验证原则，不要写成极短跳转页。
- `README.md` 面向人工读者，保留项目概括、覆盖范围和文档地图，但不重复 `.agent/INDEX.md` 的完整索引。
- `.agent/INDEX.md` 和 catalog 用于帮助 Agent 判断读什么、不读什么，不需要显式写固定 Step 0/1/2 加载路径，也不替代正文深度。
- `.agent/INDEX.md` 推荐使用 `Doc / Description / Read When / Skip When / Confidence` 这类机器友好索引，并确保所有 `.md` 引用真实存在。
- catalog 文件必须使用 `.catalog.md` 后缀；如果后续调整文件名，要同步更新 README、INDEX 和 catalog 中的引用。
- `.agent/docs/` 的文件名和拆分要贴合项目形态；不要强行把所有项目写成 routes/auth/data 这类后端 API 模板。
- 项目级文档应提供业务域、功能域或模块域地图，帮助 Agent 先判断需求属于哪个域，再进入技术链路。
- 使用稳定代码引用：文件路径、符号名、模块名、接口名。
- 文件路径使用目标仓库相对路径，不使用本机绝对路径。
- 保留 describe-design 式调研产物质量：能追 happy path、能说明边界、能画图、能解释组件通信后再落稿。
- 对 `planning.md` 标记的核心 deep dive 文档，正文不因渐进式加载结构而压缩，应保留足够的链路细节、失败模式、边界条件、修改入口和源码依据。
- 记录假设、风险和未覆盖范围。
- 不堆叠大段源码，不把文档写成代码复制集合。
- 不为了凑齐模板文件生成空泛文档；项目不涉及的主题可以省略，并在 README 中说明。
