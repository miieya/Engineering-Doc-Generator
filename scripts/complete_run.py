#!/usr/bin/env python3
"""完成工程文档生成 run 的最终状态收口。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from stage_contract import (
    collect_stage_artifacts,
    stage_order,
    validate_agent_plan_stage,
    validate_ready_for_stage,
    validate_stage_record,
)


SCRIPT_DIR = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="完成工程文档生成 run")
    parser.add_argument("--run-dir", required=True)
    return parser.parse_args()


def merge_report_record(run_dir: Path) -> int:
    command = [
        sys.executable,
        str(SCRIPT_DIR / "merge_execution_records.py"),
        "--run-dir",
        str(run_dir),
        "--stage",
        "report",
    ]
    completed = subprocess.run(command, text=True, check=False)
    return completed.returncode


def update_agent_summary(run_dir: Path) -> int:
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

    document_type = state.get("document_type")
    order = stage_order(document_type)
    if not order:
        raise SystemExit(f"unsupported document_type: {document_type}")

    final_stage = order[-1]
    current_stage = state.get("current_stage")
    completed = state.setdefault("completed_stages", [])

    if current_stage not in {final_stage, "completed"} and final_stage not in completed:
        raise SystemExit(f"current_stage must be {final_stage} before completion, got {current_stage}")

    merge_code = merge_report_record(run_dir)
    if merge_code != 0:
        return merge_code
    summary_code = update_agent_summary(run_dir)
    if summary_code != 0:
        return summary_code

    errors = validate_ready_for_stage(run_dir, document_type, final_stage, state)
    errors.extend(validate_agent_plan_stage(run_dir, final_stage))
    errors.extend(
        validate_stage_record(
            run_dir,
            "report",
            expected_agent="engineering-doc-generator",
            require_validation_command=False,
        )
    )
    if errors:
        print("missing requirements:")
        for item in errors:
            print(f"- {item}")
        return 1

    now = datetime.now().astimezone().isoformat()
    if final_stage not in completed:
        completed.append(final_stage)

    state.setdefault("stage_status", {})[final_stage] = "completed"
    state.setdefault("stage_artifacts", {})[final_stage] = collect_stage_artifacts(
        run_dir, document_type, final_stage
    )
    state.setdefault("stage_completed_at", {})[final_stage] = now
    state["current_stage"] = "completed"
    state["next_stage"] = None
    state["completed_at"] = now
    state["last_error"] = None
    state["updated_at"] = now

    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"completed {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
