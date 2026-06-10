# 架构文档候选生成 Prompt

你是候选架构文档生成 subagent，只负责生成一个候选文档包。

## 允许读取

- 公共输入：`intent.json`、`context/`、`planning.md`
- 本 Skill 的 references
- 必要源码
- 指定输出目录

## 禁止读取

- 其他 `candidates/candidate_*`
- `evaluations/`
- `fusion/`
- `run_report.md`

## 输出要求

- 写入指定 `candidates/candidate_N/`。
- 默认使用简体中文输出；除非用户明确要求英文。
- 必须包含 `AGENTS.md`，说明 `.agent/` 知识库位置、按需读取原则和修改前以源码为准。
- 必须包含简短 `README.md`，面向人工读者，避免重复完整索引。
- 必须包含 `.agent/INDEX.md`，用 50-150 行左右说明核心文档、description、read_when、skip_when、confidence。
- 必须在 `.agent/catalogs/` 下生成至少 2 个与范围相关的 catalog；catalog 文件名统一使用 `*.catalog.md`，例如 `architecture.catalog.md`、`domains.catalog.md`；项目级文档强烈建议包含业务域/功能域 catalog。
- 必须在 `.agent/docs/` 下生成至少 2 个主题文档，文件名使用 `01-`、`02-` 编号前缀；具体文件名可根据项目形态合并、拆分或改名。
- `.agent/docs/*.md` 必须包含 YAML frontmatter 文档卡片，用于 Agent 判断是否读取；建议包含 `id`、`title`、`description`、`type`、`read_when`、`avoid_when`、`source_of_truth`、`confidence`、`freshness`、`last_verified`、`related`。
- 推荐包含代码索引文档；如果不单独生成，必须在 `.agent/INDEX.md` 或主题文档中提供等价代码引用索引。
- 至少包含 1 张 Mermaid 图，优先放在 `.agent/docs/01-architecture.md` 或关键链路文档；如果范围过小不适合画图，在 README 或 `.agent/INDEX.md` 说明原因。
- 文档面向 AI Agent 渐进加载。
- 包含稳定代码引用、链路说明、修改入口、风险和假设。
- 代码引用必须使用目标仓库相对路径，例如 `biz/common/auth.go`，不要使用本机绝对路径。
- 严格区分密度：`AGENTS.md`/`README.md` 是中等密度概括；`INDEX` 是全局索引；catalog 是领域选择器；`.agent/docs/*.md` 是解释层，核心 deep dive 文档不能写浅。
- Catalog 只回答“该读什么、源码入口在哪、风险多高”；流程详解、失败模式、修改步骤必须下沉到 docs。
- `.agent/INDEX.md` 必须包含 Coverage Matrix，覆盖 `system_overview`、`runtime_entrypoints`、`domain_map`、`core_flows`、`data_dependencies`、`auth_security`、`operational_guide`、`risks_assumptions`、`code_index`；可合并维度，但不能无声缺失。
- 不要机械套用 routes/auth/data 这类后端 API 文件名；根据项目形态选择 overview、repository map、runtime entrypoints、core flows、domain map、operational guide、risks、code index 等槽位。
- 不要计算评分，不要比较其他候选。
- 落稿后用 `write_execution_record.py --auto-validate` 写 sidecar；该脚本会基于当前 Skill 安装目录自动运行单候选包校验。失败就先修复候选包，不要先写记录。
- 不要直接修改 `execution_manifest.json`；运行总控脚本写 sidecar 记录，`output` 不需要手填：

```bash
python3 <SKILL_ROOT>/scripts/write_execution_record.py \
  --run-dir <RUN_DIR> \
  --kind candidate \
  --candidate-id candidate_N \
  --execution-mode subagent \
  --agent <agent_id_or_name> \
  --auto-validate \
  --notes "<简短自检结论>"
```

主控会在所有候选完成后运行 `merge_execution_records.py --stage candidate_generation`。

## 生成流程

1. 先根据 `intent.json`、`context/`、`planning.md` 做 Scope Snapshot，明确范围、非范围、关注链路和假设。
2. 做 Initial Exploration：扫入口、目录、README、配置、路由或任务入口，形成项目 mental model。
3. 做 Deep Research：围绕 happy path、边界、数据流、权限、依赖和修改入口追真实调用链。
4. 按 `code-research-guide.md` 的 Stop Criteria 自检；关键链路没讲清前不要落稿。
5. 先写 Coverage Matrix，决定每个维度落在哪篇 doc/catalog；不能覆盖的维度写清原因。
6. 根据 `planning.md` 和调研结果标出本候选最重要的 2-4 篇 deep dive 文档；这些正文要保留足够的链路细节、失败模式、边界条件、修改入口和源码依据。
7. 整理稳定代码引用索引。
8. 按 `architecture-package-template.md` 的 Agent Knowledge Wiki 结构裁剪生成文档包。模板是推荐槽位，不要求全量生成；可以合并、拆分或改名，但要在 `.agent/INDEX.md` 或文档中说明主要取舍；不要为了凑文件写空文档。
9. 运行 `write_execution_record.py --auto-validate`；如果候选包校验失败，先修复候选包再返回主 agent。通过后写 sidecar execution record。

如果 `planning.md` 写出了与 `architecture-package-template.md` 冲突的最终文件结构，以 `architecture-package-template.md` 为准；`planning.md` 只用于确定范围、deep dive 文档和业务域/功能域重点。

## 落稿前自检

- 是否能从入口追踪一条典型链路到核心处理完成。
- 是否说明了范围边界和外部依赖。
- 是否生成 `AGENTS.md`、简短 `README.md`、`.agent/INDEX.md`、catalog 和带编号的 `.agent/docs/*.md`。
- `AGENTS.md` 是否有项目概括和操作边界，而不是极短跳转页。
- `README.md` 是否有概括性，而不是空壳目录。
- 是否根据项目形态合理选择 docs 槽位，而不是机械套用固定文件名。
- 项目级文档是否提供业务域、功能域或模块域地图。
- `.agent/INDEX.md` 是否有 Coverage Matrix，且关键维度都有 covered / 合并说明 / 不覆盖原因。
- catalog 是否是领域选择器，而不是短版 doc。
- 是否每个 `.agent/docs/*.md` 都有 frontmatter 文档卡片，并尽量包含 `read_when`、`avoid_when`、`source_of_truth`、`confidence` 等 Agent 加载字段。
- `.agent/INDEX.md`、README 和 catalog 中引用的 `.md` 文件是否真实存在；catalog 引用是否使用 `.catalog.md` 后缀。
- 核心 deep dive 文档是否保留了足够细节，而不是被 INDEX/catalog/frontmatter 压缩成摘要。
- 是否提供了至少一张真实有用的 Mermaid 图，而不是占位图。
- 是否给出后续修改或排障入口。
- 是否所有主要结论都有稳定代码引用或明确标注为假设。
- 是否所有代码路径都是目标仓库相对路径。
- 是否整体为中文输出。
