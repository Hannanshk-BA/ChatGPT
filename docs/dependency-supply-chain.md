# Automated Licence Compliance

## CI gate

The dependency supply-chain workflow runs `scripts/check_licenses.py` against the generated CycloneDX SBOM and the reviewed `policies/approved-licenses.json` allowlist. It writes `license-compliance-report.json` and uploads that report with the SBOM.

The gate is deliberately fail-closed:

- Every SBOM component must contain exactly one explicit SPDX licence identifier.
- Only exact identifiers in the allowlist pass.
- Missing identifiers, custom `LicenseRef` identifiers, licence names without SPDX IDs, expressions (including `OR` expressions), malformed entries, and unlisted identifiers fail.
- The SBOM root project in `metadata.component` is not treated as a third-party component.
- An empty component list passes but is reported explicitly as zero components; it is not proof of a complete dependency inventory.

## Allowlist governance

The allowlist is intentionally narrower than the full OSI catalogue. Its initial entries are MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, MPL-2.0, and EPL-2.0. They are cross-checked against the official [OSI Approved Licences list](https://opensource.org/licenses) and the [SPDX licence list](https://spdx.org/licenses/).

Adding an identifier requires a reviewed change to the policy file with evidence. OSI approval alone does not replace checking the exact upstream project/version, notices, patent terms, feature/add-on coverage, and transitive dependencies. Any source-available, custom, field-of-use-restricted, Commons-Clause-style, or proprietary paid add-on remains excluded from the core toolkit.

## Scope and limitations

This gate evaluates only the components and licence metadata present in the generated SBOM. Syft's source-directory scan may not capture every runtime environment, operator-supplied command, hosted service, model weight, dataset, font, icon, image, or other asset. The report records these limitations. It does not independently fetch upstream licence files or provide legal advice. Human review remains mandatory before adopting a dependency.

When a real runtime package manager and lockfile are introduced, the same review must cover the complete resolved/transitive dependency set. Missing or ambiguous package metadata must not be silently treated as approved.
