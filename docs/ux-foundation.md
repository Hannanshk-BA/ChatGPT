# UX Foundation v1 — Information Architecture and Screen Inventory

**Status:** Proposed; pending human design approval  
**Related:** [Product Requirements Document](product-requirements.md), [Design System Standard](../standards/design-system.md)

## 1. UX principles

1. Lead with project outcomes and next actions, not agent activity noise.
2. Make approval gates, blockers, risks, and provenance visible at the point of decision.
3. Distinguish proposed, validated, approved, merged, and released states.
4. Keep specialist details available without overwhelming the project overview.
5. Never make an AI action look like a human approval.
6. Design every flow for loading, empty, error, retry, success, offline, and permission-denied states.
7. Responsive and accessible behaviour is part of the base design, not a later polish phase.

## 2. Proposed information architecture

- **Global shell**
  - Workspace switcher
  - Project navigation
  - Notifications/activity
  - Help and account settings
- **Workspace**
  - Overview
  - Projects
  - Integrations
  - Workspace members and roles (future hosted capability)
- **Project**
  - Overview
  - Brief and requirements
  - Plan and task board
  - Agent activity
  - Reviews and proposals
  - Validation runs
  - Pull requests and CI
  - Decisions and audit history
  - Project settings
- **Account**
  - Profile and preferences
  - Model/provider connections
  - Security and sessions (future hosted capability)

Navigation labels are proposed and should be usability-tested before implementation.

## 3. Screen inventory

| Screen | Primary user question | Main content | Primary action |
|---|---|---|---|
| Sign-in / connect | How do I access a workspace? | Authentication and connection status | Sign in / connect |
| Workspace overview | What needs attention? | Projects, pending approvals, blockers, recent activity | Open project |
| Project creation | What are we building? | Guided project brief | Create project |
| Project overview | Is this project on track? | Phase, progress, blockers, approvals, recent decisions | Continue next step |
| Brief and requirements | What is in scope? | Problem, users, goals, constraints, acceptance criteria | Submit for scope review |
| Plan and task board | What work is planned and blocked? | Dependency-aware task board/list and filters | Review plan |
| Task detail | What is this task expected to do? | Agent role, inputs, dependencies, gate, outputs, risks | Approve eligible gate / inspect result |
| Agent activity | What are agents doing? | Agent/task timeline, status, failures, cost metadata if available | Inspect task |
| Review bundle | What did agents propose? | Summary, assumptions, risks, conflicts, file proposals | Select proposals for validation |
| Proposal diff | What will change? | Before/after diff, provenance, rationale, stale-hash warnings | Send selected proposal to validation |
| Validation run | Did the selected proposal pass checks? | Command list, logs summary, results, limitations | Inspect report |
| Pull request and CI | Is the change ready for human merge review? | PR link, diff summary, required check results | Open PR in GitHub |
| Decisions and audit | Who approved what and when? | Approval events, plan changes, validation and release records | Inspect event |
| Integrations | Which external services are connected? | GitHub/provider connection state and scopes | Connect / revoke |
| Project settings | How is this project configured? | Project metadata, policy, retention/export controls | Save settings |

Authentication, hosted workspace membership, billing, and account-security screens are conditional on the eventual deployment model; they are not current CLI features.

## 4. Primary navigation model

### Desktop
- Persistent left sidebar: workspace switcher, project navigation, and project sections.
- Main content: one clear page title, context/status summary, primary action, then supporting detail.
- Right-side contextual panel only when it adds value (task dependencies, approval evidence, or activity); avoid three-column density by default.

### Mobile
- Compact top bar with workspace/project context.
- Primary navigation through a labelled menu or bottom navigation with no more than five top-level destinations.
- Task board switches to a readable list; dependency details open in a dedicated task view.
- Diff and log content may scroll horizontally only within clearly labelled, bounded regions; page-level horizontal overflow is prohibited.
- Sticky primary actions must not obscure content or keyboard focus.

## 5. Key user journeys

### Journey A — Start a project
1. Open workspace.
2. Choose Create project.
3. Enter problem, target users, goals, constraints, and non-goals.
4. Review generated scope summary.
5. Submit for human scope approval.
6. See the project overview with pending gate clearly identified.

### Journey B — Plan and dispatch specialist work
1. Open project brief.
2. Inspect proposed tasks, dependencies, owners, risks, and acceptance criteria.
3. Resolve missing information and task conflicts.
4. Approve the required gate.
5. Start eligible tasks.
6. Monitor running, blocked, failed, and completed tasks.

### Journey C — Review and validate proposals
1. Open review bundle.
2. Read consolidated summary, assumptions, risks, and conflicts.
3. Select one or more specific task proposals.
4. Inspect proposed file changes and provenance.
5. Explicitly send selection to isolated validation.
6. Review validation results and limitations.
7. Decide whether to prepare a PR.

### Journey D — Merge and release
1. Open linked PR and inspect complete diff.
2. Verify required CI, security, SBOM, licence, and vulnerability checks.
3. Resolve all review conversations.
4. Human maintainer makes explicit merge decision.
5. Treat deployment/release as a separate approval and action.

## 6. Shared status vocabulary

| Status | Meaning | UX treatment |
|---|---|---|
| Draft | Not submitted for review | Editable; clearly not approved |
| Awaiting approval | Human decision required | Prominent label and next action |
| Ready | Dependencies and gates permit execution | Dispatch action available to authorized user |
| In progress | Work is running | Progress and last update |
| Blocked | Dependency, gate, or policy prevents work | Explain exact reason and recovery action |
| Failed | Work or validation failed | Show concise cause and retry/repair path |
| Proposed | Agent has returned an unapproved result | Never style as accepted |
| Validated | Configured checks completed successfully | Show exact checks and limitations |
| Approved | Authorized human approved a defined scope | Show actor, time, and scope |
| Merged | GitHub confirms merge | Link commit and PR |
| Released | Human-confirmed release event | Link release evidence |

Do not use colour alone to distinguish statuses. Pair labels with text and icons.

## 7. Component inventory

- Workspace/project switcher
- Sidebar and mobile navigation
- Project summary card
- Phase/progress indicator with accessible text
- Approval gate panel
- Task list/board and dependency indicator
- Agent/task activity timeline
- Risk and blocker summary
- Proposal file list and diff viewer
- Validation result list
- CI status list
- Audit event table
- Confirmation dialog for destructive or consequential actions
- Toast/inline notification and recoverable error panel
- Empty-state panel with a clear next action

Each component requires documented variants and keyboard, focus, disabled, loading, error, and responsive behaviour before production implementation.

## 8. Design system decisions to make at Gate C

Do not lock visual styling before the owner approves direction. The design system must define:
- Typography family, scale, weights, and line heights.
- Spacing scale, grid, and responsive breakpoints.
- Semantic colour tokens for background, surface, text, border, focus, success, warning, danger, and informational states.
- Shape, elevation, icon family, and illustration style.
- Light/dark theme behaviour and contrast requirements.
- Motion duration/easing and reduced-motion alternatives.
- Component density and data-visualization conventions.

Fonts, icons, illustrations, and UI assets must have OSI-compatible or otherwise explicitly approved licences appropriate to their use. Dependency licence policy applies to software; asset rights must be reviewed separately.

## 9. Accessibility and responsive acceptance

- All actions are keyboard accessible with visible focus.
- Controls have accessible names and associated labels.
- Status changes and validation errors are announced to assistive technology.
- Focus is managed when dialogs open/close and after navigation.
- Text remains usable at 200% zoom and with text resizing.
- Colour contrast meets WCAG 2.2 AA targets.
- Status is not conveyed by colour alone.
- Reduced-motion preference is respected.
- Mobile layouts have no clipped controls or page-level horizontal overflow.
- Tables, boards, diffs, and logs have usable narrow-screen alternatives.

## 10. UX open questions

1. Which platform is first: desktop web, mobile web, desktop app, or local CLI-first?
2. Should the default landing page be workspace-wide or the last-opened project?
3. Is a Kanban board, dependency list, or combined board/list the preferred task representation?
4. Should model/provider cost be shown live, summarized per task, or only in reports?
5. Which actions should be available on mobile, especially proposal and diff review?
6. What visual direction should be explored: neutral developer tool, high-density operations console, or more guided product workspace?
7. Is light/dark mode required at first release or can one accessible theme launch first?

## 11. Design gate

Gate C is not complete until the human owner approves:
- Platform and navigation model.
- Screen inventory and primary journeys.
- Task and approval visualization.
- Visual direction and design tokens.
- Responsive and accessibility acceptance criteria.
