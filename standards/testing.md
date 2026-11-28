# Testing and Quality Standard

## Test strategy
Choose tests by risk and user journeys, not coverage percentage alone.
- Unit: domain rules, validation, pure functions, state transitions.
- Integration: database, API, queues, auth, service boundaries.
- End-to-end: critical journeys across real application boundaries.
- Accessibility: semantic checks, keyboard, assistive technology where feasible.
- Visual: key layouts, breakpoints, component states.
- Security: dependency, secret, static, and dynamic checks as appropriate.
- Performance: startup, route load, interaction latency, query performance, bundle size.

## Test design
Cover success, invalid input, unauthorized access, not found, conflict, rate limiting, and dependency failure where relevant. Use deterministic fixtures and isolated test data. Avoid real credentials and production personal data. Test tenant isolation and role boundaries. Test migrations and regression fixes.

## Quality gates
No unexplained critical test failures; no unresolved critical/high security issue without documented human risk acceptance; evidence for critical journeys; reproducible build; skipped tests documented.

## Reporting
Record command, tool/version if known, environment, result, and output. Distinguish not run, blocked, skipped, passed, and failed. Never infer a pass from configuration alone.
