#!/usr/bin/env python3
"""阶段前置校验。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from stage_contract import stage_order, validate_ready_for_stage


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验工程文档生成阶段")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--stage", required=True)
    return parser.parse_args()


def validate_stage_position(state: dict, stage: str) -> list[str]:
    """Validate whether `stage` is a sensible stage to run or re-check."""
    current_stage = state.get("current_stage")
    next_stage = state.get("next_stage")
    completed_stages = set(state.get("completed_stages", []))

    if current_stage == stage:
        return []
    if next_stage == stage:
        return []
    if stage in completed_stages:
        return []
    if current_stage == "completed":
        return [f"run already completed; stage {stage} is not in completed_stages"]
    return [f"state current_stage={current_stage}, next_stage={next_stage} not ready for {stage}"]


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    state_path = run_dir / "run_state.json"
    intent_path = run_dir / "intent.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    intent = json.loads(intent_path.read_text(encoding="utf-8"))
    stage = args.stage
    document_type = intent.get("document_type")

    missing = validate_ready_for_stage(run_dir, document_type, stage, state)
    order = stage_order(document_type)
    if not order or stage not in order:
        if f"unsupported stage/document_type: {stage}/{document_type}" not in missing:
            missing.append(f"unsupported stage/document_type: {stage}/{document_type}")
    else:
        missing.extend(validate_stage_position(state, stage))

    if missing:
        print("missing requirements:")
        for item in missing:
            print(f"- {item}")
        return 1

    print("stage validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
