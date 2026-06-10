#!/usr/bin/env python3
"""Print the next orchestrator action for an engineering-doc-generator run."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from stage_contract import next_stage, stage_order


SCRIPT_DIR = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="输出工程文档生成 run 的下一步")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    return parser.parse_args()


def run_validation(run_dir: Path, stage: str) -> tuple[int, str]:
    command = [
        sys.executable,
        str(SCRIPT_DIR / "validate_stage.py"),
        "--run-dir",
        str(run_dir),
        "--stage",
        stage,
    ]
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    return completed.returncode, (completed.stdout + completed.stderr).strip()


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def planned_stage(run_dir: Path, stage: str) -> dict:
    plan = read_json(run_dir / "agent_plan.json")
    stages = plan.get("stages", [])
    if not isinstance(stages, list):
        return {}
    for item in stages:
        if isinstance(item, dict) and item.get("stage") == stage:
            return item
    return {}


def manifest_fallback_label(run_dir: Path, rel: str) -> str | None:
    manifest = read_json(run_dir / "execution_manifest.json")
    rel = rel.replace("\\", "/")
    if rel.startswith("execution_records/candidates/") and rel.endswith(".json"):
        candidate_id = Path(rel).stem
        runs = manifest.get("candidate_generation", {}).get("runs", [])
        for run in runs if isinstance(runs, list) else []:
            if (
                isinstance(run, dict)
                and run.get("candidate_id") == candidate_id
                and run.get("execution_mode") == "main_session_fallback"
                and str(run.get("fallback_reason") or "").strip()
            ):
                return f"covered by fallback: {candidate_id}"
    if rel.startswith("execution_records/judges/") and rel.endswith(".json"):
        stem = Path(rel).stem
        if "_judge_" in stem:
            candidate_id, judge_suffix = stem.split("_judge_", 1)
            judge_id = f"judge_{judge_suffix}"
            runs = manifest.get("candidate_evaluation", {}).get("runs", [])
            for run in runs if isinstance(runs, list) else []:
                if (
                    isinstance(run, dict)
                    and run.get("candidate_id") == candidate_id
                    and run.get("judge_id") == judge_id
                    and run.get("execution_mode") == "main_session_fallback"
                    and str(run.get("fallback_reason") or "").strip()
                ):
                    return f"covered by fallback: {candidate_id}/{judge_id}"
    if rel.startswith("execution_records/stages/") and rel.endswith(".json"):
        stage_name = Path(rel).stem
        record = manifest.get("stage_records", {}).get(stage_name)
        if (
            isinstance(record, dict)
            and record.get("execution_mode") == "main_session_fallback"
            and str(record.get("fallback_reason") or "").strip()
        ):
            return f"covered by fallback: {stage_name}"
    return None


def sidecar_agent_id(rel: str) -> str:
    rel = rel.replace("\\", "/")
    if rel.startswith("execution_records/candidates/") and rel.endswith(".json"):
        return Path(rel).stem
    if rel.startswith("execution_records/judges/") and rel.endswith(".json"):
        return Path(rel).stem
    if rel.startswith("execution_records/stages/") and rel.endswith(".json"):
        return Path(rel).stem
    return rel


def required_agents_status(run_dir: Path, stage: str) -> dict:
    plan = read_json(run_dir / "agent_plan.json")
    planned = planned_stage(run_dir, stage)
    if not planned:
        return {
            "stage": stage,
            "planned": False,
            "message": "no agent_plan.json entry for current stage",
            "missing": [],
            "present": [],
            "fallback": [],
        }

    document_type = str(plan.get("document_type") or "").strip()
    strict_subagent_stage = document_type == "technical_solution" and stage in {"fusion", "final_validation"}
    sidecars = planned.get("required_sidecars", [])
    missing: list[dict[str, str]] = []
    present: list[dict[str, str]] = []
    fallback: list[dict[str, str]] = []
    for rel in sidecars:
        rel_text = str(rel).strip()
        if not rel_text:
            continue
        if (run_dir / rel_text).is_file():
            present.append({"agent_id": sidecar_agent_id(rel_text), "sidecar": rel_text})
            continue
        fallback_label = None if strict_subagent_stage else manifest_fallback_label(run_dir, rel_text)
        if fallback_label:
            fallback.append(
                {
                    "agent_id": sidecar_agent_id(rel_text),
                    "sidecar": rel_text,
                    "reason": fallback_label,
                }
            )
        else:
            missing.append({"agent_id": sidecar_agent_id(rel_text), "sidecar": rel_text})
    return {
        "stage": stage,
        "planned": True,
        "executor_type": planned.get("executor_type"),
        "skill": planned.get("skill"),
        "agent_count": planned.get("agent_count"),
        "parallelizable": planned.get("parallelizable"),
        "agent_ids": planned.get("agent_ids", []),
        "required_sidecars": sidecars if isinstance(sidecars, list) else [],
        "present": present,
        "fallback": fallback,
        "missing": missing,
    }


def print_required_agents(status: dict) -> None:
    if not status.get("planned"):
        print(f"required agents: {status.get('message')}")
        return

    print("required agents:")
    print(f"- executor_type: {status.get('executor_type')}")
    print(f"- skill: {status.get('skill')}")
    print(f"- agent_count: {status.get('agent_count')}")
    print(f"- parallelizable: {status.get('parallelizable')}")
    agent_ids = status.get("agent_ids", [])
    if isinstance(agent_ids, list) and agent_ids:
        print(f"- agent_ids: {', '.join(str(item) for item in agent_ids)}")
    else:
        print("- agent_ids: none")

    sidecars = status.get("required_sidecars", [])
    if not isinstance(sidecars, list) or not sidecars:
        print("- required_sidecars: none")
        return

    present = status.get("present", [])
    fallback = status.get("fallback", [])
    missing = status.get("missing", [])
    print(f"- sidecars present: {len(present)}")
    print(f"- sidecars covered_by_fallback: {len(fallback)}")
    print(f"- sidecars missing: {len(missing)}")
    for item in missing:
        print(f"  missing: {item.get('agent_id')} -> {item.get('sidecar')}")


def stage_hint(document_type: str, stage: str, run_dir: Path) -> str:
    if stage == "intent":
        return f"initialize or inspect intent, then advance intent -> context_collection for {run_dir}"
    if stage == "context_collection":
        return "collect minimal context, update context/context_manifest.json, run sync_intent_from_context.py, then advance"
    if stage == "planning":
        return "invoke engineering-doc-planner to write planning.md and execution_records/stages/planning.json, merge planning, then continue immediately"
    if stage == "brainstorm":
        return "invoke engineering-doc-planner to write brainstorm.md and execution_records/stages/brainstorm.json, merge brainstorm, then continue immediately"
    if stage == "candidate_generation":
        return "spawn candidate subagents, write candidate sidecar records, merge candidate_generation, then continue immediately"
    if stage == "candidate_evaluation":
        return "spawn Judge subagents, write judge sidecar records, merge candidate_evaluation, validate Judge JSONs, then continue immediately"
    if stage == "aggregation":
        return "run aggregate_candidate_scores.py --run-dir, then continue immediately"
    if stage == "fusion":
        return "invoke fuse-engineering-doc to write fusion outputs and run final package precheck, then continue immediately"
    if stage == "final_validation":
        return "invoke engineering-doc-finalizer to run final validation, write final_validation.md, sync run_report.md, then continue immediately"
    if stage == "report":
        return "verify report artifacts and run complete_run.py"
    return f"execute stage {stage}"


def prior_stage_blockers(run_dir: Path, document_type: str, current_stage: str) -> list[dict]:
    blockers: list[dict] = []
    order = stage_order(document_type)
    if current_stage not in order:
        return blockers
    for stage in order[: order.index(current_stage)]:
        status = required_agents_status(run_dir, stage)
        missing = status.get("missing", [])
        if missing:
            blockers.append(
                {
                    "stage": stage,
                    "skill": status.get("skill"),
                    "missing": missing,
                }
            )
    return blockers


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    state_path = run_dir / "run_state.json"
    if not state_path.is_file():
        if args.format == "json":
            print(
                json.dumps(
                    {
                        "run_dir": str(run_dir),
                        "initialized": False,
                        "next_action": "run prepare_run_dir.py first",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 1
        print(f"run_dir: {run_dir}")
        print("next action: run is not initialized; run prepare_run_dir.py first")
        return 1

    state = json.loads(state_path.read_text(encoding="utf-8"))
    document_type = state.get("document_type")
    current_stage = state.get("current_stage")

    if current_stage == "completed":
        if args.format == "json":
            print(
                json.dumps(
                    {
                        "run_dir": str(run_dir),
                        "document_type": document_type,
                        "current_stage": current_stage,
                        "completed": True,
                        "next_action": None,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        print("next action: none; run is completed")
        return 0

    order = stage_order(document_type)
    if current_stage not in order:
        raise SystemExit(f"unsupported current_stage/document_type: {current_stage}/{document_type}")

    code, output = run_validation(run_dir, current_stage)
    agent_status = required_agents_status(run_dir, current_stage)
    blockers = prior_stage_blockers(run_dir, document_type, current_stage)
    upcoming = next_stage(document_type, current_stage)
    next_action = stage_hint(document_type, current_stage, run_dir) if code == 0 else "fix current stage preconditions before doing new work"
    result = {
        "run_dir": str(run_dir),
        "document_type": document_type,
        "current_stage": current_stage,
        "validation_passed": code == 0,
        "required_agents": agent_status,
        "blocked_by_prior_stages": blockers,
        "missing_agent_ids": [item.get("agent_id") for item in agent_status.get("missing", [])],
        "next_action": next_action,
        "advance_command": f"advance_current_stage.py --run-dir {run_dir}" if code == 0 and upcoming else None,
        "next_stage_after_advance": upcoming if code == 0 else None,
        "validation_output": output if code != 0 else "",
    }
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if code == 0 else 1

    print(f"run_dir: {run_dir}")
    print(f"document_type: {document_type}")
    print(f"current_stage: {current_stage}")
    print_required_agents(agent_status)
    if blockers:
        print("blocked by prior stage sidecars:")
        for blocker in blockers:
            print(f"- {blocker.get('stage')} ({blocker.get('skill')}):")
            for item in blocker.get("missing", []):
                print(f"  missing: {item.get('agent_id')} -> {item.get('sidecar')}")
    if code == 0:
        print(f"next action: {next_action}")
        if upcoming:
            print(f"after stage completion: advance_current_stage.py --run-dir {run_dir}")
            print(f"then continue with current_stage={upcoming} without stopping")
        else:
            print(f"after stage completion: complete_run.py --run-dir {run_dir}")
        return 0

    print("next action: fix current stage preconditions before doing new work")
    print("validation output:")
    print(output)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
