# Supervisor-to-Validation Bridge

This bridge connects the engineering supervisor's consolidated review bundle to the isolated patch validation pipeline. It does not apply proposals to the source checkout or authorize merge/deployment.

## Run

First generate a supervisor report using the documented human-approved gates:

```bash
python scripts/run_supervisor.py --brief ./my-project-brief.json \
  --execute --approved-gate implementation --output ./review/supervisor-report.json
```

Inspect the report and choose the task IDs whose proposals you want to validate. Then run:

```bash
python scripts/validate_supervisor_report.py ./review/supervisor-report.json \
  --task-id frontend-implementation \
  --task-id backend-api \
  --report ./review/validation-report.json
```

The bridge reads only `review_bundle.proposal`, checks that each selected task ID exists, and delegates to the existing isolated validator. Selected proposals are applied only in a disposable copy. Cross-agent conflicts, protected paths, stale update hashes, and unsafe validation command configuration are rejected by the underlying validator.

## Approval boundaries

- Supervisor output is a proposal bundle, not permission to apply code.
- The human explicitly selects each task ID for isolated validation.
- The validator does not modify the source checkout, create commits, push branches, open PRs, merge, or deploy.
- A passing validation report is evidence only for the configured commands; it is not a substitute for reviewing the diff, GitHub Actions, security, accessibility, or release gates.
- Review validation commands before running them because they execute project tooling in the disposable workspace.
