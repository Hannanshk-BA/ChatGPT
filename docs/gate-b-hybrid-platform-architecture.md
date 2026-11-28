# Gate B — Hybrid Platform Architecture Proposal

**Version:** 1.0  
**Status:** Approved by human product owner; implementation decisions remain open  
**Date:** 2026-11-28  
**Scope:** AI Engineering Toolkit hosted dashboard and local execution agent  
**Inputs:** Approved Gate A decisions; Reference Platform Architecture v1; ADR-001  
**Governance:** Human approval required; OSI-approved dependencies only

## 1. Executive summary

Adopt a hybrid control-plane/ execution-plane architecture:

- **Hosted control plane:** browser dashboard, authenticated API, project and approval records, orchestration, provider routing, repository metadata, audit events, usage controls, and hosted-mode artifacts.
- **Local execution plane:** a locally installed agent enrolled to one user/workspace, which performs explicitly authorized repository and workspace operations on the user's machine.
- **Specialist workers:** bounded model-driven tasks coordinated by the hosted orchestrator; workers receive scoped context and return structured results or patch proposals. They do not receive independent merge, deployment, approval, or unrestricted machine authority.
- **Human authority:** the project owner approves gates, chooses proposals, reviews changes, and makes merge/release decisions. Reviewers can comment and record review decisions but cannot approve major gates.

This proposal defines logical boundaries and protocols, not a final cloud vendor or technology stack. Those choices remain subject to cost, security, licence, and operational validation.

## 2. Approved product constraints

| Decision | Architecture consequence |
|---|---|
| Solo-first; teams, agencies, internal teams supported | Single-user onboarding; organization and role model must extend without replacing project ownership |
| Hosted dashboard + local execution agent | Separate cloud control plane from local execution plane |
| Provider-neutral repository design; GitHub first | Stable repository contract plus GitHub adapter; future GitLab/Bitbucket adapters |
| BYOK and platform-managed model access | Credential vault boundary and provider-routing policy; no browser-held secrets |
| User-selectable hosted or local-first/local-only data | Explicit per-project storage mode and data-flow enforcement |
| USD $25–$100/month initial infrastructure target | Small managed footprint, bounded workloads, measured usage; no weakened security controls |
| 5 active projects/user; 5 concurrent agents/project | Enforced quotas, bounded queue, backpressure and visible task states |
| Reviewer comments/review decisions only | Server-side RBAC; owner-only major gate approval |
| Diff viewer and controlled browser editor | Versioned proposals, conflict detection, audit trail and isolated re-validation |
| PDF, Markdown, JSON, ZIP, HTML, CSV exports | Export service with permission checks and secret redaction |
| User-controlled retention and deletion on demand | Retention scheduler, deletion workflow, backup expiry disclosure and completion evidence |

## 3. System context

### Actors
- **Project owner:** creates projects, configures integrations and storage mode, approves gates, selects proposals, and controls merge/release decisions.
- **Reviewer:** views review artifacts, comments, and records review decisions; cannot approve major gates or merge/deploy.
- **Contributor:** receives explicitly granted project-scoped capabilities.
- **Platform operator:** maintains service health with operational access separated from customer content.
- **Local agent:** executes narrowly scoped operations on an enrolled machine.
- **Specialist agent:** performs a named role's bounded analysis and returns structured outputs.

### Context diagram

```mermaid
flowchart LR
  Owner[Project owner] --> Web[Hosted dashboard]
  Reviewer[Reviewer / contributor] --> Web
  Web <--> API[Hosted API and control plane]
  API <--> DB[(Control metadata and audit store)]
  API <--> Queue[Task queue and scheduler]
  Queue <--> Orchestrator[Orchestrator and supervisor]
  Orchestrator <--> Models[Model provider adapters]
  Orchestrator <--> Repo[Repository provider adapters]
  Local[Local execution agent] <--> API
  Local --> Workspace[Authorized local repository/workspace]
  Orchestrator --> Artifacts[(Hosted artifact store)]
  Local -->|Local-mode results only when user authorizes sync| API
```

The diagram is logical. A deployment may combine small services initially, but must preserve the trust boundaries and contracts.

## 4. Logical containers and responsibilities

### 4.1 Hosted dashboard
- Project overview, brief editor, plan/task board, approval inbox, agent activity, reports, diff viewer, controlled editor, integration settings, usage view, audit history, export and retention controls.
- UI visibility is not authorization: every operation is checked by the API.
- No provider or repository secret is shipped to browser code.
- Clearly indicate project storage mode and whether content is local, synchronized, or hosted.

### 4.2 API and identity boundary
- Authenticates users and enrolled local agents.
- Enforces project/organization membership and role permissions.
- Validates all request schemas, project ownership, quotas and state transitions.
- Issues short-lived, scoped credentials/tokens to local agents.
- Records security-relevant events and approval decisions.

### 4.3 Project and audit service
- Stores project metadata, configuration, task state, approval events, connector references, usage counters and audit records.
- Tenant/project ownership is explicit in every record.
- Append-only audit semantics for approval and security events; correction is a new event, not silent mutation.
- Stores no source code or prompt content for a local-only project unless a separately authorized action explicitly transfers it.

### 4.4 Orchestrator and task scheduler
- Validates dependency graphs, approval gates, risk and task contracts.
- Enforces no more than 5 active projects per user and 5 concurrent specialist agents per project at the initial target.
- Uses bounded queues, timeouts, retry budgets, idempotency keys and cancellation.
- Dispatches only tasks whose required human gates are approved.
- Consolidates outcomes and surfaces conflicts, partial failures and blocked work.
- Model output cannot change role assignments, grant tools, approve gates, or alter policy.

### 4.5 Model-provider gateway
- Provider-neutral request/response contract with provider-specific adapters.
- Supports BYOK and platform-managed credentials.
- BYOK secrets are stored in an encrypted server-side vault or a documented local credential store according to the selected provider path; never in browser local storage, project documents, logs or prompts.
- Platform-managed access has explicit quotas, cost attribution, provider disclosure and abuse controls.
- Provider/model availability, data handling and pricing are explicit configuration, not inferred.
- Provider requests contain only the minimum task context permitted by the project's storage/privacy mode.

### 4.6 Repository connector gateway
- Defines a provider-neutral contract for repository discovery, branches, commits, change proposals, pull/merge requests, webhooks/events and CI status.
- MVP adapter: GitHub.
- GitLab and Bitbucket are future adapters, not MVP commitments.
- Normalize common operations but expose provider capability differences rather than claiming false parity.
- Prefer the local agent for local workspace reads/writes; use remote provider APIs only for explicitly authorized operations and metadata.
- Use least-privilege OAuth/app permissions and revocable installation credentials.

### 4.7 Local execution agent
- Installed and started by the user; user chooses which local workspace/repository it can access.
- Enrolls with the hosted service through a user-authorized device flow.
- Maintains an outbound authenticated connection or bounded polling channel; no inbound listener or public port is required by default.
- Receives short-lived task leases scoped to a project, workspace, task and allowed operation set.
- Validates task signature/identity, workspace binding, expiry, allowed paths, payload size and operation allowlist before acting.
- Executes file operations and approved validation commands in a restricted workspace/sandbox.
- Does not expose arbitrary shell access to models. Commands are selected from trusted application policy and/or explicitly approved by the human.
- Returns structured status, hashes, patch proposals and validation evidence; does not silently sync full source trees.
- Supports pause, revoke, upgrade, reconnect, offline state and local data cleanup.
- Has no permission to approve gates, change secrets, merge PRs, deploy, or mutate production systems.

### 4.8 Artifact and export service
- Stores hosted-mode briefs, reports, proposal bundles and exports in tenant-scoped object storage.
- Local-only mode keeps project source and artifacts local unless the user explicitly exports or synchronizes selected artifacts.
- Applies permission checks, secret scanning/redaction, size limits, malware-safe handling and retention policy to uploads/downloads.
- Generates PDF, Markdown, JSON, ZIP, HTML and CSV exports.

## 5. Data modes and data-flow policy

### Hosted mode
- Project metadata, briefs, task results and selected artifacts may be stored in the hosted service.
- Source code is not uploaded wholesale by default; context is minimized and scoped to approved tasks.
- User sees which content is sent to a model provider and which provider processes it.
- Retention settings apply to hosted content and are visible at project level.

### Local-first/local-only mode
- Source code, working files and project artifacts remain on the user's machine by default.
- Dashboard may hold minimum account/device/project metadata and status required to enroll, authorize, schedule and display the agent; the exact metadata set must be disclosed.
- Task payloads and results must not silently include source content. Any transfer to hosted storage or a model provider requires a clear user-authorized action and visible scope.
- If a feature cannot operate without transferring content, explain the limitation and ask for explicit opt-in rather than silently changing storage mode.

### Shared controls
- Storage mode is explicit per project and displayed persistently.
- Switching modes is a deliberate migration with a preview of data to be transferred or removed.
- Data classification distinguishes metadata, source content, prompts/context, model outputs, patch artifacts, credentials, and audit events.
- Deletion must propagate to primary stores, artifact stores, local agent caches, connector tokens and scheduled jobs; backup expiry and legally required exceptions are disclosed.
- Export and deletion operations are audited without retaining deleted content in the audit record.

## 6. Core interaction and execution flows

### 6.1 Enrollment
1. User installs and starts the local agent.
2. Dashboard creates a short-lived enrollment challenge.
3. User explicitly pairs the agent with their account and selects allowed workspace(s).
4. Agent exchanges the challenge for a revocable device identity and scoped credentials.
5. User sees device name, last seen, allowed workspaces, version and revoke/pause controls.
6. No repository content is uploaded during enrollment.

### 6.2 Task execution
1. Owner approves project scope/architecture/design gate as required.
2. Orchestrator validates task dependencies and per-user/per-project capacity.
3. Scheduler creates a bounded task lease with expiry, task ID, workspace binding and allowed operations.
4. Local agent receives the lease over its authenticated outbound channel.
5. Agent checks lease, workspace, policy and operation allowlist.
6. Agent executes only the permitted action and returns a structured result.
7. Orchestrator validates the result schema, provenance, file paths and hashes.
8. Dashboard displays status, output summary, risks, artifacts and any required human decision.
9. Expired, duplicate or revoked leases are rejected safely; retries use idempotency keys.

### 6.3 Proposal review and browser editing
1. Worker or local agent returns a patch proposal with base commit/file hashes and task provenance.
2. Diff viewer presents the exact change and associated evidence.
3. Authorized user edits through a versioned proposal workspace, not directly on the user's source checkout.
4. Save creates a new proposal revision; stale base hashes produce a conflict requiring reconciliation.
5. Human explicitly selects the proposal for isolated validation.
6. Validator runs approved checks in a disposable workspace and reports evidence.
7. Human reviews and submits changes through the repository connector/PR flow.
8. Merge and release remain separate human decisions.

### 6.4 Reviewer flow
- Reviewer receives project-scoped access.
- Reviewer can view permitted plans, reports, diffs and evidence; comment and record review outcomes.
- API rejects reviewer attempts to approve major gates, alter scope, merge or deploy.
- Owner sees reviewer feedback and makes the approval decision.

### 6.5 Deletion flow
1. User selects project/account deletion and sees scope, linked devices, connectors, artifacts and expected backup expiry.
2. Service blocks new work and revokes associated task leases and credentials.
3. Hosted primary records/artifacts are deleted or irreversibly anonymized according to the approved policy.
4. Local agent receives a deletion/revocation instruction when next online; local cleanup status is reported.
5. Backups expire according to the disclosed schedule; legally required exceptions are recorded without retaining unnecessary content.
6. User sees a truthful completion status distinguishing primary deletion from pending backup expiry/offline-device cleanup.

## 7. Security architecture and threat controls

| Threat | Required control |
|---|---|
| Cross-tenant access | Tenant-scoped IDs, server-side authorization on every object, isolation tests |
| Stolen local-agent credential | Short-lived scoped tokens, device binding, rotation, revocation, anomaly detection |
| Prompt injection in repo/issues/docs | Treat as untrusted data; no policy/tool authority from content; strict task allowlists |
| Malicious patch/path traversal | Normalize paths, deny protected paths, enforce workspace root, size/type limits, hash checks |
| Arbitrary command execution | No model-supplied shell commands; trusted command catalog, sandbox, human authorization for risky commands |
| Secret leakage to models/logs/exports | Secret redaction, credential vault, minimal context, log filtering, export scanning |
| SSRF/provider endpoint abuse | Allowlisted provider endpoints, HTTPS, DNS/IP validation, egress restrictions |
| Browser editor misuse | Versioned proposal layer, CSRF protection, server authorization, audit and isolated re-validation |
| Queue exhaustion/cost abuse | Per-user quotas, per-project concurrency, rate limits, budget alerts, bounded retries |
| Data-mode bypass | Explicit storage-mode policy enforced in API, agent and model gateway; tests for unintended uploads |
| Unsafe dependency/licence | OSI-only policy and automated licence gate; human exception review |

Security controls are release requirements, not optional optimizations to meet the budget.

## 8. Reliability, capacity and operations

- Initial target: up to 5 active projects/user and 5 concurrent specialist agents/project.
- Enforce concurrency at the scheduler, not only in the UI.
- Use a durable task state machine: queued, leased, running, awaiting_review, blocked, succeeded, failed, cancelled, expired.
- Leases expire; heartbeat/renewal is bounded; revoked devices cannot renew.
- Idempotency keys prevent duplicate execution on retry.
- Exponential backoff with retry ceilings; distinguish retryable provider/network errors from policy or validation failures.
- Backpressure is visible: queued work shows position/state; rejected work explains the quota.
- Observability records correlation IDs, task IDs, durations, status, provider/model identifiers and cost estimates without logging secrets or unnecessary content.
- Backups and restore tests are required for hosted metadata and artifacts.
- Local agent reports offline state and resumes safely after connectivity returns; no silent replay of expired work.
- Capacity targets must be load- and cost-tested before launch.

## 9. API and event contract boundaries

The initial API should be resource-oriented and versioned. Exact routes and schemas belong in a later API specification.

Core resources:
- User, organization, membership, role.
- Project, storage mode, project brief, context reference.
- Device enrollment, local agent, workspace binding.
- Repository connection, provider capabilities, repository reference.
- Task, dependency, lease, worker result.
- Proposal, proposal revision, validation run/report.
- Approval gate, approval event, reviewer comment/decision.
- Artifact, export job, retention policy, deletion job.
- Model provider profile, credential reference, usage record.
- Audit event and notification.

Core events:
- project.created/updated/archived
- gate.submitted/approved/rejected
- task.queued/leased/started/progressed/completed/failed/cancelled/expired
- agent.enrolled/heartbeat/revoked/offline
- proposal.created/revised/selected/rejected
- validation.started/completed/failed
- repository.pull_request.updated
- export.requested/completed/failed
- deletion.requested/progressed/completed/blocked

Every state-changing command must authenticate, authorize, validate the current state, enforce idempotency, and emit an audit event. Event consumers must tolerate duplicates and out-of-order delivery.

## 10. Proposed deployment shape under the budget constraint

Start with a small, modular deployment rather than many independently operated microservices:
- One hosted web/API application with clearly separated modules.
- One durable relational database for identities, projects, task state, permissions and audit metadata.
- A lightweight durable queue/scheduler, selected after comparing cost and operational burden.
- Object storage only for hosted-mode artifacts and exports.
- A separate model gateway module and repository adapter module within the application boundary initially.
- Local agent distributed as a signed/versioned installable package.
- External monitoring/error reporting with data minimization.

This is a logical deployment proposal, not a vendor selection. A $25–$100/month target may not cover all production-grade services at meaningful scale. Before implementation, produce a realistic cost sheet covering database, compute, queue, storage, backups, monitoring, egress, and support. Do not represent the budget as guaranteed.

## 11. Architecture decisions still required before implementation

1. **Identity provider and authentication:** account login, MFA/passkeys, session policy, device pairing.
2. **Hosting/database/queue/object storage vendors:** compare total cost, region, backup, security, free-tier limits and exit path.
3. **Local-agent packaging and runtime:** supported OSes, auto-update/signing, sandbox strategy and minimum permissions.
4. **Model-provider launch list:** specific providers/models, BYOK credential flow, managed pricing and data-processing terms.
5. **Repository GitHub adapter authorization model:** GitHub App vs OAuth App, permission scopes, webhook verification and local credential strategy.
6. **Local-only feature boundary:** exact metadata permitted in cloud, model routing behavior, and which operations require explicit content transfer.
7. **Retention schedule details:** configurable options, backup expiry window, offline-agent cleanup and legal exceptions.
8. **Browser editor implementation:** proposal storage, collaboration/conflict strategy and safe preview behavior.
9. **Tenant model and team onboarding:** when organizations/memberships become active for team and agency use.
10. **Operational support target:** uptime, incident response, backup RPO/RTO and monitoring budget.

No vendor or security-sensitive choice should be inferred from the budget alone.

## 12. Architecture approval checklist

- [x] Hybrid hosted control plane/local execution plane accepted.
- [x] Trust boundaries and local-agent permissions accepted.
- [x] Hosted vs local-first data-flow rules accepted.
- [x] BYOK and managed model access boundaries accepted.
- [x] Provider-neutral repository contract with GitHub first accepted.
- [x] Role and approval authority model accepted.
- [x] Proposal editing and isolated validation model accepted.
- [x] Tenant isolation, secrets, prompt-injection and local-agent threat controls accepted.
- [x] Capacity, queue, retry and cost assumptions accepted.
- [x] Vendor and implementation decisions explicitly assigned for follow-up.
- [x] Human owner approves Gate B before implementation begins.
