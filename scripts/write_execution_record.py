#!/usr/bin/env python3
"""Write sidecar execution records for engineering-doc-generator runs.

Subagents should write their own sidecar record instead of editing
execution_manifest.json directly. The main orchestrator later runs
merge_execution_records.py to update the canonical manifest.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = SCRIPT_DIR.parent
SKILLS_DIR = PACKAGE_DIR / "skills"


def parse_bool(value: str | None, *, default: bool = False) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y"}:
        return True
    if normalized in {"0", "false", "no", "n"}:
        return False
    raise argparse.ArgumentTypeError(f"invalid boolean: {value}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="写入工程文档生成 sidecar 执行记录")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--kind", choices=["candidate", "judge", "stage", "fallback"], required=True)
    parser.add_argument("--candidate-id")
    parser.add_argument("--judge-id")
    parser.add_argument("--stage-name", choices=["planning", "brainstorm", "fusion", "final_validation", "report"])
    parser.add_argument("--execution-mode", choices=["subagent", "main_session_fallback", "orchestrator"], default="subagent")
    parser.add_argument("--agent")
    parser.add_argument("--output")
    parser.add_argument("--fallback-reason")
    parser.add_argument("--validation-command")
    parser.add_argument("--auto-validate", action="store_true", help="推导并运行对应校验命令；失败时不写 sidecar")
    parser.add_argument("--notes", default="")
    parser.add_argument("--schema-validated", choices=["true", "false"], default="true")
    parser.add_argument("--contract-validated", choices=["true", "false"], default="true")
    parser.add_argument("--isolation-confirmed", choices=["true", "false"], default="true")
    parser.add_argument("--confirmation-required", choices=["true", "false"])
    parser.add_argument("--asked-user", choices=["true", "false"])
    parser.add_argument("--questions-json", default="[]")
    parser.add_argument("--user-response-summary", default="")
    parser.add_argument("--rationale", default="")
    parser.add_argument("--event-type")
    parser.add_argument("--message")
    return parser.parse_args()


def read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def document_type(run_dir: Path) -> str:
    intent = read_json(run_dir / "intent.json")
    state = read_json(run_dir / "run_state.json")
    return str(intent.get("document_type") or state.get("document_type") or "")


def shell_join(command: list[str]) -> str:
    return " ".join(shlex.quote(part) for part in command)


def auto_validation_command(run_dir: Path, args: argparse.Namespace) -> list[str]:
    doc_type = document_type(run_dir)
    if args.kind == "candidate":
        if not args.candidate_id:
            raise SystemExit("--candidate-id is required for candidate auto validation")
        if doc_type == "technical_solution":
            return [
                sys.executable,
                str(SKILLS_DIR / "generate-technical-solution" / "scripts" / "validate_candidate_output.py"),
                "--solution",
                str(run_dir / "candidates" / args.candidate_id / "solution.md"),
            ]
        if doc_type == "architecture_doc":
            return [
                sys.executable,
                str(SKILLS_DIR / "describe-architecture-package" / "scripts" / "validate_candidate_package.py"),
                "--candidate-dir",
                str(run_dir / "candidates" / args.candidate_id),
            ]
        raise SystemExit(f"unsupported document_type for candidate auto validation: {doc_type}")

    if args.kind == "judge":
        if not args.candidate_id or not args.judge_id:
            raise SystemExit("--candidate-id and --judge-id are required for judge auto validation")
        return [
            sys.executable,
            str(SKILLS_DIR / "evaluate-engineering-doc" / "scripts" / "validate_judge_outputs.py"),
            "--run-dir",
            str(run_dir),
            "--file",
            str(run_dir / canonical_judge_output(args.candidate_id, args.judge_id)),
        ]

    if args.kind == "stage" and args.stage_name in {"fusion", "final_validation"}:
        return [
            sys.executable,
            str(SKILLS_DIR / "fuse-engineering-doc" / "scripts" / "validate_engineering_doc_run.py"),
            "--run-dir",
            str(run_dir),
        ]

    raise SystemExit(f"--auto-validate is not supported for kind/stage: {args.kind}/{args.stage_name or ''}")


def apply_auto_validation(run_dir: Path, args: argparse.Namespace) -> None:
    if not args.auto_validate:
        return
    command = auto_validation_command(run_dir, args)
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    output = (completed.stdout + completed.stderr).strip()
    if completed.returncode != 0:
        print("auto validation failed; sidecar was not written", file=sys.stderr)
        if output:
            print(output, file=sys.stderr)
        raise SystemExit(completed.returncode)
    if output:
        print(output)
    args.validation_command = shell_join(command)


def canonical_candidate_output(run_dir: Path, candidate_id: str) -> str:
    if document_type(run_dir) == "technical_solution":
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


def normalize_output(run_dir: Path, output: str | None) -> str:
    if not output:
        return ""
    raw = output.strip()
    if not raw:
        return ""
    path = Path(raw)
    if path.is_absolute():
        try:
            raw = str(path.resolve().relative_to(run_dir.resolve()))
        except ValueError:
            raw = path.name
    return raw.replace("\\", "/").lstrip("./")


def canonicalize_output(run_dir: Path, requested: str | None, canonical: str, label: str) -> str:
    normalized = normalize_output(run_dir, requested)
    if normalized and normalized.rstrip("/") != canonical.rstrip("/"):
        print(
            f"warning: ignored non-canonical {label} output {normalized!r}; using {canonical!r}",
            file=sys.stderr,
        )
    return canonical


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def sidecar_root(run_dir: Path) -> Path:
    root = run_dir / "execution_records"
    for rel in ["candidates", "judges", "stages"]:
        (root / rel).mkdir(parents=True, exist_ok=True)
    (root / "fallback_events.jsonl").touch(exist_ok=True)
    return root


def self_check(args: argparse.Namespace) -> dict[str, Any]:
    validation_command = args.validation_command or ""
    if args.kind in {"candidate", "judge"} and not validation_command.strip():
        raise SystemExit("--validation-command is required for candidate and judge records")
    data: dict[str, Any] = {
        "schema_validated": parse_bool(args.schema_validated),
        "validation_command": validation_command,
        "notes": args.notes or "",
    }
    if args.kind == "candidate":
        data["contract_validated"] = parse_bool(args.contract_validated)
    return data


def candidate_record(run_dir: Path, args: argparse.Namespace) -> tuple[Path, dict[str, Any]]:
    if not args.candidate_id:
        raise SystemExit("--candidate-id is required for candidate records")
    if args.execution_mode == "orchestrator":
        raise SystemExit("candidate records must use subagent or main_session_fallback")
    output = canonicalize_output(
        run_dir,
        args.output,
        canonical_candidate_output(run_dir, args.candidate_id),
        args.candidate_id,
    )
    record: dict[str, Any] = {
        "candidate_id": args.candidate_id,
        "execution_mode": args.execution_mode,
        "output": output,
        "self_check": self_check(args),
        "recorded_at": datetime.now().astimezone().isoformat(),
    }
    if args.agent:
        record["agent"] = args.agent
    if args.execution_mode == "subagent":
        record["isolation_confirmed"] = parse_bool(args.isolation_confirmed, default=True)
    if args.execution_mode == "main_session_fallback":
        if not args.fallback_reason:
            raise SystemExit("--fallback-reason is required for main_session_fallback")
        record["fallback_reason"] = args.fallback_reason
        record["isolation_confirmed"] = False
    return run_dir / "execution_records" / "candidates" / f"{args.candidate_id}.json", record


def judge_record(run_dir: Path, args: argparse.Namespace) -> tuple[Path, dict[str, Any]]:
    if not args.candidate_id or not args.judge_id:
        raise SystemExit("--candidate-id and --judge-id are required for judge records")
    if args.execution_mode == "orchestrator":
        raise SystemExit("judge records must use subagent or main_session_fallback")
    label = f"{args.candidate_id}/{args.judge_id}"
    output = canonicalize_output(
        run_dir,
        args.output,
        canonical_judge_output(args.candidate_id, args.judge_id),
        label,
    )
    record: dict[str, Any] = {
        "candidate_id": args.candidate_id,
        "judge_id": args.judge_id,
        "execution_mode": args.execution_mode,
        "isolation_confirmed": parse_bool(args.isolation_confirmed, default=True),
        "output": output,
        "self_check": self_check(args),
        "recorded_at": datetime.now().astimezone().isoformat(),
    }
    if args.agent:
        record["agent"] = args.agent
    if args.execution_mode == "main_session_fallback":
        if not args.fallback_reason:
            raise SystemExit("--fallback-reason is required for main_session_fallback")
        record["fallback_reason"] = args.fallback_reason
        record["isolation_confirmed"] = False
    return (
        run_dir / "execution_records" / "judges" / f"{args.candidate_id}_{args.judge_id}.json",
        record,
    )


def stage_record(run_dir: Path, args: argparse.Namespace) -> tuple[Path, dict[str, Any]]:
    if not args.stage_name:
        raise SystemExit("--stage-name is required for stage records")
    canonical = canonical_stage_output(args.stage_name)
    output = canonicalize_output(run_dir, args.output, canonical, args.stage_name)
    record: dict[str, Any] = {
        "stage": args.stage_name,
        "execution_mode": args.execution_mode,
        "output": output,
        "notes": args.notes or "",
        "recorded_at": datetime.now().astimezone().isoformat(),
    }
    if args.agent:
        record["agent"] = args.agent
    if args.validation_command:
        record["self_check"] = {
            "schema_validated": parse_bool(args.schema_validated),
            "validation_command": args.validation_command,
            "notes": args.notes or "",
        }
    if args.execution_mode == "main_session_fallback":
        if not args.fallback_reason:
            raise SystemExit("--fallback-reason is required for main_session_fallback")
        record["fallback_reason"] = args.fallback_reason
    if args.stage_name == "brainstorm":
        try:
            questions = json.loads(args.questions_json)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"--questions-json invalid: {exc}") from exc
        if not isinstance(questions, list):
            raise SystemExit("--questions-json must decode to a list")
        record.update(
            {
                "confirmation_required": parse_bool(args.confirmation_required, default=False),
                "asked_user": parse_bool(args.asked_user, default=False),
                "questions": questions,
                "user_response_summary": args.user_response_summary,
                "rationale": args.rationale,
            }
        )
        if record["confirmation_required"] is True:
            if record["asked_user"] is not True:
                raise SystemExit("--asked-user true is required when --confirmation-required true")
            if not questions:
                raise SystemExit("--questions-json must contain blocking questions when confirmation is required")
            if not args.user_response_summary.strip():
                raise SystemExit("--user-response-summary is required when confirmation is required")
        elif not args.rationale.strip():
            raise SystemExit("--rationale is required when --confirmation-required is false")
    if args.stage_name in {"fusion", "final_validation"} and args.execution_mode == "subagent" and not args.agent:
        raise SystemExit(f"--agent is required for {args.stage_name} subagent stage records")
    if args.stage_name in {"fusion", "final_validation"} and not args.validation_command:
        raise SystemExit(f"--validation-command is required for {args.stage_name} stage records")
    return run_dir / "execution_records" / "stages" / f"{args.stage_name}.json", record


def fallback_event(run_dir: Path, args: argparse.Namespace) -> Path:
    if not args.stage_name and not args.event_type:
        raise SystemExit("--stage-name or --event-type is required for fallback records")
    if not args.fallback_reason:
        raise SystemExit("--fallback-reason is required for fallback records")
    if not any(
        str(value or "").strip()
        for value in [args.agent, args.candidate_id, args.judge_id]
    ):
        raise SystemExit("--agent or candidate/judge id is required for fallback records")
    event = {
        "stage": args.stage_name,
        "event_type": args.event_type or "fallback",
        "message": args.message or args.fallback_reason,
        "fallback_reason": args.fallback_reason,
        "agent": args.agent or "",
        "recorded_at": datetime.now().astimezone().isoformat(),
    }
    if args.candidate_id:
        event["candidate_id"] = args.candidate_id
    if args.judge_id:
        event["judge_id"] = args.judge_id
    path = run_dir / "execution_records" / "fallback_events.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    return path


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    sidecar_root(run_dir)
    apply_auto_validation(run_dir, args)

    if args.kind == "candidate":
        path, record = candidate_record(run_dir, args)
        write_json(path, record)
    elif args.kind == "judge":
        path, record = judge_record(run_dir, args)
        write_json(path, record)
    elif args.kind == "stage":
        path, record = stage_record(run_dir, args)
        write_json(path, record)
    else:
        path = fallback_event(run_dir, args)

    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
