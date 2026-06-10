#!/usr/bin/env python3
"""聚合候选评分，使用 median 汇总多个 Judge。"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="聚合候选评分")
    parser.add_argument("--run-dir", help="run 目录；提供后自动推断 rubric/input/output/expected-judges")
    parser.add_argument("--rubric", help="rubric JSON 路径")
    parser.add_argument("--input-dir", help="evaluations 目录")
    parser.add_argument("--output", help="输出前缀")
    parser.add_argument("--format", choices=["json", "markdown", "both"], default="both")
    parser.add_argument("--expected-judges", type=int, default=0, help="每个候选期望的 Judge 数量")
    args = parser.parse_args()
    if args.run_dir:
        run_dir = Path(args.run_dir)
        intent = json.loads((run_dir / "intent.json").read_text(encoding="utf-8"))
        state = json.loads((run_dir / "run_state.json").read_text(encoding="utf-8"))
        document_type = intent.get("document_type")
        skill_dir = Path(__file__).resolve().parents[1]
        rubric_by_type = {
            "architecture_doc": skill_dir / "references" / "scoring-architecture-doc.json",
            "technical_solution": skill_dir / "references" / "scoring-technical-solution.json",
        }
        if document_type not in rubric_by_type:
            parser.error(f"unsupported document_type in intent.json: {document_type}")
        args.rubric = args.rubric or str(rubric_by_type[document_type])
        args.input_dir = args.input_dir or str(run_dir / "evaluations")
        args.output = args.output or str(run_dir / "evaluations" / "aggregated_results")
        args.expected_judges = args.expected_judges or int(state.get("judge_count", 0) or 0)

    if not args.rubric or not args.input_dir or not args.output:
        parser.error("either --run-dir or --rubric, --input-dir and --output are required")
    return args


def load_rubric(rubric_path: Path) -> dict:
    data = json.loads(rubric_path.read_text(encoding="utf-8"))
    leaves = data.get("leaves", [])
    return {
        "document_type": data.get("document_type"),
        "rubric_id": data.get("rubric_id"),
        "leaves": leaves,
        "leaf_map": {item["path"]: item for item in leaves},
    }


def weighted_score(leaf_scores: dict[str, float], leaf_map: dict[str, dict]) -> float:
    missing = sorted(set(leaf_map) - set(leaf_scores))
    if missing:
        raise ValueError(f"missing leaf scores: {missing}")

    total_w = 0.0
    total_ws = 0.0
    for path, leaf in leaf_map.items():
        score = leaf_scores[path]
        weight = leaf["weight"]
        total_w += weight
        total_ws += score * weight
    return total_ws / total_w if total_w else 0.0


def load_files(input_dir: Path) -> tuple[list[dict], list[str]]:
    files = []
    warnings = []
    for path in sorted(input_dir.glob("*.json")):
        if path.name == "aggregated_results.json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            data["_source_file"] = path.name
            files.append(data)
        except json.JSONDecodeError as exc:
            warnings.append(f"{path.name}: invalid json: {exc}")
    return files, warnings


def judge_errors(data: dict, rubric: dict) -> list[str]:
    errors = []
    source = data.get("_source_file", "<unknown>")
    meta = data.get("metadata", {})

    if meta.get("document_type") != rubric["document_type"]:
        errors.append(
            f"{source}: document_type {meta.get('document_type')} != {rubric['document_type']}"
        )

    rubric_scores = data.get("rubric_scores")
    if not isinstance(rubric_scores, list):
        errors.append(f"{source}: rubric_scores missing or invalid")
        return errors

    invalid_entries = [idx for idx, item in enumerate(rubric_scores) if not isinstance(item, dict)]
    if invalid_entries:
        errors.append(f"{source}: rubric_scores entries must be object: {invalid_entries}")
    valid_scores = [item for item in rubric_scores if isinstance(item, dict)]

    expected_paths = set(rubric["leaf_map"])
    seen_paths = {item.get("path") for item in valid_scores}
    missing = sorted(expected_paths - seen_paths)
    extra = sorted(seen_paths - expected_paths)
    if missing:
        errors.append(f"{source}: missing leaves {missing}")
    if extra:
        errors.append(f"{source}: extra leaves {extra}")

    for item in valid_scores:
        path = item.get("path")
        score = item.get("score")
        if path in expected_paths and (not isinstance(score, int) or not 1 <= score <= 5):
            errors.append(f"{source}: {path}.score must be int 1-5")

    return errors


def aggregate(files: list[dict], rubric: dict, warnings: list[str], expected_judges: int = 0) -> dict:
    by_candidate = defaultdict(list)
    for data in files:
        meta = data.get("metadata", {})
        candidate_id = meta.get("candidate_id")
        if not candidate_id:
            warnings.append(f"{data.get('_source_file', '<unknown>')}: metadata.candidate_id missing")
            continue

        errors = judge_errors(data, rubric)
        if errors:
            warnings.extend(errors)
            continue

        by_candidate[candidate_id].append(data)

    ranking = []
    high_value_points_by_candidate = {}
    risk_notes_by_candidate = {}
    for candidate_id, items in by_candidate.items():
        if expected_judges and len(items) != expected_judges:
            warnings.append(
                f"{candidate_id}: judge_count {len(items)} != expected_judges {expected_judges}"
            )

        judge_scores = []
        leaf_scores_by_path = defaultdict(list)
        for item in items:
            judge_leafs = {leaf["path"]: leaf["score"] for leaf in item.get("rubric_scores", [])}
            judge_scores.append(weighted_score(judge_leafs, rubric["leaf_map"]))
            for path, score in judge_leafs.items():
                leaf_scores_by_path[path].append(score)

        leaf_medians = {path: median(leaf_scores_by_path[path]) for path in rubric["leaf_map"]}
        high_value_points = [p for item in items for p in item.get("high_value_points", [])]
        risk_notes = [p for item in items for p in item.get("risk_notes", [])]
        high_value_points_by_candidate[candidate_id] = high_value_points
        risk_notes_by_candidate[candidate_id] = risk_notes

        ranking.append(
            {
                "candidate_id": candidate_id,
                "judge_count": len(items),
                "judge_scores": [
                    {
                        "judge_id": item.get("metadata", {}).get("judge_id"),
                        "judge_model": item.get("metadata", {}).get("judge_model"),
                        "score": weighted_score(
                            {leaf["path"]: leaf["score"] for leaf in item.get("rubric_scores", [])},
                            rubric["leaf_map"],
                        ),
                    }
                    for item in items
                ],
                "leaf_medians": leaf_medians,
                "score": weighted_score(leaf_medians, rubric["leaf_map"]),
                "high_value_points": high_value_points,
                "risk_notes": risk_notes,
                "strengths": [p for item in items for p in item.get("strengths", [])],
                "weaknesses": [p for item in items for p in item.get("weaknesses", [])],
            }
        )

    ranking.sort(key=lambda item: item["score"], reverse=True)
    return {
        "rubric_id": rubric["rubric_id"],
        "document_type": rubric["document_type"],
        "winner": ranking[0]["candidate_id"] if ranking else None,
        "ranking": ranking,
        "high_value_points_by_candidate": high_value_points_by_candidate,
        "risk_notes_by_candidate": risk_notes_by_candidate,
        "judge_warnings": warnings,
    }


def write_outputs(output_prefix: Path, data: dict, fmt: str) -> None:
    if fmt in {"json", "both"}:
        output_prefix.with_suffix(".json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    if fmt in {"markdown", "both"}:
        lines = ["# Aggregated Results", ""]
        lines.append("| Candidate | Score(1-5) | Judge Count |")
        lines.append("|---|---:|---:|")
        for item in data["ranking"]:
            lines.append(f"| {item['candidate_id']} | {item['score']:.2f} | {item['judge_count']} |")
        lines.append("")
        lines.append(f"Winner: {data['winner']}")
        if data.get("judge_warnings"):
            lines.append("")
            lines.append("## Judge Warnings")
            lines.append("")
            for warning in data["judge_warnings"]:
                lines.append(f"- {warning}")
        output_prefix.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    rubric = load_rubric(Path(args.rubric))
    files, warnings = load_files(Path(args.input_dir))
    data = aggregate(files, rubric, warnings, args.expected_judges)

    if not data.get("ranking") or not data.get("winner"):
        print("aggregation failed: no valid candidate scores")
        if data.get("judge_warnings"):
            print("judge warnings:")
            for warning in data["judge_warnings"]:
                print(f"- {warning}")
        return 1

    if args.expected_judges:
        invalid_counts = [
            item for item in data["ranking"] if item.get("judge_count") != args.expected_judges
        ]
        if invalid_counts:
            print("aggregation failed: judge count mismatch")
            for item in invalid_counts:
                print(
                    f"- {item.get('candidate_id')}: {item.get('judge_count')} != {args.expected_judges}"
                )
            return 1

    write_outputs(Path(args.output), data, args.format)
    print("aggregated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
