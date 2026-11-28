import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_agent_workspace import load_validation_config, run_pipeline

RESULT = {"patches": [{
    "path": "src/new_module.py", "action": "create", "content": "VALUE = 42\\n"
}]}


class IsolatedValidationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "src").mkdir()
        (self.root / "src" / "existing.py").write_text("original\\n", encoding="utf-8")
        (self.root / ".env").write_text("SECRET=do-not-copy", encoding="utf-8")
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_sample.py").write_text("def test_ok(): pass\\n", encoding="utf-8")

    def test_approved_patch_is_applied_only_in_temporary_copy(self):
        report = run_pipeline(
            source=self.root,
            proposal={"tasks": [{"task_id": "frontend", "result": RESULT}]},
            approved_task_ids={"frontend"},
            commands=[{"name": "python-check", "command": [
                __import__("sys").executable, "-c",
                "from pathlib import Path; assert Path('src/new_module.py').read_text() == 'VALUE = 42\\n'"
            ], "timeout_seconds": 30}],
        )
        self.assertTrue(report["passed"])
        self.assertFalse(report["main_or_source_workspace_modified"])
        self.assertFalse((self.root / "src" / "new_module.py").exists())
        self.assertEqual("original\\n", (self.root / "src" / "existing.py").read_text())

    def test_failed_check_is_reported_without_touching_source(self):
        report = run_pipeline(
            source=self.root,
            proposal={"tasks": [{"task_id": "frontend", "result": RESULT}]},
            approved_task_ids={"frontend"},
            commands=[{"name": "intentional-failure", "command": [
                __import__("sys").executable, "-c", "raise SystemExit(7)"
            ], "timeout_seconds": 30}],
        )
        self.assertFalse(report["passed"])
        self.assertEqual(7, report["checks"][0]["return_code"])
        self.assertFalse((self.root / "src" / "new_module.py").exists())

    def test_conflicting_or_stale_proposals_stop_before_validation(self):
        conflict = {"tasks": [
            {"task_id": "a", "result": RESULT},
            {"task_id": "b", "result": RESULT},
        ]}
        with self.assertRaises(ValueError):
            run_pipeline(source=self.root, proposal=conflict,
                         approved_task_ids={"a", "b"}, commands=[
                             {"name": "noop", "command": ["true"], "timeout_seconds": 10}
                         ])

    def test_validation_config_rejects_shell_string_and_bad_timeout(self):
        config = self.root / "config.json"
        config.write_text(json.dumps({"commands": [
            {"name": "unsafe", "command": "python -c pass"}
        ]}), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_validation_config(config)
