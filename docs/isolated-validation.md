# Isolated Agent Patch Validation

The validation pipeline keeps proposal application away from the source checkout and from `main`.

## Run

Create a proposal report with the independent team, then select the task IDs you have reviewed:

```bash
python scripts/validate_agent_workspace.py artifacts/agent-proposals.json \\
  --task-id frontend-implementation \\
  --task-id backend-api
```

The script copies the project into a disposable temporary workspace, excluding Git metadata, common caches/build outputs, `.env*` files, credential directories, and common private-key file suffixes. It preflights and applies only the selected proposals in that copy. Cross-agent path conflicts, protected paths, and stale update hashes stop the pipeline before validation.

Validation commands are read from `.ai-toolkit-validation.json`. Each command is an argv array, not a shell string; commands run with `shell=False`, a per-command timeout (maximum 15 minutes), and a restricted environment that omits API keys and other inherited secrets. Configure commands appropriate to the project (format, lint, type-check, unit, integration, build, accessibility, or E2E).

The default example runs Python unittest discovery. Copy and adapt it for each project. Do not add secrets to command arguments or config files. Validation commands execute project tooling, so review the config before running it.

## Output and approval

The JSON report records changed paths, each command and its result, and an overall pass/fail. The source checkout is not modified; the report explicitly records this boundary. Use `--report path/to/report.json` to save the report. Use `--keep-workspace` only when you need to inspect the disposable copy; it is retained under `artifacts/validation-workspace`.

A passing local validation is not a GitHub Actions check and does not create a commit or PR. Review the resulting report and diff, then make a separate human-approved commit/PR through the normal repository workflow. Nothing in this script can push, merge, or deploy.
