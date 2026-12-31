---
name: pr
description: >-
  Pull request: create or update a PR with quality checks, signed commits, CI iteration and a merge of
  the checked commit. Use when /pr is invoked or the user explicitly asks for a PR or merge workflow.
disable-model-invocation: true
---

# Pull request workflow

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

Create a pull request, or update the branch's open one, following the complete quality workflow.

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

```bash
git branch --show-current
gh repo view --json nameWithOwner,defaultBranchRef
```

The second gives `<owner>/<repo>` and `<default-branch>` for every later step. The default branch can have any name, so never assume `main`.
On another branch, continue.

On `<default-branch>`, never commit or push there. Which move replaces it depends on the project:
- **The repo's instructions mandate a worktree**: stop and ask, naming both options. A worktree branches
  fresh from `origin/<default-branch>`, so the staged work does not follow; `git checkout -b` carries it over
  but branches the primary checkout, which that mandate forbids. Neither is this skill's call.
- **No such mandate**: `git checkout -b <descriptive-branch-name>`, which keeps the staged changes.

Name the branch after the change (for example `feature/add-user-auth`, `fix/login-bug`).

**Done when** the current branch is not `<default-branch>`.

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

**Nothing to commit.** If nothing is staged and the branch already has commits ahead of the default branch (for example because the work was committed earlier), skip the commit and go on to the next step.

**Done when** the commit exists (signed), or there was nothing to commit.

## 6. Push to remote

Push with the branch name Step 4 printed:
```bash
git push -u origin <branch>
```
Never push to `<default-branch>`, and never force-push. Record `git rev-parse HEAD` as `<head-sha>`: the commit this session pushed.

**Done when** the push succeeded and `<head-sha>` is recorded.

## 7. Create or update the pull request

```bash
gh pr list --repo <owner>/<repo> --state open --head <branch> --json number,title,body,url,isDraft,baseRefName,headRepositoryOwner
```

A pull request from this repository (`headRepositoryOwner` is `<owner>`) already exists: the push updated it, so create no second one. When its title or body no longer describes the
change, correct only what is wrong, keep the rest, and run `gh pr edit <number> --repo <owner>/<repo> --title '<PR title>' --body-file <path>`.
Otherwise create one. `<base>` is the existing PR's `baseRefName`, or `<default-branch>` for a new one. For both:

- Carry closing keywords into the body: collect every `Closes|Fixes|Resolves #N` from
  `git log --format=%B origin/<base>..HEAD`, same-repo references only, de-duplicated, and add each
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
- For a new PR (add `--draft` if needed):
  ```bash
  gh pr create --repo <owner>/<repo> --base <base> --head <branch> --title '<PR title>' --body-file /tmp/fivexl-pr-<uuid>.md
  ```

**Done when** the PR's number and URL are recorded.

## 8. Wait for CI and check results

- Wait for the checks on `<head-sha>` and read the verdict as [ci-checks.md](../references/ci-checks.md) says. Its "No checks reported" decides whether the repo has no CI; a
  missing configuration file does not.
- If CI fails, investigate: `gh run view <run-id> --repo <owner>/<repo> --log-failed`.
- **Check for review comments**, also in a repo without CI. Read and sort them as [review-threads.md](../references/review-threads.md) says.
  Comments that could not all be read: report and stop. A live finding needs a fix or an answer from the user: go to step 9, and so does failed CI. Go to step 10 only when the checks are green, or the repo has no CI and its gate passed, and nothing is open.

**Done when** the checks have a verdict and every comment is read and sorted.

## 9. Apply fixes and iterate

If CI fails, or a live finding needs a fix or an answer:
1. Identify the failing check and read its logs, or read the comments.
   Ask the user about a finding whose fix would change intended behaviour, and about every security finding: one at a time, the `rare` ones together in one question.
2. Fix the code.
3. Re-run pre-commit hooks and tests.
4. Commit the fixes as in step 5 (signed, message written to a file first) and push. Record the new `<head-sha>`.
5. Wait for the checks again and read the verdict, as in step 8.
6. **Read all review comments again after every push**, as in step 8, people's included. Automated reviewers run on each commit and may
   raise new points.

Repeat **at most twice**, then report what is still open and stop. "Until no unresolved suggestions" is not
an exit condition: the reviewer re-runs on every push and does not converge. It re-posts findings already
fixed, moved to current line numbers, so a new line number is not evidence that a finding is still live.

In a repo without CI, no check says when an automated reviewer is done. The wait of step 8 gives it five minutes; read the comments once after that and take
that reading as final.

**Done when** the checks gate of step 8 passes and every review finding is settled, answered or named as churn, or the two rounds are used up, what is open is reported, and the skill ends here without step 10.

## 10. Merge or wait for reviews

Ask the user: "All checks have passed. Merge #<number> into `<base>` now, or wait for human reviews?" In a repo without CI, say "This repo has no CI; its own tests passed", or that none ran, instead of the first sentence.

- **Merge now** (if branch protection allows): confirm the strategy (squash, merge or rebase). Then read the verdict once more with the one call of
  [ci-checks.md](../references/ci-checks.md): time has passed since step 8. `headRefOid` must be `<head-sha>`, and the checks still green (or still none, in a repo without CI).
  Another head is somebody else's push: report it and stop. Checks that are no longer green go back to step 8.
  Read the reviews again too: the comments as in step 8, and `gh pr view <number> --repo <owner>/<repo> --json isDraft,reviewDecision`. A new live finding goes to step 9. `CHANGES_REQUESTED` or a draft: report it and stop.
  ```bash
  gh pr merge <number> --repo <owner>/<repo> --squash --match-head-commit <head-sha>
  gh pr view <number> --repo <owner>/<repo> --json state,mergedAt
  ```
  Use `--merge` or `--rebase` instead of `--squash` to match the strategy confirmed. `--match-head-commit` makes GitHub refuse the merge when the head moved in between: report that and
  stop, never retry without it. Only `state` `MERGED` counts as merged; `OPEN` can mean a merge queue.

  **No `--delete-branch`.** With `delete_branch_on_merge` set, the remote branch is already gone, so the
  flag's only remaining job is the local branch, which needs the default branch checked out and fails
  whenever a worktree holds it. `gh` then exits non-zero on a merge that already landed, which reads like a
  failed merge. Delete the local branch once the worktree is gone.
- **Wait for reviews**: list likely reviewers from `git log -100 --format=%ae`, count the emails and show
  the ten most active committers. Ask which to request, then
  ```bash
  gh pr edit <number> --repo <owner>/<repo> --add-reviewer <username1>,<username2>
  ```
  and tell the user the PR is ready for review.

**Done when** `state` is `MERGED`, the merge is reported as queued or refused, or the reviewers are requested.

Notes:
- Use the `gh` CLI for GitHub operations.
- Write commit messages and PR descriptions to a file and pass them with `-F` / `--body-file`.
- Make sure all checks pass before requesting review.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
