#!/usr/bin/env python3
"""Validate a toolkit work plan and print tasks eligible for scheduling.

This is a deterministic planner only: it does not invoke models, agents, tools,
modify files, mutate task states, or perform external side effects.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_AGENTS = ROOT / "orchestration" / "agents.json"
DEFAULT_PLAN = ROOT / "orchestration" / "work-items.example.json"
VALID_STATUSES = {"backlog", "ready", "in_progress", "blocked", "review", "done"}
VALID_GATES = {"none", "scope", "architecture", "design", "implementation", "release"}
VALID_RISKS = {"low", "medium", "high", "critical"}


class PlanError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PlanError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PlanError(f"{path} must contain a JSON object")
    return value


def validate_plan(plan: dict[str, Any], registry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    agents = registry.get("agents")
    tasks = plan.get("tasks")
    if not isinstance(agents, list) or not isinstance(tasks, list):
        return ["registry.agents and plan.tasks must both be arrays"]

    agent_ids = {
        a.get("id") for a in agents
        if isinstance(a, dict) and isinstance(a.get("id"), str)
    }
    task_by_id: dict[str, dict[str, Any]] = {}

    for i, task in enumerate(tasks):
        prefix = f"tasks[{i}]"
        if not isinstance(task, dict):
            errors.append(f"{prefix} must be an object")
            continue
        task_id = task.get("id")
        if not isinstance(task_id, str) or not task_id:
            errors.append(f"{prefix}.id is required")
            continue
        if task_id in task_by_id:
            errors.append(f"duplicate task id: {task_id}")
        task_by_id[task_id] = task
        if task.get("agent") not in agent_ids:
            errors.append(f"{task_id}: unknown agent {task.get('agent')!r}")
        if task.get("status") not in VALID_STATUSES:
            errors.append(f"{task_id}: invalid status")
        if task.get("approval_gate") not in VALID_GATES:
            errors.append(f"{task_id}: invalid approval_gate")
        if task.get("risk", "medium") not in VALID_RISKS:
            errors.append(f"{task_id}: invalid risk")
        deps = task.get("depends_on")
        if not isinstance(deps, list) or any(not isinstance(d, str) for d in deps):
            errors.append(f"{task_id}: depends_on must be an array of task IDs")
        elif len(deps) != len(set(deps)):
            errors.append(f"{task_id}: duplicate dependencies")

    for task_id, task in task_by_id.items():
        deps = task.get("depends_on", [])
        if not isinstance(deps, list) or any(not isinstance(dep, str) for dep in deps):
            continue
        for dep in deps:
            if dep not in task_by_id:
                errors.append(f"{task_id}: unknown dependency {dep!r}")
            if dep == task_id:
                errors.append(f"{task_id}: task cannot depend on itself")

    if errors:
        return errors

    # Cycle detection using depth-first search.
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(task_id: str) -> None:
        if task_id in visiting:
            errors.append(f"dependency cycle detected at {task_id}")
            return
        if task_id in visited:
            return
        visiting.add(task_id)
        for dep in task_by_id[task_id].get("depends_on", []):
            visit(dep)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in task_by_id:
        visit(task_id)
    return errors


def build_schedule(
    plan: dict[str, Any],
    approved_gates: set[str] | None = None,
) -> list[dict[str, Any]]:
    approved_gates = approved_gates or set()
    tasks = {task["id"]: task for task in plan["tasks"]}
    schedule: list[dict[str, Any]] = []
    for task in plan["tasks"]:
        if task["status"] not in {"backlog", "ready"}:
            continue
        deps = task.get("depends_on", [])
        unfinished = [dep for dep in deps if tasks[dep]["status"] != "done"]
        if unfinished:
            state = "blocked-by-dependencies"
        elif task.get("approval_gate", "none") != "none" and task["approval_gate"] not in approved_gates:
            state = "awaiting-human-approval"
        else:
            state = "ready-to-assign"
        schedule.append({
            "id": task["id"],
            "agent": task["agent"],
            "state": state,
            "blocked_by": unfinished,
            "risk_review": task.get("risk", "medium") in {"high", "critical"},
            "outputs": task.get("outputs", [])
        })
    return schedule


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--agents", type=Path, default=DEFAULT_AGENTS)
    parser.add_argument("--approved-gate", action="append", default=[])
    args = parser.parse_args()

    try:
        plan = load_json(args.plan)
        registry = load_json(args.agents)
        errors = validate_plan(plan, registry)
        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1
        invalid_gates = set(args.approved_gate) - (VALID_GATES - {"none"})
        if invalid_gates:
            print(f"ERROR: invalid approved gate(s): {sorted(invalid_gates)}", file=sys.stderr)
            return 1
        schedule = build_schedule(plan, set(args.approved_gate))
    except PlanError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({"project": plan.get("project"), "schedule": schedule}, indent=2))
    print("\nPlanner only: no agent was invoked and no task state was changed.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
