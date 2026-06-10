# Customize Templates

本页说明如果要替换技术方案模板或架构文档模板，应该优先改哪些文件。原则是：先改指令和模板，再改评分标准；只有改变硬性结构约束时，才改校验脚本。

## Read This First

本页是修改路线图，可能滞后于实际实现。动手前先检查当前 Skill 包中的实际文件，尤其是对应子 Skill 的 `SKILL.md`、`prompts/`、`references/` 和校验脚本。若本页和实际脚本冲突，以脚本和校验结果为准。

## General Rule

- 只调整文档写法、章节、表达风格：通常改 `references/` 和 `prompts/`。
- 调整“好文档”的评价标准：改 `skills/evaluate-engineering-doc/references/*.json`。
- 调整最终产物必须满足的硬约束：才改 `scripts/` 校验逻辑。
- 改完一份 Skill 包后，如果仓库内同时保留 `.claude` 和 `.coco`，需要同步另一份。

## Technical Solution Template

技术方案候选生成主要由这些文件控制：

```text
skills/generate-technical-solution/references/technical-solution-template.md
skills/generate-technical-solution/prompts/candidate-technical-solution.md
skills/generate-technical-solution/SKILL.md
```

如果只是想改变技术方案的章节结构、内容重点、表达风格，优先改上面三个文件。

融合阶段的最终方案要求在：

```text
skills/fuse-engineering-doc/references/fusion-technical-solution.md
skills/fuse-engineering-doc/prompts/fuse-candidates.md
skills/fuse-engineering-doc/SKILL.md
```

评分标准在：

```text
skills/evaluate-engineering-doc/references/scoring-technical-solution.json
skills/evaluate-engineering-doc/prompts/judge-candidate.md
skills/evaluate-engineering-doc/references/scoring-guidelines.md
```

只有当你改变了技术方案候选或最终方案的硬性校验规则，才考虑修改：

```text
skills/generate-technical-solution/scripts/validate_candidate_output.py
skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py
scripts/stage_contract.py
```

例如：如果只是把“测试与验收”改名为“验证计划”，一般不需要改脚本；如果要求最终方案必须包含某个固定 JSON block，才需要改校验。

## Architecture Doc Template

架构文档候选包主要由这些文件控制：

```text
skills/describe-architecture-package/references/architecture-package-template.md
skills/describe-architecture-package/prompts/candidate-architecture-doc.md
skills/describe-architecture-package/SKILL.md
```

如果只是想调整 Wiki 样式、Catalog/Docs 分工、推荐文档槽位或正文深度，优先改上面三个文件。

融合阶段的最终架构 Wiki 要求在：

```text
skills/fuse-engineering-doc/references/fusion-architecture-doc.md
skills/fuse-engineering-doc/prompts/fuse-candidates.md
skills/fuse-engineering-doc/SKILL.md
```

评分标准在：

```text
skills/evaluate-engineering-doc/references/scoring-architecture-doc.json
skills/evaluate-engineering-doc/prompts/judge-candidate.md
skills/evaluate-engineering-doc/references/scoring-guidelines.md
```

只有当你改变最终 Wiki 的硬性文件树、frontmatter、catalog/docs 命名规则或链接规则，才考虑修改：

```text
skills/describe-architecture-package/scripts/validate_candidate_package.py
skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py
scripts/stage_contract.py
```

例如：如果只是把 docs 推荐槽位从“运行链路、数据访问、权限”调整为更贴合前端项目的“页面、状态、接口”，通常不需要改脚本；如果取消 `.agent/INDEX.md` 或 `.agent/catalogs/`，就必须同步改校验。

## Run Request Template

如果要调整用户发起任务时填写的内容，修改：

```text
references/run-request-template.md
scripts/print_run_request_template.py
```

## Run Report Template

如果要调整运行报告结构，修改：

```text
skills/fuse-engineering-doc/references/run-report-template.md
```

如果删除或重命名报告必填章节，还需要同步：

```text
skills/fuse-engineering-doc/scripts/validate_engineering_doc_run.py
scripts/stage_contract.py
```

## Stage Protocol

不建议轻易修改阶段顺序、候选数量、Judge 数量、sidecar 协议或 manifest 结构。确实需要改时，至少检查：

```text
scripts/prepare_run_dir.py
scripts/write_execution_record.py
scripts/merge_execution_records.py
scripts/validate_stage.py
scripts/stage_contract.py
scripts/advance_current_stage.py
scripts/complete_run.py
scripts/next_action.py
```

这类修改会影响整条链路，建议先做 lightweight 回归。

## Validation After Changes

改完后建议至少运行：

```bash
python3 <SKILL_ROOT>/scripts/check_distribution_readiness.py \
  --skill-root <SKILL_ROOT>
```

如果仓库里同时保留两份 Skill 包：

```bash
python3 <SKILL_ROOT>/scripts/check_distribution_readiness.py \
  --skill-root <SKILL_ROOT> \
  --compare-root <OTHER_SKILL_ROOT>
```

修改 Python 脚本后建议编译检查：

```bash
PYTHONPYCACHEPREFIX=/private/tmp/codex_pycache python3 -m py_compile <CHANGED_PY_FILES>
```
