# 架构文档包模板

这是面向 Agent 的项目级知识库 Wiki 推荐结构，不是强制清单。Agent 应根据项目架构、调研范围和实际复杂度裁剪；不要为了凑齐文件生成空泛文档。项目不涉及的主题可以省略，并在 `README.md` 或 `.agent/INDEX.md` 中说明原因。

核心思路：用 `AGENTS.md` 和 `.agent/INDEX.md` 控制渐进式加载，让 Agent 先用很小的上下文判断“该读什么、不该读什么、读完后去哪验证”，再按需读取 catalog、完整文档和源码。

注意：渐进式加载不是把所有文档都写短，而是让索引层帮助 Agent 少读无关内容。密度分层如下：

- `AGENTS.md`：中等密度，像 `CLAUDE.md` / `AGENTS.md` 一样给 Agent 建立项目概括、操作边界和高风险禁区。
- `README.md`：中等密度，面向人工读者和 Agent 的项目知识库概览，不是空壳目录。
- `.agent/INDEX.md`：短目录，一行一文档，帮助判断读什么。
- `.agent/catalogs/*.catalog.md`：短目录，一行一条目，帮助在领域内筛选；catalog 文件名统一使用 `.catalog.md` 后缀。
- `.agent/docs/*.md`：高密度正文，不因为渐进式加载而压缩；核心 deep dive 文档应保留足够的链路、边界、失败模式、修改入口和源码依据。

核心分工：

- Catalog 是选择器：回答“这个任务属于哪里、该读哪篇 doc、源码入口在哪”。
- Docs 是解释器：回答“链路怎么工作、怎么改、怎么验证、哪里危险”。
- 标题可裁剪，覆盖维度不可无声缺失；`.agent/INDEX.md` 必须给出 Coverage Matrix。

默认要求：

- 使用简体中文输出。
- 使用目标仓库相对路径，例如 `biz/common/auth.go`。
- 至少包含一张 Mermaid 图；项目级文档优先组件图，链路文档优先时序图。
- 面向 AI Agent 渐进加载，同时能迁移到项目 Wiki 或仓库 docs 中。
- `AGENTS.md` 和 `README.md` 精炼而有概括，不能只有目录占位。
- `.agent/docs/` 下的文档文件名使用 `01-`、`02-` 这类编号前缀，便于稳定排序。
- `.agent/docs/*.md` 必须包含 YAML frontmatter 文档卡片，供 Agent 做加载决策。
- `.agent/INDEX.md` 必须包含 Coverage Matrix，说明关键架构维度落在哪些 docs/catalogs，未覆盖项要写原因。
- README、`.agent/INDEX.md`、catalog 和 frontmatter 中的 `.md` 引用必须指向真实存在的最终文件；如果重命名或裁剪文件，必须同步更新引用。

```text
candidate_N/
├── AGENTS.md
├── README.md
└── .agent/
    ├── INDEX.md
    ├── catalogs/
    │   ├── architecture.catalog.md
    │   ├── domains.catalog.md
    │   ├── runtime.catalog.md
    │   ├── data.catalog.md
    │   └── security.catalog.md
    ├── docs/
    │   ├── 01-system-overview.md
    │   ├── 02-repository-map.md
    │   ├── 03-runtime-and-entrypoints.md
    │   ├── 04-core-flows.md
    │   ├── 05-domain-map.md
    │   ├── 06-operational-guide.md
    │   ├── 07-risks-and-assumptions.md
    │   └── 08-code-index.md
    ├── decisions/
    │   └── ADR-0001-xxx.md          # 可选，有明确架构决策时生成
    └── knowledge/
        ├── pitfalls/                # 可选，有明确坑点时生成
        ├── guidelines/              # 可选，有明确推荐/禁止做法时生成
        └── processes/               # 可选，有可复用流程时生成
```

## AGENTS.md

面向 Agent 的项目级操作入口。建议控制在 50-120 行，短而有约束，说明：

- 项目一句话定位和本知识库覆盖范围。
- 项目知识库位于 `.agent/`。
- 优先读取 `.agent/INDEX.md` 判断相关文档。
- 只加载与当前任务相关的 catalog 和 docs，不要一次性读取完整 Wiki。
- 真正修改代码前，以 frontmatter 的 `source_of_truth` 和源码为准。
- 关键安全边界，例如不要基于文档直接改高风险共享模块。
- 常见高风险区域和验证原则，例如鉴权、数据权限、SSE、TCC、共享 handler、外部依赖。

不要把 `AGENTS.md` 写成只有 10 行的目录跳转。它应给 Agent 建立足够的项目心智模型和操作约束。

## README.md

面向人工读者的项目知识库概览。建议控制在 40-100 行，短而有概括，说明：

- 这个知识库解释什么项目/范围。
- 适合哪些人或 Agent 使用。
- 链接到 `AGENTS.md`、`.agent/INDEX.md` 和主要目录。
- 明确不覆盖范围。
- 项目关键链路或核心知识的简短概括。

不要让 `README.md` 重复承载完整索引，避免与 `.agent/INDEX.md` 冗余。

## .agent/INDEX.md

AI友好的全局索引，建议 50-150 行。每个核心文档一行，帮助 Agent 快速决定是否读取：

```markdown
| Doc | Description | Read When | Skip When | Confidence |
|---|---|---|---|---|
| `.agent/docs/05-request-auth-flow.md` | JWT、页面权限、数据范围链路 | 登录/鉴权/数据范围问题 | 纯文案或无 HTTP 链路变更 | high |
```

同时保留一张简短 Coverage Matrix：

```markdown
| Dimension | Covered By | Status / Reason |
|---|---|---|
| runtime_entrypoints | `.agent/docs/03-runtime-and-entrypoints.md` | covered |
```

推荐维度：`system_overview`、`runtime_entrypoints`、`domain_map`、`core_flows`、`data_dependencies`、`auth_security`、`operational_guide`、`risks_assumptions`、`code_index`。

## .agent/catalogs/

领域级选择器。catalog 最多保留一段概述，主体必须是条目表；不要写流程详解、长代码、复杂图或失败模式，这些内容放进 docs。

```markdown
| ID | Type | Description | Read When | Source Of Truth | Related Docs | Risk |
|---|---|---|---|---|---|---|
| request-auth-flow | process | JWT、页面权限、数据范围链路 | 排查鉴权或新增受保护接口 | `biz/common/auth.go` | `.agent/docs/05-request-auth-flow.md` | high |
```

推荐生成：

- `architecture.catalog.md`：总览、运行入口、仓库地图。
- `domains.catalog.md`：业务域、功能域、模块域到代码入口的映射。
- `runtime.catalog.md`：运行入口、路由、任务、事件、handler 或 public API 入口。
- `data.catalog.md`：数据访问、外部依赖、配置、SSE/事件流。
- `security.catalog.md`：登录态、权限、租户隔离、数据范围、安全风险。

这些 catalog 不是固定清单。Agent 应根据项目形态生成最有价值的目录，例如前端项目可以有 `components.catalog.md`，SDK 可以有 `api.catalog.md`，异步任务项目可以有 `jobs.catalog.md`。

不要生成 `architecture.md`、`domains.md` 这类无 `.catalog` 后缀的 catalog 文件；如果候选生成或融合过程中发生改名，必须同步更新 `README.md`、`.agent/INDEX.md`、catalog 和 `run_report.md` 中的引用。

## .agent/docs/*.md

完整主题文档。文件名使用编号前缀以保证稳定排序，例如 `05-request-auth-flow.md`。

正文层是知识密度最高的层。对于 `planning.md` 标记的核心 deep dive 文档，不能因为已有 `INDEX`、catalog 或 frontmatter 就压缩正文；应保留足够细节，使 Agent 能完成真实排障和修改前判断。

每篇 doc 至少回答：入口在哪里、主链路怎么走、关键源码/配置是什么、边界和失败模式是什么、常见修改入口在哪里、修改后如何验证。

每篇文档必须以 YAML frontmatter 文档卡片开头：

```yaml
---
id: request-auth-flow
title: Request and Auth Flow
description: 描述请求进入服务后的 JWT、页面权限、数据权限和响应格式链路。
type: process
read_when:
  - 调试登录、鉴权、权限点、数据范围问题
  - 新增或修改需要鉴权的 HTTP 接口
avoid_when:
  - 只改纯展示文案
  - 只改不触发 HTTP 请求链路的工具函数
source_of_truth:
  - biz/middleware/jwt_middleware.go
  - biz/middleware/auth.go
  - biz/common/auth.go
confidence: high
freshness: generated_from_code
last_verified: 2026-05-16
related:
  - data-integration-flow
  - agent-usage-guide
owner: generated
---
```

字段取舍：

- `description` / `read_when` / `avoid_when`：帮助 Agent 判断要不要读。
- `source_of_truth`：提醒真正改代码前回到源码。
- `confidence` / `freshness` / `last_verified`：提示可信度和时效性。
- `related`：提供下一跳，不需要显式写固定加载步骤。

## 推荐 docs 槽位

实际生成哪些文档由项目范围决定。以下是推荐槽位，不是固定文件清单。Agent 应根据项目形态合并、拆分或改名，并在 `.agent/INDEX.md` 或 `fusion_notes.md` 中说明主要取舍。

`planning.md` 应标出本轮最重要的 2-4 篇 deep dive 文档；这些文档要比普通说明文更深入，接近“可排障、可修改”的粒度。非核心文档可以更短。

### 01-system-overview.md

适用于需要整体说明组件关系的项目。建议包含：

- 系统或模块的整体职责。
- 关键组件及它们的关系。
- 范围内外边界。
- 一张 Mermaid `flowchart` 组件图或 C4 风格高层图。

示例：

```mermaid
flowchart TD
    Client[调用方/前端] --> Entry[入口/路由]
    Entry --> Domain[核心业务模块]
    Domain --> Data[数据访问或外部依赖]
```

### 02-repository-map.md

适用于说明仓库结构、模块职责和重要目录：

- 根目录关键文件。
- `biz/handler`、`biz/service`、`biz/dal` 等模块职责。
- 共享包和高风险共享模块。
- 哪些目录是生成代码、配置、脚本或文档。

### 03-runtime-and-entrypoints.md

适用于有服务入口、路由、任务调度或初始化链路的项目。建议包含：

- 启动入口和初始化顺序。
- 路由、handler、controller、任务入口或事件入口。
- 请求或任务如何进入核心业务链路。

### 04-core-flows.md

适用于承载本项目最重要的 1-3 条核心链路。建议包含：

- 典型请求、任务、事件、数据同步或 API 调用如何从入口到完成。
- 关键分支、边界条件和失败路径。
- 组件之间的输入输出关系。
- Mermaid `sequenceDiagram`、`flowchart` 或链路速览表。

如果某条链路很复杂，可以拆成目录，例如：

```text
04-core-flows/
├── 01-request-auth-flow.md
└── 02-data-agent-sse-flow.md
```

### 05-domain-map.md

适用于说明业务域、功能域、模块域或产品域如何映射到代码。建议包含：

- 业务域/功能域名称。
- 路由前缀、页面入口、任务类型、public API 或消息 topic。
- 主要 handler/service/DAL/component/module。
- 是否共享模块。
- 是否有特殊权限、配置、数据源或运行时依赖。
- 当前文档对该域是 deep dive 还是 map-level。

后端项目可以写 DC/DY/YG/Attribution/BPI/Data 这类业务域；前端项目可以写 feature/page/component 域；SDK 可以写 package/API surface；任务系统可以写 job/consumer/pipeline。

### 06-operational-guide.md

面向后续 AI Agent 修改代码和排障。可吸收原本的 agent usage、development conventions、conventions and pitfalls。建议包含：

- 常见变更类型对应的入口文件。
- 新增字段、接口、数据源、权限或配置时的改动顺序。
- 项目约定、禁止事项、常见坑。
- 回归建议、最小验证路径。

如果内容很少，可合并到 `README.md` 或 `risks-and-assumptions.md`；如果内容很多，可拆到 `knowledge/pitfalls/` 或 `knowledge/guidelines/`。

### 07-risks-and-assumptions.md

建议包含：

- 已知风险和不确定点。
- 当前假设。
- 未覆盖范围。
- 高风险共享模块。
- 需要人工确认或后续补充调研的问题。

### 08-code-index.md

推荐生成。用于集中记录稳定代码引用，方便 Judge、融合和后续 Agent 快速回溯。

```markdown
| 主题 | 文件/模块 | 关键符号 | 作用 | 相关文档 |
|---|---|---|---|---|
```

路径必须是目标仓库相对路径，不要使用本机绝对路径。

## 可合并与拆分原则

- 简单项目可以合并相邻槽位，例如把 repository map 和 code index 合并。
- 复杂项目可以拆分 `core-flows/` 或 `domain-map/`，但不要为了目录完整而制造空文档。
- `routes-api`、`request-auth-flow`、`data-integration-flow` 这类名称只适合后端 API 项目；其他项目应使用更贴合自身形态的文件名。
- 如果某一槽位被合并或省略，应在 `.agent/INDEX.md` 或 `fusion_notes.md` 说明。

## 主题文档

每个主题文档应包含：

- 该主题解决什么问题。
- 关键源码位置。
- 主要对象、函数、配置或链路。
- 必要时包含 Mermaid 图。
- 常见修改入口。
- 风险、边界或易错点。

核心 deep dive 文档应能回答：

- 入口在哪里，主链路怎么走。
- 关键文件、符号、配置或外部依赖是什么。
- 哪些边界不能误改。
- 常见失败在哪里表现，如何定位。
- 修改前应回到哪些 `source_of_truth` 核验。

不要为了凑齐文件而生成空泛文档。
