import hashlib, tempfile, unittest
from pathlib import Path
from threading import Barrier, Lock
from runtime.independent_team import (
    IndependentRunError, apply_approved_patches, run_independent_team,
    validate_independent_plan, validate_patch_proposals, find_patch_conflicts,
)

AGENTS = {"agents": [
    {"id":"frontend-engineer","role_file":"agents/frontend-engineer.md"},
    {"id":"backend-engineer","role_file":"agents/backend-engineer.md"},
    {"id":"qa-engineer","role_file":"agents/qa-engineer.md"}
]}
PLAN = {"project":"Independent workers test","tasks":[
    {"id":"frontend","title":"Build frontend slice","agent":"frontend-engineer",
     "status":"ready","depends_on":[],"approval_gate":"implementation"},
    {"id":"backend","title":"Build backend slice","agent":"backend-engineer",
     "status":"ready","depends_on":[],"approval_gate":"implementation"},
    {"id":"qa","title":"Review both slices","agent":"qa-engineer",
     "status":"backlog","depends_on":["frontend","backend"],"approval_gate":"none"}
]}
CONTEXT = {"project":{"name":"Demo"}}
RESULT = {"status":"completed","summary":"Reviewed","outputs":["analysis"],
          "assumptions":[],"open_questions":[],"risks":[],"next_tasks":[],"patches":[]}

class IndependentTeamTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root/"agents").mkdir()
        for name in ("frontend-engineer","backend-engineer","qa-engineer"):
            (self.root/"agents"/f"{name}.md").write_text(f"{name} role")

    def test_independent_tasks_overlap_and_dependent_task_waits(self):
        barrier, lock = Barrier(2), Lock()
        first_wave_calls = 0
        seen = []
        def invoke(system, user):
            nonlocal first_wave_calls
            with lock:
                first_wave_calls += 1
                ordinal = first_wave_calls
                seen.append(user)
            if ordinal <= 2:
                barrier.wait(timeout=2)
            return dict(RESULT)
        report = run_independent_team(
            plan=PLAN, registry=AGENTS, project_context=CONTEXT, root=self.root,
            approved_gates={"implementation"}, invoke=invoke, max_workers=2)
        self.assertEqual(3, len(seen))
        self.assertEqual("independent-workers", report["mode"])
        self.assertEqual(["backend","frontend","qa"],
                         [item["task_id"] for item in report["tasks"]])

    def test_dry_run_never_invokes_model(self):
        report = run_independent_team(
            plan=PLAN, registry=AGENTS, project_context=CONTEXT, root=self.root,
            approved_gates={"implementation"}, invoke=None)
        self.assertEqual("dry-run", report["mode"])
        self.assertEqual(3, len(report["tasks"]))

    def test_unapproved_gate_blocks_task_and_dependents(self):
        report = run_independent_team(
            plan=PLAN, registry=AGENTS, project_context=CONTEXT, root=self.root,
            approved_gates=set(), invoke=None)
        states = {item["task_id"]: item["state"] for item in report["tasks"]}
        self.assertEqual("awaiting-human-approval", states["frontend"])
        self.assertEqual("awaiting-human-approval", states["backend"])
        self.assertEqual("blocked-by-dependencies", states["qa"])


    def test_worker_failure_preserves_independent_success_and_blocks_dependents(self):
        def invoke_for_agent(agent_id, system, user):
            if agent_id == "backend-engineer":
                raise TimeoutError("provider timed out")
            return dict(RESULT)

        report = run_independent_team(
            plan=PLAN, registry=AGENTS, project_context=CONTEXT, root=self.root,
            approved_gates={"implementation"}, invoke_for_agent=invoke_for_agent,
            max_workers=2)
        states = {item["task_id"]: item["state"] for item in report["tasks"]}
        self.assertEqual("completed", states["frontend"])
        self.assertEqual("failed", states["backend"])
        self.assertEqual("blocked-by-dependencies", states["qa"])
        self.assertEqual(1, report["worker_count"])
        self.assertEqual(1, report["failed_count"])

    def test_invalid_worker_output_is_recorded_without_losing_other_results(self):
        def invoke_for_agent(agent_id, system, user):
            if agent_id == "backend-engineer":
                return {"not": "the required schema"}
            return dict(RESULT)

        report = run_independent_team(
            plan=PLAN, registry=AGENTS, project_context=CONTEXT, root=self.root,
            approved_gates={"implementation"}, invoke_for_agent=invoke_for_agent,
            max_workers=2)
        backend = next(item for item in report["tasks"] if item["task_id"] == "backend")
        self.assertEqual("failed", backend["state"])
        self.assertEqual("invalid-structured-result", backend["error"])
        self.assertEqual(1, report["worker_count"])


    def test_backlog_tasks_are_not_dispatched_even_when_gate_is_approved(self):
        plan = {"project": "Demo", "tasks": [
            {"id": "later", "title": "Later task", "agent": "frontend-engineer",
             "status": "backlog", "depends_on": [], "approval_gate": "implementation"}
        ]}
        calls = []
        def invoke_for_agent(agent_id, system, user):
            calls.append(agent_id)
            return dict(RESULT)
        report = run_independent_team(
            plan=plan, registry=AGENTS, project_context=CONTEXT, root=self.root,
            approved_gates={"implementation"}, invoke_for_agent=invoke_for_agent)
        self.assertEqual([], calls)
        self.assertEqual("backlog", report["tasks"][0]["state"])
\n    def test_patch_validation_rejects_traversal_and_delete(self):
        self.assertTrue(validate_patch_proposals(
            {"patches":[{"path":"../secret.txt","action":"create","content":"x"}]}, self.root))
        self.assertTrue(validate_patch_proposals(
            {"patches":[{"path":"src/a.py","action":"delete","content":""}]}, self.root))
        self.assertTrue(validate_patch_proposals(
            {"patches":[{"path":".env","action":"create","content":"SECRET=x"}]}, self.root))
        self.assertTrue(validate_patch_proposals(
            {"patches":[{"path":".github/workflows/ci.yml","action":"create","content":"x"}]}, self.root))

    def test_apply_requires_selected_task_and_matching_hash(self):
        target = self.root/"src"/"app.py"
        target.parent.mkdir()
        target.write_text("old")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        proposal = {"tasks":[{"task_id":"frontend","result":{"patches":[
            {"path":"src/app.py","action":"update","expected_sha256":digest,
             "content":"new","rationale":"test"}]}}]}
        changed = apply_approved_patches(
            proposal=proposal, workspace=self.root, approved_task_ids={"frontend"})
        self.assertEqual(["src/app.py"], changed)
        self.assertEqual("new", target.read_text())


    def test_conflict_detector_reports_shared_paths_between_selected_agents(self):
        proposal = {"tasks":[
            {"task_id":"frontend","result":{"patches":[
                {"path":"src/shared.py","action":"create","content":"frontend"}]}},
            {"task_id":"backend","result":{"patches":[
                {"path":"src/shared.py","action":"create","content":"backend"}]}},
            {"task_id":"docs","result":{"patches":[
                {"path":"docs/guide.md","action":"create","content":"docs"}]}}
        ]}
        conflicts = find_patch_conflicts(proposal, {"frontend", "backend"})
        self.assertEqual([{"path":"src/shared.py","task_ids":["backend","frontend"]}], conflicts)

    def test_conflicting_approved_patches_are_rejected_before_any_write(self):
        proposal = {"tasks":[
            {"task_id":"frontend","result":{"patches":[
                {"path":"src/first.py","action":"create","content":"first"},
                {"path":"src/shared.py","action":"create","content":"frontend"}]}},
            {"task_id":"backend","result":{"patches":[
                {"path":"src/shared.py","action":"create","content":"backend"}]}}
        ]}
        with self.assertRaises(IndependentRunError):
            apply_approved_patches(
                proposal=proposal, workspace=self.root,
                approved_task_ids={"frontend", "backend"})
        self.assertFalse((self.root/"src"/"first.py").exists())
        self.assertFalse((self.root/"src"/"shared.py").exists())

    def test_stale_patch_is_rejected_before_any_selected_write(self):
        first = self.root/"src"/"first.py"
        first.parent.mkdir()
        first.write_text("original")
        digest = hashlib.sha256(first.read_bytes()).hexdigest()
        proposal = {"tasks":[
            {"task_id":"frontend","result":{"patches":[
                {"path":"src/new.py","action":"create","content":"new"},
                {"path":"src/first.py","action":"update","expected_sha256":"0"*64,
                 "content":"stale","rationale":"test"}]}}
        ]}
        with self.assertRaises(IndependentRunError):
            apply_approved_patches(
                proposal=proposal, workspace=self.root,
                approved_task_ids={"frontend"})
        self.assertFalse((self.root/"src"/"new.py").exists())
        self.assertEqual("original", first.read_text())

    def test_stale_hash_rejects_overwrite(self):
        target = self.root/"app.py"
        target.write_text("newer")
        proposal = {"tasks":[{"task_id":"frontend","result":{"patches":[
            {"path":"app.py","action":"update","expected_sha256":"0"*64,
             "content":"overwrite","rationale":"test"}]}}]}
        with self.assertRaises(IndependentRunError):
            apply_approved_patches(proposal=proposal, workspace=self.root,
                                   approved_task_ids={"frontend"})
        self.assertEqual("newer", target.read_text())

if __name__ == "__main__":
    unittest.main()
