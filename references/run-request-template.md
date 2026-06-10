# Run Request 模板

建议优先运行：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type technical_solution \
  --mode standard
```

或者：

```bash
python3 <SKILL_ROOT>/scripts/print_run_request_template.py \
  --document-type architecture_doc \
  --mode lightweight
```

如果需要手工填写，只保留这些字段：

- `RUN_ID`
- `文档类型`
- `模式`
- `主需求来源`
- `主项目`
- `范围`
- `输出目录`

模板输出已经默认对齐 `agent_plan.json`，不要再手写长篇流程要求。
