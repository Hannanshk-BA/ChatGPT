# Multi-Agent Team Runner v1

## What this is

The team runner coordinates a sequence of specialist role calls. Each task is sent to the configured model endpoint with that agent's role instructions, task data, project context, and outputs from earlier completed tasks.

**Important architecture distinction:** v1 is sequential role orchestration through one configured model endpoint. It does not start eight independent model processes, run agents in parallel, or provide a persistent message bus. The same model may serve each role with different role instructions.

## Run modes

- Dry-run is the default. It validates the plan, resolves dependencies and approval gates, and prints which tasks are ready for a model call. No network request is made.
- Execution requires `--execute`.
- Any task with an unapproved `approval_gate` stops the pipeline at that gate.
- Tasks wait until their dependencies are marked `done` in the plan or completed earlier in the same run.
- Model outputs are validated and handed to later tasks as untrusted project context.
- An optional JSON run report can be written using `--output`.

## Examples

Preview the sample plan:

```bash
python scripts/run_team.py
```

Preview after approving the scope gate:

```bash
python scripts/run_team.py --approved-gate scope
```

Execute after configuring a local model endpoint and explicitly approving each required gate:

```bash
AI_TOOLKIT_MODEL=<your-local-model-id> python scripts/run_team.py \
  --approved-gate scope --approved-gate design --approved-gate architecture \
  --approved-gate implementation --execute --output artifacts/team-run.json
```

Remote model execution additionally requires `--allow-remote-endpoint` and an HTTPS endpoint. Review model terms, privacy, and inference costs before sending project data.

## Safety boundaries

- No agent receives shell, GitHub, browser, filesystem-write, deployment, or secret access.
- The runner does not edit the plan or change task status.
- The runner does not treat model output as approval.
- Human approval is supplied explicitly through command-line gate flags; this is a local operator declaration, not a cryptographically signed approval record.
- Model outputs are untrusted and are validated only for response shape, not correctness.
- No retries or parallel calls are made automatically.
- The runner stops at the first unapproved gate in plan order.
- No persistent shared memory or cross-run state is implemented yet.

## Current limitations

This is a controlled MVP for sequential analysis and planning. Actual coding agents with restricted file patches, GitHub PR creation, parallel execution, durable approvals, and audit logs are future phases and must be added as separate permissioned capabilities.
