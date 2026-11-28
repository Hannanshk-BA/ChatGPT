import tempfile
import unittest
from pathlib import Path

from runtime.supervisor import run_supervisor, validate_supervisor_plan
from runtime.independent_team import IndependentRunError

REGISTRY = {"agents": [
    {"id": "product-planner", "role_file": "agents/product-planner.md"},
    {"id": "frontend-engineer", "role_file": "agents/frontend-engineer.md"},
    {"id": "backend-engineer", "role_file": "agents/backend-engineer.md"},
]}
PLAN = {
    "project": "Demo SaaS",
    "tasks": [
        {"id": "frontend", "title": "Build interface", "agent": "frontend-engineer",
         "status": "ready", "depends_on": [], "approval_gate": "implementation",
         "outputs": ["components"], "risk": "medium"},
        {"id": "backend", "title": "Build API", "agent": "backend-engineer",
         "status": "ready", "depends_on": [], "approval_gate": "implementation",
         "outputs": ["API"], "risk": "high"},
    ],
}
RESULT = {"status": "completed", "summary": "Done", "outputs": ["reviewed"],
          "assumptions": [], "open_questions": [], "risks": [],
          "next_tasks": [], "patches": []}


class FakeInvoker:
    def __init__(self, plan=PLAN):
        self.plan = plan
        self.calls = []

    def __call__(self, agent_id, system, user):
        self.calls.append(agent_id)
        if agent_id == "product-planner":
            return self.plan
        return dict(RESULT)


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "agents").mkdir()
        for agent in REGISTRY["agents"]:
            (self.root / agent["role_file"]).write_text(agent["id"], encoding="utf-8")

    def test_validates_explicit_gates_and_known_agents(self):
        self.assertEqual([], validate_supervisor_plan(PLAN, REGISTRY))
        invalid = {"project": "Bad", "tasks": [dict(PLAN["tasks"][0], approval_gate="none")]}
        self.assertTrue(any("explicit human approval gate" in error
                            for error in validate_supervisor_plan(invalid, REGISTRY)))

    def test_plan_is_generated_but_workers_wait_for_human_gate(self):
        invoker = FakeInvoker()
        report = run_supervisor(
            project_brief={"project": {"name": "Demo"}},
            registry=REGISTRY, root=self.root, invoke_for_agent=invoker,
            approved_gates=set(), max_workers=2)
        self.assertEqual(["product-planner"], invoker.calls)
        self.assertEqual(2, report["summary"]["awaiting_approval"])
        self.assertTrue(report["human_review_required"])

    def test_approved_tasks_are_dispatched_to_independent_specialists(self):
        invoker = FakeInvoker()
        report = run_supervisor(
            project_brief={"project": {"name": "Demo"}},
            registry=REGISTRY, root=self.root, invoke_for_agent=invoker,
            approved_gates={"implementation"}, max_workers=2)
        self.assertCountEqual(
            ["product-planner", "frontend-engineer", "backend-engineer"], invoker.calls)
        self.assertEqual(2, report["summary"]["completed_or_proposed"])
        self.assertEqual(0, report["summary"]["failed"])

    def test_rejects_planner_output_with_dependency_cycle(self):
        bad = {"project": "Bad", "tasks": [
            dict(PLAN["tasks"][0], depends_on=["backend"]),
            dict(PLAN["tasks"][1], depends_on=["frontend"]),
        ]}
        invoker = FakeInvoker(bad)
        with self.assertRaises(IndependentRunError):
            run_supervisor(project_brief={"problem": "x"}, registry=REGISTRY,
                           root=self.root, invoke_for_agent=invoker)
        self.assertEqual(["product-planner"], invoker.calls)


if __name__ == "__main__":
    unittest.main()
