import tempfile
import unittest
from pathlib import Path

from scripts.validate_supervisor_report import (
    extract_review_proposal, run_supervisor_validation,
)

def build_command():
    return [{
        "name": "check-patch",
        "command": [__import__("sys").executable, "-c",
                    "from pathlib import Path; assert Path('src/feature.py').read_text() == 'VALUE = 1' + chr(10)"],
        "timeout_seconds": 30,
    }]


class SupervisorValidationBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "src").mkdir()
        (self.root / ".env").write_text("SECRET=not-for-copy", encoding="utf-8")
        self.supervisor_report = {
            "project": "Bridge test",
            "supervisor": "engineering-supervisor-v1",
            "review_bundle": {
                "apply_authorized": False,
                "proposal": {"tasks": [{
                    "task_id": "frontend",
                    "agent": "frontend-engineer",
                    "result": {"patches": [{
                        "path": "src/feature.py", "action": "create",
                        "content": "VALUE = 1\n",
                    }]},
                }]},
            },
        }

    def test_selected_supervisor_proposal_runs_in_isolated_workspace(self):
        report = run_supervisor_validation(
            supervisor_report=self.supervisor_report, source=self.root,
            approved_task_ids={"frontend"}, commands=build_command(),
        )
        self.assertTrue(report["passed"], report["checks"])
        self.assertEqual(["frontend"], report["selected_task_ids"])
        self.assertFalse(report["main_or_source_workspace_modified"])
        self.assertFalse((self.root / "src" / "feature.py").exists())
        self.assertTrue((self.root / ".env").exists())

    def test_unknown_task_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown supervisor task IDs"):
            run_supervisor_validation(
                supervisor_report=self.supervisor_report, source=self.root,
                approved_task_ids={"missing"}, commands=build_command(),
            )

    def test_missing_review_bundle_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "review_bundle"):
            extract_review_proposal({"project": "missing"})

    def test_report_cannot_claim_application_was_authorized(self):
        invalid = {"review_bundle": {
            "apply_authorized": True, "proposal": {"tasks": []}
        }}
        with self.assertRaisesRegex(ValueError, "apply_authorized"):
            extract_review_proposal(invalid)

    def test_empty_selection_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one task"):
            run_supervisor_validation(
                supervisor_report=self.supervisor_report, source=self.root,
                approved_task_ids=set(), commands=build_command(),
            )


if __name__ == "__main__":
    unittest.main()
