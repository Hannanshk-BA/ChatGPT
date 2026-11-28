# Product Requirements Document — AI Engineering Toolkit

**Version:** 0.13  
**Status:** Gate A audience decision recorded; remaining scope decisions pending  
**Date:** 2026-11-28  
**Product:** AI Engineering Toolkit  
**Related architecture:** [Reference Platform Architecture v1](reference-platform-architecture.md)  
**Governance:** Human-governed control plane; OSI-approved dependencies only

## 1. Product summary

The AI Engineering Toolkit helps a human project owner plan, coordinate, validate, and review software-engineering work produced by independent specialist AI agents. It aims to make complex application delivery more structured and auditable without giving AI agents authority to approve their own work, merge code, or deploy software.

The current implementation is a Python CLI and GitHub-based workflow. The selected product direction is a hybrid: a hosted dashboard paired with a locally installed execution agent. This is a product decision, not a claim that either component is already implemented.

## 2. Problem statement

Software projects require coordinated product planning, architecture, UI/UX design, frontend and backend implementation, security review, QA, and code review. Running these activities across separate AI requests can create fragmented context, duplicated work, conflicting changes, unclear status, and weak approval boundaries.

The toolkit should provide a consistent workflow that:
- decomposes a project brief into dependency-aware specialist tasks;
- makes task ownership, dependencies, risk, and approval gates visible;
- collects independent specialist outputs into one reviewable report;
- validates selected code proposals in an isolated workspace;
- preserves human control over scope, architecture, implementation, merge, and release.

## 3. Users and roles

The product serves solo developers first while supporting a progression to small teams, agencies/consultants, and internal engineering teams. The following roles are proposed across those segments:

| Role | Primary goal | Permissions |
|---|---|---|
| Project owner | Define project, approve gates, inspect progress, decide release | Full project administration and approval authority |
| Contributor | Supply context, review assigned work, comment on proposals | Project-scoped access as granted by owner |
| Reviewer | Assess design, code, security, quality, or release evidence | View project review materials, comment, provide feedback, and record review decisions; cannot approve major gates, change project scope, merge, or release |
| Specialist agent | Perform bounded specialist analysis and propose work | Task-scoped inputs/outputs; no independent approval or release authority |
| Platform operator | Maintain service health and policy | Operational access separated from customer project content |

A single-maintainer deployment may combine owner, contributor, and reviewer responsibilities. The initial experience should be low-friction for a solo developer, while the underlying project and permission model should not block later team, agency, or company use. Role separation must be enforced server-side in a future hosted product, not merely hidden in the UI.

## 4. Product goals and success measures

### Goals
1. Make project scope, plan, progress, blockers, and decisions understandable from one workspace.
2. Coordinate independent specialist agents with explicit task contracts and dependencies.
3. Prevent unapproved work from being dispatched or treated as accepted.
4. Make proposed code changes reviewable and testable before a human applies them.
5. Provide evidence for quality, security, licence, and release decisions.
6. Keep provider routing and repository integrations replaceable.

### Proposed success measures
These are targets to validate, not current performance claims:
- Every planned task has an owner/agent, status, dependency list, risk label, and approval gate.
- Every proposal can be traced to a task and source project context.
- 100% of proposals selected for validation produce a recorded validation result or explicit failure.
- No agent-originated action can merge, deploy, change secrets, or approve its own gate.
- A project owner can identify blocked tasks, pending approvals, conflicts, and failed checks from the project overview without reading every worker transcript.

## 5. Core product workflow

1. Create a project and enter its problem, users, goals, constraints, and success criteria.
2. Review the generated scope summary and task plan.
3. Approve or reject scope, architecture, and design gates before dependent work proceeds.
4. Start approved specialist tasks and monitor their states.
5. Inspect consolidated results, assumptions, open questions, risks, and cross-agent conflicts.
6. Select specific patch proposals for isolated validation.
7. Review validation evidence and the actual diff.
8. Create or update a GitHub pull request.
9. Review mandatory CI and supply-chain evidence.
10. Make a human merge decision; make a separate human release/deployment decision.

## 6. Functional requirements

### Project and workspace management
- Create, rename, archive, and reopen projects subject to role permissions.
- Capture project brief fields: problem, target users, goals, non-goals, constraints, existing systems, and acceptance criteria.
- Show project status, last activity, active phase, pending approvals, blockers, and recent decisions.
- Keep projects and their artifacts isolated by owner/organization in any hosted deployment.
- Support user-selectable project data modes: hosted persistence or local-first/local-only storage, with clear disclosure of what data is stored, synchronized, and processed in each mode.

### Planning and orchestration
- Generate a structured task plan from an approved brief.
- Validate task IDs, agent IDs, dependencies, cycles, risk labels, and approval gates.
- Show dependency relationships and distinguish ready, blocked, in-progress, review, and completed tasks.
- Do not dispatch tasks whose required gate is not approved.
- Allow bounded concurrency and show provider/agent failures without silently dropping tasks.

### Specialist work
- Show each task's role, objective, inputs, expected outputs, acceptance criteria, dependencies, risk, and approval gate.
- Display worker status, result summary, assumptions, open questions, and output artifacts.
- Treat model output as untrusted data and validate it against contracts.
- Prevent workers from granting themselves tools or expanding permissions.

### Proposal review and validation
- Display proposed file changes, rationale, expected file hashes, and task provenance in a read-only diff viewer.
- Provide a controlled browser-based editing experience for authorized users, with explicit save/patch proposals, version checks, audit history, and re-validation before changes can be accepted.
- Detect conflicting proposals and stale updates.
- Require explicit human selection before isolated validation.
- Show validation commands, outcomes, rejected changes, and limitations.
- Never treat a passing validation report as approval to apply, merge, or deploy.

### Integrations and delivery
- Use a provider-neutral repository integration contract, with GitHub implemented first and GitLab/Bitbucket adapters added later without changing core project workflows.
- Display branch, PR, commit, and CI status when integration is configured.
- Surface test, secret scanning, code-quality, SBOM, licence, and vulnerability results.
- Keep merge and deployment actions under explicit human control.
- Never expose provider credentials in browser code, project briefs, logs, or agent context.

### Governance and audit
- Record approval events with actor, timestamp, gate, scope, and decision.
- Show why a task is blocked and which approval is outstanding.
- Keep an audit trail for plan changes, task dispatch, proposal selection, validation, PR links, and release decisions.
- Do not allow an agent or model to approve its own output or alter governance policy.

## 7. Non-functional requirements

### Security and privacy
- Server-side authorization for every project, task, artifact, integration, and approval operation.
- Tenant isolation before any multi-tenant hosted release.
- Least-privilege GitHub and provider credentials; encrypted secret storage in a future hosted service.
- HTTPS for remote provider endpoints.
- Protection against prompt injection, SSRF, path traversal, unsafe file handling, and cross-tenant data access.
- Minimize retained prompt and source content. Let users configure retention periods and request deletion on demand; define deletion propagation, backup expiry, and legal/security exceptions before hosted launch.

### Accessibility and usability
- Target WCAG 2.2 AA for the future web experience.
- Keyboard-operable navigation and controls, visible focus, semantic headings, accessible labels, and announced status changes.
- Never communicate status by colour alone.
- Support reduced motion, zoom, text resizing, and narrow mobile layouts.

### Reliability and performance
- Bounded timeouts, retries, concurrency, payload sizes, and provider rate limits.
- Idempotent handling for retried operations that may have side effects.
- Clear loading, empty, error, retry, offline, permission-denied, and success states.
- Preserve task and approval history across recoverable service restarts in a future hosted service.

### Portability and licensing
- OSI-approved open-source licences only for dependencies.
- Reject source-available, Commons-Clause, custom, field-of-use-restricted, unclear, and proprietary paid add-ons.
- Export project briefs, plans, reports, proposals, and audit records in PDF, Markdown, JSON, ZIP, HTML, and CSV formats.
- Avoid hard dependency on one model provider or Git hosting provider.

## 8. MVP scope proposal

### Include
- Project brief and project overview.
- Structured planning and dependency-aware task board.
- Specialist task execution and consolidated report.
- Approval gate visibility and event history.
- Proposal review and isolated validation.
- GitHub PR/CI evidence view.
- Responsive accessible web shell only after the CLI contracts are stable.

### Exclude from first hosted MVP
- Autonomous code merge or deployment.
- Direct production environment mutation.
- Unrestricted shell/browser access for agents.
- Marketplace for third-party agents or paid extensions.
- Billing, complex enterprise SSO, and multi-region hosting until core workflow and tenant model are validated.
- Automatic acceptance of security, licence, or high-risk exceptions.

## 9. Acceptance criteria

- [ ] A project owner can create a project brief and see a saved scope summary.
- [ ] A plan is validated for unique task IDs, valid agent IDs, acyclic dependencies, risk, and approval gates.
- [ ] Tasks behind unapproved gates remain blocked and are not dispatched.
- [ ] Task states, dependencies, outputs, failures, and blockers are visible.
- [ ] A user can inspect consolidated worker outputs and cross-agent file conflicts.
- [ ] A user explicitly selects proposals before isolated validation.
- [ ] Validation runs in a disposable workspace and reports checks and limitations.
- [ ] No agent can approve a gate, merge a PR, deploy, or change secrets.
- [ ] GitHub CI and supply-chain evidence are visible when the integration is enabled.
- [ ] All primary flows include loading, empty, error, retry, success, and permission-denied states.
- [ ] Core workflows are keyboard accessible and responsive.
- [ ] No dependency is introduced without OSI licence evidence and human approval.

## 10. Assumptions and open questions

These are deliberately unresolved; do not silently turn them into product decisions.

1. **Resolved for Gate A:** Hybrid platform — hosted dashboard with a local execution agent. The dashboard provides project management, visibility, approvals, and collaboration; the local agent performs bounded repository/workspace operations under explicit user authorization.
2. **Resolved for Gate A:** All four segments are in the target market, with solo developers and independent builders as the initial starting segment. Team, agency, and internal engineering workflows should be supported by the product direction without overloading the first-run solo experience.
3. **Resolved for Gate A:** Use a provider-neutral repository connector architecture, with GitHub implemented first. GitLab and Bitbucket are future adapters, not day-one MVP integrations.
4. **Resolved for Gate A:** Support both BYOK and platform-managed model access. The initial provider list, key-storage approach, billing/usage limits, and provider-specific terms remain implementation decisions requiring review.
5. **Resolved for Gate A:** Offer hybrid, user-selectable data handling. Users can choose hosted persistence or local-first/local-only handling, subject to clearly documented feature differences, data flows, synchronization behavior, retention, and deletion controls.
6. **Resolved for Gate A:** Initial hosting and operating budget target is USD $25–$100 per month. Treat this as a planning constraint, not a guaranteed operating-cost estimate; model provider usage separately and validate capacity, security, backups, and observability within the budget.
7. **Resolved for Gate A:** Plan for up to 5 active projects per user and up to 5 concurrent specialist agents per project. These are initial design targets, not performance guarantees; implementation must enforce limits and queue or reject excess work clearly.
8. **Resolved for Gate A:** A reviewer can view review materials, add comments and feedback, and record review decisions, but cannot approve major gates. The project owner retains final approval authority.
9. **Resolved for Gate A:** Include both a diff viewer and controlled browser-based editing in the product direction. The MVP must preserve explicit proposal review, version/conflict checks, audit history, and isolated re-validation; editing does not grant merge or release authority.
10. **Resolved for Gate A:** Export formats are PDF, Markdown, JSON, ZIP, HTML, and CSV. Retention is user-controlled, with deletion on demand. The exact configurable periods, deletion propagation, backup expiry, and any legally required exceptions must be specified before launch.

## 11. Human approval gates

- **Gate A — Scope:** Approve target users, product positioning, MVP and non-goals.
- **Gate B — Architecture:** Confirm this PRD aligns with the accepted reference architecture and approve unresolved platform decisions.
- **Gate C — Design:** Approve information architecture, screen inventory, interaction model, and design system.
- **Gate D — Implementation plan:** Approve prioritized backlog and release sequence.
- **Gate E — Release:** Approve security, accessibility, licence, quality, and operational evidence before release.
