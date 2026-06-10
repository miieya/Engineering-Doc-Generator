# 上下文契约

上下文契约只定义最小可执行输入和来源索引，不做复杂问卷，也不强制统一每份输入文件的内容格式。

`context_collection` 的目标是让后续 Agent 清楚：

- 用户提供了哪些材料。
- 每份材料来自哪里、是什么、用于什么。
- 当前上下文是否已经足够继续。
- 是否存在需要用户确认的关键冲突。

不要在这里做深度代码调研或提前写方案。深度调研交给后续候选生成 Skill。

## architecture_doc

最小上下文：

- 项目、模块或链路范围。
- 如果当前工作区明确，可以默认当前项目。

增强上下文：

- 目标读者。
- 关注链路。
- 运行标识。

默认行为：

- 不要求 PRD、会议纪要或需求描述。
- 只在无法判断项目或范围时追问。
- 当前工作区明确时，可把当前仓库记录为 `code` 类型、`code_reference` 用途的来源并继续。

## technical_solution

最小上下文：

- PRD 链接、需求正文、会议结论、用户口述目标之一。
- `context_manifest.json.sources[]` 至少有一个 primary requirement 来源。

增强上下文：

- 会议纪要。
- 飞书文档。
- 群消息或讨论 thread。
- 业务域、相关模块、PSM、接口约束、数据约束。
- 代码仓库路径。

默认行为：

- 缺少增强上下文时记录假设并继续。
- 缺失信息会改变技术路线、接口边界、数据语义、权限安全或实施范围时，最多追问 1-3 个关键问题。
- 如果 PRD、会议结论、群消息或用户口述之间存在关键冲突，先说明 Agent 判断和理由，再向用户确认。

primary requirement 来源判定：

- `source.role` 包含 `primary_requirement` 时直接视为主需求来源。
- 或 `source.type` 属于 `prd`、`requirement`、`user_input`、`meeting_conclusion`、`lark_doc`、`lark_message`，且 `role` 不是纯 `code_reference` / `background`。
- 技术方案分支建议为每个 source 填写 `role`，尤其要标出主需求、背景资料、代码参考、讨论记录或约束来源。

## context/ 目录

```text
context/
├── raw_inputs.md
├── prd.md
├── lark_docs.md
├── lark_messages.md
├── code_context.md
└── context_manifest.json
```

只生成实际需要的文件。`raw_inputs.md`、`prd.md`、`lark_docs.md`、`lark_messages.md`、`code_context.md` 都不要求固定模板，可以保留原始格式或轻量摘要。

## context_manifest.json

`context_manifest.json` 是上下文阶段最重要的结构化产物。它不承载全文内容，只记录来源索引、最小可执行判断和需要确认的问题。

`prepare_run_dir.py` 会预创建空的 `context/context_manifest.json`。上下文阶段应读取该文件后覆盖/更新内容，不要按新建文件方式写入；如果使用的编辑工具区分“创建”和“覆盖”，必须选择覆盖/更新既有文件。

引用旧 run、架构文档或外部资料时，只写来源索引和简短作用说明。除非当前阶段确实需要，不要把旧 run 的候选、Judge、融合正文整包复制进 context；后续候选生成器可按需读取具体章节。

建议结构：

```json
{
  "run_id": "<RUN_ID>",
  "document_type": "technical_solution",
  "minimum_context_ready": true,
  "sources": [
    {
      "id": "source_1",
      "type": "prd | lark_doc | lark_message | user_input | code | other",
      "title": "来源标题或简述",
      "path": "context/prd.md",
      "url": "https://...",
      "description": "这个来源是什么，包含什么信息",
      "role": "primary_requirement | background | code_reference | discussion | constraint"
    }
  ],
  "missing_context": [],
  "assumptions": [],
  "conflicts": []
}
```

字段要求：

- `sources` 至少包含一个来源。每个来源至少写清 `type`、`title`、`description`。
- `path` 和 `url` 按实际情况填写；没有就省略，不要编造。
- `role` 用来说明来源用途，可自由选择短语，不需要强枚举；技术方案分支推荐必填，并至少标出一个 primary requirement 来源。
- `missing_context` 只记录缺失但有价值的信息；不阻塞的信息可以带假设继续。
- `assumptions` 记录继续执行时采用的假设。
- `conflicts` 记录来源间的关键冲突，以及是否需要用户确认。

冲突记录建议：

```json
{
  "summary": "PRD 说需要支持 X，但会议记录提到暂不支持 X",
  "sources": ["source_1", "source_2"],
  "agent_judgement": "倾向以 PRD 为准，因为它是正式需求文档",
  "needs_user_confirmation": true
}
```

如果存在 `needs_user_confirmation: true` 的冲突，总控应先向用户说明判断并请求确认，不要直接进入后续阶段。
