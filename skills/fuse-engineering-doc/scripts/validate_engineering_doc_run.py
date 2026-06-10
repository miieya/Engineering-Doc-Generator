#!/usr/bin/env python3
"""校验整个工程文档生成 run 是否完整。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

GENERATOR_SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "scripts"
if str(GENERATOR_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(GENERATOR_SCRIPTS_DIR))

from render_agent_summary import END_MARKER, START_MARKER, build_summary, render_markdown


REQUIRED = [
    "intent.json",
    "run_state.json",
    "execution_manifest.json",
    "evaluations/aggregated_results.json",
    "fusion/fusion_notes.md",
    "fusion/final",
    "run_report.md",
]

TECHNICAL_SOLUTION_MIN_CHARS = 500
LOCAL_ABSOLUTE_PATH_PATTERNS = [
    re.compile(r"/" r"Users/"),
    re.compile(r"/private/"),
]

FUSION_NOTES_REQUIRED_SECTIONS = [
    "## 1. 主文档选择",
    "## 2. 吸收的补充点",
    "## 3. 未吸收内容",
    "## 4. 冲突处理",
    "## 5. 风险保留",
    "## 6. 最终仍需确认的问题",
]

RUN_REPORT_REQUIRED_SECTIONS = [
    "## 1. 基本信息",
    "## 2. 阶段执行情况",
    "## 3. 候选结果",
    "## 4. Judge Warnings",
    "## 5. Winner",
    "## 6. 融合摘要",
    "## 7. 风险与待确认问题",
    "## 8. 校验与修复记录",
    "## 9. 最终产物路径",
]

AGENT_EXECUTION_SUMMARY_SECTION = "## Agent 执行摘要"

REPORT_PLACEHOLDER_MARKERS = [
    "pending_update",
    "待执行",
    "待更新",
    "待 final_validation 阶段更新",
    "待本次融合产物落盘后执行",
]

FINAL_WIKI_PROVENANCE_PATTERNS = [
    re.compile(r"\bcandidate_\d+\b", re.IGNORECASE),
    re.compile(r"\bwinner\b", re.IGNORECASE),
    re.compile(r"吸收自"),
    re.compile(r"来源候选"),
    re.compile(r"候选来源"),
    re.compile(r"融合策略"),
    re.compile(r"融合视角"),
    re.compile(r"融合版"),
    re.compile(r"主轴\s*base", re.IGNORECASE),
]

TECHNICAL_FINAL_PROVENANCE_PATTERNS = [
    re.compile(r"\bcandidate_\d+\b", re.IGNORECASE),
    re.compile(r"\bwinner\b", re.IGNORECASE),
    re.compile(r"吸收自"),
    re.compile(r"来源候选"),
    re.compile(r"候选来源"),
    re.compile(r"融合阶段"),
    re.compile(r"候选遗漏"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验工程文档生成 run")
    parser.add_argument("--run-dir", required=True)
    return parser.parse_args()


def load_json(path: Path, errors: list[str]) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"invalid json: {path.relative_to(path.parents[0])}: {exc}")
    except FileNotFoundError:
        errors.append(f"missing: {path}")
    return {}


def non_empty_file(path: Path) -> bool:
    return path.is_file() and bool(path.read_text(encoding="utf-8").strip())


def require_sections(path: Path, sections: list[str], errors: list[str]) -> None:
    if not non_empty_file(path):
        errors.append(f"{path.name} missing or empty")
        return
    text = path.read_text(encoding="utf-8")
    for section in sections:
        if section not in text:
            errors.append(f"{path.name} missing section: {section}")


def validate_technical_solution_contract(path: Path, errors: list[str], label: str) -> None:
    if not non_empty_file(path):
        errors.append(f"{label} missing or empty")
        return

    text = path.read_text(encoding="utf-8").strip()
    if len(text) < TECHNICAL_SOLUTION_MIN_CHARS:
        errors.append(f"{label} too short for a self-contained technical document")
    if not re.search(r"(?m)^#{1,6}\s+\S", text):
        errors.append(f"{label} must contain at least one markdown heading")


def validate_technical_final_solution_provenance_free(path: Path, errors: list[str]) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    for pattern in TECHNICAL_FINAL_PROVENANCE_PATTERNS:
        match = pattern.search(text)
        if match:
            errors.append(
                f"fusion/final/final_solution.md contains generation provenance term: {match.group(0)}"
            )


def collect_local_absolute_path_warnings(path: Path, label: str) -> list[str]:
    if not non_empty_file(path):
        return []
    text = path.read_text(encoding="utf-8")
    if any(pattern.search(text) for pattern in LOCAL_ABSOLUTE_PATH_PATTERNS):
        return [f"{label} contains local absolute paths; prefer repo-relative source paths"]
    return []


def candidate_ids(count: int) -> list[str]:
    return [f"candidate_{idx}" for idx in range(1, count + 1)]


def expected_candidate_output(document_type: str, candidate_id: str) -> str:
    if document_type == "technical_solution":
        return f"candidates/{candidate_id}/solution.md"
    return f"candidates/{candidate_id}/"


def validate_execution_manifest(run_dir: Path, errors: list[str]) -> None:
    manifest = load_json(run_dir / "execution_manifest.json", errors)
    if not manifest:
        return

    state = load_json(run_dir / "run_state.json", errors)
    intent = load_json(run_dir / "intent.json", errors)
    document_type = state.get("document_type") or intent.get("document_type") or ""
    current_stage = state.get("current_stage")
    candidate_count = int(state.get("candidate_count", 3))
    judge_count = int(state.get("judge_count", 3))
    schema_version = int(manifest.get("schema_version", 1) or 1)

    brainstorm = manifest.get("brainstorm")
    if schema_version >= 2 and document_type == "technical_solution":
        brainstorm_path = run_dir / "brainstorm.md"
        brainstorm_text = brainstorm_path.read_text(encoding="utf-8") if brainstorm_path.is_file() else ""
        if not isinstance(brainstorm, dict):
            errors.append("execution_manifest.json missing object: brainstorm")
        else:
            confirmation_required = brainstorm.get("confirmation_required")
            asked_user = brainstorm.get("asked_user")
            if not isinstance(confirmation_required, bool):
                errors.append("execution_manifest.json brainstorm.confirmation_required must be boolean")
            if not isinstance(asked_user, bool):
                errors.append("execution_manifest.json brainstorm.asked_user must be boolean")
            questions = brainstorm.get("questions", [])
            if questions is not None and not isinstance(questions, list):
                errors.append("execution_manifest.json brainstorm.questions must be a list")
            user_response_summary = str(brainstorm.get("user_response_summary") or "").strip()
            if confirmation_required is True:
                if asked_user is not True:
                    errors.append("brainstorm requires user confirmation before candidate_generation")
                if not questions:
                    errors.append("execution_manifest.json brainstorm.questions must list blocking questions")
                if not user_response_summary:
                    errors.append("execution_manifest.json brainstorm.user_response_summary missing")
            if confirmation_required is False and not str(brainstorm.get("rationale") or "").strip():
                errors.append("execution_manifest.json brainstorm.rationale missing")
            if asked_user is True:
                if not user_response_summary:
                    errors.append("execution_manifest.json brainstorm.user_response_summary missing when asked_user=true")
                if re.search(r"已获得的用户回复摘要\s*[:：]\s*待确认", brainstorm_text):
                    errors.append("brainstorm.md still contains stale user response summary: 待确认")
                if user_response_summary and user_response_summary not in brainstorm_text:
                    errors.append("brainstorm.md must include execution_manifest.json brainstorm.user_response_summary")

                sidecar_path = run_dir / "execution_records" / "stages" / "brainstorm.json"
                if not sidecar_path.is_file():
                    errors.append("missing brainstorm sidecar for user confirmation sync")
                else:
                    sidecar = load_json(sidecar_path, errors)
                    for field in ["confirmation_required", "asked_user", "questions", "user_response_summary"]:
                        if sidecar.get(field) != brainstorm.get(field):
                            errors.append(
                                f"brainstorm sidecar mismatch: {field} differs from execution_manifest.json"
                            )

    candidate_stage = manifest.get("candidate_generation")
    if not isinstance(candidate_stage, dict):
        errors.append("execution_manifest.json missing object: candidate_generation")
        candidate_runs = []
    else:
        candidate_runs = candidate_stage.get("runs")
        if not isinstance(candidate_runs, list):
            errors.append("execution_manifest.json candidate_generation.runs must be a list")
            candidate_runs = []

    candidate_by_id = {
        run.get("candidate_id"): run for run in candidate_runs if isinstance(run, dict)
    }
    for candidate_id in candidate_ids(candidate_count):
        run = candidate_by_id.get(candidate_id)
        if not isinstance(run, dict):
            errors.append(f"execution_manifest.json missing candidate_generation run: {candidate_id}")
            continue
        execution_mode = str(run.get("execution_mode") or "").strip()
        if execution_mode not in {"subagent", "main_session_fallback"}:
            errors.append(
                f"execution_manifest.json {candidate_id} execution_mode must be subagent or main_session_fallback"
            )
        if execution_mode == "main_session_fallback" and not str(run.get("fallback_reason") or "").strip():
            errors.append(f"execution_manifest.json {candidate_id} fallback_reason missing")
        if schema_version >= 2:
            expected_output = expected_candidate_output(document_type, candidate_id)
            if str(run.get("output") or "").strip().rstrip("/") != expected_output.rstrip("/"):
                errors.append(f"execution_manifest.json {candidate_id} output must be {expected_output}")
            self_check = run.get("self_check")
            if not isinstance(self_check, dict):
                errors.append(f"execution_manifest.json {candidate_id} self_check must be an object")
            else:
                if self_check.get("schema_validated") is not True:
                    errors.append(f"execution_manifest.json {candidate_id} self_check.schema_validated must be true")
                if self_check.get("contract_validated") is not True:
                    errors.append(f"execution_manifest.json {candidate_id} self_check.contract_validated must be true")
                validation_command = str(self_check.get("validation_command") or "").strip()
                if (
                    "validate_candidate_output.py" not in validation_command
                    and "validate_candidate_package.py" not in validation_command
                    and "validate_stage.py" not in validation_command
                    and "stage_contract" not in validation_command
                ):
                    errors.append(f"execution_manifest.json {candidate_id} self_check.validation_command missing")

    judge_stage = manifest.get("candidate_evaluation")
    if not isinstance(judge_stage, dict):
        errors.append("execution_manifest.json missing object: candidate_evaluation")
        judge_runs = []
    else:
        judge_runs = judge_stage.get("runs")
        if not isinstance(judge_runs, list):
            errors.append("execution_manifest.json candidate_evaluation.runs must be a list")
            judge_runs = []

    judge_by_key = {
        (run.get("candidate_id"), run.get("judge_id")): run
        for run in judge_runs
        if isinstance(run, dict)
    }
    for candidate_id in candidate_ids(candidate_count):
        for judge_idx in range(1, judge_count + 1):
            judge_id = f"judge_{judge_idx}"
            run = judge_by_key.get((candidate_id, judge_id))
            label = f"{candidate_id}/{judge_id}"
            if not isinstance(run, dict):
                errors.append(f"execution_manifest.json missing judge run: {label}")
                continue
            execution_mode = str(run.get("execution_mode") or "").strip()
            if execution_mode not in {"subagent", "main_session_fallback"}:
                errors.append(
                    f"execution_manifest.json {label} execution_mode must be subagent or main_session_fallback"
                )
            if execution_mode == "main_session_fallback" and not str(run.get("fallback_reason") or "").strip():
                errors.append(f"execution_manifest.json {label} fallback_reason missing")
            if execution_mode == "subagent" and run.get("isolation_confirmed") is not True:
                errors.append(f"execution_manifest.json {label} isolation_confirmed must be true")
            if schema_version >= 2:
                expected_output = f"evaluations/{candidate_id}_{judge_id}.json"
                if str(run.get("output") or "").strip() != expected_output:
                    errors.append(f"execution_manifest.json {label} output must be {expected_output}")
                self_check = run.get("self_check")
                if not isinstance(self_check, dict):
                    errors.append(f"execution_manifest.json {label} self_check must be an object")
                elif self_check.get("schema_validated") is not True:
                    errors.append(f"execution_manifest.json {label} self_check.schema_validated must be true")
                else:
                    validation_command = str(self_check.get("validation_command") or "").strip()
                    if "validate_judge_outputs.py" not in validation_command:
                        errors.append(f"execution_manifest.json {label} self_check.validation_command missing")

    if schema_version >= 2:
        eval_dir = run_dir / "evaluations"
        for candidate_id in candidate_ids(candidate_count):
            if (eval_dir / candidate_id).exists():
                errors.append(f"unexpected nested judge directory: evaluations/{candidate_id}")
            for judge_idx in range(1, judge_count + 1):
                if (eval_dir / f"{candidate_id}__judge_{judge_idx}.json").exists():
                    errors.append(f"unexpected duplicate judge json: evaluations/{candidate_id}__judge_{judge_idx}.json")

    fallback_events = manifest.get("fallback_events", [])
    if not isinstance(fallback_events, list):
        errors.append("execution_manifest.json fallback_events must be a list")
        fallback_events = []
    validate_fallback_events_complete(manifest, fallback_events, errors)
    has_fallback = bool(fallback_events)
    for runs in [candidate_runs, judge_runs]:
        has_fallback = has_fallback or any(
            isinstance(run, dict) and run.get("execution_mode") == "main_session_fallback"
            for run in runs
        )
    stage_records = manifest.get("stage_records", {})
    if isinstance(stage_records, dict):
        has_fallback = has_fallback or any(
            isinstance(record, dict) and record.get("execution_mode") == "main_session_fallback"
            for record in stage_records.values()
        )

    if has_fallback:
        report = run_dir / "run_report.md"
        report_text = report.read_text(encoding="utf-8") if report.exists() else ""
        if not any(term in report_text for term in ["兜底", "fallback", "主会话", "main session", "隔离性"]):
            errors.append("run_report.md must mention fallback execution and isolation impact")
        summary = build_summary(run_dir)
        for row in summary["rows"]:
            for detail in row.get("fallback_details", []):
                if not str(detail.get("fallback_reason") or "").strip():
                    errors.append(
                        f"run_report.md Agent execution summary missing fallback reason for "
                        f"{row.get('stage')} {detail.get('agent_id')}"
                    )
        for event in summary["fallback_events"]:
            if not str(event.get("stage") or "").strip():
                errors.append("fallback event missing stage")
            if not str(event.get("fallback_reason") or "").strip():
                errors.append("fallback event missing fallback_reason")
            if not any(
                str(event.get(field) or "").strip()
                for field in ["agent", "candidate_id", "judge_id"]
            ):
                errors.append("fallback event missing agent identifier")

    if schema_version >= 3 and current_stage not in {"fusion"}:
        validate_stage_record(
            manifest,
            "fusion",
            expected_output="fusion/final/",
            expected_agent="fuse-engineering-doc",
            require_validation_command=True,
            required_execution_mode="subagent" if document_type == "technical_solution" else None,
            errors=errors,
        )
    if schema_version >= 3 and current_stage not in {"fusion", "final_validation"}:
        validate_stage_record(
            manifest,
            "final_validation",
            expected_output="final_validation.md",
            expected_agent="engineering-doc-finalizer",
            require_validation_command=True,
            required_execution_mode="subagent" if document_type == "technical_solution" else None,
            errors=errors,
        )


def validate_stage_record(
    manifest: dict,
    stage_name: str,
    *,
    expected_output: str,
    expected_agent: str,
    require_validation_command: bool,
    required_execution_mode: str | None = None,
    errors: list[str],
) -> None:
    stage_records = manifest.get("stage_records")
    if not isinstance(stage_records, dict):
        errors.append("execution_manifest.json missing object: stage_records")
        return
    record = stage_records.get(stage_name)
    if not isinstance(record, dict):
        errors.append(f"execution_manifest.json missing stage_records.{stage_name}")
        return

    if record.get("stage") != stage_name:
        errors.append(f"execution_manifest.json stage_records.{stage_name}.stage must be {stage_name}")
    output = str(record.get("output") or "").strip()
    if output.rstrip("/") != expected_output.rstrip("/"):
        errors.append(f"execution_manifest.json stage_records.{stage_name}.output must be {expected_output}")
    execution_mode = str(record.get("execution_mode") or "").strip()
    if execution_mode not in {"subagent", "main_session_fallback", "orchestrator"}:
        errors.append(
            f"execution_manifest.json stage_records.{stage_name}.execution_mode must be subagent, main_session_fallback, or orchestrator"
        )
    if required_execution_mode and execution_mode != required_execution_mode:
        errors.append(
            f"execution_manifest.json stage_records.{stage_name}.execution_mode must be {required_execution_mode}"
        )
    if execution_mode == "subagent":
        agent = str(record.get("agent") or "").strip()
        if expected_agent not in agent:
            errors.append(
                f"execution_manifest.json stage_records.{stage_name}.agent must include {expected_agent}"
            )
    if execution_mode == "main_session_fallback" and not str(record.get("fallback_reason") or "").strip():
        errors.append(f"execution_manifest.json stage_records.{stage_name}.fallback_reason missing")

    if require_validation_command:
        self_check = record.get("self_check")
        if not isinstance(self_check, dict):
            errors.append(f"execution_manifest.json stage_records.{stage_name}.self_check must be an object")
        else:
            if self_check.get("schema_validated") is not True:
                errors.append(
                    f"execution_manifest.json stage_records.{stage_name}.self_check.schema_validated must be true"
                )
            validation_command = str(self_check.get("validation_command") or "").strip()
            if "validate_engineering_doc_run.py" not in validation_command:
                errors.append(
                    f"execution_manifest.json stage_records.{stage_name}.self_check.validation_command missing"
                )


def fallback_event_key(stage, agent, candidate_id, judge_id, fallback_reason) -> tuple[str, str, str, str, str]:
    return tuple(
        str(value or "").strip()
        for value in [stage, agent, candidate_id, judge_id, fallback_reason]
    )


def validate_fallback_events_complete(manifest: dict, fallback_events: list, errors: list[str]) -> None:
    actual = {
        fallback_event_key(
            event.get("stage"),
            event.get("agent"),
            event.get("candidate_id"),
            event.get("judge_id"),
            event.get("fallback_reason"),
        )
        for event in fallback_events
        if isinstance(event, dict)
    }
    expected: list[tuple[str, str, str, str, str]] = []
    for run in manifest.get("candidate_generation", {}).get("runs", []):
        if isinstance(run, dict) and run.get("execution_mode") == "main_session_fallback":
            expected.append(
                fallback_event_key(
                    "candidate_generation",
                    run.get("agent"),
                    run.get("candidate_id"),
                    "",
                    run.get("fallback_reason"),
                )
            )
    for run in manifest.get("candidate_evaluation", {}).get("runs", []):
        if isinstance(run, dict) and run.get("execution_mode") == "main_session_fallback":
            expected.append(
                fallback_event_key(
                    "candidate_evaluation",
                    run.get("agent"),
                    run.get("candidate_id"),
                    run.get("judge_id"),
                    run.get("fallback_reason"),
                )
            )
    stage_records = manifest.get("stage_records", {})
    if isinstance(stage_records, dict):
        for stage_name, record in stage_records.items():
            if isinstance(record, dict) and record.get("execution_mode") == "main_session_fallback":
                expected.append(
                    fallback_event_key(
                        stage_name,
                        record.get("agent"),
                        "",
                        "",
                        record.get("fallback_reason"),
                    )
                )
    for key in expected:
        if not key[-1]:
            continue
        if key not in actual:
            stage, agent, candidate_id, judge_id, _reason = key
            label = "/".join(part for part in [stage, agent, candidate_id, judge_id] if part)
            errors.append(f"execution_manifest.json fallback_events missing canonical event: {label}")


def validate_report_finalized(run_report: Path, errors: list[str]) -> None:
    run_dir = run_report.parent
    manifest = load_json(run_dir / "execution_manifest.json", errors)
    state = load_json(run_dir / "run_state.json", errors)
    try:
        schema_version = int(manifest.get("schema_version", 1) or 1)
    except (TypeError, ValueError):
        schema_version = 1
    plan = load_json(run_dir / "agent_plan.json", [])
    try:
        plan_schema_version = int(plan.get("schema_version", 1) or 1)
    except (TypeError, ValueError):
        plan_schema_version = 1
    if plan_schema_version < 2:
        return
    if not non_empty_file(run_report):
        errors.append("run_report.md missing or empty")
        return
    text = run_report.read_text(encoding="utf-8")
    if AGENT_EXECUTION_SUMMARY_SECTION not in text:
        errors.append(f"run_report.md missing section: {AGENT_EXECUTION_SUMMARY_SECTION}")
        return
    summary = build_summary(run_dir)
    expected_block = render_markdown(summary).strip()
    if START_MARKER not in text or END_MARKER not in text:
        errors.append("run_report.md missing generated Agent execution summary marker block")
        return
    start = text.index(START_MARKER)
    end = text.index(END_MARKER, start) + len(END_MARKER)
    actual_block = text[start:end].strip()
    if actual_block != expected_block:
        errors.append("run_report.md Agent execution summary is stale; rerun render_agent_summary.py --update-report")
    for row in summary["rows"]:
        for detail in row.get("fallback_details", []):
            if not str(detail.get("fallback_reason") or "").strip():
                errors.append(
                    f"run_report.md Agent execution summary missing fallback reason for "
                    f"{row.get('stage')} {detail.get('agent_id')}"
                )
    if state.get("current_stage") == "fusion":
        return
    for marker in REPORT_PLACEHOLDER_MARKERS:
        if marker in text:
            errors.append(f"run_report.md contains unresolved placeholder: {marker}")


def contains_frontmatter(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    return text.startswith("---\n") and "\n---" in text[4:]


def frontmatter_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else ""


def validate_agent_index(index: Path, final_dir: Path, errors: list[str]) -> None:
    if not non_empty_file(index):
        return
    text = index.read_text(encoding="utf-8")
    for header in ["Description", "Read When", "Skip When", "Confidence"]:
        if header not in text:
            errors.append(f"{index.relative_to(final_dir)} missing index column or section: {header}")
    if "Coverage Matrix" not in text:
        errors.append(f"{index.relative_to(final_dir)} missing Coverage Matrix")


def validate_doc_frontmatter_fields(path: Path, final_dir: Path, errors: list[str]) -> None:
    fm = frontmatter_text(path)
    if not fm:
        return
    required_fields = [
        "id:",
        "title:",
        "description:",
        "type:",
        "read_when:",
        "avoid_when:",
        "source_of_truth:",
        "confidence:",
        "freshness:",
        "last_verified:",
        "related:",
    ]
    for field in required_fields:
        if field not in fm:
            errors.append(f"{path.relative_to(final_dir)} frontmatter missing field: {field[:-1]}")


def markdown_reference_targets(text: str) -> list[str]:
    """Return markdown file references from inline code and link targets."""
    targets: list[str] = []
    for match in re.finditer(r"`([^`]+\.md(?:#[^`]*)?)`", text):
        targets.append(match.group(1))
    for match in re.finditer(r"\[[^\]]+\]\(([^)]+\.md(?:#[^)]+)?)\)", text):
        targets.append(match.group(1))
    return targets


def validate_markdown_references(final_dir: Path, errors: list[str]) -> None:
    """Validate relative markdown links inside the final documentation package."""
    markdown_files = sorted(final_dir.rglob("*.md"))
    for path in markdown_files:
        text = path.read_text(encoding="utf-8")
        for raw_target in markdown_reference_targets(text):
            target = raw_target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#", "/")):
                continue
            target_path = Path(target)
            if target_path.is_absolute():
                continue
            candidates = [
                path.parent / target_path,
                final_dir / target_path,
                final_dir / ".agent" / target_path,
            ]
            if not any(candidate.exists() for candidate in candidates):
                errors.append(
                    f"{path.relative_to(final_dir)} references missing markdown file: {target}"
                )


def validate_catalog_references(final_dir: Path, errors: list[str]) -> None:
    """Catch stale references to pre-rename catalog filenames such as domains.md."""
    catalogs_dir = final_dir / ".agent" / "catalogs"
    if not catalogs_dir.is_dir():
        return

    stale_names = {
        path.name.replace(".catalog.md", ".md"): path.name
        for path in catalogs_dir.glob("*.catalog.md")
    }
    if not stale_names:
        return

    for path in sorted(final_dir.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for stale_name, current_name in stale_names.items():
            if stale_name in text and current_name not in text:
                errors.append(
                    f"{path.relative_to(final_dir)} contains stale catalog reference "
                    f"{stale_name}; use {current_name}"
                )


def validate_final_wiki_provenance_free(final_dir: Path, errors: list[str]) -> None:
    """Keep final Wiki files free of candidate/provenance wording."""
    for path in sorted(final_dir.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for pattern in FINAL_WIKI_PROVENANCE_PATTERNS:
            match = pattern.search(text)
            if match:
                errors.append(
                    f"{path.relative_to(final_dir)} contains fusion provenance term: {match.group(0)}"
                )
                break


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    missing = [rel for rel in REQUIRED if not (run_dir / rel).exists()]
    if missing:
        print("missing:")
        for item in missing:
            print(f"- {item}")
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    intent = load_json(run_dir / "intent.json", errors)
    aggregated = load_json(run_dir / "evaluations" / "aggregated_results.json", errors)
    document_type = intent.get("document_type") or aggregated.get("document_type")

    if not aggregated.get("winner"):
        errors.append("aggregated_results.json missing winner")
    ranking = aggregated.get("ranking")
    if not isinstance(ranking, list) or not ranking:
        errors.append("aggregated_results.json missing non-empty ranking")
    elif aggregated.get("winner"):
        ranked_candidates = {
            item.get("candidate_id") for item in ranking if isinstance(item, dict)
        }
        if aggregated["winner"] not in ranked_candidates:
            errors.append("aggregated_results.json winner is not present in ranking")
    if aggregated.get("document_type") and document_type and aggregated.get("document_type") != document_type:
        errors.append(
            f"document_type mismatch: intent={document_type}, aggregated={aggregated.get('document_type')}"
        )
    judge_warnings = aggregated.get("judge_warnings", [])
    if isinstance(judge_warnings, list):
        blocking_warning_terms = ["manual", "manually", "人工", "schema 不匹配", "different judge JSON schema"]
        for warning in judge_warnings:
            text = str(warning)
            if any(term in text for term in blocking_warning_terms):
                errors.append(f"blocking judge warning: {text}")
    else:
        errors.append("aggregated_results.json judge_warnings must be a list when present")

    fusion_notes = run_dir / "fusion" / "fusion_notes.md"
    require_sections(fusion_notes, FUSION_NOTES_REQUIRED_SECTIONS, errors)

    run_report = run_dir / "run_report.md"
    require_sections(run_report, RUN_REPORT_REQUIRED_SECTIONS, errors)
    validate_report_finalized(run_report, errors)
    validate_execution_manifest(run_dir, errors)

    final_dir = run_dir / "fusion" / "final"
    if not final_dir.is_dir():
        errors.append("fusion/final must be a directory")
    elif not any(final_dir.iterdir()):
        errors.append("fusion/final is empty")
    elif document_type == "technical_solution":
        final_solution = final_dir / "final_solution.md"
        validate_technical_solution_contract(
            final_solution,
            errors,
            "fusion/final/final_solution.md",
        )
        validate_technical_final_solution_provenance_free(final_solution, errors)
        warnings.extend(
            collect_local_absolute_path_warnings(
                final_solution,
                "fusion/final/final_solution.md",
            )
        )
    elif document_type == "architecture_doc":
        readme = final_dir / "README.md"
        agents = final_dir / "AGENTS.md"
        agent_dir = final_dir / ".agent"
        index = agent_dir / "INDEX.md"
        catalogs_dir = agent_dir / "catalogs"
        docs_dir = agent_dir / "docs"
        if not non_empty_file(readme):
            errors.append("architecture_doc requires non-empty fusion/final/README.md")
        if not non_empty_file(agents):
            errors.append("architecture_doc requires non-empty fusion/final/AGENTS.md")
        if not non_empty_file(index):
            errors.append("architecture_doc requires non-empty fusion/final/.agent/INDEX.md")
        else:
            validate_agent_index(index, final_dir, errors)
        if not catalogs_dir.is_dir():
            errors.append("architecture_doc requires fusion/final/.agent/catalogs")
        else:
            catalogs = sorted(catalogs_dir.glob("*.catalog.md"))
            if len(catalogs) < 2:
                errors.append("architecture_doc requires at least two .agent/catalogs/*.catalog.md files")
        if not docs_dir.is_dir():
            errors.append("architecture_doc requires fusion/final/.agent/docs")
        else:
            docs = sorted(docs_dir.glob("*.md"))
            numbered_docs = [path for path in docs if path.name[:2].isdigit() and path.name[2] == "-"]
            if len(numbered_docs) < 2:
                errors.append("architecture_doc requires at least two numbered .agent/docs/NN-*.md files")
            for path in numbered_docs:
                if not contains_frontmatter(path):
                    errors.append(f"{path.relative_to(final_dir)} missing YAML frontmatter")
                else:
                    validate_doc_frontmatter_fields(path, final_dir, errors)
        validate_catalog_references(final_dir, errors)
        validate_markdown_references(final_dir, errors)
        validate_final_wiki_provenance_free(final_dir, errors)
    else:
        errors.append(f"unsupported document_type: {document_type}")

    if aggregated.get("judge_warnings"):
        report_text = run_report.read_text(encoding="utf-8") if run_report.exists() else ""
        if "judge_warnings" not in report_text and "Judge Warnings" not in report_text and "评分告警" not in report_text:
            errors.append("run_report.md must mention judge_warnings when warnings exist")

    if errors:
        print("invalid run:")
        for error in errors:
            print(f"- {error}")
        for warning in warnings:
            print(f"- warning: {warning}")
        return 1

    print("run valid")
    for warning in warnings:
        print(f"- warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
