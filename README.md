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
6. Use [the licence policy](standards/licensing.md) before adopting any tool, library, model, template, or asset.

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

These are role definitions, not a claim that independent agents are automatically running. The orchestrator or human operator assigns work and consolidates results.

## Repository structure

```text
agents/       Specialist role instructions
catalogue/    Structured technology inventory
docs/         Workflow and reusable project artefacts
policies/     Approval and change-control policies
scripts/      Local validation utilities
standards/    Engineering, design, security, testing and licence standards
templates/    Reusable briefs and decision records
tests/        Tests for toolkit utilities
```

## Catalogue validation

Run `python scripts/verify_catalogue.py` to validate local catalogue metadata. This is a fail-closed check against a small reviewed SPDX allowlist; it does not fetch upstream licences or replace a version-specific human review.

## Important execution boundary

ChatGPT's GitHub connection can help inspect and edit repository content when the connected workflow permits it. A GitHub connector alone does not provide a running terminal, browser preview, local development server, or test runner. Execute builds and tests through an approved Codex environment, a local environment, or CI runner. Treat CI output as evidence; do not claim tests passed unless they were actually run.

## Licence

The toolkit's own licence is MIT. Third-party tools, dependencies, models, fonts, icons, images, and templates retain their own licences and must be assessed independently. See [standards/licensing.md](standards/licensing.md).
