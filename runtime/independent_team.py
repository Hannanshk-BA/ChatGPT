"""Independent specialist workers with concurrent calls and reviewable patch proposals.

Workers have isolated prompts and model requests. They never receive tools or
write access. Code changes are returned as bounded proposals for human review.
"""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

from runtime.prompts import build_independent_prompts, load_role
from scripts.run_agent import validate_result

MAX_PATCHES_PER_AGENT = 20
MAX_PATCH_BYTES = 100_000
BLOCKED_PATH_PARTS = {'.github', '.git', 'secrets', 'certs', 'credentials'}
BLOCKED_NAMES = {'.env', '.env.local', '.env.production', 'id_rsa', 'id_ed25519'}
SAFE_PATH = re.compile(r"^[A-Za-z0-9_.@/-]+$")


class IndependentRunError(ValueError):
    """Invalid independent-agent plan or output."""


def validate_patch_proposals(result: dict[str, Any], workspace: Path) -> list[str]:
    errors: list[str] = []
    patches = result.get("patches")
    if not isinstance(patches, list):
        return ["patches must be an array"]
    if len(patches) > MAX_PATCHES_PER_AGENT:
        return [f"at most {MAX_PATCHES_PER_AGENT} patches are allowed per agent"]
    seen: set[str] = set()
    root = workspace.resolve()
    for index, patch in enumerate(patches):
        prefix = f"patches[{index}]"
        if not isinstance(patch, dict):
            errors.append(f"{prefix} must be an object")
            continue
        path = patch.get("path")
        if not isinstance(path, str) or not path or not SAFE_PATH.fullmatch(path):
            errors.append(f"{prefix}.path contains unsupported characters")
            continue
        candidate = Path(path)
        if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
            errors.append(f"{prefix}.path must be a clean relative path")
            continue
        if path in seen:
            errors.append(f"duplicate patch path: {path}")
        seen.add(path)
        lowered_parts = {part.lower() for part in candidate.parts}
        if lowered_parts & BLOCKED_PATH_PARTS or candidate.name.lower() in BLOCKED_NAMES:
            errors.append(f"{prefix}.path targets a protected location")
        if candidate.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            errors.append(f"{prefix}.path targets a protected credential file")
        action = patch.get("action")
        if action not in {"create", "update"}:
            errors.append(f"{prefix}.action must be create or update")
        content = patch.get("content")
        if not isinstance(content, str):
            errors.append(f"{prefix}.content must be a string")
        elif len(content.encode("utf-8")) > MAX_PATCH_BYTES:
            errors.append(f"{prefix}.content exceeds 100 KB")
        expected = patch.get("expected_sha256")
        if action == "create" and expected not in (None, ""):
            errors.append(f"{prefix}: create patches must not set expected_sha256")
        if action == "update" and (
            not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected)
        ):
            errors.append(f"{prefix}: update patches require the current file SHA-256")
        resolved = (root / candidate).resolve()
        if root not in resolved.parents:
            errors.append(f"{prefix}.path escapes the workspace")
    return errors


def _task_ready(task: dict[str, Any], tasks: dict[str, dict[str, Any]],
                completed: set[str]) -> tuple[bool, list[str]]:
    deps = task.get("depends_on", [])
    unfinished = [
        dep for dep in deps
        if tasks[dep].get("status") != "done" and dep not in completed
    ]
    return not unfinished, unfinished


def validate_independent_plan(plan: dict[str, Any], registry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    tasks, agents = plan.get("tasks"), registry.get("agents")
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
            elif dep == task_id:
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


def run_independent_team(
    *,
    plan: dict[str, Any],
    registry: dict[str, Any],
    project_context: dict[str, Any],
    root: Path,
    approved_gates: set[str],
    invoke: Callable[[str, str], dict[str, Any]] | None = None,
    invoke_for_agent: Callable[[str, str, str], dict[str, Any]] | None = None,
    max_workers: int = 4,
) -> dict[str, Any]:
    """Run independent tasks concurrently in isolated request contexts.

    The callable is invoked once per agent task. It must not expose tools or
    filesystem capabilities to the model. Returned patches are proposals only.
    """
    errors = validate_independent_plan(plan, registry)
    if errors:
        raise IndependentRunError("; ".join(errors))
    if not 1 <= max_workers <= 8:
        raise IndependentRunError("max_workers must be between 1 and 8")

    agents = {agent["id"]: agent for agent in registry["agents"]}
    tasks = {task["id"]: task for task in plan["tasks"]}
    completed: set[str] = set()
    outputs: dict[str, dict[str, Any]] = {}
    records: list[dict[str, Any]] = []
    pending = {
        task["id"] for task in plan["tasks"]
        if task.get("status", "backlog") == "ready"
    }
    for task in plan["tasks"]:
        if task.get("status") == "done":
            completed.add(task["id"])
            records.append({"task_id": task["id"], "agent": task["agent"], "state": "already-done"})
        elif task.get("status", "backlog") == "backlog":
            records.append({"task_id": task["id"], "agent": task["agent"], "state": "backlog"})

    while pending:
        ready: list[dict[str, Any]] = []
        for task_id in list(pending):
            task = tasks[task_id]
            can_run, unfinished = _task_ready(task, tasks, completed)
            if not can_run:
                continue
            gate = task.get("approval_gate", "none")
            if gate != "none" and gate not in approved_gates:
                records.append({"task_id": task_id, "agent": task["agent"],
                                "state": "awaiting-human-approval", "approval_gate": gate})
                pending.remove(task_id)
                continue
            ready.append(task)
        if not ready:
            break
        ready.sort(key=lambda item: item["id"])
        if invoke is None and invoke_for_agent is None:
            for task in ready:
                records.append({"task_id": task["id"], "agent": task["agent"],
                                "state": "ready-for-independent-worker"})
                pending.remove(task["id"])
                completed.add(task["id"])
            continue

        def prepare(task: dict[str, Any]) -> tuple[dict[str, Any], str, str]:
            agent = agents[task["agent"]]
            role = load_role(root, agent)
            context = dict(project_context)
            context["completed_agent_outputs"] = [
                {"task_id": key, "agent": tasks[key]["agent"], "result": value}
                for key, value in sorted(outputs.items())
            ]
            system, user = build_independent_prompts(
                role_text=role, task=task, project_context=context
            )
            return task, system, user

        prepared = [prepare(task) for task in ready]
        wave_results: dict[str, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=min(max_workers, len(prepared))) as pool:
            future_map = {}
            for task, system, user in prepared:
                if invoke_for_agent is not None:
                    future = pool.submit(invoke_for_agent, task['agent'], system, user)
                else:
                    future = pool.submit(invoke, system, user)
                future_map[future] = task
            wave_failures: dict[str, str] = {}
            for future in as_completed(future_map):
                task = future_map[future]
                try:
                    result = future.result()
                except Exception as exc:
                    # Do not persist exception messages: providers or custom
                    # adapters may accidentally include sensitive request data.
                    wave_failures[task["id"]] = type(exc).__name__
                    continue
                base_errors = validate_result(result)
                if base_errors:
                    wave_failures[task["id"]] = "invalid-structured-result"
                    continue
                patch_errors = validate_patch_proposals(result, root)
                if patch_errors:
                    wave_failures[task["id"]] = "invalid-patch-proposals"
                    continue
                wave_results[task["id"]] = result

        for task in ready:
            if task["id"] in wave_failures:
                records.append({
                    "task_id": task["id"], "agent": task["agent"],
                    "state": "failed", "error": wave_failures[task["id"]]
                })
                pending.remove(task["id"])
                continue
            result = wave_results[task["id"]]
            outputs[task["id"]] = result
            records.append({
                "task_id": task["id"], "agent": task["agent"],
                "state": "proposal-ready" if result.get("patches") else "completed",
                "result": result
            })
            completed.add(task["id"])
            pending.remove(task["id"])

    for task_id in sorted(pending):
        task = tasks[task_id]
        _, unfinished = _task_ready(task, tasks, completed)
        records.append({"task_id": task_id, "agent": task["agent"],
                        "state": "blocked-by-dependencies", "blocked_by": unfinished})

    return {
        "project": plan.get("project"),
        "mode": "dry-run" if invoke is None and invoke_for_agent is None else "independent-workers",
        "worker_count": len(outputs),
        "failed_count": sum(1 for item in records if item.get("state") == "failed"),
        "tasks": records,
        "patches_require_human_review": True,
        "side_effects": "no repository writes; agent patches are proposals only"
    }


def find_patch_conflicts(
    proposal: dict[str, Any], approved_task_ids: set[str] | None = None
) -> list[dict[str, Any]]:
    """Return paths proposed by more than one selected task."""
    owners: dict[str, list[str]] = {}
    for task in proposal.get("tasks", []):
        task_id = task.get("task_id")
        if approved_task_ids is not None and task_id not in approved_task_ids:
            continue
        result = task.get("result", {})
        for patch in result.get("patches", []) if isinstance(result, dict) else []:
            if isinstance(patch, dict) and isinstance(patch.get("path"), str):
                owners.setdefault(patch["path"], []).append(str(task_id))
    return [
        {"path": path, "task_ids": sorted(set(task_ids))}
        for path, task_ids in sorted(owners.items())
        if len(set(task_ids)) > 1
    ]


def apply_approved_patches(*, proposal: dict[str, Any], workspace: Path,
                           approved_task_ids: set[str]) -> list[str]:
    """Preflight all selected patches, then apply approved hash-checked changes."""
    root = workspace.resolve()
    selected: list[tuple[str, dict[str, Any], Path]] = []
    conflicts = find_patch_conflicts(proposal, approved_task_ids)
    if conflicts:
        details = "; ".join(
            f"{item['path']} ({', '.join(item['task_ids'])})" for item in conflicts
        )
        raise IndependentRunError(f"Conflicting proposals target the same file: {details}")

    seen_paths: set[str] = set()
    for task in proposal.get("tasks", []):
        task_id = task.get("task_id")
        if task_id not in approved_task_ids:
            continue
        result = task.get("result", {})
        if not isinstance(result, dict):
            raise IndependentRunError(f"{task_id}: result must be an object")
        patches = result.get("patches", [])
        errors = validate_patch_proposals({"patches": patches}, root)
        if errors:
            raise IndependentRunError(f"{task_id}: {'; '.join(errors)}")
        for patch in patches:
            relative = patch["path"]
            if relative in seen_paths:
                raise IndependentRunError(f"Duplicate selected patch path: {relative}")
            seen_paths.add(relative)
            path = (root / relative).resolve()
            if root not in path.parents:
                raise IndependentRunError("Patch path escapes workspace")
            if patch["action"] == "create":
                if path.exists():
                    raise IndependentRunError(f"Create target already exists: {relative}")
            else:
                if not path.is_file():
                    raise IndependentRunError(f"Update target does not exist: {relative}")
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if digest != patch["expected_sha256"]:
                    raise IndependentRunError(f"File changed since proposal: {relative}")
            selected.append((task_id, patch, path))

    # All selected paths and hashes are checked before the first write.
    changed: list[str] = []
    for task_id, patch, path in selected:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(patch["content"], encoding="utf-8")
        changed.append(patch["path"])
    return changed
