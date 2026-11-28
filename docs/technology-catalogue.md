# Technology Catalogue

This is a curated starting catalogue, not a universal stack prescription. Entries below are **repository-level candidates** whose root `LICENSE` file was inspected during this catalogue update. The listed SPDX identifiers are OSI-approved according to the SPDX License List's OSI Approved field. Re-check the exact release, distribution, optional features, plugins, assets, and transitive dependencies before adoption.

## How to use this catalogue

1. Start with the product requirements and constraints.
2. Filter candidates by capability and deployment model.
3. Review the upstream repository and exact version intended for use.
4. Confirm the licence for that version and all bundled components.
5. Check maintenance, security advisories, compatibility, cost, and operational burden.
6. Record the decision in an ADR and obtain approval before adding dependencies or services.

## Initial verified candidates

| Area | Project | Repository licence | Suggested evaluation use |
|---|---|---|---|
| Frontend build tooling | [Vite](https://github.com/vitejs/vite) | MIT | Fast dev server and frontend build pipeline |
| Backend framework | [Fastify](https://github.com/fastify/fastify) | MIT | Node.js HTTP APIs and plugins |
| Design tool | [Penpot](https://github.com/penpot/penpot) | MPL-2.0 | Open-source UI design and prototyping |
| Unit/component testing | [Vitest](https://github.com/vitest-dev/vitest) | MIT | JavaScript/TypeScript unit and component tests |
| Browser automation / E2E | [Playwright](https://github.com/microsoft/playwright) | Apache-2.0 | Browser-based end-to-end testing |
| Accessibility testing | [axe-core](https://github.com/dequelabs/axe-core) | MPL-2.0 | Automated accessibility rules in tests |
| Secret scanning | [Gitleaks](https://github.com/gitleaks/gitleaks) | MIT | Detect secrets accidentally committed to source |
| Vulnerability / configuration scanning | [Trivy](https://github.com/aquasecurity/trivy) | Apache-2.0 | Scan dependencies, images, and configuration |
| Dynamic application security testing | [OWASP ZAP](https://github.com/zaproxy/zaproxy) | Apache-2.0 | Test web application security in authorized environments |
| CI server | [Woodpecker CI](https://github.com/woodpecker-ci/woodpecker) | Apache-2.0 | Self-hostable continuous integration |

## Not yet approved for the catalogue

Database engines, cache/queue systems, agent orchestration frameworks, model weights, and hosting platforms are intentionally not listed as approved selections yet. They require separate evaluation of exact licence, model terms, edition boundaries, security, operational cost, and compatibility.

## Important licence boundaries

- The licence on an upstream repository does not automatically cover every model, dataset, plugin, binary, container image, font, icon, template, or hosted service associated with it.
- A free hosted tier is not an open-source licence.
- A project can have open-source core code and proprietary add-ons. Only the reviewed, OSI-licensed portion may be considered for the core.
- Model weights and model-specific terms must be reviewed separately from inference code.
- Catalogue status is not legal advice or a warranty of security or quality.

## Verification record

- Verification method: fetched the upstream root `LICENSE` file through the GitHub connector and checked the SPDX identifier against the SPDX OSI Approved field.
- SPDX reference: [SPDX License List](https://spdx.org/licenses/).
- OSI reference: [OSI Approved Licences](https://opensource.org/licenses).
- Review date: 2026-11-28.
- The automated validator in `scripts/verify_catalogue.py` checks the curated approved-ID allowlist and required metadata. It does not fetch upstream repositories or replace a human review.
