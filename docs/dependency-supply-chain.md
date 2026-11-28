# SBOM and Vulnerability Scanning

## CI workflow

`.github/workflows/dependency-supply-chain.yml`:

- Generates a CycloneDX JSON SBOM from the repository source using Syft.
- Installs Syft and Grype from pinned official release archives and verifies each archive with a fixed SHA-256 digest before execution.
- Scans the generated SBOM with Grype and fails the job for known vulnerabilities rated High or Critical.
- Uploads the SBOM as a 30-day GitHub Actions artifact.
- Uses read-only repository permissions and SHA-pinned GitHub Actions.

Syft and Grype are Apache-2.0 licensed. Their release versions and checksums are deliberately pinned; updates require a reviewed version and checksum change.

## Current dependency inventory

The source-level inventory currently finds no third-party Python runtime dependencies. The SBOM may therefore contain no application package components. This is an expected result, not evidence that every external runtime environment or optional operator-supplied command has been inventoried.

The workflow scans what Syft discovers in the checked-out repository. It does not scan a deployed image, the GitHub runner's entire operating system, external model providers, or arbitrary commands configured by an operator.

## Vulnerability threshold

The CI gate fails on High or Critical findings. Lower-severity findings remain visible in the Grype output for review. Vulnerability databases are updated by the tool at run time; a scan can be affected by upstream database availability.

## Licence compliance boundary

An SBOM is an inventory and evidence input, not automatic OSI approval. Every discovered dependency and transitive component must still be checked against `standards/licensing.md`, including exact version, SPDX identifier, upstream licence text, and any optional feature/add-on terms. Unknown or non-OSI-approved licences must not be admitted to the core toolkit.

Because the current Python source has no third-party runtime dependencies, a package-level licence allowlist gate would currently have no package records to evaluate. Add a machine-enforced licence gate alongside the first actual runtime dependency, using the resolved lockfile and reviewed SPDX licence identifiers. Do not infer licence approval from a package name or SBOM presence.
