# Main Branch Protection and Human Approval

## Required GitHub repository settings

Apply these settings to the `main` branch using GitHub repository Settings → Rules → Rulesets (or Branches → Branch protection rules).

Create an active ruleset targeting the default branch `main`:

- Require a pull request before merging.
- Require at least one approval from someone other than the pull-request author, when a second maintainer is available.
- Dismiss stale approvals when new commits are pushed.
- Require approval of the most recent reviewable push.
- Require all conversations to be resolved.
- Require these status checks before merging:
  - `python-tests`
  - `gitleaks`
  - `python-security-quality`
  - `Generate SBOM, check licences, and scan vulnerabilities`
- Require branches to be up to date before merging, if the selected GitHub plan/settings support it.
- Block force pushes.
- Block branch deletion.
- Do not allow bypass for ordinary users or automation; keep any emergency bypass limited to repository owner/admin and document its use.
- Do not enable automatic merging for security-sensitive changes.

## Single-maintainer limitation

A one-approval rule requires an eligible reviewer other than the PR author. If the repository has only one maintainer, that rule can prevent every PR from merging. Add a trusted second maintainer before enabling the approval count. Until then, retain the pull-request requirement and required CI checks, and have the owner perform a deliberate manual review before squash-merging. Do not use self-approval as a substitute.

## Human approval policy

AI agents and automation may create branches, propose patches, run tests, and open pull requests. They must not merge, bypass protections, change repository rules, or deploy. A human maintainer reviews the diff, licence evidence, CI results, security implications, and scope before merging.

## Current verification status

The repository's GitHub API currently returns no repository rulesets. The connected GitHub integration cannot read the classic branch-protection endpoint (permission denied) and does not expose a ruleset-creation action. Therefore this document records the intended policy; it does not claim that GitHub enforcement is already active. An owner must configure and verify the settings in GitHub.

After configuration, verify the active ruleset from Settings → Rules → Rulesets and test that a PR cannot merge when a required check is failing or when required approval is absent.
