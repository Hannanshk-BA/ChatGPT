# Dependency Inventory

**Review date:** 2026-11-28  
**Reviewed branch:** `main` at `d2902251eb0abfcee2818648d806760816041d95`

## Result

The current Python application and test suite use the Python standard library plus imports from this repository. The reviewed source does not currently declare or import third-party Python runtime packages.

Examples of standard-library modules observed include:

- HTTP and URL handling: `urllib`
- JSON and data handling: `json`
- Concurrency: `concurrent.futures`, `threading`
- Filesystem and process utilities: `pathlib`, `os`, `shutil`, `subprocess`, `tempfile`
- Testing: `unittest`, `unittest.mock`
- Other standard modules: `argparse`, `hashlib`, `importlib.util`, `dataclasses`, `typing`, `time`, `re`, `sys`

Internal imports are from the repository's `runtime` and `scripts` packages.

## Manifest and lockfile decision

No `requirements.txt`, `pyproject.toml`, `Pipfile`, `poetry.lock`, or `uv.lock` exists in the reviewed tree. No application dependency manifest or lockfile is added by this inventory change: creating an empty lockfile would imply a package-management contract that the project does not currently need.

The CI security workflow installs pinned analysis tools (`ruff`, `bandit`, and `pip-audit`) in the hosted runner. These are CI tooling dependencies, not application runtime dependencies. They must remain separately inventoried and pinned; they should not be described as dependencies installed by the toolkit for its users.

## Audit coverage and limitations

- Reviewed Python imports across `runtime/`, `scripts/`, and `tests/`.
- Reviewed the existing workflow configuration and repository tree for common Python dependency manifests.
- No third-party Python runtime package was identified in the reviewed source.
- This is a source-level inventory, not a guarantee about optional tools invoked by user-supplied validation commands, external model providers, operating-system packages, GitHub-hosted runner images, or future plugins.
- Re-run the inventory whenever runtime imports, packaging metadata, validation commands, or CI tooling changes.

## Policy for future dependencies

Before adding a third-party dependency, record its exact name, version, source repository, SPDX licence identifier, OSI approval evidence, transitive dependencies, security posture, and any external service/data/cost implications. Reject unclear, source-available, field-of-use-restricted, or non-OSI-approved components under `standards/licensing.md`.

If a runtime dependency is introduced, add an appropriate manifest and reproducible lockfile in the same change, then enable vulnerability and licence checks against that resolved dependency set.
