#!/usr/bin/env python3
"""Validate human-selected supervisor proposals in a disposable workspace."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runtime.independent_team import IndependentRunError
from scripts.validate_agent_workspace import load_validation_config, run_pipeline


def extract_review_proposal(report: dict[str, Any]) -> dict[str, Any]:
    """Return the supervisor's consolidated proposal bundle after shape checks."""
    bundle = report.get("review_bundle")
    if not isinstance(bundle, dict):
        raise ValueError("Supervisor report is missing review_bundle")
    if bundle.get("apply_authorized") is not False:
        raise ValueError("Supervisor report has an unexpected apply_authorized value")
    proposal = bundle.get("proposal")
    if not isinstance(proposal, dict) or not isinstance(proposal.get("tasks"), list):
        raise ValueError("Supervisor review bundle does not contain a valid proposal")
    return proposal


def run_supervisor_validation(
    *, supervisor_report: dict[str, Any], source: Path,
    approved_task_ids: set[str], commands: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate selected tasks from a supervisor report; never write to source."""
    if not approved_task_ids:
        raise ValueError("Select at least one task with --task-id")
    proposal = extract_review_proposal(supervisor_report)
    available = {
        task.get("task_id")
        for task in proposal["tasks"]
        if isinstance(task, dict) and isinstance(task.get("task_id"), str)
    }
    unknown = approved_task_ids - available
    if unknown:
        raise ValueError("Unknown supervisor task IDs: " + ", ".join(sorted(unknown)))
    report = run_pipeline(
        source=source, proposal=proposal,
        approved_task_ids=approved_task_ids, commands=commands,
    )
    report["project"] = supervisor_report.get("project")
    report["supervisor"] = supervisor_report.get("supervisor")
    report["selected_task_ids"] = sorted(approved_task_ids)
    report["source_report_validation"] = "supervisor-review-bundle"
    report["main_or_source_workspace_modified"] = False
    report["human_review_required"] = True
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("supervisor_report", type=Path, help="JSON output from run_supervisor.py")
    parser.add_argument("--task-id", action="append", required=True,
                        help="Supervisor proposal task to validate; repeat for multiple tasks")
    parser.add_argument("--config", type=Path,
                        default=ROOT / ".ai-toolkit-validation.example.json")
    parser.add_argument("--report", type=Path, default=None,
                        help="Optional JSON validation report destination")
    args = parser.parse_args()
    try:
        source_report = json.loads(args.supervisor_report.read_text(encoding="utf-8"))
        if not isinstance(source_report, dict):
            raise ValueError("Supervisor report must contain a JSON object")
        commands = load_validation_config(args.config)
        report = run_supervisor_validation(
            supervisor_report=source_report, source=ROOT,
            approved_task_ids=set(args.task_id), commands=commands,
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
