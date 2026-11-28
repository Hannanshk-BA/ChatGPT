# Secret Scanning

The `.github/workflows/secret-scanning.yml` workflow scans the checked-out repository and its full Git history on pull requests to `main`, pushes to `main`, and manual dispatch.

## Scanner provenance

- Gitleaks CLI v8.30.1 is distributed under the MIT licence.
- The workflow downloads the Linux x64 release archive and verifies its SHA-256 digest before installing it.
- The GitHub checkout action is pinned to the full commit SHA for v7.0.1.
- The workflow uses read-only repository permissions and does not print detected secret values (`--redact`).

## If a secret is detected

Treat any finding as potentially exposed:
1. Do not paste the value into an issue, pull request, chat, or log.
2. Revoke or rotate the credential with its provider; deleting the text from the latest commit is not sufficient if it exists in Git history.
3. Review access logs and scope for possible misuse.
4. Coordinate any history rewrite with repository collaborators and only after the credential is revoked.
5. Add a narrowly scoped, documented allowlist entry only when a finding is confirmed to be a non-secret test fixture.

A clean scan is not proof that no secret exists. Detection patterns have false positives and false negatives. Never commit real credentials to test the scanner.

## Licence note

This workflow invokes the MIT-licensed Gitleaks CLI binary directly. It does not use the separate `gitleaks/gitleaks-action` wrapper, whose licensing terms must be reviewed independently.
