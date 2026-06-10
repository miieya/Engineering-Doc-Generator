#!/usr/bin/env python3
"""Merge sidecar execution records into execution_manifest.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


STAGE_CHOICES = [
    "candidate_generation",
    "candidate_evaluation",
    "brainstorm",
    "planning",
    "fusion",
    "final_validation",
    "report",
    "fallback_events",
    "all",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="合并 sidecar 执行记录到 execution_manifest.json")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--stage", choices=STAGE_CHOICES, default="all")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def document_type(manifest: dict[str, Any]) -> str:
    return str(manifest.get("document_type") or "").strip()


def normalize_output(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().replace("\\", "/")
    return text.lstrip("./")


def canonical_candidate_output(doc_type: str, candidate_id: str) -> str:
    if doc_type == "technical_solution":
        return f"candidates/{candidate_id}/solution.md"
    return f"candidates/{candidate_id}/"


def canonical_judge_output(candidate_id: str, judge_id: str) -> str:
    return f"evaluations/{candidate_id}_{judge_id}.json"


def canonical_stage_output(stage_name: str) -> str:
    if stage_name in {"planning", "brainstorm"}:
        return f"{stage_name}.md"
    if stage_name == "fusion":
        return "fusion/final/"
    if stage_name == "final_validation":
        return "final_validation.md"
    if stage_name == "report":
        return "run_report.md"
    return ""


def read_records(directory: Path) -> list[dict[str, Any]]:
    if not directory.is_dir():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        data = load_json(path)
        data["_source_record"] = str(path)
        records.append(data)
    return records


def merge_by_key(existing: list[Any], incoming: list[dict[str, Any]], keys: tuple[str, ...]) -> list[dict[str, Any]]:
    merged: dict[tuple[Any, ...], dict[str, Any]] = {}
    passthrough: list[dict[str, Any]] = []
    for item in existing:
        if not isinstance(item, dict):
            continue
        key = tuple(item.get(name) for name in keys)
        if all(value for value in key):
            merged[key] = item
        else:
            passthrough.append(item)
    for item in incoming:
        clean = {key: value for key, value in item.items() if not key.startswith("_")}
        key = tuple(clean.get(name) for name in keys)
        if not all(value for value in key):
            raise SystemExit(f"record missing key {keys}: {item.get('_source_record', '<unknown>')}")
        merged[key] = clean
    return passthrough + [merged[key] for key in sorted(merged)]


def append_fallback_event(
    manifest: dict[str, Any],
    *,
    stage: str,
    fallback_reason: str,
    agent: str = "",
    candidate_id: str = "",
    judge_id: str = "",
    message: str = "",
    recorded_at: str = "",
) -> bool:
    fallback_reason = str(fallback_reason or "").strip()
    if not fallback_reason:
        return False
    events = manifest.setdefault("fallback_events", [])
    if not isinstance(events, list):
        raise SystemExit("execution_manifest.json fallback_events must be a list")
    event = {
        "stage": stage,
        "event_type": "fallback",
        "message": str(message or fallback_reason).strip(),
        "fallback_reason": fallback_reason,
        "agent": str(agent or "").strip(),
    }
    if candidate_id:
        event["candidate_id"] = candidate_id
    if judge_id:
        event["judge_id"] = judge_id
    if recorded_at:
        event["recorded_at"] = recorded_at
    key_fields = ("stage", "agent", "candidate_id", "judge_id", "fallback_reason")
    new_key = tuple(event.get(field, "") for field in key_fields)
    for existing in events:
        if not isinstance(existing, dict):
            continue
        existing_key = tuple(str(existing.get(field, "")).strip() for field in key_fields)
        if existing_key == new_key:
            return False
    events.append(event)
    return True


def sync_fallback_events_from_manifest(manifest: dict[str, Any]) -> int:
    added = 0
    candidate_stage = manifest.get("candidate_generation", {})
    if isinstance(candidate_stage, dict):
        runs = candidate_stage.get("runs", [])
        if isinstance(runs, list):
            for run in runs:
                if not isinstance(run, dict) or run.get("execution_mode") != "main_session_fallback":
                    continue
                if append_fallback_event(
                    manifest,
                    stage="candidate_generation",
                    fallback_reason=str(run.get("fallback_reason") or ""),
                    agent=str(run.get("agent") or ""),
                    candidate_id=str(run.get("candidate_id") or ""),
                    message=str(run.get("notes") or ""),
                    recorded_at=str(run.get("recorded_at") or ""),
                ):
                    added += 1
    judge_stage = manifest.get("candidate_evaluation", {})
    if isinstance(judge_stage, dict):
        runs = judge_stage.get("runs", [])
        if isinstance(runs, list):
            for run in runs:
                if not isinstance(run, dict) or run.get("execution_mode") != "main_session_fallback":
                    continue
                if append_fallback_event(
                    manifest,
                    stage="candidate_evaluation",
                    fallback_reason=str(run.get("fallback_reason") or ""),
                    agent=str(run.get("agent") or ""),
                    candidate_id=str(run.get("candidate_id") or ""),
                    judge_id=str(run.get("judge_id") or ""),
                    message=str(run.get("notes") or ""),
                    recorded_at=str(run.get("recorded_at") or ""),
                ):
                    added += 1
    stage_records = manifest.get("stage_records", {})
    if isinstance(stage_records, dict):
        for stage_name, record in stage_records.items():
            if not isinstance(record, dict) or record.get("execution_mode") != "main_session_fallback":
                continue
            if append_fallback_event(
                manifest,
                stage=str(stage_name),
                fallback_reason=str(record.get("fallback_reason") or ""),
                agent=str(record.get("agent") or ""),
                message=str(record.get("notes") or ""),
                recorded_at=str(record.get("recorded_at") or ""),
            ):
                added += 1
    return added


def merge_candidate_generation(manifest: dict[str, Any], run_dir: Path) -> int:
    records = read_records(run_dir / "execution_records" / "candidates")
    doc_type = document_type(manifest)
    for record in records:
        candidate_id = str(record.get("candidate_id") or "").strip()
        if candidate_id:
            record["output"] = canonical_candidate_output(doc_type, candidate_id)
    stage_manifest = manifest.setdefault("candidate_generation", {"expected": [], "runs": []})
    stage_manifest["runs"] = merge_by_key(
        stage_manifest.get("runs", []),
        records,
        ("candidate_id",),
    )
    sync_fallback_events_from_manifest(manifest)
    return len(records)


def merge_candidate_evaluation(manifest: dict[str, Any], run_dir: Path) -> int:
    records = read_records(run_dir / "execution_records" / "judges")
    for record in records:
        candidate_id = str(record.get("candidate_id") or "").strip()
        judge_id = str(record.get("judge_id") or "").strip()
        if candidate_id and judge_id:
            record["output"] = canonical_judge_output(candidate_id, judge_id)
    stage_manifest = manifest.setdefault("candidate_evaluation", {"expected": [], "runs": []})
    stage_manifest["runs"] = merge_by_key(
        stage_manifest.get("runs", []),
        records,
        ("candidate_id", "judge_id"),
    )
    sync_fallback_events_from_manifest(manifest)
    return len(records)


def merge_brainstorm(manifest: dict[str, Any], run_dir: Path) -> int:
    path = run_dir / "execution_records" / "stages" / "brainstorm.json"
    if not path.is_file():
        return 0
    record = load_json(path)
    record["output"] = canonical_stage_output("brainstorm")
    manifest["brainstorm"] = {
        "confirmation_required": bool(record.get("confirmation_required")),
        "asked_user": bool(record.get("asked_user")),
        "questions": record.get("questions", []),
        "user_response_summary": str(record.get("user_response_summary") or ""),
        "rationale": str(record.get("rationale") or ""),
    }
    manifest.setdefault("stage_records", {})["brainstorm"] = {
        key: value for key, value in record.items() if key not in {"confirmation_required", "asked_user", "questions", "user_response_summary", "rationale"}
    }
    sync_fallback_events_from_manifest(manifest)
    return 1


def merge_planning(manifest: dict[str, Any], run_dir: Path) -> int:
    path = run_dir / "execution_records" / "stages" / "planning.json"
    if not path.is_file():
        return 0
    record = load_json(path)
    record["output"] = canonical_stage_output("planning")
    manifest.setdefault("stage_records", {})["planning"] = record
    sync_fallback_events_from_manifest(manifest)
    return 1


def merge_generic_stage(manifest: dict[str, Any], run_dir: Path, stage_name: str) -> int:
    path = run_dir / "execution_records" / "stages" / f"{stage_name}.json"
    if not path.is_file():
        return 0
    record = load_json(path)
    record["output"] = canonical_stage_output(stage_name)
    manifest.setdefault("stage_records", {})[stage_name] = record
    sync_fallback_events_from_manifest(manifest)
    return 1


def merge_fallback_events(manifest: dict[str, Any], run_dir: Path) -> int:
    path = run_dir / "execution_records" / "fallback_events.jsonl"
    if not path.is_file():
        return 0
    existing = manifest.setdefault("fallback_events", [])
    if not isinstance(existing, list):
        raise SystemExit("execution_manifest.json fallback_events must be a list")
    seen = {json.dumps(item, ensure_ascii=False, sort_keys=True) for item in existing if isinstance(item, dict)}
    added = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        key = json.dumps(event, ensure_ascii=False, sort_keys=True)
        if key in seen:
            continue
        existing.append(event)
        seen.add(key)
        added += 1
    added += sync_fallback_events_from_manifest(manifest)
    return added


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    manifest_path = run_dir / "execution_manifest.json"
    manifest = load_json(manifest_path)

    stages = STAGE_CHOICES[:-1] if args.stage == "all" else [args.stage]
    counts: dict[str, int] = {}
    for stage in stages:
        if stage == "candidate_generation":
            counts[stage] = merge_candidate_generation(manifest, run_dir)
        elif stage == "candidate_evaluation":
            counts[stage] = merge_candidate_evaluation(manifest, run_dir)
        elif stage == "brainstorm":
            counts[stage] = merge_brainstorm(manifest, run_dir)
        elif stage == "planning":
            counts[stage] = merge_planning(manifest, run_dir)
        elif stage in {"fusion", "final_validation", "report"}:
            counts[stage] = merge_generic_stage(manifest, run_dir, stage)
        elif stage == "fallback_events":
            counts[stage] = merge_fallback_events(manifest, run_dir)
    counts["fallback_sync"] = sync_fallback_events_from_manifest(manifest)

    write_json(manifest_path, manifest)
    print("merged execution records")
    for stage, count in counts.items():
        print(f"- {stage}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
