#!/usr/bin/env python3
"""Advance the current engineering-doc-generator stage without hand-written from/to."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from stage_contract import (
    collect_stage_artifacts,
    next_stage,
    stage_order,
    validate_ready_for_stage,
)


SCRIPT_DIR = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按 run_state.json 自动推进当前阶段")
    parser.add_argument("--run-dir", required=True)
    return parser.parse_args()


def complete_run(run_dir: Path) -> int:
    command = [sys.executable, str(SCRIPT_DIR / "complete_run.py"), "--run-dir", str(run_dir)]
    completed = subprocess.run(command, text=True, check=False)
    return completed.returncode


def merge_current_stage_records(run_dir: Path, stage: str) -> int:
    merge_stages = {
        "planning",
        "brainstorm",
        "candidate_generation",
        "candidate_evaluation",
        "fusion",
        "final_validation",
        "report",
    }
    if stage not in merge_stages:
        return 0
    command = [
        sys.executable,
        str(SCRIPT_DIR / "merge_execution_records.py"),
        "--run-dir",
        str(run_dir),
        "--stage",
        stage,
    ]
    completed = subprocess.run(command, text=True, check=False)
    return completed.returncode


def update_agent_summary(run_dir: Path) -> int:
    if not (run_dir / "run_report.md").is_file():
        return 0
    command = [
        sys.executable,
        str(SCRIPT_DIR / "render_agent_summary.py"),
        "--run-dir",
        str(run_dir),
        "--update-report",
    ]
    completed = subprocess.run(command, text=True, check=False)
    return completed.returncode


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    state_path = run_dir / "run_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))

    current_stage = state.get("current_stage")
    if current_stage == "completed":
        print("run already completed")
        return 0

    document_type = state.get("document_type")
    order = stage_order(document_type)
    if not order or current_stage not in order:
        raise SystemExit(f"unsupported current_stage/document_type: {current_stage}/{document_type}")

    upcoming = next_stage(document_type, current_stage)
    if upcoming is None:
        merge_code = merge_current_stage_records(run_dir, current_stage)
        if merge_code != 0:
            return merge_code
        return complete_run(run_dir)

    merge_code = merge_current_stage_records(run_dir, current_stage)
    if merge_code != 0:
        return merge_code
    if current_stage in {"fusion", "final_validation"}:
        summary_code = update_agent_summary(run_dir)
        if summary_code != 0:
            return summary_code

    preflight_errors = validate_ready_for_stage(run_dir, document_type, upcoming, state)
    if preflight_errors:
        now = datetime.now().astimezone().isoformat()
        state["last_error"] = {
            "stage": current_stage,
            "attempted_transition": f"{current_stage} -> {upcoming}",
            "errors": preflight_errors,
            "timestamp": now,
        }
        state["updated_at"] = now
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        print("cannot advance; next stage requirements are not met:")
        for error in preflight_errors:
            print(f"- {error}")
        return 1

    now = datetime.now().astimezone().isoformat()
    completed = state.setdefault("completed_stages", [])
    if current_stage not in completed:
        completed.append(current_stage)

    stage_status = state.setdefault("stage_status", {})
    stage_status[current_stage] = "completed"
    stage_status[upcoming] = "running"

    state.setdefault("stage_artifacts", {})[current_stage] = collect_stage_artifacts(
        run_dir, document_type, current_stage
    )
    state.setdefault("stage_completed_at", {})[current_stage] = now
    state.setdefault("stage_started_at", {}).setdefault(upcoming, now)

    state["current_stage"] = upcoming
    state["next_stage"] = next_stage(document_type, upcoming)
    state["last_error"] = None
    state["updated_at"] = now
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"advanced {current_stage} -> {upcoming}")
    print(f"continue immediately with current_stage={upcoming}; do not stop at this boundary")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
