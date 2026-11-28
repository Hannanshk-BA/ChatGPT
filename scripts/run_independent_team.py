#!/usr/bin/env python3
"""Run independent specialist workers concurrently; patches remain proposals."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from typing import Any
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.independent_team import IndependentRunError, run_independent_team
from runtime.model_router import ModelRouter, ModelRoutingError
from runtime.openai_compatible import RuntimeErrorSafe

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
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--routing", type=Path, default=ROOT / "orchestration" / "model-routing.example.json")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check-providers", action="store_true", help="Probe each configured provider profile and exit")
    parser.add_argument("--allow-remote-endpoint", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "agent-proposals.json")
    args = parser.parse_args()
    try:
        router = ModelRouter.from_file(
            args.routing, allow_remote_endpoint=args.allow_remote_endpoint
        ) if args.execute or args.check_providers else None
        if args.check_providers:
            health = router.health_check_all()
            print(json.dumps(health, indent=2, ensure_ascii=False))
            return 0 if health["ok"] else 1
        report = run_independent_team(
            plan=read_json(args.plan), registry=read_json(args.agents),
            project_context=read_json(args.context), root=ROOT,
            approved_gates=set(args.approved_gate),
            invoke_for_agent=(lambda agent_id, system, user: router.complete(
                agent_id, system_prompt=system, user_prompt=user
            )) if router else None,
            max_workers=args.workers,
        )
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        print(rendered)
        if args.execute:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
            print(f"Proposal report written to {args.output}")
        return 0
    except (ValueError, RuntimeErrorSafe, ModelRoutingError, IndependentRunError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
