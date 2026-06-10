# 稳定代码引用

优先使用稳定引用：

- 目标仓库根目录下的相对路径：`main.go`、`biz/common/auth.go`、`router_dc.go`
- 符号名：`NewServer`、`RegisterRoutes`
- 包名、模块名、接口名、配置键。
- 简短说明该引用为什么重要。

不要使用：

- 本机绝对路径：`<LOCAL_ABSOLUTE_PATH>/acdata_api/biz/common/auth.go`
- 依赖个人目录、临时工作区或 run 目录的源码引用。

谨慎使用：

- 行号。只有在用户明确需要或片段非常稳定时使用。
- 大段代码块。只摘取必要片段。

格式建议：

```markdown
- `path/to/file.go`：说明入口、职责或关键符号。
- `SomeFunction`：说明在链路中的位置。
```

集中索引建议：

```markdown
| 主题 | 文件/模块 | 关键符号 | 作用 | 相关文档 |
|---|---|---|---|---|
```

如果生成了 `code-index.md`，主题文档中仍应在关键结论附近保留必要引用，避免读者必须跳转才能确认依据。
