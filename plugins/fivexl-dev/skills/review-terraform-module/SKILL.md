---
name: review-terraform-module
description: Review a Terraform module repository against FivexL conventions (layout, pre-commit checks, CI, docs, tests, secrets, upgrade safety, registry readiness) and list what is missing. Use when the user asks to review, align or prepare a Terraform module for publishing, or asks how a FivexL module repo should look.
---

# Review a Terraform module against FivexL conventions

This is a **read-only review**: do not change files, commit or push anything. Report first, then offer to make the changes (use the
`fivexl-git-workflow` skill when you do).

The checklist was derived on 5 November 2026 from FivexL's public `terraform-aws-*` repositories (cloudtrail-to-slack, sso-elevator,
tag-generator, account-baseline) and the `AGENTS.md` of sso-elevator. It is a starting point: where a point is marked (check), confirm it
with the team before treating it as a rule.

## 1. Look at the repository
List the files, `.github/workflows`, `.pre-commit-config.yaml`, `versions.tf`, the variables and outputs files, `examples/`, `tests/` and the README.
Check the git history for state files, `.tfvars` with values, keys or secrets (`git log --all --stat`, `.gitignore`).

Then find what changed since the latest release. Run `git fetch --tags`, take the highest stable SemVer tag from `git tag --sort=-v:refname`, and read
`git diff <tag> -- '*.tf'`. With no release tag, or when the fetch fails, say so in the report; without a tag, skip "Upgrade safety" below.

**Done when** the repository is read and the release tag you compared with, or its absence, is noted.

## 2. Compare with the checklist

**Layout**
- `versions.tf` with `required_version` and `required_providers` (a provider minimum that was actually tested).
- Variables (`variables.tf` or `vars.tf`) with a description and type for every variable; outputs with descriptions.
- `examples/` with at least one complete, working example. `LICENSE`. `README.md`.
- Lambda or script code in `src/` with `tests/` and one script that runs them. Tests mock all external dependencies (AWS, Slack).
- `SECURITY.md`; `CHANGELOG.md` once there are releases; `UPGRADE-*.md` for breaking changes.

**Before every commit (`.pre-commit-config.yaml`)**
- As in sso-elevator: `codespell`, `terraform_fmt`, `terraform_validate`, `terraform_tflint`, `terraform_docs` (keeps the inputs and outputs tables in the README current), `terraform_trivy`.
- Python (sso-elevator): `ruff` and a syntax check. Stage the files by name (not `git add .`), then run `pre-commit run -a`.

**CI (`.github/workflows`)**
- A `base` workflow on push and pull request to `main` that runs the same checks. cloudtrail-to-slack calls the shared workflows in
  `fivexl/github-reusable-workflows` (`terraform-job.yml`, `python-job.yml`); sso-elevator has its own `base.yml`. Prefer the shared ones where they fit.
  In sso-elevator third-party actions are pinned to a commit.

**README**
- FivexL header and banner, table of contents, why the module exists, usage, example, known limitations, generated Terraform specs
  (requirements, providers, resources, inputs, outputs) and the licence.

**Security**
- No state files, `.tfvars` with values, keys or secrets in git. Secrets only through sensitive variables or a secret store, never in defaults.
  Say that Terraform state can contain secrets.
- IAM limited to what is needed. Public endpoints documented, throttled and, where possible, behind a WAF.
- Defaults that fail closed (an empty allow list refuses everything).

**Upgrade safety** (compared with the latest release tag)
- A resource or module that was renamed, split or changed from `count` to `for_each` has a `moved` block for each old address. Without one, Terraform destroys and recreates it
  for everyone who upgrades.
- A new variable has a default, or the next release is a major version.

**Releases and the Terraform Registry** (check)
- The repository is public and named `terraform-<provider>-<name>`.
- Releases are stable bare SemVer tags such as `1.2.3` (no leading `v`, no prerelease tags). The `CHANGELOG.md` entry is part of the release pull request.
- Never rename or delete a `docs/` page or an `UPGRADE-*.md` file: Registry pages for old tags link to them. Leave a stub that points to the new place.
- The Registry expects the standard module structure at the repository root (check that the layout is accepted).

## 3. Report
Three groups: **must fix** (security, broken), **should fix** (conventions), **nice to have**. Each finding has the file and line (no line for a missing file), what the convention expects, and a short
proposed diff in the report. A missing `moved` block is a must fix. Then one short list: what is already fine, what to fix first,
and the commands to check (`pre-commit run -a`, `terraform validate`, the test script). Ask which group the user wants you to start on.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-skill-issue` skill.
