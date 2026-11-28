#!/usr/bin/env python3
"""Run a sequential, approval-gated specialist team analysis pipeline.

Dry-run is the default. Add --execute to call the configured model endpoint.
This runner does not grant model tools or repository write permissions.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runtime.openai_compatible import (  # noqa: E402
    OpenAICompatibleRuntime, RuntimeConfig, RuntimeErrorSafe
)
from runtime.team_runner import TeamRunError, run_team  # noqa: E402


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=ROOT / "orchestration" / "work-items.example.json")
    parser.add_argument("--agents", type=Path, default=ROOT / "orchestration" / "agents.json")
    parser.add_argument("--context", type=Path, default=ROOT / "orchestration" / "project-context.template.json")
    parser.add_argument("--approved-gate", action="append", default=[])
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--allow-remote-endpoint", action="store_true")
    parser.add_argument("--output", type=Path, help="Optional path for a JSON run report")
    args = parser.parse_args()

    try:
        plan = read_json(args.plan)
        registry = read_json(args.agents)
        context = read_json(args.context)
        config = RuntimeConfig.from_env(allow_remote_endpoint=args.allow_remote_endpoint)
        runtime = OpenAICompatibleRuntime(config) if args.execute else None
        report = run_team(
            plan=plan,
            registry=registry,
            project_context=context,
            root=ROOT,
            approved_gates=set(args.approved_gate),
            invoke=(lambda system, user: runtime.complete(
                system_prompt=system, user_prompt=user
            )) if runtime else None,
        )
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        print(rendered)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        return 0
    except (ValueError, RuntimeErrorSafe, TeamRunError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
