"""轻量阶段契约：阶段顺序、阶段产物与结构校验。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from render_agent_summary import END_MARKER, START_MARKER, build_summary, render_markdown


STAGE_ORDER = {
    "architecture_doc": [
        "intent",
        "context_collection",
        "planning",
        "candidate_generation",
        "candidate_evaluation",
        "aggregation",
        "fusion",
        "final_validation",
        "report",
    ],
    "technical_solution": [
        "intent",
        "context_collection",
        "brainstorm",
        "candidate_generation",
        "candidate_evaluation",
        "aggregation",
        "fusion",
        "final_validation",
        "report",
    ],
}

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


def stage_order(document_type: str) -> list[str]:
    return STAGE_ORDER.get(document_type, [])


def next_stage(document_type: str, stage: str) -> str | None:
    order = stage_order(document_type)
    if stage not in order:
        return None
    idx = order.index(stage)
    return order[idx + 1] if idx + 1 < len(order) else None


def is_adjacent_transition(document_type: str, from_stage: str, to_stage: str) -> bool:
    return next_stage(document_type, from_stage) == to_stage


def read_json(path: Path, errors: list[str]) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"missing: {path}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid json: {path}: {exc}")
    return {}


def is_non_empty_file(path: Path) -> bool:
    return path.is_file() and bool(path.read_text(encoding="utf-8").strip())


def candidate_ids(count: int) -> list[str]:
    return [f"candidate_{idx}" for idx in range(1, count + 1)]


def validate_run_counts(candidate_count: int, judge_count: int, *, strict: bool = False) -> list[str]:
    errors: list[str] = []
    if strict:
        if (candidate_count, judge_count) not in {(3, 3), (2, 1)}:
            errors.append(
                "strict mode requires candidate_count/judge_count to be 3x3 or 2x1, "
                f"got {candidate_count}x{judge_count}"
            )
        return errors
    if candidate_count not in {2, 3}:
        errors.append(f"candidate_count must be 2 or 3, got {candidate_count}")
    if judge_count not in {1, 3}:
        errors.append(f"judge_count must be 1 or 3, got {judge_count}")
    return errors


TECHNICAL_SOLUTION_PRIMARY_SOURCE_TYPES = {
    "prd",
    "requirement",
    "user_input",
    "meeting_conclusion",
    "lark_doc",
    "lark_message",
}

TECHNICAL_SOLUTION_MIN_CHARS = 500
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


def validate_markdown_contract(
    path: Path,
    *,
    required_sections: list[str],
    required_markers: list[str] | None = None,
    label: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if not is_non_empty_file(path):
        errors.append(f"missing or empty: {label or path}")
        return errors

    text = path.read_text(encoding="utf-8")
    display = label or str(path)
    for section in required_sections:
        if section not in text:
            errors.append(f"{display} missing section: {section}")

    for marker in required_markers or []:
        if marker not in text:
            errors.append(f"{display} missing required marker: {marker}")

    return errors


def validate_flexible_markdown(path: Path, *, label: str, min_chars: int = 0) -> list[str]:
    """Validate only the markdown shell, not a fixed heading template."""
    errors: list[str] = []
    if not is_non_empty_file(path):
        errors.append(f"missing or empty: {label}")
        return errors

    text = path.read_text(encoding="utf-8").strip()
    if min_chars and len(text) < min_chars:
        errors.append(f"{label} too short for a self-contained technical document")
    if not re.search(r"(?m)^#{1,6}\s+\S", text):
        errors.append(f"{label} must contain at least one markdown heading")
    return errors


def validate_context_manifest(run_dir: Path, document_type: str) -> list[str]:
    """Lightly validate that collected context is usable by later stages."""
    errors: list[str] = []
    manifest = read_json(run_dir / "context" / "context_manifest.json", errors)
    if not manifest:
        return errors

    manifest_document_type = manifest.get("document_type")
    if manifest_document_type and manifest_document_type != document_type:
        errors.append(f"context document_type mismatch: {manifest_document_type} != {document_type}")

    if manifest.get("minimum_context_ready") is not True:
        errors.append("context_manifest.json minimum_context_ready must be true")

    sources = manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("context_manifest.json sources must be a non-empty list")
    else:
        for idx, source in enumerate(sources, start=1):
            if not isinstance(source, dict):
                errors.append(f"context source #{idx} must be an object")
                continue
            for field in ["type", "title", "description"]:
                value = source.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"context source #{idx} missing non-empty field: {field}")

    missing_context = manifest.get("missing_context", [])
    if not isinstance(missing_context, list):
        errors.append("context_manifest.json missing_context must be a list")
    else:
        for idx, item in enumerate(missing_context, start=1):
            if not isinstance(item, dict):
                continue
            if item.get("blocking") is True or item.get("severity") == "blocking":
                errors.append(f"context missing_context #{idx} is blocking")

    conflicts = manifest.get("conflicts", [])
    if not isinstance(conflicts, list):
        errors.append("context_manifest.json conflicts must be a list")
    else:
        for idx, conflict in enumerate(conflicts, start=1):
            if not isinstance(conflict, dict):
                errors.append(f"context conflict #{idx} must be an object")
                continue
            if conflict.get("needs_user_confirmation") is True:
                errors.append(f"context conflict #{idx} still needs user confirmation")

    return errors


def _is_primary_requirement_source(source: dict[str, Any]) -> bool:
    role = str(source.get("role") or "").strip()
    source_type = str(source.get("type") or "").strip()
    if "primary_requirement" in role:
        return True
    return source_type in TECHNICAL_SOLUTION_PRIMARY_SOURCE_TYPES and role not in {"code_reference", "background"}


def validate_technical_context_manifest(run_dir: Path) -> list[str]:
    errors: list[str] = []
    manifest = read_json(run_dir / "context" / "context_manifest.json", errors)
    if not manifest:
        return errors

    sources = manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        return errors

    if not any(isinstance(source, dict) and _is_primary_requirement_source(source) for source in sources):
        errors.append("context_manifest.json must include at least one primary requirement source for technical_solution")

    return errors


def validate_technical_brainstorm_contract(run_dir: Path) -> list[str]:
    errors = validate_flexible_markdown(run_dir / "brainstorm.md", label="brainstorm.md")
    manifest = read_json(run_dir / "execution_manifest.json", errors)
    brainstorm_text = ""
    brainstorm_path = run_dir / "brainstorm.md"
    if brainstorm_path.is_file():
        brainstorm_text = brainstorm_path.read_text(encoding="utf-8")
    if manifest and int(manifest.get("schema_version", 1) or 1) >= 2:
        brainstorm = manifest.get("brainstorm")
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
            if sidecar_path.is_file():
                sidecar = read_json(sidecar_path, errors)
                if sidecar:
                    for field in ["confirmation_required", "asked_user", "questions", "user_response_summary"]:
                        if sidecar.get(field) != brainstorm.get(field):
                            errors.append(
                                f"brainstorm sidecar mismatch: {field} differs from execution_manifest.json"
                            )
            elif asked_user is True:
                errors.append("missing brainstorm sidecar for user confirmation sync")
    return errors


def validate_technical_solution_contract(path: Path, label: str) -> list[str]:
    return validate_flexible_markdown(
        path,
        label=label,
        min_chars=TECHNICAL_SOLUTION_MIN_CHARS,
    )


def validate_technical_final_solution_provenance_free(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return errors
    text = path.read_text(encoding="utf-8")
    for pattern in TECHNICAL_FINAL_PROVENANCE_PATTERNS:
        match = pattern.search(text)
        if match:
            errors.append(
                f"fusion/final/final_solution.md contains generation provenance term: {match.group(0)}"
            )
    return errors


def validate_fusion_notes_contract(run_dir: Path) -> list[str]:
    return validate_markdown_contract(
        run_dir / "fusion" / "fusion_notes.md",
        required_sections=FUSION_NOTES_REQUIRED_SECTIONS,
        label="fusion/fusion_notes.md",
    )


def validate_run_report_contract(run_dir: Path) -> list[str]:
    return validate_markdown_contract(
        run_dir / "run_report.md",
        required_sections=RUN_REPORT_REQUIRED_SECTIONS,
        label="run_report.md",
    )


def validate_report_finalized(run_dir: Path) -> list[str]:
    errors: list[str] = []
    if _agent_plan_schema_version(run_dir) < 2:
        return errors
    report = run_dir / "run_report.md"
    if not is_non_empty_file(report):
        errors.append("missing or empty: run_report.md")
        return errors
    text = report.read_text(encoding="utf-8")
    if AGENT_EXECUTION_SUMMARY_SECTION not in text:
        errors.append(f"run_report.md missing section: {AGENT_EXECUTION_SUMMARY_SECTION}")
        return errors
    summary = build_summary(run_dir)
    expected_block = render_markdown(summary).strip()
    if START_MARKER not in text or END_MARKER not in text:
        errors.append("run_report.md missing generated Agent execution summary marker block")
        return errors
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
    for marker in REPORT_PLACEHOLDER_MARKERS:
        if marker in text:
            errors.append(f"run_report.md contains unresolved placeholder: {marker}")
    return errors


def validate_stage_record(
    run_dir: Path,
    stage_name: str,
    *,
    expected_agent: str | None = None,
    require_validation_command: bool = False,
    required_execution_mode: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if _execution_schema_version(run_dir) < 3:
        return errors

    manifest = read_json(run_dir / "execution_manifest.json", errors)
    if not manifest:
        return errors
    stage_records = manifest.get("stage_records")
    if not isinstance(stage_records, dict):
        errors.append("execution_manifest.json missing object: stage_records")
        return errors
    record = stage_records.get(stage_name)
    if not isinstance(record, dict):
        errors.append(f"execution_manifest.json missing stage_records.{stage_name}")
        return errors

    if record.get("stage") != stage_name:
        errors.append(f"execution_manifest.json stage_records.{stage_name}.stage must be {stage_name}")
    expected_output = {
        "planning": "planning.md",
        "brainstorm": "brainstorm.md",
        "fusion": "fusion/final/",
        "final_validation": "final_validation.md",
        "report": "run_report.md",
    }.get(stage_name)
    output = str(record.get("output") or "").strip()
    if expected_output and output.rstrip("/") != expected_output.rstrip("/"):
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
    if execution_mode == "main_session_fallback" and not str(record.get("fallback_reason") or "").strip():
        errors.append(f"execution_manifest.json stage_records.{stage_name}.fallback_reason missing")

    agent = str(record.get("agent") or "").strip()
    if expected_agent and execution_mode in {"subagent", "orchestrator"} and expected_agent not in agent:
        errors.append(
            f"execution_manifest.json stage_records.{stage_name}.agent must include {expected_agent}"
        )

    self_check = record.get("self_check")
    if require_validation_command:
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

    return errors


def _planned_stage(agent_plan: dict[str, Any], stage: str) -> dict[str, Any] | None:
    stages = agent_plan.get("stages", [])
    if not isinstance(stages, list):
        return None
    for item in stages:
        if isinstance(item, dict) and item.get("stage") == stage:
            return item
    return None


def _has_fallback_for_planned_sidecar(manifest: dict[str, Any], rel: str) -> bool:
    rel = rel.replace("\\", "/")
    if rel.startswith("execution_records/candidates/") and rel.endswith(".json"):
        candidate_id = Path(rel).stem
        runs = manifest.get("candidate_generation", {}).get("runs", [])
        if isinstance(runs, list):
            for run in runs:
                if (
                    isinstance(run, dict)
                    and run.get("candidate_id") == candidate_id
                    and run.get("execution_mode") == "main_session_fallback"
                    and str(run.get("fallback_reason") or "").strip()
                ):
                    return True
    if rel.startswith("execution_records/judges/") and rel.endswith(".json"):
        stem = Path(rel).stem
        if "_judge_" in stem:
            candidate_id, judge_suffix = stem.split("_judge_", 1)
            judge_id = f"judge_{judge_suffix}"
            runs = manifest.get("candidate_evaluation", {}).get("runs", [])
            if isinstance(runs, list):
                for run in runs:
                    if (
                        isinstance(run, dict)
                        and run.get("candidate_id") == candidate_id
                        and run.get("judge_id") == judge_id
                        and run.get("execution_mode") == "main_session_fallback"
                        and str(run.get("fallback_reason") or "").strip()
                    ):
                        return True
    if rel.startswith("execution_records/stages/") and rel.endswith(".json"):
        stage_name = Path(rel).stem
        record = manifest.get("stage_records", {}).get(stage_name)
        return (
            isinstance(record, dict)
            and record.get("execution_mode") == "main_session_fallback"
            and str(record.get("fallback_reason") or "").strip()
        )
    return False


def validate_agent_plan_stage(run_dir: Path, stage: str) -> list[str]:
    errors: list[str] = []
    if _agent_plan_schema_version(run_dir) < 2:
        return errors
    plan_path = run_dir / "agent_plan.json"
    if not plan_path.exists():
        errors.append("missing: agent_plan.json")
        return errors
    agent_plan = read_json(plan_path, errors)
    if not agent_plan:
        return errors
    planned = _planned_stage(agent_plan, stage)
    if not planned:
        errors.append(f"agent_plan.json missing stage: {stage}")
        return errors
    document_type = str(agent_plan.get("document_type") or "").strip()
    strict_subagent_stage = document_type == "technical_solution" and stage in {"fusion", "final_validation"}
    sidecars = planned.get("required_sidecars", [])
    if not isinstance(sidecars, list):
        errors.append(f"agent_plan.json {stage}.required_sidecars must be a list")
        return errors
    manifest = read_json(run_dir / "execution_manifest.json", errors)
    for rel in sidecars:
        rel_text = str(rel).strip()
        if not rel_text:
            continue
        if (run_dir / rel_text).is_file():
            continue
        if (
            planned.get("fallback_allowed") is True
            and not strict_subagent_stage
            and _has_fallback_for_planned_sidecar(manifest, rel_text)
        ):
            continue
        errors.append(f"agent_plan missing required sidecar for {stage}: {rel_text}")
    return errors


def validate_agent_plan_before_stage(run_dir: Path, document_type: str, stage: str) -> list[str]:
    """Validate planned sidecars for all stages that must finish before `stage`.

    `validate_ready_for_stage` is used both when a stage starts and when the
    previous stage is trying to advance into it. The current stage's own
    sidecars are therefore checked by the next transition, not at stage entry.
    """
    errors: list[str] = []
    if _agent_plan_schema_version(run_dir) < 2:
        return errors

    order = stage_order(document_type)
    if stage not in order:
        return errors

    for completed_stage in order[: order.index(stage)]:
        errors.extend(validate_agent_plan_stage(run_dir, completed_stage))
    return errors


def validate_judge_json_contract(path: Path, document_type: str) -> list[str]:
    """Validate the minimal Judge JSON shape before score aggregation."""
    errors: list[str] = []
    data = read_json(path, errors)
    if not data:
        return errors

    rel = path.name
    metadata = data.get("metadata")
    if not isinstance(metadata, dict):
        errors.append(f"{rel}: metadata missing or invalid")
        metadata = {}

    for field in ["run_id", "document_type", "candidate_id", "judge_id", "judge_model"]:
        value = metadata.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{rel}: metadata.{field} missing")

    if metadata.get("document_type") and metadata.get("document_type") != document_type:
        errors.append(f"{rel}: document_type {metadata.get('document_type')} != {document_type}")

    rubric_scores = data.get("rubric_scores")
    if not isinstance(rubric_scores, list) or not rubric_scores:
        errors.append(f"{rel}: rubric_scores must be a non-empty list")
        return errors

    for idx, item in enumerate(rubric_scores, start=1):
        if not isinstance(item, dict):
            errors.append(f"{rel}: rubric_scores #{idx} must be an object")
            continue
        for field in ["path", "module", "criteria", "template_anchor", "score", "weight", "reasoning"]:
            if field not in item:
                errors.append(f"{rel}: rubric_scores #{idx} missing field: {field}")
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{rel}: rubric_scores #{idx}.evidence must be a non-empty list")

    return errors


def _execution_manifest_for_stage(run_dir: Path, stage: str, errors: list[str]) -> dict[str, Any]:
    path = run_dir / "execution_manifest.json"
    if not path.exists():
        errors.append("missing: execution_manifest.json")
        return {}
    manifest = read_json(path, errors)
    stage_manifest = manifest.get(stage)
    if not isinstance(stage_manifest, dict):
        errors.append(f"execution_manifest.json missing object: {stage}")
        return {}
    return stage_manifest


def _execution_schema_version(run_dir: Path) -> int:
    try:
        manifest = json.loads((run_dir / "execution_manifest.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return 1
    try:
        return int(manifest.get("schema_version", 1) or 1)
    except (TypeError, ValueError):
        return 1


def _agent_plan_schema_version(run_dir: Path) -> int:
    try:
        plan = json.loads((run_dir / "agent_plan.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return 1
    try:
        return int(plan.get("schema_version", 1) or 1)
    except (TypeError, ValueError):
        return 1


def expected_candidate_output(document_type: str, candidate_id: str) -> str:
    if document_type == "technical_solution":
        return f"candidates/{candidate_id}/solution.md"
    return f"candidates/{candidate_id}/"


def validate_candidate_execution_manifest(
    run_dir: Path,
    candidate_count: int,
    document_type: str,
) -> list[str]:
    errors: list[str] = []
    stage_manifest = _execution_manifest_for_stage(run_dir, "candidate_generation", errors)
    if not stage_manifest:
        return errors

    runs = stage_manifest.get("runs")
    if not isinstance(runs, list):
        errors.append("execution_manifest.json candidate_generation.runs must be a list")
        return errors

    by_candidate = {
        run.get("candidate_id"): run for run in runs if isinstance(run, dict)
    }
    for candidate_id in candidate_ids(candidate_count):
        run = by_candidate.get(candidate_id)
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
        if _execution_schema_version(run_dir) >= 2:
            output = str(run.get("output") or "").strip()
            expected_output = expected_candidate_output(document_type, candidate_id)
            if output.rstrip("/") != expected_output.rstrip("/"):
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

    return errors


def validate_judge_execution_manifest(run_dir: Path, candidate_count: int, judge_count: int) -> list[str]:
    errors: list[str] = []
    stage_manifest = _execution_manifest_for_stage(run_dir, "candidate_evaluation", errors)
    if not stage_manifest:
        return errors

    runs = stage_manifest.get("runs")
    if not isinstance(runs, list):
        errors.append("execution_manifest.json candidate_evaluation.runs must be a list")
        return errors

    by_key = {
        (run.get("candidate_id"), run.get("judge_id")): run
        for run in runs
        if isinstance(run, dict)
    }
    for candidate_id in candidate_ids(candidate_count):
        for judge_idx in range(1, judge_count + 1):
            judge_id = f"judge_{judge_idx}"
            run = by_key.get((candidate_id, judge_id))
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
            isolation = run.get("isolation_confirmed")
            if execution_mode == "subagent" and isolation is not True:
                errors.append(f"execution_manifest.json {label} isolation_confirmed must be true")
            if _execution_schema_version(run_dir) >= 2:
                output = str(run.get("output") or "").strip()
                expected_output = f"evaluations/{candidate_id}_{judge_id}.json"
                if output != expected_output:
                    errors.append(f"execution_manifest.json {label} output must be {expected_output}")
                self_check = run.get("self_check")
                if not isinstance(self_check, dict):
                    errors.append(f"execution_manifest.json {label} self_check must be an object")
                else:
                    if self_check.get("schema_validated") is not True:
                        errors.append(f"execution_manifest.json {label} self_check.schema_validated must be true")
                    validation_command = str(self_check.get("validation_command") or "").strip()
                    if "validate_judge_outputs.py" not in validation_command:
                        errors.append(f"execution_manifest.json {label} self_check.validation_command missing")

    return errors


def validate_evaluation_layout(run_dir: Path, candidate_count: int, judge_count: int) -> list[str]:
    errors: list[str] = []
    eval_dir = run_dir / "evaluations"
    for candidate_id in candidate_ids(candidate_count):
        nested_dir = eval_dir / candidate_id
        if nested_dir.exists():
            errors.append(f"unexpected nested judge directory: evaluations/{candidate_id}")
        for judge_idx in range(1, judge_count + 1):
            expected = eval_dir / f"{candidate_id}_judge_{judge_idx}.json"
            typo = eval_dir / f"{candidate_id}__judge_{judge_idx}.json"
            if not expected.is_file():
                errors.append(f"missing judge json: evaluations/{candidate_id}_judge_{judge_idx}.json")
            if typo.exists():
                errors.append(f"unexpected duplicate judge json: evaluations/{candidate_id}__judge_{judge_idx}.json")
    return errors


def validate_fallback_events_reported(run_dir: Path, errors: list[str]) -> None:
    manifest = read_json(run_dir / "execution_manifest.json", errors)
    if not manifest:
        return
    fallback_events = manifest.get("fallback_events", [])
    if not isinstance(fallback_events, list):
        errors.append("execution_manifest.json fallback_events must be a list")
        return
    validate_fallback_events_complete(manifest, fallback_events, errors)
    has_fallback = bool(fallback_events)
    for stage in ["candidate_generation", "candidate_evaluation"]:
        stage_manifest = manifest.get(stage, {})
        if isinstance(stage_manifest, dict):
            runs = stage_manifest.get("runs", [])
            if isinstance(runs, list):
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

    if not has_fallback:
        return

    report = run_dir / "run_report.md"
    if not is_non_empty_file(report):
        errors.append("run_report.md must mention fallback execution when execution_manifest has fallback events")
        return
    text = report.read_text(encoding="utf-8")
    if not any(term in text for term in ["兜底", "fallback", "主会话", "main session", "隔离性"]):
        errors.append("run_report.md must mention fallback execution and isolation impact")


def fallback_event_key(
    stage: Any,
    agent: Any,
    candidate_id: Any,
    judge_id: Any,
    fallback_reason: Any,
) -> tuple[str, str, str, str, str]:
    return tuple(
        str(value or "").strip()
        for value in [stage, agent, candidate_id, judge_id, fallback_reason]
    )


def validate_fallback_events_complete(
    manifest: dict[str, Any],
    fallback_events: list[Any],
    errors: list[str],
) -> None:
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


def has_frontmatter(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    return text.startswith("---\n") and "\n---" in text[4:]


def frontmatter_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else ""


def validate_agent_index(index: Path, final_dir: Path, errors: list[str]) -> None:
    if not is_non_empty_file(index):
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


def validate_architecture_planning_contract(run_dir: Path) -> list[str]:
    """Prevent planning.md from overriding the architecture package template."""
    errors: list[str] = []
    planning = run_dir / "planning.md"
    if not is_non_empty_file(planning):
        errors.append("missing or empty: planning.md")
        return errors

    text = planning.read_text(encoding="utf-8")
    old_flat_files = [
        "00_index.md",
        "01_overview.md",
        "02_request_lifecycle.md",
        "03_routing.md",
        "04_auth_permission.md",
        "05_data_agent_sse.md",
        "06_data_access.md",
        "07_external_dependencies.md",
        "08_config_bootstrap.md",
    ]

    if "fusion/final/" in text and ".agent/" not in text:
        errors.append("planning.md must not define a legacy flat fusion/final tree without .agent/")
    old_matches = [name for name in old_flat_files if name in text]
    if old_matches:
        errors.append(
            "planning.md contains legacy flat architecture package files; "
            f"use Agent Knowledge Wiki slots instead: {old_matches}"
        )

    return errors


def validate_architecture_final_package(final_dir: Path, errors: list[str]) -> None:
    readme = final_dir / "README.md"
    agents = final_dir / "AGENTS.md"
    agent_dir = final_dir / ".agent"
    index = agent_dir / "INDEX.md"
    catalogs_dir = agent_dir / "catalogs"
    docs_dir = agent_dir / "docs"

    if not is_non_empty_file(readme):
        errors.append("architecture_doc requires non-empty fusion/final/README.md")
    if not is_non_empty_file(agents):
        errors.append("architecture_doc requires non-empty fusion/final/AGENTS.md")
    if not is_non_empty_file(index):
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
        numbered_docs = [
            path for path in sorted(docs_dir.glob("*.md")) if path.name[:2].isdigit() and path.name[2] == "-"
        ]
        if len(numbered_docs) < 2:
            errors.append("architecture_doc requires at least two numbered .agent/docs/NN-*.md files")
        for path in numbered_docs:
            if not has_frontmatter(path):
                errors.append(f"{path.relative_to(final_dir)} missing YAML frontmatter")
            else:
                validate_doc_frontmatter_fields(path, final_dir, errors)

    validate_catalog_references(final_dir, errors)
    validate_markdown_references(final_dir, errors)
    validate_final_wiki_provenance_free(final_dir, errors)


def validate_ready_for_stage(run_dir: Path, document_type: str, stage: str, state: dict[str, Any]) -> list[str]:
    """Validate artifacts needed before executing `stage`."""
    errors: list[str] = []
    candidate_count = int(state.get("candidate_count", 3))
    judge_count = int(state.get("judge_count", 3))
    errors.extend(
        validate_run_counts(
            candidate_count,
            judge_count,
            strict=_agent_plan_schema_version(run_dir) >= 2,
        )
    )

    if stage not in stage_order(document_type):
        return [f"unsupported stage/document_type: {stage}/{document_type}"]

    errors.extend(validate_agent_plan_before_stage(run_dir, document_type, stage))

    if stage == "intent":
        return errors

    for required in ["intent.json", "run_state.json", "context/context_manifest.json"]:
        if not (run_dir / required).exists():
            errors.append(f"missing: {required}")

    if stage != "context_collection":
        errors.extend(validate_context_manifest(run_dir, document_type))
        if document_type == "technical_solution":
            errors.extend(validate_technical_context_manifest(run_dir))

    if stage in {"candidate_generation", "candidate_evaluation", "aggregation", "fusion", "final_validation", "report"}:
        if document_type == "architecture_doc" and not is_non_empty_file(run_dir / "planning.md"):
            errors.append("missing or empty: planning.md")
        if document_type == "technical_solution" and not is_non_empty_file(run_dir / "brainstorm.md"):
            errors.append("missing or empty: brainstorm.md")
        if document_type == "technical_solution":
            errors.extend(validate_technical_brainstorm_contract(run_dir))

    if document_type == "architecture_doc" and stage in {
        "candidate_generation",
        "candidate_evaluation",
        "aggregation",
        "fusion",
        "final_validation",
        "report",
    }:
        errors.extend(validate_architecture_planning_contract(run_dir))

    if stage in {"candidate_evaluation", "aggregation", "fusion", "final_validation", "report"}:
        for candidate_id in candidate_ids(candidate_count):
            candidate_dir = run_dir / "candidates" / candidate_id
            if not candidate_dir.is_dir():
                errors.append(f"missing candidate dir: candidates/{candidate_id}")
                continue
            if document_type == "technical_solution":
                errors.extend(
                    validate_technical_solution_contract(
                        candidate_dir / "solution.md",
                        f"candidates/{candidate_id}/solution.md",
                    )
                )
            elif not any(candidate_dir.glob("*.md")):
                errors.append(f"candidate has no markdown files: candidates/{candidate_id}")
        errors.extend(validate_candidate_execution_manifest(run_dir, candidate_count, document_type))

    if stage in {"aggregation", "fusion", "final_validation", "report"}:
        eval_dir = run_dir / "evaluations"
        if _execution_schema_version(run_dir) >= 2:
            errors.extend(validate_evaluation_layout(run_dir, candidate_count, judge_count))
        for candidate_id in candidate_ids(candidate_count):
            files = sorted(eval_dir.glob(f"{candidate_id}_judge_*.json"))
            if len(files) < judge_count:
                errors.append(
                    f"judge json count for {candidate_id}: {len(files)} < expected {judge_count}"
                )
            for path in files:
                errors.extend(validate_judge_json_contract(path, document_type))
        errors.extend(validate_judge_execution_manifest(run_dir, candidate_count, judge_count))

    if stage in {"fusion", "final_validation", "report"}:
        aggregated = read_json(run_dir / "evaluations" / "aggregated_results.json", errors)
        if not aggregated.get("winner"):
            errors.append("aggregated_results.json missing winner")
        if aggregated.get("document_type") and aggregated.get("document_type") != document_type:
            errors.append(
                f"aggregated document_type mismatch: {aggregated.get('document_type')} != {document_type}"
            )

    if stage in {"final_validation", "report"}:
        errors.extend(
            validate_stage_record(
                run_dir,
                "fusion",
                expected_agent="fuse-engineering-doc",
                require_validation_command=True,
                required_execution_mode="subagent" if document_type == "technical_solution" else None,
            )
        )
        errors.extend(validate_fusion_notes_contract(run_dir))
        final_dir = run_dir / "fusion" / "final"
        if not final_dir.is_dir() or not any(final_dir.iterdir()):
            errors.append("missing or empty: fusion/final")
        elif document_type == "technical_solution":
            errors.extend(
                validate_technical_solution_contract(
                    final_dir / "final_solution.md",
                    "fusion/final/final_solution.md",
                )
            )
            errors.extend(validate_technical_final_solution_provenance_free(final_dir / "final_solution.md"))
        elif document_type == "architecture_doc":
            validate_architecture_final_package(final_dir, errors)

    if stage in {"final_validation", "report"}:
        errors.extend(validate_run_report_contract(run_dir))
        validate_fallback_events_reported(run_dir, errors)
    if stage == "report":
        errors.extend(
            validate_stage_record(
                run_dir,
                "final_validation",
                expected_agent="engineering-doc-finalizer",
                require_validation_command=True,
                required_execution_mode="subagent" if document_type == "technical_solution" else None,
            )
        )
        if not is_non_empty_file(run_dir / "final_validation.md"):
            errors.append("missing or empty: final_validation.md")
        errors.extend(validate_report_finalized(run_dir))

    return errors


def collect_stage_artifacts(run_dir: Path, document_type: str, stage: str) -> list[str]:
    artifacts: list[str] = []

    def add(path: Path) -> None:
        if path.exists():
            artifacts.append(str(path.relative_to(run_dir)))

    if stage == "intent":
        add(run_dir / "intent.json")
        add(run_dir / "run_state.json")
    elif stage == "context_collection":
        context_dir = run_dir / "context"
        if context_dir.is_dir():
            for path in sorted(context_dir.iterdir()):
                add(path)
        add(run_dir / "execution_manifest.json")
    elif stage == "planning":
        add(run_dir / "planning.md")
    elif stage == "brainstorm":
        add(run_dir / "brainstorm.md")
    elif stage == "candidate_generation":
        for path in sorted((run_dir / "candidates").glob("candidate_*")):
            add(path)
    elif stage == "candidate_evaluation":
        for path in sorted((run_dir / "evaluations").glob("candidate_*_judge_*.json")):
            add(path)
    elif stage == "aggregation":
        add(run_dir / "evaluations" / "aggregated_results.json")
        add(run_dir / "evaluations" / "aggregated_results.md")
    elif stage == "fusion":
        add(run_dir / "fusion" / "fusion_notes.md")
        add(run_dir / "fusion" / "final")
    elif stage == "final_validation":
        add(run_dir / "final_validation.md")
    elif stage == "report":
        add(run_dir / "run_report.md")

    return artifacts
