#!/usr/bin/env python3
"""更新 run_state.json 的阶段状态。"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from stage_contract import (
    collect_stage_artifacts,
    is_adjacent_transition,
    next_stage,
    validate_ready_for_stage,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="推进工程文档生成阶段")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--from", dest="from_stage", required=True)
    parser.add_argument("--to", dest="to_stage", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    state_path = run_dir / "run_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))

    if state.get("current_stage") != args.from_stage:
        raise SystemExit(f"current_stage mismatch: {state.get('current_stage')} != {args.from_stage}")

    document_type = state.get("document_type")
    if not is_adjacent_transition(document_type, args.from_stage, args.to_stage):
        expected = next_stage(document_type, args.from_stage)
        raise SystemExit(f"invalid transition: {args.from_stage} -> {args.to_stage}, expected {expected}")

    preflight_errors = validate_ready_for_stage(run_dir, document_type, args.to_stage, state)
    if preflight_errors:
        now = datetime.now().astimezone().isoformat()
        state["last_error"] = {
            "stage": args.from_stage,
            "attempted_transition": f"{args.from_stage} -> {args.to_stage}",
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
    if args.from_stage not in completed:
        completed.append(args.from_stage)

    stage_status = state.setdefault("stage_status", {})
    stage_status[args.from_stage] = "completed"
    stage_status[args.to_stage] = "running"

    state.setdefault("stage_artifacts", {})[args.from_stage] = collect_stage_artifacts(
        run_dir, document_type, args.from_stage
    )
    state.setdefault("stage_completed_at", {})[args.from_stage] = now
    state.setdefault("stage_started_at", {}).setdefault(args.to_stage, now)

    state["current_stage"] = args.to_stage
    state["next_stage"] = next_stage(document_type, args.to_stage)
    state["last_error"] = None
    state["updated_at"] = now
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"advanced {args.from_stage} -> {args.to_stage}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
