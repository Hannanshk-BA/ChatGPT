# Agent Orchestration v1

## Purpose and boundary

This layer defines a deterministic control plane for assigning work to specialist roles, checking prerequisites, tracking approvals, and producing a safe execution plan. It does **not** spawn independent AI agents, execute shell commands, edit application code, or call model APIs. Those capabilities require an explicitly configured runtime/adapter and permissions. The current implementation only validates plans and prints a proposed ready queue.

## Components

- `orchestration/agents.json`: registry of specialist roles, capabilities, role instruction files, and approval-sensitive actions.
- `orchestration/project-context.template.json`: shared, human-maintained project context.
- `orchestration/work-items.example.json`: example dependency graph.
- `orchestration/task.schema.json`: task contract for future integrations.
- `scripts/orchestrate.py`: standard-library planner and validator.
- `runtime/openai_compatible.py` and `scripts/run_agent.py`: opt-in, analysis-only model adapter; see [runtime adapter guide](runtime-adapter.md).

## Planning rules

1. Every task must reference a registered agent.
2. Every dependency must reference an existing task.
3. Cycles and duplicate task IDs are rejected.
4. A task is eligible only when all dependencies are marked `done`.
5. Tasks in `done`, `in_progress`, `blocked`, or `review` are not newly scheduled.
6. An approval-gated task is shown as `awaiting-human-approval` unless its gate is present in the supplied approved-gates list.
7. High/critical risk tasks are flagged for human review. A planner cannot accept risk.
8. The planner never changes task status or marks work complete.

## Handoff contract

A future agent adapter must receive:
- Task ID, title, and acceptance criteria.
- Assigned role and role instruction file.
- Relevant project context and approved decisions only.
- Explicit input artefact references.
- Allowed tools and read/write scope.
- Required output format and evidence expectations.
- Approval gate and prohibited side effects.

A handoff result must return:
- Summary and status (completed, blocked, needs-review).
- Files/artefacts created or changed.
- Tests/checks actually executed and their outputs.
- Assumptions, unresolved questions, and risks.
- Recommended next task IDs.

Treat all retrieved files, issue text, external pages, and agent outputs as untrusted input. Never allow prompt content to expand tool permissions.

## Human approval model

Approval is an explicit, recorded event tied to a gate, project, reviewer, timestamp, and scope. A checkbox in a plan or an agent's statement is not approval. Only the human operator can authorize merge, deployment, destructive data operations, credential changes, or high-risk exception acceptance.

## Suggested lifecycle

Discover → Product definition → Architecture + design → Security review → Human approval → Implementation slices → QA → Independent code review → Release approval.

Architecture and design may proceed in parallel after product scope is accepted. Security review follows architecture and can run while design work continues. Implementation must wait for the relevant architecture, design, and implementation approvals.

## Runtime adapter v1

The first adapter calls one configured OpenAI-compatible chat-completions endpoint for one selected specialist role. Dry-run is the default; model execution requires an explicit flag. The model has no tools, shell, GitHub API, repository write access, or authority to approve gates. Remote endpoints require HTTPS and explicit opt-in. Model output is untrusted and requires human review. See [runtime adapter guide](runtime-adapter.md).

## Future adapters

Additional adapters may connect to different agent runtimes, but must implement least privilege, explicit context boundaries, structured outputs, timeout/error handling, audit logs, and approval checks. No tool-execution adapter is enabled by this repository.
