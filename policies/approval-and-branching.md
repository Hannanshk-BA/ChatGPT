# Approval and Branching Policy

## Branch policy
- Keep main protected and stable.
- Use short-lived branches: feat/<topic>, fix/<topic>, docs/<topic>.
- Do not commit directly to main.
- Keep changes small and logically grouped.
- Use pull requests for review and merge.

## Explicit human approval required
Adding/replacing dependencies or external services; changing authentication, authorization, tenancy, retention, or security; destructive migrations or real-data changes; secrets, credentials, permissions, or production config; merging; deployment; accepting high/critical security risks.

## Pull request checklist
- [ ] Problem and scope clear
- [ ] Acceptance criteria met
- [ ] Design and architecture documented
- [ ] Tests/checks run and results reported
- [ ] Security and privacy reviewed
- [ ] Dependency and asset licences checked
- [ ] Migration, rollback, and operational impact documented
- [ ] No secrets or unrelated files included
- [ ] Human reviewer approved

## Commit hygiene
Use descriptive messages. Do not include credentials, private data, build output, or unrelated formatting churn. Explain skipped validation.
