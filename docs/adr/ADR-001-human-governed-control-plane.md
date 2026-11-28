# ADR-001: Preserve a Human-Governed Control Plane

- **Status:** Accepted as the current repository design constraint
- **Date:** 2026-11-28
- **Decision owners:** Human repository maintainer

## Context

The toolkit coordinates specialist model requests and code proposals. Model outputs and external project content are untrusted. Direct agent access to repository writes, merge, deployment, credentials, or production data would combine untrusted inference with consequential authority and make approval boundaries difficult to audit.

## Decision

Keep planning, inference, proposal generation, isolated validation, repository mutation, merge, and deployment as separate stages.

1. Agents may analyze and propose bounded patches.
2. The supervisor may validate plans, dispatch eligible work, and consolidate reports.
3. A human explicitly approves gates and selects proposals for validation.
4. Validation occurs in a disposable workspace and does not modify the source checkout.
5. Repository changes are submitted through pull requests and mandatory CI.
6. A human maintainer reviews and merges; deployment requires a separate human decision.
7. No model output may grant itself tools, permissions, or approval.

## Consequences

### Positive
- Limits blast radius from prompt injection and incorrect model output.
- Creates reviewable evidence at each stage.
- Allows providers and models to change without changing repository authority.
- Keeps current CLI workflow usable without requiring hosted infrastructure.

### Trade-offs
- More human review and slower end-to-end delivery.
- Patch proposals require validation and application steps.
- A future hosted product must implement durable approval and audit records rather than relying on transient CLI flags.

## Security and licence impact

No runtime dependency or new external service is introduced by this decision. The design follows least privilege, treats provider output as untrusted, and preserves the repository's OSI-only dependency policy.
