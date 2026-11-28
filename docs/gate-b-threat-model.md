# Gate B — Initial Threat Model

**Status:** Accepted as the initial Gate B threat-model baseline; detailed assessment required before release  
**Scope:** Hosted dashboard, API/control plane, model/repository adapters, local execution agent, project data and artifacts.

## Assets
- User identities, sessions, memberships and role assignments.
- BYOK credentials, platform provider credentials and repository tokens.
- Project briefs, source context, model prompts/results and patch proposals.
- Local workspaces and repository state.
- Approval events, audit records, validation evidence and exports.
- Device identities, task leases and usage/cost records.

## Trust boundaries
1. Browser to hosted API.
2. User/tenant to another tenant.
3. Hosted control plane to model providers.
4. Hosted control plane to repository providers.
5. Hosted control plane to local execution agent.
6. Local agent to selected local workspace.
7. Untrusted model/repository/document content to trusted orchestration policy.
8. Hosted artifact storage and backups.

## Principal threats and required mitigations

| Threat | Impact | Minimum mitigation |
|---|---|---|
| Broken object-level authorization | Cross-project/tenant disclosure or modification | Server-side tenant-scoped authorization on every object and negative isolation tests |
| Session/device token theft | Unauthorized project or local workspace actions | Short-lived tokens, device binding, revocation, rotation and least privilege |
| Malicious repository content or prompt injection | Policy override, data exfiltration or unsafe action | Treat content as data; never accept tool/permission changes from model output; bounded context |
| Malicious patch or path traversal | Local file overwrite or source corruption | Workspace-root enforcement, canonical path validation, protected paths, hash/version checks |
| Arbitrary command execution | Host compromise or data loss | No model-supplied shell commands; trusted command catalog, sandbox and explicit human authorization |
| Credential leakage | Provider/repository account compromise | Secret vault, no browser exposure, redaction, scoped credentials and rotation |
| SSRF or malicious provider URL | Internal network access | Fixed/allowlisted endpoints, HTTPS, egress restrictions and destination validation |
| Browser editor race/conflict | Lost updates or unreviewed changes | Immutable proposal revisions, optimistic concurrency, diff review and re-validation |
| Queue/cost exhaustion | Service degradation or unexpected spend | Per-user/project quotas, concurrency caps, queue limits, timeouts and budget alerts |
| Local-only mode data leak | User privacy expectation violated | Data-mode enforcement across API, agent and model gateway; explicit transfer consent and tests |
| Incomplete deletion | Residual sensitive content | Deletion workflow across stores, devices and backups; truthful completion states |
| Export leakage | Secrets or unauthorized data disclosure | Authorization checks, secret scanning/redaction, scoped export manifests and audit |

## Security invariants

- No agent or model output can grant permissions, approve gates, or authorize merge/deploy.
- No task can access a workspace not explicitly bound by the user.
- No local task executes after lease expiry or device revocation.
- No local-only source content is uploaded without a separately authorized transfer.
- No secret is returned to browser code or included in model context, ordinary logs, or exports.
- Every state-changing operation is authorized server-side and auditable.
- Validation runs in a disposable workspace and cannot mutate the user's source checkout.

## Verification required before release
- Tenant isolation and authorization matrix tests.
- Device enrollment, expiry, revocation and stolen-token scenarios.
- Prompt injection and malicious repository fixture tests.
- Path traversal, symlink and oversized patch tests.
- Secret scanning across logs, prompts, artifacts and exports.
- Local-only mode egress/data-transfer tests.
- Deletion propagation and backup expiry tests.
- Queue saturation, retry/idempotency and provider outage tests.
- Browser editor concurrency and stale-revision tests.

This is an initial threat model, not a completed security assessment. It must be expanded with concrete technology choices and abuse cases before launch.
