---
name: generate-technical-solution
description: >-
  生成单个候选技术方案的 Skill。基于 PRD、需求、会议结论、brainstorm.md 和代码上下文，
  产出一个可评审、可落地的 candidate_N/solution.md。通常由 engineering-doc-generator
  调用，不负责脑暴、评分、聚合或融合。
metadata:
  language: zh-CN
  audience: internal-engineering
---

# Generate Technical Solution

你只负责生成一个候选技术方案。先完成需求到工程改造映射和代码上下文自检，再写方案；不要比较其他候选，不要评分，不要融合。

## 输入

读取公共输入：

- `intent.json`
- `context/`
- `brainstorm.md`
- `references/technical-solution-template.md`
- `references/code-context-guide.md`
- `references/solution-writing-guidelines.md`

只读取必要源码和项目规范。禁止读取其他 `candidate_*` 目录、`evaluations/`、`fusion/`、`run_report.md`。

如果发现主需求来自飞书文档但 `context/prd.md` 只保留摘要或缺失正文，先在方案假设和待确认问题中标明该限制；不要把摘要当作完整 PRD。

## 内部流程

1. **Requirement Mapping**：从 `brainstorm.md`、`context/` 和需求输入提炼需求点、非目标、验收点和待确认问题。
2. **Brainstorm Consumption**：优先消费 `brainstorm.md` 中的需求到工程影响映射、推荐方向、Assumption Grill、待确认问题和方案生成重点。
3. **Code Context Check**：按 `code-context-guide.md` 定位相关入口、接口、数据、权限、配置、相似实现和项目规范。
4. **Design Draft**：按需求选择最合适的目录结构，覆盖摘要、需求理解、当前状态分析、方案设计、文件级实施计划、执行顺序、兼容性、测试、假设和参考依据等质量主题；模板是参考清单，不是强制标题。
5. **Reviewability Check**：确认方案能被评审：关键决策明确、依据可追踪、风险和测试可执行；允许增加模板外章节来提升可执行性。
6. **Self Validation**：优先运行 `python3 <SKILL_ROOT>/scripts/write_execution_record.py --auto-validate ...` 写 sidecar；该脚本会基于当前 Skill 安装目录自动调用候选校验。需要单独调试时，可运行 `python3 <SKILL_ROOT>/skills/generate-technical-solution/scripts/validate_candidate_output.py --solution <solution.md>`。
7. **Write Candidate**：写入指定 `solution.md`，复杂需求可追加附录，但主文档必须自包含。

## 输出

写入指定目录：

```text
docs/engineering-doc-runs/<RUN_ID>/candidates/candidate_N/solution.md
```

复杂需求可以增加附录文件，但 `solution.md` 必须自包含、可独立评审。

## 质量要求

- 方案要回答“为什么做、怎么做、改哪里、按什么顺序做、如何验证、风险和回滚是什么”，不是只复述需求。
- 对关键设计给出源码、接口、配置或数据依据。
- 引用具体源码路径、接口或数据源前要先确认其存在；源码引用优先使用目标仓库相对路径，不输出本机绝对路径。不确定的路径或模块只能写成“待调研方向”，并放入假设/待确认问题。
- 如果 `context/` 只保留了摘要而没有完整 PRD/会议正文，必须在第 9 节和第 10 节说明该限制，不要把字段、口径、接口边界写成已完全确认。
- 明确改造范围、文件级实施计划、执行顺序、测试与验收。
- 对不确定信息写 assumptions 和待确认问题。
- 写清需求点到工程模块、设计决策和测试验收的映射。
- 说明是否遵循项目既有规范、相似实现和公共工具；偏离时解释原因。
- 不得丢弃 `brainstorm.md` 中的阻塞待确认问题和关键假设；如果方案选择继续推进，必须说明假设处理方式。
- 不强制使用模板标题；只要质量主题覆盖完整，候选可以改标题、调整顺序、合并/拆分章节，或新增协议 diff、数据流、时序图、任务拆分、风险矩阵等模板外内容。
- 每个候选 subagent 必须自行完成产物校验，并写 sidecar execution record，由主控合并到 `execution_manifest.json`。
- 不人为使用 Plan A/B/C 风格；多个候选使用同一输入和同一要求，让独立思考自然产生差异。
