#!/usr/bin/env python3
"""Validate a single technical-solution candidate output.

This intentionally checks the document shell and traceability basics only.
It does not require fixed section titles because candidates may choose their
own structure and add domain-specific sections.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


MIN_CHARS = 500
LOCAL_ABSOLUTE_PATH_PATTERNS = [
    re.compile(r"/" r"Users/"),
    re.compile(r"/private/"),
]
RECOMMENDED_TOPICS = {
    "goal_or_summary": ["目标", "摘要", "背景", "问题"],
    "requirement_mapping": ["需求", "验收", "映射", "范围"],
    "current_state": ["现状", "代码", "接口", "链路", "模块"],
    "solution_design": ["方案", "设计", "改造", "取舍"],
    "implementation": ["实施", "步骤", "文件", "模块", "落地"],
    "compatibility": ["兼容", "灰度", "回滚", "降级"],
    "testing": ["测试", "验证", "验收", "联调"],
    "uncertainty": ["假设", "决策", "待确认", "风险"],
    "references": ["依据", "参考", "源码", "PRD", "文档"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验单个候选技术方案输出")
    parser.add_argument("--solution", required=True, help="candidate_N/solution.md 路径")
    return parser.parse_args()


def warn_local_absolute_paths(text: str, path: Path, warnings: list[str]) -> None:
    if any(pattern.search(text) for pattern in LOCAL_ABSOLUTE_PATH_PATTERNS):
        warnings.append(
            f"{path} contains local absolute paths; prefer repo-relative source paths"
        )


def main() -> int:
    args = parse_args()
    path = Path(args.solution)
    errors: list[str] = []
    warnings: list[str] = []

    if not path.is_file():
        errors.append(f"missing: {path}")
    else:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            errors.append(f"empty: {path}")
        if len(text) < MIN_CHARS:
            errors.append(f"{path} too short for a self-contained technical solution")
        if not re.search(r"(?m)^#{1,6}\s+\S", text):
            errors.append(f"{path} must contain at least one markdown heading")
        warn_local_absolute_paths(text, path, warnings)

        found = []
        for topic, keywords in RECOMMENDED_TOPICS.items():
            if any(keyword in text for keyword in keywords):
                found.append(topic)
            else:
                warnings.append(f"recommended topic not clearly found: {topic}")
        if len(found) < 7:
            errors.append(
                f"{path} covers only {len(found)}/{len(RECOMMENDED_TOPICS)} recommended quality topics"
            )

    if errors:
        print("candidate output invalid")
        for error in errors:
            print(f"- {error}")
        for warning in warnings:
            print(f"- warning: {warning}")
        return 1

    print("candidate output valid")
    for warning in warnings:
        print(f"- warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
