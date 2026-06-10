#!/usr/bin/env python3
"""初始化工程文档生成 run 目录。"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from stage_contract import stage_order


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="准备工程文档生成 run 目录")
    parser.add_argument("--run-dir", required=True, help="运行目录；相对路径按当前工作目录解析")
    parser.add_argument("--document-type", choices=["architecture_doc", "technical_solution"], required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--mode", choices=["standard", "lightweight"])
    parser.add_argument("--candidate-count", type=int)
    parser.add_argument("--judge-count", type=int)
    return parser.parse_args()


def mode_for_counts(candidate_count: int, judge_count: int) -> str:
    if candidate_count == 2 and judge_count == 1:
        return "lightweight"
    if candidate_count == 3 and judge_count == 3:
        return "standard"
    raise SystemExit(
        "unsupported mode/count combination: "
        f"candidate_count={candidate_count}, judge_count={judge_count}. "
        "Use standard=3x3 or lightweight=2x1."
    )


def resolve_mode_and_counts(args: argparse.Namespace) -> tuple[str, int, int]:
    defaults = {
        "standard": (3, 3),
        "lightweight": (2, 1),
    }
    if args.mode:
        expected_candidate_count, expected_judge_count = defaults[args.mode]
        candidate_count = args.candidate_count if args.candidate_count is not None else expected_candidate_count
        judge_count = args.judge_count if args.judge_count is not None else expected_judge_count
        if (candidate_count, judge_count) != (expected_candidate_count, expected_judge_count):
            raise SystemExit(
                f"{args.mode} mode requires candidate_count={expected_candidate_count}, "
                f"judge_count={expected_judge_count}; got "
                f"candidate_count={candidate_count}, judge_count={judge_count}"
            )
        return args.mode, candidate_count, judge_count

    candidate_count = args.candidate_count if args.candidate_count is not None else 3
    judge_count = args.judge_count if args.judge_count is not None else 3
    return mode_for_counts(candidate_count, judge_count), candidate_count, judge_count


def build_agent_plan(document_type: str, mode: str, candidate_count: int, judge_count: int) -> dict:
    candidate_agent_ids = [f"candidate_{idx}" for idx in range(1, candidate_count + 1)]
    judge_agent_ids = [
        f"candidate_{candidate_idx}_judge_{judge_idx}"
        for candidate_idx in range(1, candidate_count + 1)
        for judge_idx in range(1, judge_count + 1)
    ]
    planner_stage = "planning" if document_type == "architecture_doc" else "brainstorm"
    candidate_skill = "describe-architecture-package" if document_type == "architecture_doc" else "generate-technical-solution"
    strict_final_subagents = document_type == "technical_solution"

    stages = [
        {
            "stage": "intent",
            "executor_type": "orchestrator",
            "skill": "engineering-doc-generator",
            "agent_count": 0,
            "agent_ids": [],
            "parallelizable": False,
            "required_sidecars": [],
            "fallback_allowed": False,
        },
        {
            "stage": "context_collection",
            "executor_type": "orchestrator",
            "skill": "engineering-doc-generator",
            "agent_count": 0,
            "agent_ids": [],
            "parallelizable": False,
            "required_sidecars": [],
            "fallback_allowed": False,
        },
        {
            "stage": planner_stage,
            "executor_type": "subagent",
            "skill": "engineering-doc-planner",
            "agent_count": 1,
            "agent_ids": [planner_stage],
            "parallelizable": False,
            "required_sidecars": [f"execution_records/stages/{planner_stage}.json"],
            "fallback_allowed": True,
        },
        {
            "stage": "candidate_generation",
            "executor_type": "subagent",
            "skill": candidate_skill,
            "agent_count": candidate_count,
            "agent_ids": candidate_agent_ids,
            "parallelizable": True,
            "required_sidecars": [
                f"execution_records/candidates/{candidate_id}.json"
                for candidate_id in candidate_agent_ids
            ],
            "fallback_allowed": True,
        },
        {
            "stage": "candidate_evaluation",
            "executor_type": "subagent",
            "skill": "evaluate-engineering-doc",
            "agent_count": candidate_count * judge_count,
            "agent_ids": judge_agent_ids,
            "parallelizable": True,
            "required_sidecars": [
                f"execution_records/judges/{agent_id}.json"
                for agent_id in judge_agent_ids
            ],
            "fallback_allowed": True,
        },
        {
            "stage": "aggregation",
            "executor_type": "orchestrator_script",
            "skill": "evaluate-engineering-doc",
            "agent_count": 0,
            "agent_ids": [],
            "parallelizable": False,
            "required_sidecars": [],
            "fallback_allowed": False,
        },
        {
            "stage": "fusion",
            "executor_type": "subagent",
            "skill": "fuse-engineering-doc",
            "agent_count": 1,
            "agent_ids": ["fusion"],
            "parallelizable": False,
            "required_sidecars": ["execution_records/stages/fusion.json"],
            "fallback_allowed": not strict_final_subagents,
        },
        {
            "stage": "final_validation",
            "executor_type": "subagent",
            "skill": "engineering-doc-finalizer",
            "agent_count": 1,
            "agent_ids": ["final_validation"],
            "parallelizable": False,
            "required_sidecars": ["execution_records/stages/final_validation.json"],
            "fallback_allowed": not strict_final_subagents,
        },
        {
            "stage": "report",
            "executor_type": "orchestrator",
            "skill": "engineering-doc-generator",
            "agent_count": 0,
            "agent_ids": [],
            "parallelizable": False,
            "required_sidecars": ["execution_records/stages/report.json"],
            "fallback_allowed": False,
        },
    ]
    active_stages = set(stage_order(document_type))
    return {
        "schema_version": 2,
        "document_type": document_type,
        "mode": mode,
        "candidate_count": candidate_count,
        "judge_count": judge_count,
        "strict": True,
        "fallback_policy": (
            "technical_solution fusion/final_validation require subagent records; "
            "other missing planned sidecars block advancement unless canonical manifest records "
            "main_session_fallback with fallback_reason"
        ),
        "stages": [stage for stage in stages if stage["stage"] in active_stages],
    }


def main() -> int:
    args = parse_args()
    mode, candidate_count, judge_count = resolve_mode_and_counts(args)
    run_dir = Path(args.run_dir)
    context_dir = run_dir / "context"
    candidates_dir = run_dir / "candidates"
    evaluations_dir = run_dir / "evaluations"
    fusion_dir = run_dir / "fusion"
    final_dir = fusion_dir / "final"
    execution_records_dir = run_dir / "execution_records"

    for path in [
        run_dir,
        context_dir,
        candidates_dir,
        evaluations_dir,
        fusion_dir,
        final_dir,
        execution_records_dir,
        execution_records_dir / "candidates",
        execution_records_dir / "judges",
        execution_records_dir / "stages",
    ]:
        path.mkdir(parents=True, exist_ok=True)
    (execution_records_dir / "fallback_events.jsonl").touch(exist_ok=True)

    intent = {
        "run_id": args.run_id,
        "document_type": args.document_type,
        "confidence": "high",
        "reason": "initialised by prepare_run_dir.py",
        "minimum_context_ready": False,
        "missing_context": [],
        "assumptions": [],
        "next_stage": "context_collection",
    }
    state = {
        "run_id": args.run_id,
        "document_type": args.document_type,
        "current_stage": "intent",
        "stage_status": {stage: "pending" for stage in stage_order(args.document_type)},
        "completed_stages": [],
        "next_stage": "context_collection",
        "stage_artifacts": {},
        "stage_started_at": {},
        "stage_completed_at": {},
        "candidate_count": candidate_count,
        "judge_count": judge_count,
        "warnings": [],
        "last_error": None,
        "updated_at": datetime.now().astimezone().isoformat(),
    }
    state["stage_status"]["intent"] = "running"

    (run_dir / "intent.json").write_text(json.dumps(intent, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "run_state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "agent_plan.json").write_text(
        json.dumps(
            build_agent_plan(args.document_type, mode, candidate_count, judge_count),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (context_dir / "context_manifest.json").write_text(
        json.dumps(
            {
                "run_id": args.run_id,
                "document_type": args.document_type,
                "minimum_context_ready": False,
                "sources": [],
                "missing_context": [],
                "assumptions": [],
                "conflicts": [],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (run_dir / "execution_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 3,
                "run_id": args.run_id,
                "document_type": args.document_type,
                "candidate_generation": {
                    "expected": [
                        {"candidate_id": f"candidate_{idx}"}
                        for idx in range(1, candidate_count + 1)
                    ],
                    "runs": [],
                },
                "candidate_evaluation": {
                    "expected": [
                        {
                            "candidate_id": f"candidate_{candidate_idx}",
                            "judge_id": f"judge_{judge_idx}",
                        }
                        for candidate_idx in range(1, candidate_count + 1)
                        for judge_idx in range(1, judge_count + 1)
                    ],
                    "runs": [],
                },
                "brainstorm": {
                    "confirmation_required": False,
                    "asked_user": False,
                    "questions": [],
                    "user_response_summary": "",
                    "rationale": "",
                },
                "fallback_events": [],
                "stage_records": {},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"initialized {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
