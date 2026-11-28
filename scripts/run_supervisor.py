#!/usr/bin/env python3
"""Plan and coordinate specialist agents under explicit human approval gates."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runtime.model_router import ModelRouter, ModelRoutingError
from runtime.openai_compatible import RuntimeErrorSafe
from runtime.supervisor import run_supervisor
from runtime.independent_team import IndependentRunError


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
    parser.add_argument("--brief", type=Path, required=True,
                        help="JSON project brief; use a copy of project-context.template.json")
    parser.add_argument("--agents", type=Path, default=ROOT / "orchestration" / "agents.json")
    parser.add_argument("--routing", type=Path, default=ROOT / "orchestration" / "model-routing.example.json")
    parser.add_argument("--approved-gate", action="append", default=[],
                        choices=["scope", "architecture", "design", "implementation", "release"])
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--execute", action="store_true",
                        help="Call the planner and approved specialist workers; otherwise exit without calls")
    parser.add_argument("--allow-remote-endpoint", action="store_true")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional report path; default is stdout only (no workspace files written)")
    args = parser.parse_args()

    if not args.execute:
        print("No model calls made. Review the brief, then rerun with --execute to plan and coordinate agents.")
        return 0

    try:
        brief = read_json(args.brief)
        registry = read_json(args.agents)
        router = ModelRouter.from_file(
            args.routing, allow_remote_endpoint=args.allow_remote_endpoint
        )
        report = run_supervisor(
            project_brief=brief,
            registry=registry,
            root=ROOT,
            invoke_for_agent=lambda agent_id, system, user: router.complete(
                agent_id, system_prompt=system, user_prompt=user
            ),
            approved_gates=set(args.approved_gate),
            max_workers=args.workers,
        )
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        if args.output is not None:
            print(f"\nSupervisor report written to {args.output}")
        return 0
    except (ValueError, RuntimeErrorSafe, ModelRoutingError, IndependentRunError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
