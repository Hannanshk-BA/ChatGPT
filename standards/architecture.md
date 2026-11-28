# Architecture Standard

## Principles
- Start from user and business requirements, not a fashionable stack.
- Prefer modular boundaries and explicit ownership over premature microservices.
- Keep domain rules independent from UI and infrastructure adapters where practical.
- Define contracts between frontend, backend, jobs, and external services.
- Minimize sensitive data and apply least privilege.
- Design for observable failures, safe retries, and recoverable operations.
- Prefer portable interfaces and documented export paths.

## Required architecture notes
1. System context and actors.
2. Components and responsibilities.
3. Data flow and trust boundaries.
4. Authentication and authorization.
5. Data entities, ownership, retention, and deletion.
6. API contracts and error conventions.
7. Jobs, retries, idempotency, and rate limits.
8. External services, costs, licences, and fallback options.
9. Deployment, secrets, backups, and recovery.
10. Observability, alerting, and operational ownership.

## Security architecture
Enforce authorization at the server/data boundary. Use least-privilege identities and scoped credentials. Validate untrusted input and encode output for its context. Protect against injection, broken access control, SSRF, CSRF where relevant, and unsafe file handling. Never store secrets in source or client bundles.

## Data and tenancy
Make tenant ownership explicit. Enforce tenant scoping on every relevant read and write. Define retention, export, correction, and deletion. Use migrations with rollback or forward-recovery plans. Do not use production personal data in development/tests without explicit approval and protection.

## Architecture decisions
Use an ADR for expensive-to-reverse choices. Record context, options, decision, consequences, security, licence impact, and date.
