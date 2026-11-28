"""Sequential, approval-gated specialist team runner.

This coordinates role-specific analysis calls through one configured model
endpoint. It is not parallel multi-agent execution and grants no tools,
repository writes, shell access, or deployment permissions to the model.
"""
from __future__ import annotations

from typing import Any, Callable

from runtime.openai_compatible import RuntimeErrorSafe
from runtime.prompts import build_prompts, load_role
from scripts.run_agent import validate_result


class TeamRunError(ValueError):
    """Invalid plan or unsafe team-run configuration."""


def validate_team_plan(plan: dict[str, Any], registry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    tasks = plan.get("tasks")
    agents = registry.get("agents")
    if not isinstance(tasks, list) or not isinstance(agents, list):
        return ["plan.tasks and registry.agents must be arrays"]
    agent_ids = {a.get("id") for a in agents if isinstance(a, dict)}
    task_map: dict[str, dict[str, Any]] = {}
    for index, task in enumerate(tasks):
        if not isinstance(task, dict):
            errors.append(f"tasks[{index}] must be an object")
            continue
        task_id = task.get("id")
        if not isinstance(task_id, str) or not task_id:
            errors.append(f"tasks[{index}].id is required")
            continue
        if task_id in task_map:
            errors.append(f"duplicate task id: {task_id}")
        task_map[task_id] = task
        if task.get("agent") not in agent_ids:
            errors.append(f"{task_id}: unknown agent")
        if not isinstance(task.get("title"), str) or not task["title"].strip():
            errors.append(f"{task_id}: title is required")
        if task.get("approval_gate", "none") not in {
            "none", "scope", "architecture", "design", "implementation", "release"
        }:
            errors.append(f"{task_id}: invalid approval gate")
        deps = task.get("depends_on", [])
        if not isinstance(deps, list) or any(not isinstance(dep, str) for dep in deps):
            errors.append(f"{task_id}: depends_on must be an array of strings")
        elif len(deps) != len(set(deps)):
            errors.append(f"{task_id}: duplicate dependencies")
    for task_id, task in task_map.items():
        for dep in task.get("depends_on", []):
            if dep not in task_map:
                errors.append(f"{task_id}: unknown dependency {dep}")
            if dep == task_id:
                errors.append(f"{task_id}: cannot depend on itself")
    if errors:
        return errors

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(task_id: str) -> None:
        if task_id in visiting:
            errors.append(f"dependency cycle detected at {task_id}")
            return
        if task_id in visited:
            return
        visiting.add(task_id)
        for dep in task_map[task_id].get("depends_on", []):
            visit(dep)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in task_map:
        visit(task_id)
    return errors


def run_team(
    *,
    plan: dict[str, Any],
    registry: dict[str, Any],
    project_context: dict[str, Any],
    root,
    approved_gates: set[str],
    invoke: Callable[[str, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run ready tasks sequentially; invoke=None returns a safe dry-run plan."""
    errors = validate_team_plan(plan, registry)
    if errors:
        raise TeamRunError("; ".join(errors))

    agent_map = {agent["id"]: agent for agent in registry["agents"]}
    task_map = {task["id"]: task for task in plan["tasks"]}
    completed: dict[str, dict[str, Any]] = {}
    dry_run_scheduled: set[str] = set()
    records: list[dict[str, Any]] = []
    blocked = False

    for task in plan["tasks"]:
        task_id = task["id"]
        if task.get("status") == "done":
            records.append({"task_id": task_id, "agent": task["agent"], "state": "already-done"})
            continue
        if task.get("status", "backlog") not in {"backlog", "ready"}:
            records.append({"task_id": task_id, "agent": task["agent"], "state": "not-scheduled"})
            continue
        dependencies = task.get("depends_on", [])
        unfinished = [
            dep for dep in dependencies
            if task_map[dep].get("status") != "done" and dep not in completed and dep not in dry_run_scheduled
        ]
        if unfinished:
            records.append({"task_id": task_id, "agent": task["agent"],
                            "state": "blocked-by-dependencies", "blocked_by": unfinished})
            continue

        gate = task.get("approval_gate", "none")
        if gate != "none" and gate not in approved_gates:
            records.append({"task_id": task_id, "agent": task["agent"],
                            "state": "awaiting-human-approval", "approval_gate": gate})
            blocked = True
            # Preserve dependency order: do not run downstream tasks beyond an
            # unapproved gate, even if another independent branch could proceed.
            break

        agent = agent_map[task["agent"]]
        role_text = load_role(root, agent)
        context = dict(project_context)
        context["completed_agent_outputs"] = [
            {"task_id": item["task_id"], "agent": item["agent"], "result": item["result"]}
            for item in records if item.get("state") == "completed"
        ]
        system_prompt, user_prompt = build_prompts(
            role_text=role_text, task=task, project_context=context
        )
        if invoke is None:
            records.append({"task_id": task_id, "agent": task["agent"],
                            "state": "ready-for-model", "approval_gate": gate})
            dry_run_scheduled.add(task_id)
            continue

        try:
            result = invoke(system_prompt, user_prompt)
        except RuntimeErrorSafe:
            raise
        except Exception as exc:
            raise RuntimeErrorSafe(f"Agent call failed for {task_id}: {exc}") from exc
        result_errors = validate_result(result)
        if result_errors:
            raise RuntimeErrorSafe(
                f"Agent result rejected for {task_id}: {'; '.join(result_errors)}"
            )
        record = {"task_id": task_id, "agent": task["agent"],
                  "state": "completed", "result": result}
        records.append(record)
        completed[task_id] = result

    return {
        "project": plan.get("project"),
        "mode": "executed" if invoke is not None else "dry-run",
        "tasks": records,
        "approval_required": blocked or any(
            item["state"] == "awaiting-human-approval" for item in records
        ),
        "side_effects": "model analysis only; no tools, repository writes, or deployment"
    }
