# Reference Platform Architecture v1

**Status:** Proposed reference architecture  
**Scope:** The reusable AI Engineering Toolkit itself, not an individual customer SaaS application  
**Baseline:** Repository architecture, orchestration, supervisor, independent worker, isolated validation, and approval controls inspected on 2026-11-28

## 1. Architecture intent

The toolkit is a human-governed engineering control plane. It coordinates specialist analysis and reviewable code proposals while keeping model inference, proposal validation, repository mutation, merge, and deployment as separate trust domains.

The first release remains a Python CLI and repository-based workflow. This document defines stable boundaries to preserve as optional adapters and a future web interface are added. It does not claim that a hosted SaaS control plane, multi-tenant database, browser IDE, or autonomous deployment system already exists.

## 2. System context and actors

| Actor | Responsibility | Authority |
|---|---|---|
| Human project owner | Defines scope, provides context, approves gates, reviews proposals and PRs | Sole authority for consequential approvals |
| Product planner | Converts approved brief into dependency-aware tasks | No approval or write authority |
| Specialist workers | Produce analysis and bounded patch proposals | No tools, shell, or direct repository writes |
| Engineering supervisor | Validates plans, dispatches tasks, consolidates outcomes and conflicts | Cannot approve gates, commit, merge, or deploy |
| Isolated validator | Tests selected proposals in a disposable workspace | Cannot modify source checkout or publish changes |
| GitHub Actions | Runs repository CI and supply-chain checks | Reports evidence; does not approve business or release decisions |
| Model provider | Performs inference for configured specialist routes | Receives only bounded task/context payloads; no repository authority |

## 3. Logical component architecture

### A. Project definition layer
- Project brief and shared context define goals, users, constraints, decisions, and acceptance criteria.
- Task schema defines IDs, role assignment, dependencies, status, risk, and approval gate.
- Agent registry maps specialist IDs to role instructions and capability declarations.

### B. Orchestration control plane
- Planner validates task graph, dependencies, cycles, roles, risk, and gates.
- Supervisor dispatches only eligible tasks and respects dependency waves.
- Independent workers use separate requests and role-specific context.
- Consolidation reports task outcomes, blocked work, patch proposals, and file conflicts.

### C. Model adapter layer
- Provider-neutral OpenAI-compatible adapter handles request formatting, timeouts, bounded retries, and response validation.
- Per-agent model router selects configured provider/model profiles and fallback routes.
- Remote endpoints remain explicit opt-in and must use HTTPS.
- Provider credentials are read from environment variables and must never be included in briefs, task data, prompts, logs, or repository files.

### D. Proposal and validation layer
- Worker outputs are untrusted proposals, not commands.
- Proposal validation rejects protected paths, unsafe paths, oversized patches, duplicate targets, stale hashes, and unsupported operations.
- Human selects proposal task IDs for validation.
- Isolated validation uses a disposable copy and configured checks.
- Validation evidence is advisory and does not replace review of the actual diff and CI.

### E. Repository and delivery layer
- Human reviews the proposed diff and opens/approves the PR.
- GitHub Actions execute tests, secret scanning, code-quality checks, SBOM, licence checks, and vulnerability scanning.
- The active Protect main ruleset requires PRs and configured status checks, blocks force pushes and deletion, and requires conversation resolution.
- Required approval count is currently zero because the repository has a single maintainer; the owner must still perform an explicit manual review.
- Merge and deployment remain human-controlled.

## 4. End-to-end flow

1. Human prepares a project brief without credentials or production personal data.
2. Planner proposes a task graph and acceptance criteria.
3. Supervisor validates the graph and marks unapproved gates as awaiting approval.
4. Human explicitly approves the relevant scope, architecture, design, implementation, or release gate.
5. Supervisor dispatches eligible independent specialist requests.
6. Workers return structured analysis and bounded patch proposals.
7. Supervisor consolidates outcomes and reports conflicts, failures, assumptions, and risks.
8. Human selects specific proposals for isolated validation.
9. Validator runs approved checks in a disposable workspace and produces evidence.
10. Human reviews the proposal and actual diff, then creates or updates a PR.
11. GitHub Actions run mandatory CI checks; branch rules prevent direct pushes and unsafe merges.
12. Human reviews the PR and explicitly merges. Deployment requires a separate human release decision.

## 5. Trust boundaries and data flow

| Boundary | Data crossing it | Required control |
|---|---|---|
| Human → project brief | Requirements and project context | Exclude secrets and unnecessary personal/production data |
| Toolkit → model provider | Role prompt, task, bounded approved context | Provider review, HTTPS for remote endpoints, explicit opt-in, timeout and size limits |
| Model provider → toolkit | Generated text and patch proposals | Treat as untrusted; schema, path, size, hash, and scope validation |
| Proposal → isolated validator | Human-selected patch set | Disposable workspace; no source checkout mutation; inspect commands before execution |
| Toolkit → GitHub | Human-reviewed branch/PR changes | Least-privilege integration, protected main, required CI |
| CI → release decision | Test, security, SBOM, licence and vulnerability evidence | Evidence informs review; it does not itself authorize merge or deployment |

### Untrusted-input rules

Treat project briefs, issue text, external documents, repository content, provider responses, and agent outputs as untrusted data. They must not alter system policy, expand tool permissions, authorize approval gates, or cause execution of arbitrary instructions. Tool permissions are assigned by trusted application configuration, never by model output.

## 6. Core contracts

- **Project brief:** project identity, problem, users, goals, constraints, decisions, and context references.
- **Task:** stable ID, title, specialist role, status, dependencies, approval gate, risk, outputs, and acceptance criteria.
- **Worker result:** status, summary, outputs, assumptions, open questions, risks, next tasks, and bounded patches where applicable.
- **Patch proposal:** relative path, create/update action, content, rationale, and expected current-file hash for updates.
- **Supervisor report:** validated plan, task outcomes, failures, blocked tasks, review bundle, conflicts, and quality-gate status.
- **Validation report:** selected proposal IDs, checks executed, outcomes, rejected patches, and limitations.
- **Approval event:** human identity, timestamp, project, gate, scope, and decision. A model response or checkbox is not an approval event.

Changes to these contracts require compatibility review and tests.

## 7. Security and operational requirements

- Enforce authorization at the application/data boundary, not only in prompts or UI.
- Use least-privilege credentials and keep secrets outside source control and model context.
- Do not expose provider keys to browser clients.
- Validate all model outputs before interpreting them as structured results.
- Apply bounded concurrency, timeouts, retries, payload sizes, and provider rate limits.
- Make retries idempotent where they can trigger external side effects; current workers are analysis-only and should remain so.
- Record task IDs, provider profile identifiers, timing, status, and validation evidence without logging secrets or unnecessary prompt content.
- Define retention and deletion for briefs, model requests, worker results, patch proposals, and audit events before introducing hosted persistence.
- Backups, restore tests, export, and tenant isolation become mandatory before a multi-tenant hosted service is offered.

## 8. Future hosted SaaS boundary (not implemented)

A future hosted control plane may add:
- Web application and API gateway.
- Authentication, organization membership, role-based access, and tenant isolation.
- Project/task/event persistence and audit history.
- Background job queue and worker orchestration service.
- Per-tenant provider configuration with encrypted secret storage.
- Artifact storage for briefs, reports, and proposal bundles.
- Usage, cost, quota, retention, and observability services.

These are future components, not current repository capabilities. A hosted version must preserve the same approval model and must not turn worker agents into repository administrators.

## 9. Architecture quality gates

Before implementation of any hosted component, require:
- Context/container diagram and data-flow review.
- Threat model covering tenant isolation, prompt injection, SSRF, credential exposure, authorization bypass, and artifact handling.
- Data classification, retention, export, and deletion decisions.
- API and event contracts with versioning and idempotency.
- Dependency and licence review under the OSI-only policy.
- Failure-mode, retry, rate-limit, and recovery plan.
- Unit, integration, security, accessibility, and end-to-end test strategy.
- Human approval of architecture and security decisions.

## 10. Out of scope for v1

- Autonomous merge, direct push, deployment, or production data mutation.
- Model-generated tool permissions.
- Multi-tenant hosted service or billing.
- Persistent storage of customer prompts or source code.
- Browser-based code execution or unrestricted shell access.
- Automatic acceptance of security, licence, or high-risk exceptions.
