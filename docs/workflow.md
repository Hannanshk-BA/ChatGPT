# Engineering Delivery Workflow

## 1. Discover
Inspect repository structure, manifests, framework versions, conventions, and tests. Identify users, critical tasks, data sensitivity, integrations, and deployment target. Separate confirmed requirements from assumptions.
**Output:** project brief and repository assessment.

## 2. Define
Map primary, alternate, and failure journeys. Include authentication, onboarding, core tasks, settings, account lifecycle, loading, empty, error, validation, success, offline, and permission states. Write measurable acceptance criteria and non-goals.
**Output:** requirements and acceptance criteria. Human approval: Gate A.

## 3. Architect
Define system boundaries, components, data ownership, API contracts, and trust boundaries. Document authentication, authorization, tenancy, retention, backups, observability, failure handling, cost, and lock-in.
**Output:** architecture notes and ADRs. Human approval: Gate B.

## 4. Design
Establish tokens for colour, typography, spacing, radii, elevation, motion, and breakpoints. Design reusable components and page templates. Specify responsive behaviour, keyboard interaction, focus, contrast, and reduced motion.
**Output:** design specification and flow review. Human approval: Gate C.

## 5. Plan implementation
Break work into small vertical slices. Define API/component contracts. Identify dependencies, licences, migrations, security controls, and test coverage.
**Output:** ordered implementation plan. Human approval: Gate D.

## 6. Implement
Implement one user-visible flow at a time. Separate UI, business logic, persistence, and integrations. Validate input server-side, enforce authorization server-side, and keep secrets outside source and client bundles.

## 7. Verify
Run relevant formatting, lint, type, unit, integration, E2E, accessibility, dependency, secret, build, performance, and visual checks where tools exist. Report commands, environment, results, skipped checks, and limitations. A planned test is not a passed test.

## 8. Review and release
Review the complete diff and licence changes. Confirm migrations, backup, rollback, monitoring, and incident response. Human approves release readiness, merge, and deployment. Human approval: Gate E.

## Definition of done
Acceptance criteria met; primary and failure states implemented; authorization and validation enforced; responsive/accessibility requirements checked; relevant tests executed and reported; licences reviewed; documentation updated; required human approval obtained.
