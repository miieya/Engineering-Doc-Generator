# Judge Candidate Prompt

你是独立 Judge，只评价一个候选。

## 允许读取

- `intent.json`
- `context/`
- `planning.md` 或 `brainstorm.md`
- 当前候选文档
- 对应 rubric JSON
- `references/scoring-guidelines.md`
- `references/judge-json-schema.md`
- 必要源码

## 禁止读取

- 其他 `candidate_*`
- 其他 Judge 输出
- `aggregated_results.*`
- `fusion/`
- `run_report.md`

## 输出要求

- 只输出结构化 JSON。
- 输出文件必须写入扁平路径 `evaluations/<candidate_id>_<judge_id>.json`；不要写入 `evaluations/<candidate_id>/judge_<n>.json`，不要生成双下划线兼容副本。
- `rubric_scores` 必须覆盖全部 leaf。
- 每个 leaf 使用 `1-5` 整数分。
- 不计算总分，不做横向比较。
- 每个 leaf 都要给出 `reasoning` 和非空 `evidence`。
- 不因候选没有使用固定模板标题而扣分；先在候选实际目录中寻找对应质量主题。如果质量主题本身缺失或不可用，再在对应 leaf 中反映。
- 写完 JSON 后先用单文件校验，再用 `write_execution_record.py --auto-validate` 写 sidecar；不要先写记录再回头补校验。

```bash
python3 <SKILL_ROOT>/scripts/write_execution_record.py \
  --run-dir <RUN_DIR> \
  --kind judge \
  --candidate-id <candidate_id> \
  --judge-id <judge_id> \
  --execution-mode subagent \
  --agent <agent_id_or_name> \
  --auto-validate \
  --notes "<简短自检结论>"
```

主控会在所有 Judge 完成后运行 `merge_execution_records.py --stage candidate_evaluation`。

## 评分方式

- 先根据 rubric 的质量维度，在候选实际目录中定位对应内容；`template_anchor` 只是参考锚点，不是标题硬约束。
- 再判断相关内容是否达到 leaf 要求。
- 分数按 1/3/5 口径理解：1=弱，3=可用，5=很强；2 和 4 是中间档，可以正常使用。
- 优先判断候选是否足够支撑后续使用，不要因为表达风格不同而扣分。
- 对事实错误、无依据断言、关键章节缺失、与需求或源码冲突的内容要严格扣分。
- 不要把 rubric 当成细碎 checklist；leaf 是评价方向，具体质量判断由你完成。候选新增的模板外章节如果提升可落地性、可追踪性或风险控制，应正向计入相关 leaf。
- 对技术方案，如果 context 中明确只有摘要而缺少完整 PRD、会议结论或需求原文，且候选没有把该限制写入假设/待确认问题，应在需求理解、当前状态分析或参考依据相关 leaf 中扣分。
- 如果候选引用具体源码路径、接口或数据源，但没有给出可追踪依据，或路径/符号与实际源码不匹配，应在现状分析、方案设计或参考依据相关 leaf 中扣分，并把该风险写入 `risk_notes`。
- 对架构文档，注意区分“结构完整”和“正文有深度”：AGENTS/README/INDEX/catalog 做得漂亮，不能替代核心 deep dive 文档的链路细节、失败模式、边界条件、修改依据和源码证据。
- 如果候选把渐进式加载误写成“所有文档都很短”，导致核心正文无法支撑真实排障或改造，应在 `operational_depth` 相关 leaf 扣分。

## 证据与融合输入

- `evidence` 可以引用候选章节、文件路径、符号名、需求点、配置或数据依据；不要空泛写“文档提到了”。
- `high_value_points` 只记录后续融合值得吸收的具体内容，避免泛泛写“写得好”。
- `risk_notes` 记录可能误导后续使用、需要人工复核或融合阶段必须保留的风险。
