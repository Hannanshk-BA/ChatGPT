# Engineering Supervisor v1

The engineering supervisor is a planning and coordination layer over the existing independent specialist worker pool.

## Workflow

1. A product-planner model request converts the project brief and registered agent list into a dependency-aware task plan.
2. The supervisor validates task IDs, agent IDs, dependencies, cycles, risk labels, and approval gates.
3. Tasks with unapproved gates remain in `awaiting-human-approval`; they are not sent to worker agents.
4. Tasks whose gates are explicitly approved are dispatched to independent specialist requests. Dependency waves are respected and workers run concurrently within the configured limit.
5. The supervisor consolidates the plan, task outcomes, failures, blocked work, patch proposals, cross-agent file conflicts, and quality-review status into one JSON report. Its default output is stdout; it does not write a report file into the repository unless you explicitly supply `--output`.

## Prepare a brief

Copy `orchestration/project-context.template.json` to a separate JSON file and fill in the project name, problem, users, goals, constraints, and known decisions. Do not put credentials, access tokens, private keys, or production data in the brief.

## Run

Preview the command without model calls:

```bash
python scripts/run_supervisor.py --brief ./my-project-brief.json
```

Generate a plan and coordinate only tasks whose gates you explicitly approve:

```bash
python scripts/run_supervisor.py \
  --brief ./my-project-brief.json \
  --execute \
  --approved-gate scope \
  --approved-gate architecture \
  --workers 4
```

Add `--allow-remote-endpoint` only when the selected remote profile is explicitly approved in the routing configuration and its privacy, retention, model terms, and costs have been reviewed. The report is printed to stdout by default. Use `--output ./review/supervisor-report.json` only if you explicitly want a report file written to that path.

The planner uses the `product-planner` route. Each worker uses its own configured agent route and the existing provider failover rules.

## Approval model

- The planner cannot approve its own plan.
- Every planned task must have an explicit gate: scope, architecture, design, implementation, or release.
- Only gates passed with repeated `--approved-gate` flags are eligible for execution.
- A downstream task remains blocked until its prerequisites have completed.
- A worker response is a proposal, not an approval.
- Patch proposals are consolidated into one review bundle. Same-file proposals from different agents are flagged as conflicts.
- Security, QA, and code-review roles are reported as quality gates; missing or incomplete reviews prevent a ready-for-release recommendation.
- Patch proposals still require separate human review and explicit application through `scripts/apply_agent_proposals.py`.
- The workflow never authorizes `main` changes, merging, or deployment. The human must review the PR and explicitly merge it in GitHub.
- The supervisor cannot commit, push, merge, deploy, change secrets, or directly write repository files. The default CLI report goes to stdout and does not create a file in the repository.

## Limits

- Maximum 24 tasks per generated plan.
- Project brief maximum 24,000 serialized characters.
- Agent registry maximum 12,000 serialized characters.
- Worker concurrency remains limited by the independent team runner (1–8).
- The supervisor uses configured model inference and may incur provider costs. Dry preview makes no model calls.

## Validation

Run the repository's Python test suite / GitHub Actions checks. Supervisor tests use a fake invoker and do not call paid model endpoints.
