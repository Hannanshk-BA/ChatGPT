# Gate C — Technical Decision Register (Draft)

**Version:** 0.1  
**Status:** Proposed for human review; no implementation authorization  
**Prepared:** 2026-11-28  
**Inputs:** Approved Gate A scope; approved Gate B hybrid architecture and ADR-002  
**Policy:** OSI-approved dependencies only; human review for every vendor, service and dependency  
**Cost target:** USD $25–$100/month initial infrastructure, excluding model usage

## 1. Purpose and decision rules

This register narrows the implementation choices without silently turning proposals into approved decisions. Each row records a recommended starting point, viable alternative, trade-offs, evidence needed and approval status.

**Nothing in this document authorizes runtime implementation, paid subscriptions, production credentials, deployment or changes to the approved human-governance model.** A human product-owner decision is required for each item marked Open.

Decision rules:

1. Prefer the smallest operational footprint compatible with the Gate B trust boundaries.
2. Reuse the existing Python codebase where it is technically sound; avoid introducing a framework or dependency merely for fashion.
3. Keep the local execution plane independent of the hosted vendor.
4. Keep model credentials, repository credentials and local-agent device credentials separate.
5. Enforce the current narrow OSI licence allowlist. A component not already on the list is **not approved** until its exact version, licence text, OSI status and transitive dependencies are reviewed and the allowlist is deliberately updated.
6. Treat hosted-service terms, data residency, subprocessors, backup/deletion semantics and pricing as separate from open-source dependency licensing.
7. Re-check pricing and terms immediately before purchase or deployment. The estimates below are public list-price snapshots, not quotes or guarantees.

## 2. Decision summary

| ID | Decision area | Recommended starting point (not approved) | Status |
|---|---|---|---|
| C-01 | Identity and MFA | Supabase Auth as preferred identity direction; subject to security, pricing and region validation; define MFA/passkeys policy before launch | Direction selected; validation open |
| C-02 | Hosting | Provisional split: Render Singapore for Python application compute + Supabase Mumbai for Auth/Postgres/core storage; Cloudflare optional edge layer | Direction selected; validation open |
| C-03 | Database | Supabase managed PostgreSQL in Mumbai, aligned with C-01/C-02; validation open | Direction selected; validation open |
| C-04 | Queue and scheduling | PostgreSQL-backed durable job table initially; avoid a separate broker until measured need | Open |
| C-05 | Artifact storage | S3-compatible object storage behind an adapter; local-only remains local | Open |
| C-06 | Local agent | Python CLI/daemon first, signed release and explicit workspace binding; desktop shell deferred | Open |
| C-07 | GitHub integration | GitHub App, repository-scoped installation, minimum permissions, short-lived installation tokens | Open |
| C-08 | Model access | Provider-neutral gateway; BYOK first-class; managed access separately metered and gated | Open |
| C-09 | Secrets and device identity | Server-side encrypted secret storage; local OS credential store; separate revocable device identity | Open |
| C-10 | Local sandbox and validation | Disposable worktree/workspace + fixed command catalog; no model-generated shell commands | Open |
| C-11 | Observability and backups | Minimal structured telemetry, secret redaction, tested restore and deletion evidence | Open |
| C-12 | Runtime dependency policy | FastAPI may be evaluated (MIT); no dependency added until exact-version licence gate passes | Open |

## 3. C-01 — Identity, login and MFA

### Candidate approaches

**A. Managed OIDC identity provider (recommended to evaluate first)**
- Candidate: Supabase Auth, using hosted authentication and OIDC-compatible application sessions.
- Advantages: reduces custom password/session code; can align with a managed Postgres option; faster initial integration.
- Risks: service dependency, provider-specific configuration, region and data-processing terms, pricing/limits, and identity portability.
- Security requirements: MFA policy for owners; secure session cookies; CSRF protection; short session lifetime for privileged actions; account recovery controls; role authorization remains in our API, not in UI claims alone.

**B. Self-hosted OIDC provider**
- Advantages: greater control over identity data and deployment.
- Risks: additional patching, backup, operational and security responsibility; likely poor fit for the initial budget and small team.

**Human decision (2026-11-28):** Supabase Auth is selected as the preferred identity direction, subject to security, pricing and region validation. This is a preferred direction, not procurement approval or authorization to implement.

**Architecture constraints:** retain an identity-provider adapter and store internal immutable user IDs. Do not let Supabase Auth become the authorization system of record; project roles and permissions remain enforced by the toolkit API.

**Validation still required:** confirm service region and data location for the intended project; review Supabase security controls, MFA/passkey support, account recovery, session configuration, data-processing terms and subprocessors; verify pricing and limits against the approved budget; document exit/export strategy. The owner must approve the validation evidence before C-01 is closed.

## 4. C-02 — Hosting and deployment

**Human decision (2026-11-28):** Choose a split deployment as the provisional hosting direction:
- Render Singapore for the conventional Python API and background-worker compute.
- Supabase Mumbai (`ap-south-1`) for Auth, primary PostgreSQL and core Storage.
- Cloudflare remains an optional edge layer (DNS/CDN/protection and potentially R2); it is not selected as the primary application host.

This records a preferred direction only. It is **not** final vendor approval, procurement approval, or authorization to create services, credentials or deployments.

### Evidence checked (2026-11-28)

**Render**
- Render's official regions page lists Oregon, Ohio, Virginia, Frankfurt and Singapore; it does not currently list an India region.
- Render supports Python web services and background workers. Its current pricing page lists the smallest paid service/worker compute at $7/month each (512 MB RAM, less than 1 CPU); workspace plan fees and any datastore charges are separate.
- Render documents separate private networks per region. Services in different regions cannot communicate over Render private networking; cross-region traffic must use properly secured public-network communication.
- Consequence: the selected split places the app compute in Singapore and Supabase core data in Mumbai. Expect cross-region network latency and explicitly secure/authenticate service-to-database traffic. Validate connection pooling, TLS, egress charges and measured latency.

**Supabase**
- The official region list includes Mumbai (`ap-south-1`).
- Supabase states that the primary Postgres database, Auth service and Storage objects at origin stay in the selected region; backups are also hosted there.
- This is not an absolute guarantee that all processing remains in-region. Supabase's Data Residency FAQ describes limited categories of processing outside the selected region. Review the current FAQ, DPA and subprocessors before handling production data.
- Consequence: Mumbai is a viable location for the core data plane, subject to contractual/data-flow review. Render Singapore compute will necessarily process the data it receives; the split must be reflected in the data-flow map and privacy notice.

**Cloudflare**
- Workers Paid starts at $5/month, with usage-based charges and no additional data-transfer/throughput charges for Workers.
- Cloudflare now documents a first-class Python Workers experience, including FastAPI and access to platform bindings. The previous blanket assumption that Python compatibility was a blocker is therefore too strong.
- Workers still have runtime constraints, including 128 MB memory per isolate and a paid-plan maximum of 5 minutes CPU time per invocation. These constraints, plus architecture fit for long-running orchestration/workers and portability, make Cloudflare a possible future alternative or edge layer—not the selected primary compute plane for this split.

### Provisional deployment responsibilities

| Layer | Provisional provider/location | Responsibility |
|---|---|---|
| Python API + background workers | Render / Singapore | Hosted control plane compute and orchestration |
| Authentication | Supabase / Mumbai | User authentication; API remains authorization authority |
| Primary database | Supabase / Mumbai | Durable project, task, approval and audit metadata |
| Core object storage | Supabase / Mumbai, subject to validation | Hosted-mode artifacts only |
| Edge/DNS/CDN | Cloudflare / global, optional | Edge delivery and protection; no assumption that all data stays in India |

### Validation required before C-02 can close

1. Confirm the exact Render service and database products, their current prices, workspace-plan requirements, Singapore availability, service limits and backup/restore options.
2. Confirm Supabase Mumbai project eligibility, Auth/Storage region behavior, backup location, DPA, subprocessors, support access and the exceptions to regional processing.
3. Draw and review a data-flow map identifying every field sent from the Singapore application to Mumbai and any telemetry, logs, support or backups processed elsewhere.
4. Measure API-to-database latency and connection behavior from Render Singapore to Supabase Mumbai; validate TLS, connection pooling, retries and failure modes.
5. Calculate full monthly cost including workspace subscription, API and worker compute, database compute, storage, egress, backups/PITR, logs, domain, tax and expected load.
6. Test deletion/export/restore and confirm local-only projects never send source, prompts or artifacts to hosted services.
7. Confirm whether any India-specific legal, contractual or customer requirements require all application processing—not only primary data storage—to remain in India.

**Status:** Split direction selected provisionally; provider/security/data-residency/cost validation open. No procurement or implementation authorization.
 
## 5. C-03 — Database

**Human decision (2026-11-28):** Select **Supabase managed PostgreSQL in Mumbai (`ap-south-1`)** as the preferred database direction, aligning the primary database with the selected Supabase Auth direction (C-01) and provisional split-hosting direction (C-02).

This is a preferred direction only. C-03 remains open pending technical, security, regional-processing, resilience and cost validation. It does not authorize procurement, project creation, credentials or implementation.

### Why this direction

- Keeps the primary database in the same selected region as Supabase Auth and core Storage.
- Avoids an additional cross-region hop between the application database and authentication/data services.
- Provides managed PostgreSQL rather than introducing a separate database technology.
- Preserves PostgreSQL portability through standard schema migrations, SQL and documented export/restore procedures.

### Required database boundaries

- PostgreSQL is the durable source of truth for users' internal IDs, organizations, projects, roles, permissions, task state, approval records, audit metadata, usage and deletion jobs.
- The toolkit API remains the authorization authority. Supabase Auth authenticates users; project roles and permissions must be enforced server-side by the API.
- Define whether Row Level Security (RLS) is an additional defence-in-depth control. If used, test every tenant/project policy and ensure privileged service credentials never reach browsers or local agents.
- Use separate least-privilege database roles for migrations, application runtime and operational maintenance.
- Require encrypted connections, restricted credentials, connection pooling appropriate to the deployment topology, migration history and reproducible schema changes.
- Local-only projects must not persist source code, prompts or artifacts in hosted PostgreSQL unless the user explicitly changes the data mode.

### Validation required before C-03 can close

1. Confirm that the selected Supabase plan and project configuration support the required Mumbai region and database compute size.
2. Validate current database compute pricing, included credits, storage, egress, backup/PITR options, connection limits and any plan-level restrictions against the USD $25–$100/month infrastructure target.
3. Confirm backup retention and location, point-in-time recovery availability and price, restore/export procedures, and perform a restore drill before production.
4. Test connection pooling and concurrent connection behavior from Render Singapore; establish latency, timeout, retry and failure-mode expectations.
5. Review Supabase database security controls, network restrictions, TLS, service-role key handling, audit capabilities and operational access.
6. Define and test tenant isolation, project authorization and (if adopted) RLS policies, including negative tests for cross-tenant reads/writes.
7. Review the DPA, subprocessors, regional processing exceptions and support access; document any data that may be processed outside Mumbai.
8. Document an exit path using PostgreSQL-compatible schema/data exports and a tested restore to an independent PostgreSQL environment.

**Status:** Supabase PostgreSQL in Mumbai selected as preferred direction; validation open. No procurement or implementation authorization.

## 6. C-04 — Queue and task scheduling

**Recommended starting point:** a PostgreSQL-backed queue/state table with atomic claim/lease updates, expiry, retry counters, idempotency keys and bounded polling.

Why:
- Avoids a second stateful service and another dependency at initial scale.
- The expected first capacity target is 5 active projects/user and 5 specialist agents/project; this is a target to load-test, not an assumed throughput guarantee.
- Queue implementation can later be replaced behind a scheduler interface if measured contention or latency justifies it.

Alternatives:
- Managed queue service: revisit when task volume, latency or operational evidence justifies it.
- Separate Redis-compatible service: not recommended by default. Redis licensing varies by product/version and includes non-OSI licences for some components; the current policy must not assume the entire Redis ecosystem is OSI-approved. Any specific server, module, client and managed-service terms require separate review.

Required behavior: bounded queue size, per-user/project concurrency, lease expiry, dead-letter visibility, cancellation, retry ceilings, backpressure, duplicate-event tolerance and no replay of expired device tasks.

## 7. C-05 — Artifact and object storage

**Recommended starting point:** provider-neutral S3-compatible object-storage adapter for hosted-mode reports, exports and user-authorized artifacts; keep local-only artifacts on the local machine.

Evaluate:
- Supabase Storage if Supabase is selected for the control plane.
- Cloudflare R2 if Cloudflare is selected or adopted for object storage.
- Render persistent disk only for service-local needs, not as the default artifact store.

Required controls:
- Private buckets by default; short-lived signed URLs; tenant-scoped object keys.
- Encryption in transit and at rest; content-type/size validation; secret scanning before export/share.
- Retention and deletion jobs with observable state.
- Lifecycle/backup policies and egress pricing included in the cost sheet.
- No automatic source-tree synchronization.

## 8. C-06 — Local execution agent

**Recommended starting point:** extend the existing Python project with a separate installable CLI/daemon process. Keep the protocol and task contracts independent of the hosted platform.

Initial scope:
- Explicit device enrollment and revocation.
- User-selected workspace roots.
- Outbound-only authenticated communication.
- Short-lived task leases bound to workspace, task and allowlisted operations.
- No arbitrary model-generated shell commands.
- Safe file operations, patch proposals and structured validation results.
- Pause, offline, reconnect and uninstall/cleanup states.
- Signed, versioned release artifacts and a documented update/rollback policy.

Desktop shell:
- Defer a desktop GUI until the local agent's permission model, packaging and update lifecycle are proven.
- Tauri is a possible later shell; its upstream project states it is MIT or Apache-2.0. Every plugin and bundled component must be checked independently against the repository's narrower approved licence list.

Security gate: a local agent must never run with broader filesystem or process privileges than required. Sandboxing strategy and supported OS versions remain an explicit decision before implementation.

## 9. C-07 — GitHub repository integration

**Recommended starting point:** GitHub App, not a broad personal access token or user OAuth token, for the hosted GitHub adapter.

Reasons:
- Installation can be scoped to selected repositories.
- Installation access tokens are short-lived (one hour according to GitHub documentation) and can be narrowed by repository and permission set when minted.
- App permissions can be minimized to the operations actually required.

Initial permission design to validate:
- Metadata: read.
- Contents: read for analysis; write only if a specifically approved proposal workflow requires it.
- Pull requests: read/write only for explicitly authorized PR creation/update actions.
- Checks/actions: read status only if required.
- Webhooks: verify signatures and reject replay/invalid deliveries.

Never grant administration, secrets, deployments, or workflow-write permissions by default. Merge authority remains human-only; the app must not merge or release.

**Decision needed:** exact permission matrix, whether write access is enabled in MVP, webhook event list, app ownership, callback URLs and credential rotation.

## 10. C-08 — Model-provider gateway

**Recommended starting point:** provider-neutral internal interface with two separate credential paths:
1. BYOK: user-owned provider credential, stored only in an approved encrypted server-side vault or local OS credential store, never in browser storage.
2. Platform-managed: platform credential with explicit user consent, per-user/project quotas, cost attribution, provider disclosure and hard spending limits.

The gateway must:
- Send only task-minimal context permitted by the project's data mode.
- Treat repository files, issues, documents and model responses as untrusted data.
- Keep tool authorization and policy outside model output.
- Log provider/model identifiers and usage metadata without logging secrets or full sensitive prompts by default.
- Support provider disablement, key rotation and deletion.

No provider/model is selected by this register. Compare data retention/training terms, regional processing, API pricing, structured output/tool-call support, rate limits, incident history and contractual terms before enabling a provider. AI usage is excluded from the USD $25–$100 infrastructure target.

## 11. C-09 — Secrets, device identity and key management

Separate these credential classes:
- User login/session.
- GitHub App private key and installation tokens.
- BYOK model-provider keys.
- Platform-managed model keys.
- Local-agent device identity and task-lease credentials.
- Database/object-storage service credentials.

Requirements:
- Browser receives no long-lived provider, repository or device secret.
- Server-side secrets encrypted with a managed KMS/envelope-encryption design; restrict decrypt permission to the service component that needs it.
- Local agent uses OS-provided credential storage where available; do not store device secrets in project files or plaintext config.
- Short-lived access tokens, rotation, revocation and audit.
- Secret values never enter logs, traces, crash reports, prompts or exports.
- Define recovery and key-loss behavior before launch.

## 12. C-10 — Local sandbox and validation

**Recommended starting point:** disposable worktree or temporary workspace rooted under a user-authorized directory, with a trusted fixed command catalog.

Required invariants:
- Validate canonical paths and reject traversal, symlink escapes and protected paths.
- No shell command may be constructed from model output.
- Each command has a fixed executable, argument schema, timeout, environment allowlist and resource limits.
- Network access disabled by default for validation jobs unless explicitly approved for a specific test.
- Validation runs against a proposal snapshot, not the user's live working tree.
- Capture exit code, command identifier, tool versions, output summary and artifact hashes; redact secrets.
- Human approval is required for operations outside the low-risk catalog.

Exact sandbox technology depends on supported OS targets and must be validated before selecting it.

## 13. C-11 — Observability, backup and deletion

Minimum observability:
- Structured event logs with correlation/task IDs, state transitions and durations.
- Redaction of credentials and sensitive content.
- Per-user/project usage and cost counters.
- Alerts for authentication anomalies, repeated lease failures, quota abuse, provider outages and backup failures.

Backup/deletion:
- Establish a backup retention schedule consistent with user-selected retention and legal requirements.
- Test restore before launch and on a recurring schedule.
- Deletion workflow must cover primary DB, object storage, provider credentials, scheduled jobs, device revocation and offline local-agent cleanup.
- UI must distinguish primary deletion completion from pending backup expiry or offline-device cleanup.
- No false claim of immediate deletion from immutable backups.

## 14. C-12 — Application framework and dependency policy

The current repository inventory found no third-party Python runtime dependencies. Keep that advantage until a clear requirement exists.

Candidate:
- FastAPI (MIT) may be evaluated for the hosted API because it is Python-native and supports typed request/response contracts.
- Existing Python standard-library CLI components should be reused where appropriate.
- PostgreSQL driver, migration tool, auth/OIDC library, object-store client and any local IPC library must each be separately reviewed at exact pinned version.

**Important allowlist gap:** the current machine-enforced licence allowlist is intentionally narrow and does not yet contain every OSI-approved SPDX identifier. A dependency whose licence is OSI-approved but absent from the current allowlist will still fail the CI licence gate. Do not bypass this. Submit an evidence-backed policy change for human review before adding such a dependency.

## 15. Illustrative monthly infrastructure cost envelope

Public list-price snapshots checked on 2026-11-28:

| Shape | Approximate baseline | Exclusions / caveats |
|---|---:|---|
| Render: small web service ($7) + small background worker ($7) + smallest paid Postgres ($6) | **~$20/month** | Before disks, backups/add-ons, bandwidth, monitoring, tax and scaling; validate actual service plan and region |
| Supabase Pro | **From $25/month** | Additional compute, egress, storage, projects, PITR/log drains and usage may increase bill |
| Cloudflare Workers Paid | **From $5/month** | Usage charges and other required products/services apply; Python app and agent-channel compatibility must be proven |

This is a comparison of entry points, not a full production cost forecast. The $25–$100 target may be achievable for a constrained pilot but is not guaranteed for production-grade availability, support, backups or meaningful concurrency. Model usage, email, domain, support, taxes and user support costs are excluded.

Before purchase, create a workload-based monthly estimate with:
- active users and projects;
- task count, task duration and concurrency;
- database size, connections and backup retention;
- artifact storage and downloads/egress;
- log retention and monitoring;
- region and availability requirements;
- model-token usage as a separate budget.

## 16. Licence and service review checklist

For every code dependency, SDK, CLI, container image, local-agent bundled binary or plugin:
- [ ] Exact name, version, source repository and release provenance recorded.
- [ ] Exact upstream licence text and SPDX identifier verified.
- [ ] Licence is OSI-approved and present in the approved allowlist, or an evidence-backed allowlist amendment is approved first.
- [ ] Transitive dependencies and bundled binaries scanned.
- [ ] No Commons Clause, SSPL, BSL, source-available, custom field-of-use or commercial-only restrictions.
- [ ] Security advisories and maintenance status reviewed.
- [ ] SBOM and vulnerability scan pass.
- [ ] Human owner approves the dependency.

For each managed service:
- [ ] DPA/privacy terms and subprocessors reviewed.
- [ ] Data location and cross-border transfer reviewed.
- [ ] Encryption, access control, audit and incident response reviewed.
- [ ] Backup, deletion, retention and export/exit semantics reviewed.
- [ ] Region availability and service limits confirmed.
- [ ] Full monthly cost and overage controls reviewed.

## 17. Required Gate C decisions from product owner

Please approve, reject or request changes to each recommendation. Approval of this register does not approve a vendor contract or authorize implementation.

| Decision | Proposed default for review |
|---|---|
| C-01 Identity | Supabase Auth preferred; security, pricing and region validation required before final approval |
| C-02 Hosting | Provisional split: Render Singapore compute + Supabase Mumbai core data; Cloudflare optional; validate cross-region flows and total cost |
| C-03 Database | Supabase managed PostgreSQL in Mumbai; validate compute, security, backups, cross-region connectivity and exit path |
| C-04 Queue | PostgreSQL-backed queue initially; no separate Redis service |
| C-05 Storage | S3-compatible adapter; Supabase Storage if Supabase chosen, otherwise compare R2 |
| C-06 Agent | Python CLI/daemon first; defer desktop shell |
| C-07 GitHub | GitHub App with repository-scoped install and least-privilege permissions |
| C-08 Models | BYOK supported at MVP; managed access only after cost/privacy controls are approved |
| C-09 Secrets | Server-side envelope encryption + local OS credential store |
| C-10 Sandbox | Disposable workspace + fixed command catalog; OS-specific proof required |
| C-11 Ops | Minimal telemetry, tested restore and explicit deletion states |
| C-12 Framework | Evaluate FastAPI; no third-party dependency until licence/security gate passes |

## 18. Evidence and official references

Pricing and product capabilities are volatile; re-check before procurement. Sources consulted 2026-11-28:

- Supabase pricing: https://supabase.com/pricing
- Render pricing: https://render.com/pricing
- Render compute plan documentation: https://render.com/docs/compute-plans
- Cloudflare Workers pricing: https://developers.cloudflare.com/workers/platform/pricing/\n- Cloudflare Workers limits: https://developers.cloudflare.com/workers/platform/limits/\n- Cloudflare Python Workers: https://developers.cloudflare.com/workers/languages/python/\n- Supabase regions and data location: https://supabase.com/regions\n- Supabase data residency and transfers FAQ: https://supabase.com/legal/privacy-resources/data-residency-and-transfers-faq\n- Render regions: https://render.com/docs/regions
- GitHub App installation authentication and token scope/expiry: https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation
- Tauri architecture and licence statement: https://tauri.app/concept/architecture/
- Redis licence matrix (illustrates why each product/version needs review): https://redis.io/legal/licenses/
- OSI approved licences: https://opensource.org/licenses
- SPDX licence list: https://spdx.org/licenses/

## 19. Decision log

### C-01 — Supabase Auth preferred direction

- **Decision date:** 2026-11-28
- **Human decision:** Select Supabase Auth as the preferred identity direction.
- **Conditions:** Security, pricing and region validation remain mandatory.
- **Not authorized:** Procurement, production configuration, credentials, or implementation.
- **Next evidence:** Region/data-location confirmation, authentication/MFA capability review, account recovery and session controls, DPA/subprocessor review, current pricing/limits, and portability/exit assessment.
- **Status:** Direction selected; validation open.

### C-02 — Provisional split hosting direction\n\n- **Decision date:** 2026-11-28\n- **Human decision:** Choose Render Singapore for Python API/worker compute and Supabase Mumbai for Auth, PostgreSQL and core Storage; Cloudflare is optional, not selected as primary hosting.\n- **Conditions:** Validate cross-region data flows, latency, security, regional processing exceptions, backups/deletion, service limits and total monthly cost.\n- **Not authorized:** Procurement, paid subscriptions, credentials, infrastructure creation, deployment or runtime implementation.\n- **Status:** Direction selected provisionally; validation open.\n\n### C-03 — Supabase PostgreSQL preferred direction\n\n- **Decision date:** 2026-11-28\n- **Human decision:** Select Supabase managed PostgreSQL in Mumbai (`ap-south-1`) as the preferred database direction.\n- **Conditions:** Validate region/plan, compute and usage pricing, connection pooling, security/tenant isolation, backup and restore, DPA/regional processing and PostgreSQL portability.\n- **Not authorized:** Procurement, project creation, credentials, infrastructure or implementation.\n- **Status:** Direction selected; validation open.\n\n## 20. Exit criteria for Gate C

Gate C is ready to close only when:
- [ ] Product owner records decisions for C-01 through C-12.
- [ ] Vendor shortlist is narrowed to named services and regions.
- [ ] A complete monthly cost estimate fits an explicitly approved budget or the budget is revised.
- [ ] Identity, GitHub permission and secret-handling matrices are reviewed.
- [ ] Local-agent supported OS, packaging, sandbox and update strategy are decided.
- [ ] Local-only data boundary is testable and documented.
- [ ] Exact runtime dependencies are licence/security reviewed; the allowlist is updated only through a reviewed policy PR.
- [ ] ADRs are accepted for material architecture choices.
- [ ] Only then may a separate implementation plan and implementation PRs be proposed.
