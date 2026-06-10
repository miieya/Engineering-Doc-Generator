#!/usr/bin/env python3
"""Check whether engineering-doc-generator is ready to share across skill roots."""

from __future__ import annotations

import argparse
import filecmp
import os
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_SKILL_ROOT = SCRIPT_DIR.parent
REPO_REL_SKILL_ROOT = Path("skills") / "engineering-doc-generator"
FORBIDDEN_PATTERNS = [
    "acdata_api/.claude/skills/engineering-doc-generator",
    "acdata_api/.coco/skills/engineering-doc-generator",
    ".claude/skills",
    ".coco/skills",
    "/Users/",
]
IGNORED_NAMES = {".DS_Store"}
TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".json",
    ".txt",
    ".yaml",
    ".yml",
    ".toml",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="检查 Skill 包是否适合跨安装目录分发")
    parser.add_argument("--skill-root", default=str(DEFAULT_SKILL_ROOT))
    parser.add_argument(
        "--compare-root",
        help="可选：另一份 engineering-doc-generator Skill 根目录，用于一致性比较",
    )
    parser.add_argument(
        "--no-auto-compare",
        action="store_true",
        help="不自动比较仓库内 .coco/.claude 两份 Skill 包",
    )
    return parser.parse_args()


def is_text_file(path: Path) -> bool:
    return path.suffix in TEXT_SUFFIXES or path.name in {"SKILL.md"}


def iter_files(root: Path) -> list[Path]:
    return [
        path
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.name not in IGNORED_NAMES
    ]


def scan_forbidden_patterns(root: Path) -> list[str]:
    errors: list[str] = []
    self_path = Path(__file__).resolve()
    for path in iter_files(root):
        if path.resolve() == self_path:
            continue
        if not is_text_file(path):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in FORBIDDEN_PATTERNS:
            if pattern in text:
                errors.append(f"{path.relative_to(root)} contains forbidden pattern: {pattern}")
    return errors


def compare_roots(left: Path, right: Path) -> list[str]:
    errors: list[str] = []
    if not right.exists():
        return errors
    comparison = filecmp.dircmp(left, right, ignore=sorted(IGNORED_NAMES))
    collect_diff_errors(comparison, errors)
    return errors


def collect_diff_errors(comparison: filecmp.dircmp, errors: list[str]) -> None:
    for name in comparison.left_only:
        errors.append(f"only in {comparison.left}: {name}")
    for name in comparison.right_only:
        errors.append(f"only in {comparison.right}: {name}")
    for name in comparison.diff_files:
        errors.append(f"differs: {comparison.left / name} != {comparison.right / name}")
    for sub in comparison.subdirs.values():
        collect_diff_errors(sub, errors)


def repo_root_from_skill_root(skill_root: Path) -> Path | None:
    parts = skill_root.parts
    for marker in [".claude", ".coco"]:
        if marker in parts:
            idx = parts.index(marker)
            return Path(*parts[:idx]) if idx > 0 else Path(os.sep)
    return None


def auto_compare_root(skill_root: Path) -> Path | None:
    repo_root = repo_root_from_skill_root(skill_root)
    if repo_root is None:
        return None
    if ".claude" in skill_root.parts:
        candidate = repo_root / ".coco" / REPO_REL_SKILL_ROOT
    elif ".coco" in skill_root.parts:
        candidate = repo_root / ".claude" / REPO_REL_SKILL_ROOT
    else:
        return None
    return candidate if candidate.exists() else None


def main() -> int:
    args = parse_args()
    skill_root = Path(args.skill_root).resolve()
    errors: list[str] = []

    if not skill_root.is_dir():
        print("distribution readiness check failed")
        print(f"- missing skill root: {skill_root}")
        return 1

    errors.extend(scan_forbidden_patterns(skill_root))

    compare_root = Path(args.compare_root).resolve() if args.compare_root else None
    if compare_root is None and not args.no_auto_compare:
        compare_root = auto_compare_root(skill_root)
    if compare_root is not None:
        errors.extend(compare_roots(skill_root, compare_root))

    if errors:
        print("distribution readiness check failed")
        for error in errors:
            print(f"- {error}")
        return 1

    print("distribution readiness check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
