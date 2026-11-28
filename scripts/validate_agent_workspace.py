#!/usr/bin/env python3
"""Apply approved agent proposals in a disposable copy and run validation commands."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.independent_team import IndependentRunError, apply_approved_patches

MAX_COMMANDS = 12
MAX_TIMEOUT_SECONDS = 900
MAX_OUTPUT_CHARS = 12000
IGNORED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", "node_modules", "artifacts", ".next", "dist", "build",
}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


def _ignore(directory: str, names: list[str]) -> set[str]:
    ignored = set()
    for name in names:
        path = Path(directory) / name
        if name in IGNORED_DIRS or name == ".env" or name.startswith(".env."):
            ignored.add(name)
        elif name in {".ai-toolkit-validation.local.json", "credentials", "secrets"}:
            ignored.add(name)
        elif path.suffix.lower() in SENSITIVE_SUFFIXES:
            ignored.add(name)
    return ignored


def copy_workspace(source: Path, destination: Path) -> None:
    """Copy project files while excluding Git internals, caches, and common secrets."""
    shutil.copytree(source, destination, ignore=_ignore, symlinks=True)


def load_validation_config(path: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read validation config: {exc}") from exc
    commands = data.get("commands") if isinstance(data, dict) else None
    if not isinstance(commands, list) or not commands or len(commands) > MAX_COMMANDS:
        raise ValueError(f"validation config must contain 1-{MAX_COMMANDS} commands")
    normalized = []
    seen = set()
    for index, item in enumerate(commands):
        if not isinstance(item, dict):
            raise ValueError(f"commands[{index}] must be an object")
        name, command = item.get("name"), item.get("command")
        timeout = item.get("timeout_seconds", 300)
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError(f"commands[{index}].name must be non-empty and unique")
        if not isinstance(command, list) or not command or any(
            not isinstance(arg, str) or not arg for arg in command
        ):
            raise ValueError(f"commands[{index}].command must be a non-empty string array")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= MAX_TIMEOUT_SECONDS:
            raise ValueError(f"commands[{index}].timeout_seconds must be 1-{MAX_TIMEOUT_SECONDS}")
        seen.add(name)
        normalized.append({"name": name, "command": command, "timeout_seconds": timeout})
    return normalized


def run_validation(workspace: Path, commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run argv commands without a shell and with a deliberately limited environment."""
    safe_env = {
        key: value for key, value in os.environ.items()
        if key in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "LC_ALL", "CI"}
    }
    results = []
    for item in commands:
        record = {"name": item["name"], "command": item["command"]}
        try:
            completed = subprocess.run(
                item["command"], cwd=workspace, env=safe_env, shell=False,
                capture_output=True, text=True, timeout=item["timeout_seconds"], check=False,
            )
            record.update({
                "passed": completed.returncode == 0,
                "return_code": completed.returncode,
                "stdout": completed.stdout[-MAX_OUTPUT_CHARS:],
                "stderr": completed.stderr[-MAX_OUTPUT_CHARS:],
            })
        except subprocess.TimeoutExpired:
            record.update({"passed": False, "error": "timeout"})
        except OSError as exc:
            record.update({"passed": False, "error": type(exc).__name__})
        results.append(record)
    return results


def run_pipeline(
    *, source: Path, proposal: dict[str, Any], approved_task_ids: set[str],
    commands: list[dict[str, Any]], keep_workspace: bool = False,
) -> dict[str, Any]:
    """Apply only approved proposals to a temporary copy, then validate that copy."""
    if not approved_task_ids:
        raise ValueError("Select at least one task with --task-id")
    with tempfile.TemporaryDirectory(prefix="ai-toolkit-validation-") as temporary:
        workspace = Path(temporary) / "workspace"
        copy_workspace(source.resolve(), workspace)
        changed = apply_approved_patches(
            proposal=proposal, workspace=workspace, approved_task_ids=approved_task_ids
        )
        checks = run_validation(workspace, commands)
        report = {
            "mode": "isolated-validation",
            "applied_files": changed,
            "checks": checks,
            "passed": bool(checks) and all(check.get("passed") is True for check in checks),
            "main_or_source_workspace_modified": False,
            "human_review_required": True,
        }
        if keep_workspace:
            retained = source / "artifacts" / "validation-workspace"
            if retained.exists():
                shutil.rmtree(retained)
            retained.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(workspace, retained, symlinks=True)
            report["retained_workspace"] = str(retained)
        return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal", type=Path, help="JSON report from the independent team")
    parser.add_argument("--task-id", action="append", required=True,
                        help="Proposal task to approve; repeat for multiple tasks")
    parser.add_argument("--config", type=Path, default=ROOT / ".ai-toolkit-validation.json")
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON report destination")
    parser.add_argument("--keep-workspace", action="store_true",
                        help="Retain the disposable validation copy under artifacts/")
    args = parser.parse_args()
    try:
        proposal = json.loads(args.proposal.read_text(encoding="utf-8"))
        if not isinstance(proposal, dict):
            raise ValueError("proposal file must contain a JSON object")
        commands = load_validation_config(args.config)
        report = run_pipeline(
            source=ROOT, proposal=proposal, approved_task_ids=set(args.task_id),
            commands=commands, keep_workspace=args.keep_workspace,
        )
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        print(rendered)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(rendered + "\\n", encoding="utf-8")
        return 0 if report["passed"] else 1
    except (OSError, json.JSONDecodeError, ValueError, IndependentRunError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
