# Open-Source AI Engineering Toolkit

A reusable, human-governed engineering framework for designing, building, testing, securing, and reviewing production-quality SaaS applications with AI-assisted specialist workflows.

## Goals

- Build complete applications, not isolated screens or code snippets.
- Coordinate specialist roles across product, architecture, design, frontend, backend, security, QA, and review.
- Keep decisions, assumptions, risks, and acceptance criteria visible.
- Require human approval before consequential repository changes, dependency additions, secrets changes, merges, or deployments.
- Prefer self-hostable infrastructure and software with OSI-approved open-source licences.
- Keep provider-specific instructions optional; the core workflow is tool-agnostic.

## Start here

1. Read [AGENTS.md](AGENTS.md) for operating rules.
2. Read [the workflow](docs/workflow.md) for the delivery lifecycle and approval gates.
3. Read [the architecture standard](standards/architecture.md) and [design system standard](standards/design-system.md).
4. Use the role files in [agents/](agents/) to delegate specialist reviews or work.
5. Review the [technology catalogue](docs/technology-catalogue.md) and structured [tool inventory](catalogue/tools.json).
6. Read the [orchestration guide](docs/agent-orchestration.md), [agent registry](orchestration/agents.json), and [runtime adapter guide](docs/runtime-adapter.md).
7. Use [the licence policy](standards/licensing.md) before adopting any tool, library, model, template, or asset.

## Specialist roles

| Role | Responsibility |
|---|---|
| Product planner | Requirements, user journeys, scope, acceptance criteria |
| Architect | System boundaries, data flow, technical decisions |
| UI/UX designer | Information architecture, visual system, responsive behaviour |
| Frontend engineer | Accessible, responsive, resilient interfaces |
| Backend engineer | APIs, business logic, data, integrations |
| Security reviewer | Threat modelling, secure defaults, vulnerability review |
| QA engineer | Unit, integration, end-to-end and regression strategy |
| Code reviewer | Correctness, maintainability, risk and release readiness |

These are role definitions. The independent worker pool gives each task a separate model request and can route roles to different configured OpenAI-compatible endpoints and models.

## Repository structure

```text
agents/        Specialist role instructions
catalogue/     Structured technology inventory
docs/          Workflow, orchestration, and runtime guides
policies/      Approval and change-control policies
orchestration/ Agent registry, task contracts, and shared project context
runtime/       Model adapters, per-agent router, and independent worker pool
scripts/       Local validation, planning, and agent runner utilities
standards/     Engineering, design, security, testing and licence standards
templates/     Reusable briefs and decision records
tests/         Tests for toolkit utilities
```

## Local validation and planning

Run `python scripts/verify_catalogue.py` to validate local catalogue metadata.

Run `python scripts/orchestrate.py` to validate the example work plan and print tasks that are ready, blocked by dependencies, or awaiting human approval. Supply a different plan with `--plan path/to/plan.json`; record an explicitly approved gate with `--approved-gate scope`.

## Runtime adapter

Run `python scripts/run_agent.py --task-id define-product-scope` for a dry-run prompt preview. Add `--execute` only after configuring a trusted OpenAI-compatible endpoint and reviewing the data/privacy/cost implications. Remote endpoints require HTTPS and `--allow-remote-endpoint`. The model has no tools or repository write access. See [runtime adapter guide](docs/runtime-adapter.md).

## Sequential specialist team runner

Run `python scripts/run_team.py` to preview the example multi-role workflow. The runner uses one configured model endpoint sequentially with different specialist role instructions; it is not eight separate autonomous model processes. It stops at unapproved approval gates. Add `--execute` only after reviewing endpoint privacy, model terms, and inference costs. See [team runner guide](docs/multi-agent-team-runner.md).

## Independent coding agents

Run `python scripts/run_independent_team.py` to preview independent specialist workers. Add `--execute` to send separate role-specific requests concurrently; dependency waves are respected. Configure per-agent providers/models in a private routing JSON file based on [the example](orchestration/model-routing.example.json). Run `python scripts/run_independent_team.py --check-providers` to probe configured provider profiles before executing agents. Coding agents return create/update patch proposals rather than writing files directly. Failed workers no longer discard successful independent results: failed tasks are recorded and their dependents are blocked. Review and apply selected proposals with `python scripts/apply_agent_proposals.py <proposal-file> --task-id <task-id>`, which requires typing `APPLY`. Protected paths, cross-agent file conflicts, and stale updates are rejected before any selected patch in the batch is written. See the [independent agents guide](docs/independent-agents.md), [per-agent routing guide](docs/per-agent-model-routing.md), and [provider runtime guide](docs/provider-runtime.md), and [provider failover guide](docs/provider-failover.md).

## Engineering supervisor

Run `python scripts/run_supervisor.py --brief path/to/project-brief.json` for a no-call preview. Add `--execute` to have the product-planner route create a validated task plan and coordinate approved specialist workers. Every planned task requires an explicit approval gate; use repeated `--approved-gate` flags to authorize only the stages you are ready to run. The supervisor consolidates the plan, proposals, failures, blocked tasks, cross-agent patch conflicts, and security/QA/code-review gate status into one report. It prints to stdout by default and does not write into the repository unless `--output` is explicitly supplied. It cannot apply patches, commit, push, merge, or deploy; the human reviews and merges any PR. See the [engineering supervisor guide](docs/engineering-supervisor.md).

## Isolated patch validation

Run `python scripts/validate_agent_workspace.py <proposal-file> --task-id <task-id>` to apply selected proposals in a disposable copy and run the commands in `.ai-toolkit-validation.example.json`. The source checkout is not modified. Configure project-specific formatting, lint, type, unit, integration, build, accessibility, and E2E commands in a reviewed validation config. See [isolated validation guide](docs/isolated-validation.md).

For end-to-end supervisor integration, run `python scripts/validate_supervisor_report.py <supervisor-report> --task-id <task-id>` to select proposals directly from the supervisor's consolidated review bundle and validate them in the same disposable workspace. See [the supervisor validation bridge guide](docs/supervisor-validation-bridge.md).

## Important execution boundary

A GitHub connection alone does not provide a running terminal, browser preview, local development server, or test runner. Run the scripts and tests in an approved local/Codex environment or CI runner. Treat model output as untrusted analysis, not evidence that code was changed or tests passed.

## Licence

The toolkit's own licence is MIT. Third-party tools, dependencies, models, fonts, icons, images, and templates retain their own licences and must be assessed independently. See [standards/licensing.md](standards/licensing.md).
