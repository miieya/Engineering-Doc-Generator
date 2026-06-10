#!/usr/bin/env python3
"""校验工程文档候选 Judge JSON 输出。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验 Judge JSON 输出")
    parser.add_argument("--run-dir", help="run 目录；提供后自动推断 rubric 与 evaluations 目录")
    parser.add_argument("--rubric", help="rubric JSON 路径")
    parser.add_argument("--dir", help="evaluations 目录")
    parser.add_argument("--file", help="只校验单个 Judge JSON 文件，供 Judge subagent 自检使用")
    parser.add_argument("--dry-run", action="store_true", help="仅校验")
    args = parser.parse_args()
    if args.run_dir:
        run_dir = Path(args.run_dir)
        intent_path = run_dir / "intent.json"
        document_type = json.loads(intent_path.read_text(encoding="utf-8")).get("document_type")
        skill_dir = Path(__file__).resolve().parents[1]
        rubric_by_type = {
            "architecture_doc": skill_dir / "references" / "scoring-architecture-doc.json",
            "technical_solution": skill_dir / "references" / "scoring-technical-solution.json",
        }
        if document_type not in rubric_by_type:
            parser.error(f"unsupported document_type in intent.json: {document_type}")
        args.rubric = args.rubric or str(rubric_by_type[document_type])
        args.dir = args.dir or str(run_dir / "evaluations")

    if not args.rubric:
        parser.error("either --run-dir or --rubric is required")
    if not args.file and not args.dir:
        parser.error("either --file or --dir is required")
    return args


def load_rubric(rubric_path: Path) -> dict:
    data = json.loads(rubric_path.read_text(encoding="utf-8"))
    leaves = {}
    for item in data.get("leaves", []):
        leaves[item["path"]] = item
    return {
        "document_type": data.get("document_type"),
        "leaves": leaves,
    }


def has_detail(value: object) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        detail = value.get("detail")
        return isinstance(detail, str) and bool(detail.strip())
    return False


def validate_file(path: Path, rubric: dict) -> tuple[bool, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    expected = rubric["leaves"]

    meta = data.get("metadata")
    if not isinstance(meta, dict):
        errors.append("metadata missing or invalid")
        meta = {}

    for key in ["run_id", "document_type", "candidate_id", "judge_id", "judge_model"]:
        if not meta.get(key):
            errors.append(f"metadata.{key} missing")
    if meta.get("document_type") != rubric.get("document_type"):
        errors.append(
            f"metadata.document_type mismatch: {meta.get('document_type')} != {rubric.get('document_type')}"
        )

    rubric_scores = data.get("rubric_scores")
    if not isinstance(rubric_scores, list):
        errors.append("rubric_scores must be list")
        return False, errors

    invalid_entries = [idx for idx, item in enumerate(rubric_scores) if not isinstance(item, dict)]
    if invalid_entries:
        errors.append(f"rubric_scores entries must be object: {invalid_entries}")
    valid_scores = [item for item in rubric_scores if isinstance(item, dict)]

    seen = {item.get("path") for item in valid_scores}
    missing = sorted(set(expected) - seen)
    extra = sorted(seen - set(expected))
    if missing:
        errors.append(f"missing leaves: {missing}")
    if extra:
        errors.append(f"extra leaves: {extra}")

    for score in valid_scores:
        path_id = score.get("path")
        expected_leaf = expected.get(path_id)
        if not expected_leaf:
            continue
        if score.get("module") != expected_leaf.get("module"):
            errors.append(f"{path_id}.module mismatch")
        if score.get("template_anchor") != expected_leaf.get("template_anchor"):
            errors.append(f"{path_id}.template_anchor mismatch")
        if score.get("criteria") != expected_leaf.get("criteria"):
            errors.append(f"{path_id}.criteria mismatch")
        if score.get("weight") != expected_leaf.get("weight"):
            errors.append(f"{path_id}.weight mismatch")
        if not isinstance(score.get("score"), int) or not (1 <= score["score"] <= 5):
            errors.append(f"{path_id}.score must be int 1-5")
        if not score.get("reasoning"):
            errors.append(f"{path_id}.reasoning missing")
        evidence = score.get("evidence")
        if not isinstance(evidence, list):
            errors.append(f"{path_id}.evidence must be list")
        elif not evidence:
            errors.append(f"{path_id}.evidence must not be empty")
        elif any(not has_detail(item) for item in evidence):
            errors.append(f"{path_id}.evidence items must be non-empty strings or objects with detail")

    for field in ["strengths", "weaknesses", "high_value_points", "risk_notes"]:
        if field not in data:
            errors.append(f"{field} missing")
        elif not isinstance(data[field], list):
            errors.append(f"{field} must be list")
        elif field in {"high_value_points", "risk_notes"}:
            for idx, item in enumerate(data[field]):
                if not has_detail(item):
                    errors.append(f"{field}[{idx}] must be non-empty string or object with detail")

    if "overall_score" in data:
        errors.append("overall_score should not be emitted by judge")

    return not errors, errors


def main() -> int:
    args = parse_args()
    rubric = load_rubric(Path(args.rubric))
    if args.file:
        files = [Path(args.file)]
    else:
        eval_dir = Path(args.dir)
        files = sorted(p for p in eval_dir.glob("*.json") if p.name != "aggregated_results.json")
    if not files:
        print("no judge json files found")
        return 1

    ok = True
    for path in files:
        if not path.is_file():
            valid, errors = False, [f"missing file: {path}"]
        else:
            valid, errors = validate_file(path, rubric)
        if valid:
            print(f"valid: {path.name}")
        else:
            ok = False
            print(f"invalid: {path.name}")
            for error in errors:
                print(f"  - {error}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
