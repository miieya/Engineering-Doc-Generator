#!/usr/bin/env python3
"""Validate a single architecture-doc candidate package."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

LOCAL_USER_PATH = "/" "Users/"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验单个候选架构文档包")
    parser.add_argument("--candidate-dir", required=True, help="candidates/candidate_N 目录")
    return parser.parse_args()


def non_empty(path: Path) -> bool:
    return path.is_file() and bool(path.read_text(encoding="utf-8").strip())


def has_frontmatter(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    return text.startswith("---\n") and "\n---" in text[4:]


def markdown_links(text: str) -> list[str]:
    return re.findall(r"\[[^\]]+\]\(([^)#][^)]+\.md)(?:#[^)]+)?\)", text)


def warn_catalog_depth(path: Path, candidate_dir: Path, warnings: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    second_level_headers = re.findall(r"(?m)^##\s+", text)
    if len(second_level_headers) > 2:
        warnings.append(
            f"{path.relative_to(candidate_dir)} looks too deep for a catalog; keep details in docs"
        )
    if "```mermaid" in text:
        warnings.append(
            f"{path.relative_to(candidate_dir)} contains Mermaid; catalogs should usually link to docs instead"
        )


def main() -> int:
    args = parse_args()
    candidate_dir = Path(args.candidate_dir)
    errors: list[str] = []
    warnings: list[str] = []

    if not candidate_dir.is_dir():
        errors.append(f"missing candidate dir: {candidate_dir}")
    else:
        required = [
            "AGENTS.md",
            "README.md",
            ".agent/INDEX.md",
        ]
        for rel in required:
            if not non_empty(candidate_dir / rel):
                errors.append(f"missing or empty: {rel}")
        if non_empty(candidate_dir / ".agent" / "INDEX.md"):
            index_text = (candidate_dir / ".agent" / "INDEX.md").read_text(encoding="utf-8")
            if "Coverage Matrix" not in index_text:
                warnings.append(".agent/INDEX.md should include a Coverage Matrix")

        catalogs_dir = candidate_dir / ".agent" / "catalogs"
        docs_dir = candidate_dir / ".agent" / "docs"
        if not catalogs_dir.is_dir():
            errors.append("missing: .agent/catalogs")
        else:
            catalogs = sorted(catalogs_dir.glob("*.catalog.md"))
            if len(catalogs) < 2:
                errors.append(".agent/catalogs requires at least two *.catalog.md files")
            for path in catalogs:
                warn_catalog_depth(path, candidate_dir, warnings)

        if not docs_dir.is_dir():
            errors.append("missing: .agent/docs")
        else:
            docs = sorted(docs_dir.glob("*.md"))
            numbered_docs = [
                path for path in docs if path.name[:2].isdigit() and path.name[2:3] == "-"
            ]
            if len(numbered_docs) < 2:
                errors.append(".agent/docs requires at least two numbered NN-*.md files")
            for path in numbered_docs:
                if not has_frontmatter(path):
                    errors.append(f"{path.relative_to(candidate_dir)} missing YAML frontmatter")

        md_files = sorted(candidate_dir.rglob("*.md"))
        if not md_files:
            errors.append("candidate package has no markdown files")
        for path in md_files:
            text = path.read_text(encoding="utf-8")
            if LOCAL_USER_PATH in text:
                errors.append(f"{path.relative_to(candidate_dir)} contains local absolute path")
            for target in markdown_links(text):
                if "://" in target:
                    continue
                target_path = (path.parent / target).resolve()
                try:
                    target_path.relative_to(candidate_dir.resolve())
                except ValueError:
                    warnings.append(
                        f"{path.relative_to(candidate_dir)} links outside candidate dir: {target}"
                    )
                    continue
                if not target_path.exists():
                    errors.append(
                        f"{path.relative_to(candidate_dir)} links missing markdown file: {target}"
                    )

        if not any("```mermaid" in path.read_text(encoding="utf-8") for path in md_files):
            warnings.append("no Mermaid block found; acceptable only if package explains why")

    if errors:
        print("candidate package invalid")
        for error in errors:
            print(f"- {error}")
        for warning in warnings:
            print(f"- warning: {warning}")
        return 1

    print("candidate package valid")
    for warning in warnings:
        print(f"- warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
