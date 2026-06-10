#!/usr/bin/env python3
"""从 context_manifest.json 回写 intent.json 的最小上下文状态。"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any


DEFAULT_INIT_REASON = "initialised by prepare_run_dir.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="同步上下文状态到 intent.json")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--reason", help="可选：覆盖 intent.reason")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    intent_path = run_dir / "intent.json"
    manifest_path = run_dir / "context" / "context_manifest.json"

    intent = load_json(intent_path)
    manifest = load_json(manifest_path)

    if intent.get("run_id") != manifest.get("run_id"):
        raise SystemExit(f"run_id mismatch: {intent.get('run_id')} != {manifest.get('run_id')}")
    if intent.get("document_type") != manifest.get("document_type"):
        raise SystemExit(
            f"document_type mismatch: {intent.get('document_type')} != {manifest.get('document_type')}"
        )

    intent["minimum_context_ready"] = manifest.get("minimum_context_ready") is True
    intent["missing_context"] = manifest.get("missing_context", [])
    intent["assumptions"] = manifest.get("assumptions", [])
    intent["conflicts"] = manifest.get("conflicts", [])

    if args.reason:
        intent["reason"] = args.reason
    elif intent.get("reason") == DEFAULT_INIT_REASON:
        source_titles = [
            source.get("title")
            for source in manifest.get("sources", [])
            if isinstance(source, dict) and source.get("title")
        ]
        source_summary = "、".join(source_titles[:3]) if source_titles else "已收集上下文来源"
        intent["reason"] = f"已根据上下文来源确认 {intent.get('document_type')} 目标：{source_summary}"

    intent["updated_at"] = datetime.now().astimezone().isoformat()
    intent_path.write_text(json.dumps(intent, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"synced {intent_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
