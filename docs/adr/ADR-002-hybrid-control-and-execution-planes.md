# ADR-002: Separate Hosted Control Plane from Local Execution Plane

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decision owner:** Human product owner

## Context

Gate A selected a hybrid product: a hosted dashboard with a local execution agent. The hosted service must coordinate projects, tasks, approvals, audit history and model/repository integrations, while the user's repository and workspace operations remain bounded on the user's machine. The product must also support user-selectable hosted and local-first/local-only data modes.

Combining these responsibilities in one hosted process would blur the boundary between cloud control authority and local workspace access. Giving model workers direct machine credentials or unrestricted shell access would undermine the accepted human-governed control-plane decision in ADR-001.

## Proposed decision

Adopt two distinct logical planes:

1. **Hosted control plane:** identity, project metadata, role authorization, approvals, orchestration, task scheduling, provider routing, repository metadata, usage controls and audit records.
2. **Local execution plane:** a user-installed agent bound to explicitly selected workspaces. It receives short-lived scoped task leases over an authenticated outbound channel and performs only policy-allowed local operations.

The local agent:
- is explicitly enrolled and revocable;
- has no default inbound network listener;
- validates task identity, expiry, workspace binding, allowed paths and operation allowlists;
- does not accept arbitrary model-generated shell commands;
- returns structured results and patch proposals;
- cannot approve gates, change secrets, merge, deploy or mutate production systems.

The hosted control plane must enforce project roles and approval gates independently of the local agent.

## Consequences

### Positive
- Keeps repository/workspace access on the user's machine.
- Allows a hosted dashboard without requiring the cloud to hold a full source checkout.
- Makes device enrollment, workspace binding, revocation and offline state explicit.
- Preserves a provider-neutral interface for future local execution implementations.

### Trade-offs
- Requires a secure enrollment and device identity lifecycle.
- Adds local-agent packaging, update, compatibility and support responsibilities.
- Offline devices and interrupted task leases require explicit recovery semantics.
- Local-only mode limits features that require server-side content processing.

## Required controls

- Short-lived scoped credentials, revocation and rotation.
- Outbound-only connectivity by default.
- Explicit user workspace authorization.
- Strict operation allowlists and isolated validation.
- No model-controlled permission escalation.
- Auditable task leases and device lifecycle events.
- Clear disclosure before any local content is transferred to hosted storage or a model provider.

## Alternatives considered

- **Hosted-only execution:** rejected for the initial direction because it would require repository content to be transferred to hosted execution infrastructure and would not satisfy the selected local execution model.
- **Local-only application:** rejected because the selected product includes a hosted dashboard and shared project control plane.
- **Single undifferentiated service:** rejected because it obscures trust boundaries and makes least-privilege enforcement harder.

This ADR was accepted through the human product owner's merge of the Gate B architecture proposal on 2026-11-28. Vendor-specific and implementation decisions remain subject to their own review.
