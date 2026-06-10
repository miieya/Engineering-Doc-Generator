#!/usr/bin/env python3
"""Print a copyable engineering-doc-generator request template."""

from __future__ import annotations

import argparse


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="输出组内可复制的工程文档生成请求模板")
    parser.add_argument("--document-type", choices=["technical_solution", "architecture_doc"], required=True)
    parser.add_argument("--mode", choices=["standard", "lightweight"], required=True)
    return parser.parse_args()


def counts_for_mode(mode: str) -> tuple[int, int, str]:
    if mode == "lightweight":
        return 2, 1, "轻量模式"
    return 3, 3, "标准模式"


def document_label(document_type: str) -> str:
    if document_type == "technical_solution":
        return "AI Agent 可使用的技术方案文档"
    return "AI Agent 可使用的架构文档包"


def source_placeholder(document_type: str) -> str:
    if document_type == "technical_solution":
        return "<PRD_URL_OR_REQUIREMENT_TEXT>"
    return "<CODE_SCOPE_OR_ARCHITECTURE_SOURCE>"


def scope_placeholder(document_type: str) -> str:
    if document_type == "technical_solution":
        return "<BACKEND_ONLY_OR_MODULE_SCOPE>"
    return "<PROJECT_OR_MODULE_SCOPE>"


def main() -> int:
    args = parse_args()
    candidate_count, judge_count, mode_label = counts_for_mode(args.mode)
    label = document_label(args.document_type)
    print(
        f"""/engineering-doc-generator 请使用该 skill，在 <PROJECT_PATH> 项目目录下生成 {label}。

RUN_ID: <RUN_ID>
文档类型: {args.document_type}
模式: {mode_label}，candidate_count={candidate_count}, judge_count={judge_count}
主需求来源: {source_placeholder(args.document_type)}
主项目: <PROJECT_PATH>
范围: {scope_placeholder(args.document_type)}
输出目录: <PROJECT_PATH>/docs/engineering-doc-runs/<RUN_ID>/

要求:
- 按 stage loop 执行，尽量一次对话跑到 completed。
- 如果主需求来源是飞书文档，请使用 lark-cli 读取并尽量完整保存正文到 context/prd.md。
- 阶段恢复和 agent 补跑以 next_action.py 输出为准。
"""
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
