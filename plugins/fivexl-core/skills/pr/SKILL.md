---
name: pr
description: >-
  Pull request: create a PR with quality checks, signed commits where the repo asks for them, GitHub
  CLI workflow, and CI iteration. Use when /pr is invoked or the user explicitly asks for a PR or merge
  workflow.
disable-model-invocation: true
---

# Pull request workflow

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

Create a pull request following the complete quality workflow.

Follow these steps precisely. Before running any shell recipe, read
[worktree-safe shell](../references/worktree-safe-shell.md): every recipe here follows it. Every `gh`
command, `git push` and signed commit may need network or signing-agent access.

## 1. Run pre-commit hooks

- If `.pre-commit-config.yaml` does not exist in the repo root, skip this step.
- Otherwise run `pre-commit run --all-files`, fix any failure, and re-run until all hooks pass.

**Done when** hooks pass or the step was skipped.

## 2. Run tests

- Look for test commands in the repo's instruction files (`AGENTS.md`, `CLAUDE.md`, `README.md`, or
  similar).
- If none exist, detect the project type and run the usual tests (`pytest`, `npm test`, `cargo test`,
  `make test`, `terraform test` and so on).
- Fix failures and re-run until all pass. If there are no tests, say so.

**Done when** tests pass, or the lack of tests is noted.

## 3. Review the diff and stage intentional changes

- `git diff` and `git diff --cached` to review everything; `git status --short` to list every changed,
  untracked, staged and unstaged file.
- Make sure every change to be included is intentional and correct.
- Do not stage ambiguous or unrelated files; ask the user before including them.
- Unstage anything that should not go in: `git restore --staged <files>`. Stage the rest:
  `git add <files>`.

**Done when** the staged diff holds only intentional PR content and every excluded change is noted.

## 4. Ensure the correct branch

Run `git branch --show-current`. On a feature branch, continue.

On `main` or `master`, never commit or push there. Which move replaces it depends on the project:
- **The repo's instructions mandate a worktree**: stop and ask, naming both options. A worktree branches
  fresh from `origin/<default-branch>`, so the staged work does not follow; `git checkout -b` carries it over
  but branches the primary checkout, which that mandate forbids. Neither is this skill's call.
- **No such mandate**: `git checkout -b <descriptive-branch-name>`, which keeps the staged changes.

Name the branch after the change (for example `feature/add-user-auth`, `fix/login-bug`).

## 5. Create the commit

Write a detailed message with the file-writing tool to `/tmp/fivexl-commit-<uuid>.md`.
Follow the `writing-style` skill; the format given here wins where they conflict.

```markdown
<type>: <short summary>

<detailed description of changes>

- Point 1 about changes
- Point 2 about changes
```

Types: feat, fix, docs, style, refactor, test, chore. Follow the repo's own commit convention if it has one (in FivexL repositories the `fivexl-git-workflow` skill of the `fivexl-dev` plugin, if installed, defines it).

**Signing.** Always sign: commit with `-S`:
```bash
git commit -S -F /tmp/fivexl-commit-<uuid>.md
```
If signing is not configured or fails, stop and tell the user what is missing (key, agent). Never commit
unsigned and never bypass signing to get past an error.

**Nothing to commit.** If nothing is staged and the branch already has commits ahead of the default branch (for example after `implement-plan`), skip the commit and go on to the next step.

**Done when** the commit exists (signed), or there was nothing to commit.

## 6. Push to remote

Push with the branch name Step 4 printed:
```bash
git push -u origin <branch>
```
If the branch already exists remotely, `git push`. Never force-push.

## 7. Create the pull request

- Carry closing keywords into the body: collect every `Closes|Fixes|Resolves #N` from
  `git log --format=%B origin/<default-branch>..HEAD`, same-repo references only, de-duplicated, and add each
  to the end of the body, keeping any text already there. Skip an issue whose
  `gh issue view <n> --repo <owner>/<repo> --json state,stateReason` reads `stateReason` `REOPENED`: a human reopened it, and
  copying the keyword would re-close it at merge.
- Write the description with the file-writing tool to `/tmp/fivexl-pr-<uuid>.md`.
  Follow the `writing-style` skill; the format given here wins where they conflict.
  ```markdown
  ## Summary
  <Brief description of what this PR does>

  ## Changes
  - Change 1
  - Change 2

  ## Testing
  - How the changes were tested

  ## Checklist
  - [ ] Tests pass
  - [ ] Pre-commit hooks pass
  - [ ] Code has been reviewed
  ```
  Use the repo's PR template instead if it has one.
- Create the PR from the file (add `--draft` if needed):
  ```bash
  gh pr create --repo <owner>/<repo> --title '<PR title>' --body-file /tmp/fivexl-pr-<uuid>.md
  ```

**Done when** the PR URL is recorded.

## 8. Wait for CI and check results

- If the repo has no CI configuration (`.github/workflows/`, `.gitlab-ci.yml`, `.circleci/`, `Jenkinsfile`,
  `.travis.yml`), skip the waiting and go on with the review comments below.
- Otherwise wait for checks, then take the verdict from JSON. A shell hook may rewrite `gh pr checks` text
  into pass/fail counts that cannot express `cancelled`, `skipped`, `neutral` or `timed_out`, so use
  `--watch` to wait and `statusCheckRollup` to decide:
  ```bash
  gh pr checks <number> --repo <owner>/<repo> --watch
  ```
  ```bash
  gh pr view <number> --repo <owner>/<repo> --json statusCheckRollup
  ```
  Read each entry's name (`name`, else `context`), `status`, and conclusion (`conclusion`, else `state`).
- If CI fails, investigate: `gh run view <run-id> --log-failed`.
- **Check for review comments**; automated reviewers run on each commit. Read and sort them as [review-threads.md](../references/review-threads.md) says.
  Comments that could not all be read: report and stop. A live finding needs a fix or an answer from the user: go to step 9, and so does failed CI. Go to step 10 only when CI is green or absent and nothing is open.

## 9. Apply fixes and iterate

If CI fails, or a live finding needs a fix or an answer:
1. Identify the failing check and read its logs, or read the comments.
   Ask the user about a finding whose fix would change intended behaviour, and about every security finding: one at a time, the `rare` ones together in one question.
2. Fix the code.
3. Re-run pre-commit hooks and tests.
4. Commit the fixes as in step 5 (signed where required, message written to a file first) and push.
5. Wait for CI again and re-read the verdict from `statusCheckRollup`, never from `gh pr checks` text.
6. **Read all review comments again after every push**, as in step 8, people's included. Automated reviewers run on each commit and may
   raise new points.

Repeat **at most twice**, then report what is still open and stop. "Until no unresolved suggestions" is not
an exit condition: the reviewer re-runs on every push and does not converge. It re-posts findings already
fixed, moved to current line numbers, so a new line number is not evidence that a finding is still live.

**Done when** CI is green and every review finding is settled, answered or named as churn, or the two rounds are used up, what is open is reported, and the skill ends here without step 10.

## 10. Merge or wait for reviews

Ask the user: "All checks have passed. Merge now, or wait for human reviews?" In a repo without CI, say "This repo has no CI" instead of the first sentence.

- **Merge now** (if branch protection allows): confirm the strategy (squash, merge or rebase), then
  ```bash
  gh pr merge <number> --repo <owner>/<repo> --squash   # or --merge / --rebase, to match the strategy confirmed
  ```
  **No `--delete-branch`.** With `delete_branch_on_merge` set, the remote branch is already gone, so the
  flag's only remaining job is the local branch, which needs the default branch checked out and fails
  whenever a worktree holds it. `gh` then exits non-zero on a merge that already landed, which reads like a
  failed merge. Delete the local branch once the worktree is gone. Confirm the merge succeeded.
- **Wait for reviews**: list likely reviewers from `git log -100 --format=%ae`, count the emails and show
  the ten most active committers. Ask which to request, then
  ```bash
  gh pr edit <number> --repo <owner>/<repo> --add-reviewer <username1>,<username2>
  ```
  and tell the user the PR is ready for review.

Notes:
- Use the `gh` CLI for GitHub operations.
- Write commit messages and PR descriptions to a file and pass them with `-F` / `--body-file`.
- Never commit directly to main/master, and never force-push.
- Make sure all checks pass before requesting review.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
