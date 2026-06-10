# 代码调研指南

目标是找出能帮助 AI Agent 后续理解和修改代码的架构知识。

## Scope Snapshot

开始读源码前，先从 `intent.json`、`context/`、`planning.md` 提炼：

- 本候选要解释的项目、模块、链路或代码范围。
- 明确不覆盖的范围。
- 读者最可能用文档完成的任务，例如改接口、排障、扩展数据链路。
- 当前假设和缺失上下文。

如果范围仍不清楚，采用最小可行范围继续推进，并把假设写进候选文档；不要在候选生成阶段发散成问卷。

## Initial Exploration

先做宽而浅的探索，建立 mental model：

- 扫目录结构、README、配置、启动脚本和已有文档。
- 定位项目入口、初始化流程、路由、handler、controller 或任务入口。
- 识别主要分层、核心包、外部依赖和数据源。
- 找到与 `planning.md` 关注范围最相关的 2-5 条入口线索。

## Deep Research

围绕架构问题追真实调用链，而不是按目录穷尽阅读。

优先调研：

- 项目入口和初始化流程。
- 路由、handler、controller 或任务入口。
- service / domain / repository / data access 分层。
- 权限、鉴权、数据权限和租户隔离。
- 外部依赖、RPC、HTTP、消息队列、存储、缓存。
- 核心业务链路和数据流。
- 配置、环境变量、启动参数。
- 测试、mock、调试入口。

调研方式：

- 先用 `rg --files`、`rg` 定位入口和符号。
- 从真实调用链写文档，不凭目录名想象架构。
- 对不确定内容标注为假设，不要写成事实。

需要深挖时，优先沿这些问题展开：

- happy path：典型请求、任务或操作如何从入口走到核心处理完成。
- 边界：哪些模块属于本链路，哪些只是外部系统、SDK、框架或数据源。
- 数据流：输入如何转换、过滤、查询、聚合、返回。
- 权限与配置：鉴权、数据权限、开关、环境差异在哪里生效。
- 修改入口：新增字段、接口、数据源、权限或配置时通常改哪里。
- 业务域/功能域：用户需求通常落在哪个业务域、功能域、模块域、页面域、任务类型或 public API surface。

## Stop Criteria

满足以下条件后再落稿：

- 能从入口追踪一条典型请求或任务到核心处理完成，中间没有关键断点。
- 能说清核心组件的输入、输出、职责和依赖。
- 能明确范围内模块与外部依赖的边界。
- 能画出至少一张非占位 Mermaid 图，例如组件关系图、请求链路时序图或数据流图。
- 能给出常见修改或排障入口。
- 能用稳定代码引用支撑主要结论。

如果出现以下信号，说明还不该落稿：

- 使用“应该、可能、大概”描述关键链路。
- 发现未追踪的关键调用、配置、数据源或权限点。
- 无法解释数据如何从 A 流到 B。
- 画出的图仍是占位节点，不能对应到真实组件、文件、服务或数据源。

如果出现以下信号，说明调研已经过深，应停止扩散：

- 正在阅读外部库、框架内部或无关业务目录。
- 为了覆盖率逐文件阅读，而不是围绕架构问题阅读。
- 细节不会影响文档读者理解架构或后续修改。

## Code Reference Index

落稿前整理稳定代码引用。推荐单独写入 `code-index.md`，也可以放在 README 或主题文档中。

推荐字段：

```markdown
| 主题 | 文件/模块 | 关键符号 | 作用 | 相关文档 |
|---|---|---|---|---|
```

引用优先使用目标仓库根目录下的相对路径、包名、函数/结构体/常量/接口名。只有在片段非常稳定且确有必要时才使用行号。

路径规范：

- 推荐：`biz/common/auth.go`、`router_dc.go`、`biz/service/data_agent_service.go`
- 避免：`<LOCAL_ABSOLUTE_PATH>/acdata_api/biz/common/auth.go`
- 如果 run 目录在大仓库中，仍以被解释的目标项目为相对路径根，不要把本机 workspace 绝对路径写入最终文档。

## Mermaid 图

架构文档包默认应包含 Mermaid 图：

- 项目级或模块级文档优先使用 `flowchart` 表达组件关系和依赖边界。
- 请求、任务、数据同步、事件流优先使用 `sequenceDiagram` 表达时序。
- 业务域或模块域可以使用矩阵表、ASCII 分层图、Mermaid subgraph、链路速览表表达，不强制只用一种图。
- 图应只覆盖当前文档范围，不要把无关组件塞进一张大图。
- 图中节点名称要能映射到真实模块、文件、服务、数据源或外部依赖。

**Flowcharts** for component relationships:
```mermaid
flowchart TD
    A[Client] --> B[API Gateway]
    B --> C[Service]
    C --> D[(Database)]
```

**Sequence diagrams** for request flows:
```mermaid
sequenceDiagram
    Client->>API: Request
    API->>Service: Process
    Service-->>API: Response
    API-->>Client: Result
```

可借鉴的图示/结构表达：

- 分层架构图：用于说明 middleware / handler / service / DAL / external dependencies。
- 请求生命周期图：用于说明请求从入口到响应的顺序。
- 中间件链图：用于说明认证、权限、数据权限的执行位置。
- 数据访问栈图：用于说明 handler/service/DAL/外部系统关系。
- 链路速览表：用于以 `步骤 / 模块 / 关键调用 / 文件 / 备注` 方式快速定位。
- 失败模式表：用于说明常见症状、第一怀疑点、验证入口。
