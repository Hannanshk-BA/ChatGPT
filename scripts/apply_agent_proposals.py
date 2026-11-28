#!/usr/bin/env python3
"""Interactively approve and apply selected agent patch proposals."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.independent_team import IndependentRunError, apply_approved_patches

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal", type=Path)
    parser.add_argument("--task-id", action="append", required=True,
                         help="Task ID to approve; may be repeated")
    parser.add_argument("--yes", action="store_true",
                         help="Confirm in non-interactive environments")
    args = parser.parse_args()
    try:
        proposal = json.loads(args.proposal.read_text(encoding="utf-8"))
        selected = set(args.task_id)
        matches = [task for task in proposal.get("tasks", [])
                   if task.get("task_id") in selected and task.get("result", {}).get("patches")]
        if not matches:
            raise ValueError("No patch proposals found for the selected task IDs.")
        print(json.dumps(matches, indent=2, ensure_ascii=False))
        if not args.yes:
            if input("Review these changes. Type APPLY to write them into this workspace: ") != "APPLY":
                print("No files changed.")
                return 1
        changed = apply_approved_patches(
            proposal=proposal, workspace=ROOT, approved_task_ids=selected)
        print("Applied files:")
        for path in changed:
            print(f"- {path}")
        return 0
    except (OSError, json.JSONDecodeError, ValueError, IndependentRunError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
