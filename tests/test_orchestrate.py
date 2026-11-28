import importlib.util
import json
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "orchestrate.py"
SPEC = importlib.util.spec_from_file_location("orchestrate", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

ROOT = MODULE.ROOT


class OrchestrationPlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = MODULE.load_json(ROOT / "orchestration" / "agents.json")
        cls.plan = MODULE.load_json(ROOT / "orchestration" / "work-items.example.json")

    def test_example_plan_is_valid(self):
        self.assertEqual([], MODULE.validate_plan(self.plan, self.registry))

    def test_tasks_wait_for_dependencies_and_gate_approval(self):
        schedule = MODULE.build_schedule(self.plan)
        by_id = {item["id"]: item for item in schedule}
        self.assertEqual("awaiting-human-approval", by_id["define-product-scope"]["state"])
        self.assertEqual("blocked-by-dependencies", by_id["design-system"]["state"])
        approved = MODULE.build_schedule(self.plan, {"scope"})
        approved_by_id = {item["id"]: item for item in approved}
        self.assertEqual("ready-to-assign", approved_by_id["define-product-scope"]["state"])

    def test_rejects_unknown_agent(self):
        plan = json.loads(json.dumps(self.plan))
        plan["tasks"][0]["agent"] = "made-up-agent"
        self.assertTrue(any("unknown agent" in e for e in MODULE.validate_plan(plan, self.registry)))

    def test_rejects_dependency_cycle(self):
        plan = {"tasks": [
            {"id":"task-one","agent":"architect","status":"backlog","depends_on":["task-two"],"approval_gate":"none"},
            {"id":"task-two","agent":"architect","status":"backlog","depends_on":["task-one"],"approval_gate":"none"}
        ]}
        self.assertTrue(any("cycle" in e for e in MODULE.validate_plan(plan, self.registry)))

    def test_rejects_missing_dependency(self):
        plan = {"tasks":[
            {"id":"task-one","agent":"architect","status":"backlog","depends_on":["missing-task"],"approval_gate":"none"}
        ]}
        self.assertTrue(any("unknown dependency" in e for e in MODULE.validate_plan(plan, self.registry)))

    def test_rejects_malformed_dependency_list_without_crashing(self):
        plan = {"tasks":[
            {"id":"task-one","agent":"architect","status":"backlog","depends_on":42,"approval_gate":"none"}
        ]}
        errors = MODULE.validate_plan(plan, self.registry)
        self.assertTrue(any("depends_on must be an array" in e for e in errors))

    def test_rejects_malformed_dependency_list_without_crashing(self):
        plan = {"tasks":[
            {"id":"task-one","agent":"architect","status":"backlog","depends_on":42,"approval_gate":"none"}
        ]}
        errors = MODULE.validate_plan(plan, self.registry)
        self.assertTrue(any("depends_on must be an array" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
