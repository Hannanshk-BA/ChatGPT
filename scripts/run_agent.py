#!/usr/bin/env python3
"""Run one specialist analysis through an explicitly configured model endpoint.

Dry-run is the default. Execution requires --execute. Remote endpoints also
require --allow-remote-endpoint and must use HTTPS. The model receives context
for analysis only; it receives no tools and cannot change repository files.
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
    OpenAICompatibleRuntime,
    RuntimeConfig,
    RuntimeErrorSafe,
)
from runtime.prompts import build_prompts, load_role  # noqa: E402

VALID_STATUSES = {"completed", "blocked", "needs-review"}


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object.")
    return data


def validate_result(result: dict[str, Any]) -> list[str]:
    errors = []
    if result.get("status") not in VALID_STATUSES:
        errors.append("status must be completed, blocked, or needs-review")
    if not isinstance(result.get("summary"), str) or not result["summary"].strip():
        errors.append("summary must be a non-empty string")
    for key in ("outputs", "assumptions", "open_questions", "risks", "next_tasks"):
        if not isinstance(result.get(key), list) or any(not isinstance(x, str) for x in result[key]):
            errors.append(f"{key} must be an array of strings")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", type=Path, default=ROOT / "orchestration" / "work-items.example.json")
    parser.add_argument("--task-id", default="define-product-scope")
    parser.add_argument("--context", type=Path, default=ROOT / "orchestration" / "project-context.template.json")
    parser.add_argument("--agents", type=Path, default=ROOT / "orchestration" / "agents.json")
    parser.add_argument("--execute", action="store_true", help="Send this task to the configured model endpoint.")
    parser.add_argument("--allow-remote-endpoint", action="store_true", help="Allow a configured remote HTTPS endpoint.")
    args = parser.parse_args()

    try:
        plan = read_json(args.task)
        context = read_json(args.context)
        registry = read_json(args.agents)
        task_list = plan.get("tasks")
        if not isinstance(task_list, list):
            raise ValueError("Task plan must contain a tasks array.")
        task = next((item for item in task_list if isinstance(item, dict) and item.get("id") == args.task_id), None)
        if task is None:
            raise ValueError(f"Task ID not found: {args.task_id}")
        agent = next((item for item in registry.get("agents", []) if isinstance(item, dict) and item.get("id") == task.get("agent")), None)
        if agent is None:
            raise ValueError(f"No registered agent found for task: {args.task_id}")
        role_text = load_role(ROOT, agent)
        system_prompt, user_prompt = build_prompts(
            role_text=role_text, task=task, project_context=context
        )
        if not args.execute:
            print(json.dumps({
                "mode": "dry-run",
                "task_id": args.task_id,
                "agent": agent["id"],
                "role_file": agent["role_file"],
                "model_call": False,
                "repository_write": False,
                "message": "Prompt assembled. Re-run with --execute to call the configured endpoint."
            }, indent=2))
            return 0

        config = RuntimeConfig.from_env(allow_remote_endpoint=args.allow_remote_endpoint)
        result = OpenAICompatibleRuntime(config).complete(
            system_prompt=system_prompt, user_prompt=user_prompt
        )
        errors = validate_result(result)
        if errors:
            raise RuntimeErrorSafe("Model result rejected: " + "; ".join(errors))
        print(json.dumps({
            "mode": "executed-analysis",
            "task_id": args.task_id,
            "agent": agent["id"],
            "result": result,
            "side_effects": "none; model has no tools and repository access"
        }, indent=2))
        return 0
    except (ValueError, RuntimeErrorSafe) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
