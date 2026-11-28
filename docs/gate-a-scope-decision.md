# Gate A — Product Scope Decision

**Status:** Partially approved by product owner  
**Decision date:** 2026-11-28

## Confirmed target audience

The product will serve:
1. Solo developers and independent builders.
2. Small software development teams.
3. Software agencies and consultants.
4. Internal engineering teams in companies.

**Go-to-market and experience priority:** Start with solo developers and independent builders. The initial experience should be simple and useful for one person, while preserving a path to collaboration, role separation, and organization-level controls for the other segments.

This does not mean all team and enterprise capabilities must be built in the first release. The product model should avoid decisions that make those later segments impractical.

## Scope principles

- A solo user can create and manage a project without inviting members or configuring an organization.
- Projects, tasks, approvals, proposals, validation evidence, and audit events have explicit ownership and provenance.
- Collaboration roles can be introduced without changing the core project/task model.
- Team and agency features should be added when validated by real workflows, not assumed to be MVP requirements.
- Enterprise SSO, advanced policy administration, and multi-region hosting remain outside the first MVP unless separately approved.
- Human approval authority remains explicit; agents never gain approval or release authority.

## Proposed MVP

### Must have
- Project creation and structured project brief.
- Project overview showing current phase, next action, blockers, and pending approvals.
- Dependency-aware plan and task list.
- Specialist agent orchestration with visible task ownership and status.
- Consolidated agent report with assumptions, risks, failures, and conflicts.
- Human approval gates and auditable decisions.
- Patch proposal review and isolated validation.
- GitHub PR and required CI evidence.
- Export of core project artifacts.
- Accessible responsive experience for desktop and mobile web if web is selected as the first UI platform.

### Not in the first MVP
- Autonomous merge, deployment, or production changes.
- Public agent marketplace or paid extensions.
- Complex enterprise SSO and multi-region infrastructure.
- Advanced billing, chargeback, and organization-wide analytics.
- Unrestricted agent shell/browser access.
- Multiple repository providers unless required by first validated customer workflows.

## Product positioning

**Working positioning:** A human-governed AI engineering workspace that coordinates specialist agents from project brief through validated, reviewable software changes.

It is not an autonomous software developer that can independently approve, merge, or release code.

## Confirmed platform decision

**Hybrid — hosted dashboard with local execution agent.** The hosted dashboard is the control and collaboration surface for project setup, planning, task status, approvals, reports, and audit history. A locally installed execution agent performs bounded operations against the user's authorized repository and workspace. The local agent must authenticate securely to the hosted service, receive only scoped tasks, and return structured results; it must not bypass human approval gates or gain autonomous merge/deployment authority.

This choice creates explicit design requirements for secure device enrollment, agent-to-cloud authentication, outbound connectivity, task leasing, local workspace isolation, revocation, offline/reconnect behavior, and version compatibility. These details require architecture review before implementation.

## Still pending explicit decisions

1. Repository integration: GitHub-only for MVP, or provider-neutral connector contract from day one.
3. Model access: bring-your-own API keys, platform-managed provider access, or both.
4. Project data handling: local-only, hosted persistence, or user-selectable modes; define retention and deletion.
5. MVP operating budget and hosting constraints.
6. Initial usage envelope: expected project size and concurrent specialist tasks.

Do not infer or silently decide these items. They affect security architecture, operating cost, onboarding, and product design.

## Approval record

- Target audience: **Approved — all four segments, solo-first**
- Platform: **Approved — hybrid hosted dashboard + local execution agent**
- Solo-first experience with team-ready foundations: **Approved as product direction**
- Proposed MVP scope: **For review; not yet fully approved**
- Platform, provider, data-handling, and operating constraints: **Pending**
