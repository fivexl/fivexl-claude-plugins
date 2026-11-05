---
name: review-terraform-module
description: Review a Terraform module repository against FivexL's conventions (layout, pre-commit checks, CI, docs, tests, secrets) and list what is missing. Use when the user asks to review, align or prepare a Terraform module for publishing.
---

# Review a Terraform module against FivexL conventions

The checklist below comes from reading FivexL's public `terraform-aws-*` repositories (for example cloudtrail-to-slack,
sso-elevator, tag-generator) on 5 November 2026. Treat it as a starting point and confirm unclear points with the team.

## How to work
1. List the repository files and compare them with the checklist. Do not change anything yet.
2. Report findings in three groups: must fix (security, broken), should fix (conventions), nice to have.
3. Offer to make the changes. Make small, separate commits per topic.

## Checklist
**Layout**
- `versions.tf` with `required_version` and `required_providers` (provider versions with a minimum that was actually tested).
- `variables.tf` (or `vars.tf`) with a description and type for every variable; `outputs.tf` with descriptions.
- `examples/` with at least one complete, working example. `LICENSE`. `README.md`.
- Lambda or script code in `src/` with a `tests/` folder and a script to run them.
- Documentation for upgrades (`UPGRADE-*.md`) and a `CHANGELOG.md` once there are releases; `SECURITY.md` for how to report problems.

**Checks before every commit (`.pre-commit-config.yaml`)**
- `codespell`, `terraform_fmt`, `terraform_validate`, `terraform_tflint`, `terraform_docs` (keeps the inputs/outputs tables in the README current), `terraform_trivy` (security scan).
- For Python: `ruff` and a syntax check.

**CI (`.github/workflows`)**
- A `base` workflow on push and pull request to `main` that runs the same checks. The other FivexL modules call the shared
  workflows in `fivexl/github-reusable-workflows` (`terraform-job.yml`, `python-job.yml`) instead of copying steps.
- Third-party actions pinned to a commit.

**README**
- Starts with the standard FivexL header, a table of contents, why the module exists, usage, an example, known limitations,
  the generated Terraform specs (requirements, providers, resources, inputs, outputs) and the licence.

**Security**
- No state files, `.tfvars` with values, keys or secrets in git (check `.gitignore` and the history).
- Secrets only through sensitive variables or a secret store, never in defaults. Mention that Terraform state can contain secrets.
- IAM policies limited to the resources they need. Public endpoints documented, throttled and, where possible, behind a WAF.
- Defaults that fail closed (an empty allow list refuses everything).

## Output
Finish with a short list: what is already fine, what to fix first, and the commands the user can run to check
(`pre-commit run -a`, `terraform validate`, the test script).
