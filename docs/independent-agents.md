# Independent Coding Agents v1

## What independent means

Each ready specialist task receives its own model request, role file, task payload, and bounded context. Tasks in the same dependency wave are dispatched concurrently. Dependent tasks wait for earlier outputs. If one worker fails or returns invalid structured output, other tasks in the same wave are still collected. Successful outputs remain in the report, the failed task is marked `failed`, and tasks that depend on it are marked `blocked-by-dependencies`. The report includes a `failed_count`; exception messages are not persisted to avoid leaking provider/request details.

The default adapter can send these requests to the same configured model endpoint/model. These are independent worker sessions and request contexts, not necessarily different model vendors or model weights. Per-agent model routing is a future enhancement.

## Code change proposals

Coding agents return structured file patch proposals:
- `create`: create a new file that does not exist.
- `update`: replace a file only if its current SHA-256 matches the proposal.
- Deletes are unsupported.
- At most 20 patches per worker; each patch is limited to 100 KB.
- Paths must be relative and remain inside the workspace.

Workers have no filesystem, shell, GitHub, browser, or deployment tools. They cannot write directly. Proposals are saved in a JSON report for review.

## Run

Preview without model calls:

```bash
python scripts/run_independent_team.py --approved-gate implementation
```

Execute independent workers concurrently:

```bash
AI_TOOLKIT_MODEL=<your-model-id> python scripts/run_independent_team.py \
  --approved-gate implementation --execute --workers 4
```

The default report path is `artifacts/agent-proposals.json`. Remote endpoints require HTTPS and `--allow-remote-endpoint`. Review provider privacy, model licence/terms, and inference costs before sending code or project data.

## Review and apply

Inspect the proposal report and select task IDs:

```bash
python scripts/apply_agent_proposals.py artifacts/agent-proposals.json \
  --task-id frontend-implementation
```

The script prints selected proposals and requires typing `APPLY`. Only selected task IDs are applied. Before writing, the applier checks every selected patch, rejects paths proposed by multiple selected tasks, and verifies all update hashes. A conflict or stale hash stops the entire selected batch before the first file is written. Updates require the exact SHA-256 from proposal time, preventing stale overwrites. Review the resulting diff and run tests before committing. This only changes the local workspace; it does not push, merge, or deploy.

## Safety

- Approval gates must be explicitly supplied for the run.
- Independent tasks can run concurrently; dependent tasks wait for outputs.
- Model output is never approval.
- Patches are proposals until a human explicitly applies them.
- No deletes, shell commands, package installs, secrets, migrations, CI permission edits, commits, pushes, merges, or deployments are available to workers.
- Model output is untrusted and requires correctness, security, licence, and scope review.
- Selected patch batches are preflighted; duplicate cross-agent paths and stale updates reject the batch before writes begin.
