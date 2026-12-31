---
name: fivexl-git-workflow
description: FivexL git, commit and release workflow for repositories (branch per change, commit title format, signed commits, pre-commit, SemVer release tags). Use when committing, opening a pull request, preparing a release or when the user asks how to commit or release in a FivexL repository.
---

# FivexL git and release workflow

These rules come from the `AGENTS.md` of `terraform-aws-sso-elevator` (read on 5 November 2026). Parts are specific to that repository
(its CLI, Homebrew cask and signing); the general parts are marked **general**. If the repository you are in has its own `AGENTS.md`
or contributing guide, **that one wins**. If unsure whether a rule applies here, ask.

## Commits and branches (general)
- Start a new branch from `main` for every change.
- Commit title: `[fix]`, `[feature]` or `[refactoring]` followed by the task name, for example `[feature] add SAML providers input`.
  The message body is a detailed summary of the task.
- Sign commits (`git commit -S`). If signing is not set up, tell the user instead of committing unsigned.
- Commit everything at the end of each task.
- Write each commit message and pull request description to a temp file with your file-writing tool (the OS temp directory, as an absolute path), and pass it:
  `git commit -S -F <file>`, `gh pr create --body-file <file>`. Do not use heredocs or `&&` chains: many agent shells refuse them. Use `git --no-pager` for log and diff so nothing opens a pager.
- Before committing stage the files you changed **by name** (not `git add .`, which can pick up secrets and stray files), then run `pre-commit run -a` as a separate command. Hooks can rewrite files, so stage again afterwards. Then run the repository's tests, and re-run the full test suite after finishing a task.

## Pushing and pull requests
- Pushing a branch and opening a pull request is an outward-facing step: **show the user what will be pushed and wait for their yes.**
- Do not merge your own pull request unless the user explicitly says to.
- Never force-push a shared branch. Never push to `main`.

## Releases (as in sso-elevator; check for other repositories)
- Tags are stable bare SemVer such as `4.4.3`: no leading `v`, no prerelease tags.
- Prepare the release on `main`: keep the version in the code, the generated README documentation and the tag the same, and add the version's
  `CHANGELOG.md` entry in the release pull request.
- Pushing the tag is the only release trigger. GitHub Actions creates the release; do not create a GitHub Release by hand.
- **Never create, move, delete or push a release tag without the user's explicit authorization.** You may prepare and verify a release;
  the maintainer owns the trigger.
- Never rename or delete a `docs/` page or an `UPGRADE-*.md` file (Terraform Registry pages for old tags link to them). Replace a moved page with a stub that links to the new place.

## Never
- Commit secrets, tokens, state files or `.tfvars` with values.
- Skip hooks (`--no-verify`) or bypass signing to make a commit go through. Fix the cause or ask the user.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-skill-issue` skill.
