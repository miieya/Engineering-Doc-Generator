#!/usr/bin/env python3
"""Render or verify the Agent execution summary block in run_report.md."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


START_MARKER = "<!-- AGENT_EXECUTION_SUMMARY:START -->"
END_MARKER = "<!-- AGENT_EXECUTION_SUMMARY:END -->"
SECTION = "## Agent 执行摘要"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成或校验 Agent 执行摘要")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--update-report", action="store_true")
    parser.add_argument("--check-report", action="store_true")
    return parser.parse_args()


def read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def read_fallback_events(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def manifest_schema_version(run_dir: Path) -> int:
    manifest = read_json(run_dir / "execution_manifest.json")
    try:
        return int(manifest.get("schema_version", 1) or 1)
    except (TypeError, ValueError):
        return 1


def plan_schema_version(run_dir: Path) -> int:
    plan = read_json(run_dir / "agent_plan.json")
    try:
        return int(plan.get("schema_version", 1) or 1)
    except (TypeError, ValueError):
        return 1


def fallback_reason(record: dict[str, Any]) -> str:
    return str(record.get("fallback_reason") or "").strip()


def stage_records(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    records = manifest.get("stage_records", {})
    if not isinstance(records, dict):
        return {}
    return {str(key): value for key, value in records.items() if isinstance(value, dict)}


def candidate_runs(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    runs = manifest.get("candidate_generation", {}).get("runs", [])
    return [run for run in runs if isinstance(run, dict)] if isinstance(runs, list) else []


def judge_runs(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    runs = manifest.get("candidate_evaluation", {}).get("runs", [])
    return [run for run in runs if isinstance(run, dict)] if isinstance(runs, list) else []


def actual_records_for_stage(manifest: dict[str, Any], stage: str) -> list[dict[str, Any]]:
    if stage == "candidate_generation":
        return candidate_runs(manifest)
    if stage == "candidate_evaluation":
        return judge_runs(manifest)
    record = stage_records(manifest).get(stage)
    return [record] if isinstance(record, dict) else []


def record_agent_id(record: dict[str, Any], stage: str) -> str:
    if stage == "candidate_generation":
        return str(record.get("candidate_id") or "")
    if stage == "candidate_evaluation":
        return f"{record.get('candidate_id')}/{record.get('judge_id')}"
    return str(record.get("stage") or stage)


def build_summary(run_dir: Path) -> dict[str, Any]:
    plan = read_json(run_dir / "agent_plan.json")
    manifest = read_json(run_dir / "execution_manifest.json")
    manifest_events = manifest.get("fallback_events", [])
    if isinstance(manifest_events, list):
        events = [event for event in manifest_events if isinstance(event, dict)]
    else:
        events = read_fallback_events(run_dir / "execution_records" / "fallback_events.jsonl")
    deduped_events: list[dict[str, Any]] = []
    seen_events: set[str] = set()
    for event in events:
        key = json.dumps(event, ensure_ascii=False, sort_keys=True)
        if key in seen_events:
            continue
        seen_events.add(key)
        deduped_events.append(event)
    events = deduped_events

    rows: list[dict[str, Any]] = []
    stages = plan.get("stages", [])
    if not isinstance(stages, list):
        stages = []
    for planned in stages:
        if not isinstance(planned, dict):
            continue
        stage = str(planned.get("stage") or "")
        records = actual_records_for_stage(manifest, stage)
        subagent_records = [
            record for record in records if record.get("execution_mode") == "subagent"
        ]
        fallback_records = [
            record for record in records if record.get("execution_mode") == "main_session_fallback"
        ]
        missing_sidecars: list[str] = []
        sidecars = planned.get("required_sidecars", [])
        if isinstance(sidecars, list):
            for rel in sidecars:
                rel_text = str(rel).strip()
                if rel_text and not (run_dir / rel_text).is_file():
                    missing_sidecars.append(rel_text)
        rows.append(
            {
                "stage": stage,
                "skill": planned.get("skill"),
                "executor_type": planned.get("executor_type"),
                "planned_count": planned.get("agent_count", 0),
                "actual_subagent_count": len(subagent_records),
                "fallback_count": len(fallback_records),
                "fallback_details": [
                    {
                        "agent_id": record_agent_id(record, stage),
                        "fallback_reason": fallback_reason(record),
                    }
                    for record in fallback_records
                ],
                "missing_sidecars": missing_sidecars,
            }
        )

    event_details = [
        {
            "stage": str(event.get("stage") or ""),
            "event_type": str(event.get("event_type") or ""),
            "message": str(event.get("message") or ""),
            "agent": str(event.get("agent") or ""),
            "candidate_id": str(event.get("candidate_id") or ""),
            "judge_id": str(event.get("judge_id") or ""),
            "fallback_reason": str(event.get("fallback_reason") or ""),
        }
        for event in events
        if any(str(event.get(field) or "").strip() for field in ["stage", "event_type", "message"])
    ]
    fallback_total = sum(int(row["fallback_count"]) for row in rows)
    return {
        "schema_version": {
            "agent_plan": plan_schema_version(run_dir),
            "execution_manifest": manifest_schema_version(run_dir),
        },
        "rows": rows,
        "fallback_events": event_details,
        "fallback_total": fallback_total,
        "has_fallback": fallback_total > 0 or bool(event_details),
    }


def render_markdown(summary: dict[str, Any]) -> str:
    lines = [
        START_MARKER,
        SECTION,
        "",
        "| 阶段 | 计划执行者 | 计划数量 | 实际 subagent | fallback | 说明 |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in summary["rows"]:
        missing = row.get("missing_sidecars", [])
        details = row.get("fallback_details", [])
        if details:
            note = "；".join(
                f"{item.get('agent_id')}: {item.get('fallback_reason') or '未填写原因'}"
                for item in details
            )
        elif missing:
            note = "缺失 sidecar: " + ", ".join(str(item) for item in missing)
        else:
            note = "无主会话兜底"
        lines.append(
            "| {stage} | `{skill}` | {planned} | {actual} | {fallback} | {note} |".format(
                stage=row.get("stage") or "",
                skill=row.get("skill") or "",
                planned=row.get("planned_count", 0),
                actual=row.get("actual_subagent_count", 0),
                fallback=row.get("fallback_count", 0),
                note=note.replace("|", "\\|"),
            )
        )

    lines.extend(["", "Fallback 事件："])
    if summary["fallback_events"]:
        for event in summary["fallback_events"]:
            agent_bits = [bit for bit in [event.get("agent"), event.get("candidate_id"), event.get("judge_id")] if bit]
            reason = event.get("fallback_reason") or event.get("message") or "无详情"
            lines.append(
                "- {stage} / {event_type} / {agent}: {reason}".format(
                    stage=event.get("stage") or "unknown",
                    event_type=event.get("event_type") or "fallback",
                    agent=" / ".join(str(bit) for bit in agent_bits) or "unknown",
                    reason=str(reason).replace("\n", " "),
                )
            )
    else:
        lines.append("- 无")

    if summary["has_fallback"]:
        lines.append("")
        lines.append("影响：存在主会话兜底或 fallback 事件，评分独立性和 winner 可信度需结合上述明细复核。")
    else:
        lines.append("")
        lines.append("影响：无主会话兜底；计划内 subagent sidecar 均以当前记录为准。")
    lines.append(END_MARKER)
    return "\n".join(lines) + "\n"


def update_report(run_dir: Path, block: str) -> None:
    report = run_dir / "run_report.md"
    text = report.read_text(encoding="utf-8") if report.exists() else "# 工程文档生成运行报告\n"
    if START_MARKER in text and END_MARKER in text:
        start = text.index(START_MARKER)
        end = text.index(END_MARKER, start) + len(END_MARKER)
        new_text = text[:start] + block.rstrip() + text[end:]
    elif SECTION in text:
        start = text.index(SECTION)
        next_section = text.find("\n## ", start + len(SECTION))
        end = len(text) if next_section == -1 else next_section + 1
        new_text = text[:start] + block + text[end:]
    else:
        insert_at = text.find("\n## 3. ")
        if insert_at == -1:
            new_text = text.rstrip() + "\n\n" + block
        else:
            new_text = text[: insert_at + 1] + block + "\n" + text[insert_at + 1 :]
    report.write_text(new_text.rstrip() + "\n", encoding="utf-8")


def check_report(run_dir: Path, block: str) -> list[str]:
    if plan_schema_version(run_dir) < 2:
        return []
    report = run_dir / "run_report.md"
    if not report.is_file():
        return ["run_report.md missing"]
    text = report.read_text(encoding="utf-8")
    expected = block.strip()
    if START_MARKER not in text or END_MARKER not in text:
        return ["run_report.md missing generated Agent execution summary marker block"]
    start = text.index(START_MARKER)
    end = text.index(END_MARKER, start) + len(END_MARKER)
    actual = text[start:end].strip()
    if actual != expected:
        return ["run_report.md Agent execution summary is stale; run render_agent_summary.py --update-report"]
    summary = build_summary(run_dir)
    if summary["has_fallback"]:
        for row in summary["rows"]:
            for detail in row.get("fallback_details", []):
                if not detail.get("fallback_reason"):
                    return [f"fallback reason missing in summary source: {row.get('stage')} {detail.get('agent_id')}"]
        for event in summary["fallback_events"]:
            if not str(event.get("stage") or "").strip():
                return ["fallback event missing stage in summary source"]
            if not str(event.get("fallback_reason") or "").strip():
                return ["fallback event missing fallback_reason in summary source"]
            agent_bits = [
                str(event.get("agent") or "").strip(),
                str(event.get("candidate_id") or "").strip(),
                str(event.get("judge_id") or "").strip(),
            ]
            if not any(agent_bits):
                return ["fallback event missing agent identifier in summary source"]
    return []


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    summary = build_summary(run_dir)
    block = render_markdown(summary)

    if args.update_report:
        update_report(run_dir, block)
    if args.check_report:
        errors = check_report(run_dir, block)
        if errors:
            print("agent summary check failed")
            for error in errors:
                print(f"- {error}")
            return 1
        print("agent summary check passed")
        return 0
    if args.format == "json":
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(block, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
