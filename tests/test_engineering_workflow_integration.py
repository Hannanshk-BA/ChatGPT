"""End-to-end tests for supervisor planning through isolated patch validation."""
import sys
import tempfile
import unittest
from pathlib import Path

from runtime.supervisor import run_supervisor
from scripts.validate_supervisor_report import run_supervisor_validation


REGISTRY = {
    "agents": [
        {
            "id": "product-planner",
            "role_file": "agents/product-planner.md",
        },
        {
            "id": "frontend-engineer",
            "role_file": "agents/frontend-engineer.md",
        },
    ]
}

PLAN = {
    "project": "Workflow integration test",
    "tasks": [
        {
            "id": "frontend",
            "title": "Create a small feature module",
            "agent": "frontend-engineer",
            "status": "ready",
            "depends_on": [],
            "approval_gate": "implementation",
            "outputs": ["src/feature.py"],
            "risk": "low",
        }
    ],
}

WORKER_RESULT = {
    "status": "completed",
    "summary": "Proposed the feature module.",
    "outputs": ["Feature module proposal"],
    "assumptions": [],
    "open_questions": [],
    "risks": [],
    "next_tasks": [],
    "patches": [
        {
            "path": "src/feature.py",
            "action": "create",
            "content": "VALUE = 42\\n",
            "rationale": "Provide the requested feature module.",
        }
    ],
}


class EngineeringWorkflowIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "agents").mkdir()
        (self.root / "agents" / "frontend-engineer.md").write_text(
            "Implement the scoped feature and return a reviewable patch.",
            encoding="utf-8",
        )
        (self.root / "src").mkdir()
        (self.root / ".env").write_text(
            "SECRET=must-not-enter-validation-copy",
            encoding="utf-8",
        )

    def make_invoker(self):
        calls = []

        def invoke(agent_id, system, user):
            calls.append(agent_id)
            if agent_id == "product-planner":
                return PLAN
            if agent_id == "frontend-engineer":
                return WORKER_RESULT
            raise AssertionError("Unexpected agent: " + agent_id)

        return invoke, calls

    def test_approved_supervisor_proposal_passes_isolated_validation(self):
        invoke, calls = self.make_invoker()
        supervisor_report = run_supervisor(
            project_brief={"goal": "Add a feature module"},
            registry=REGISTRY,
            root=self.root,
            invoke_for_agent=invoke,
            approved_gates={"implementation"},
            max_workers=1,
        )

        self.assertCountEqual(
            ["product-planner", "frontend-engineer"], calls
        )
        self.assertFalse(supervisor_report["review_bundle"]["apply_authorized"])
        self.assertTrue(supervisor_report["human_review_required"])
        self.assertEqual(["frontend"], [
            item["task_id"]
            for item in supervisor_report["review_bundle"]["proposal"]["tasks"]
        ])

        command = [
            sys.executable,
            "-c",
            (
                "from pathlib import Path; "
                "assert Path('src/feature.py').read_text(encoding='utf-8') "
                "== 'VALUE = 42' + chr(10)"
            ),
        ]
        validation = run_supervisor_validation(
            supervisor_report=supervisor_report,
            source=self.root,
            approved_task_ids={"frontend"},
            commands=[{
                "name": "verify-feature-output",
                "command": command,
                "timeout_seconds": 30,
            }],
        )

        self.assertTrue(validation["passed"], validation["checks"])
        self.assertEqual(["frontend"], validation["selected_task_ids"])
        self.assertFalse(validation["main_or_source_workspace_modified"])
        self.assertFalse((self.root / "src" / "feature.py").exists())
        self.assertTrue((self.root / ".env").exists())

    def test_unapproved_gate_produces_no_patch_to_validate(self):
        invoke, calls = self.make_invoker()
        supervisor_report = run_supervisor(
            project_brief={"goal": "Add a feature module"},
            registry=REGISTRY,
            root=self.root,
            invoke_for_agent=invoke,
            approved_gates=set(),
            max_workers=1,
        )

        self.assertEqual(["product-planner"], calls)
        self.assertEqual(0, supervisor_report["review_bundle"]["proposal_count"])
        self.assertEqual(1, supervisor_report["summary"]["awaiting_approval"])
        self.assertFalse(supervisor_report["review_bundle"]["apply_authorized"])


if __name__ == "__main__":
    unittest.main()
