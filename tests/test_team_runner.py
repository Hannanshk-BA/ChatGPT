import tempfile
import unittest
from pathlib import Path

from runtime.openai_compatible import RuntimeErrorSafe
from runtime.team_runner import run_team, validate_team_plan

AGENTS = {"agents": [
    {"id":"product-planner","role_file":"agents/product-planner.md"},
    {"id":"architect","role_file":"agents/architect.md"}
]}
PLAN = {"project":"Test SaaS","tasks":[
    {"id":"scope","title":"Define scope","agent":"product-planner","status":"ready",
     "depends_on":[],"approval_gate":"scope"},
    {"id":"architecture","title":"Design architecture","agent":"architect","status":"backlog",
     "depends_on":["scope"],"approval_gate":"architecture"}
]}
CONTEXT = {"project":{"name":"Test SaaS"}}
RESULT = {"status":"completed","summary":"Reviewed","outputs":["brief"],
          "assumptions":[],"open_questions":[],"risks":[],"next_tasks":[]}


class TeamRunnerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root/"agents").mkdir()
        (self.root/"agents"/"product-planner.md").write_text("Product role")
        (self.root/"agents"/"architect.md").write_text("Architect role")

    def test_validates_example_team_plan(self):
        self.assertEqual([], validate_team_plan(PLAN, AGENTS))

    def test_stops_at_unapproved_scope_gate(self):
        report = run_team(plan=PLAN, registry=AGENTS, project_context=CONTEXT,
                          root=self.root, approved_gates=set())
        self.assertEqual("awaiting-human-approval", report["tasks"][0]["state"])
        self.assertTrue(report["approval_required"])

    def test_dry_run_lists_tasks_in_dependency_order(self):
        report = run_team(plan=PLAN, registry=AGENTS, project_context=CONTEXT,
                          root=self.root, approved_gates={"scope","architecture"})
        self.assertEqual(["scope","architecture"], [x["task_id"] for x in report["tasks"]])
        self.assertTrue(all(x["state"] == "ready-for-model" for x in report["tasks"]))

    def test_executes_sequentially_and_hands_off_prior_outputs(self):
        seen = []
        def fake_invoke(system, user):
            seen.append(user)
            return RESULT
        report = run_team(plan=PLAN, registry=AGENTS, project_context=CONTEXT,
                          root=self.root, approved_gates={"scope","architecture"},
                          invoke=fake_invoke)
        self.assertEqual(["scope","architecture"], [x["task_id"] for x in report["tasks"]])
        self.assertIn("completed_agent_outputs", seen[1])
        self.assertEqual("completed", report["tasks"][1]["state"])

    def test_rejects_unknown_agent_and_dependency_cycle(self):
        bad = {"tasks":[{"id":"x","title":"x","agent":"missing","depends_on":[],
                         "approval_gate":"none"}]}
        self.assertTrue(validate_team_plan(bad, AGENTS))
        cycle = {"tasks":[
            {"id":"a","title":"A","agent":"architect","depends_on":["b"],"approval_gate":"none"},
            {"id":"b","title":"B","agent":"architect","depends_on":["a"],"approval_gate":"none"}]}
        self.assertTrue(any("cycle" in e for e in validate_team_plan(cycle, AGENTS)))

    def test_skips_tasks_already_marked_done(self):
        plan = {"tasks":[{"id":"scope","title":"Already done","agent":"product-planner",
                          "status":"done","depends_on":[],"approval_gate":"scope"}]}
        calls = []
        report = run_team(plan=plan, registry=AGENTS, project_context=CONTEXT,
                          root=self.root, approved_gates=set(),
                          invoke=lambda system, user: calls.append(user) or RESULT)
        self.assertEqual([], calls)
        self.assertEqual("already-done", report["tasks"][0]["state"])

    def test_rejects_bad_model_output(self):
        def bad_invoke(system, user):
            return {"status":"completed"}
        with self.assertRaises(RuntimeErrorSafe):
            run_team(plan={"tasks":[{"id":"scope","title":"Define scope",
                         "agent":"product-planner","depends_on":[],"approval_gate":"none"}]},
                     registry=AGENTS, project_context=CONTEXT, root=self.root,
                     approved_gates=set(), invoke=bad_invoke)


if __name__ == "__main__":
    unittest.main()
