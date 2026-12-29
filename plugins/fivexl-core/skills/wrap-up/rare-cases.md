# wrap-up: rare cases

Read a section only when its case applies. The safety rules of [SKILL.md](SKILL.md) hold here too.

## CI run without a verdict

A run that ended without producing a verdict is infrastructure, not a verdict. Re-run it, at most **two
retries per run**, then report and stop that PR. Classify from the check's `conclusion` and the failing
step's own explicit statement, never from generic log text:

- `cancelled`: first look in the run list for a **newer run on the same `headSha`** (a concurrency cancel)
  and wait on that one instead.
- runner killed: `exit code 143`, or "runner has received a shutdown signal".
- `timed_out`.
- the review workflow's own guard, such as "Review did not complete ... Failing rather than reporting a
  clean review".

```bash
gh run view <run-id> --repo <owner>/<repo> --log-failed
gh run rerun <run-id> --repo <owner>/<repo> --failed
```

`<run-id>` is in the check's `detailsUrl` (`/actions/runs/<id>`). If no job is in a failed state, use
`gh run rerun <run-id>` without `--failed`. Every other red check is a verdict, including an external check with no readable log.

## No checks reported

Checks can come from outside GitHub Actions, with no workflow file and no Actions run, and they can appear a
minute after the push. So "no checks" is a claim you prove. Read all three:

```bash
gh pr view <number> --repo <owner>/<repo> --json statusCheckRollup
gh run list --repo <owner>/<repo> --commit <head-sha> --json databaseId,status,conclusion
gh pr list --repo <owner>/<repo> --state merged --limit 5 --json number,statusCheckRollup
```

Repeat the first two every 30 seconds until something appears, for at least five minutes after the last push.

- Something appears: wait for it and gate on it.
- Nothing appears, but recent merged PRs had checks, or the PR head has a file in `.github/workflows/` that runs on pull requests or on a push to this branch: CI is
  missing here, not absent. Report and stop that PR.
- Nothing appears, and recent merged PRs had none either (or there are none): the repo has **no CI**. Any
  failed lookup means you do not know: report and stop.

**No CI: the repo's own tests are the gate.** Run what its `AGENTS.md`, `CLAUDE.md`, `README.md` or build files name as tests,
on exactly the PR head: in the PR's worktree when its `HEAD` is `<head-sha>` and `git status --porcelain` is
empty, otherwise in a fresh scratch clone (`git clone --shared --no-checkout . <new path>`, then
`git -C <new path> checkout --detach <head-sha>`). Pass: the CI gate passes; say "no CI, local
tests passed" in the report. Fail: report and stop. No tests, or they cannot run here: ask "No CI and no tests
ran. Merge / skip?".

## Repos with 300 or more PRs

A truncated list proves nothing about what is missing from it. Two lookups close the gap:

```bash
gh pr list --repo <owner>/<repo> --state open --limit 5000 --json number,headRefName,headRefOid,baseRefName
gh api -X GET search/issues -f q="repo:<owner>/<repo> is:pr <tip>"
```

The coverage is complete when the open list has fewer rows than its limit **and** the search returned
`"incomplete_results":false`. Then `total_count` 0 means no PR has this tip; any hit joins the pool after
`gh pr view` gives its `headRefOid`. Anything else stays **unknown**.

## Branch behind the default branch, not pushed yet

After step 2's commit and before the review gate, when `git rev-list --count HEAD..origin/<default-branch>` is not 0:

1. `git rev-list --merges --count origin/<default-branch>..HEAD` is not 0: do not rebase, because a rebase
   drops merge commits and the conflict resolutions in them. Continue with the branch as it is.
   Do the same when the tree still holds changes you left out of the commit.
2. Record `<old-tip>` (`git rev-parse HEAD`) and `<old-base>` (`git merge-base origin/<default-branch> HEAD`).
3. `git log --format=raw <old-base>..HEAD` shows whether the commits carry a `gpgsig` line.
4. Rebase. `-S` signs again, because a rebase drops signatures; leave it out only when no commit was signed
   and neither the repo nor the operator asks for signed commits.
   ```bash
   git rebase -S --no-autostash --no-update-refs origin/<default-branch>
   git log --format=raw origin/<default-branch>..HEAD
   git range-diff --no-color <old-base>..<old-tip> origin/<default-branch>..HEAD
   ```
5. A conflict: `git rebase --abort`, report, stop that PR. With `-S`, a commit without `gpgsig`:
   `git reset --keep <old-tip>`, report, stop.
6. A `range-diff` line that is not `=` is a changed patch. Tell the operator; it counts as changed since the
   review, whatever the review gate says.

A branch that is **already pushed** is not rebased here. When GitHub refuses the merge because it is behind or
conflicts (`mergeStateStatus` `BEHIND` or `DIRTY`), report it and ask: "rebase it and push with a lease / skip".
On a yes, use the steps above, then push as in step 6 of "Stacked PRs"; the new head goes through step 3 again.

## Stacked PRs

A PR whose base is another branch. Order the stack bottom-up. After the base has merged (in this run or
earlier), each upper PR needs the following. A stopped upper PR, and anything stacked on it, is skipped with
its reason; independent items continue.

1. Record two SHAs and type them literally from here on: `<base-old-sha>`, the base's final pre-squash head
   (`gh pr view <base> --repo <owner>/<repo> --json headRefOid`), and `<upper-old-sha>`, the upper's current head on GitHub. The
   local branch must be at that same commit; if not, report and stop that PR.
2. In the upper PR's worktree, with a clean tree. Park any uncommitted cross-review fixes first as a patch,
   one file per PR, `/tmp/fivexl-wrap-up-<owner>-<repo>-pr-<number>.patch`, as separate commands:
   `git add -A`, then
   `git diff --cached --binary --full-index --no-color --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/ --output=<that path>`, then
   `git apply --cached --check -R <that path>`, then `git diff --quiet`, which fails when a file changed after the `add`. Only when both succeed and the patch is not empty: `git reset --hard`. A merge commit in `<base-old-sha>..<upper-old-sha>`, a failed fetch or a rebase
   conflict (`git rebase --abort`): report and stop that PR. `-S` as in the section above.
   ```bash
   git fetch origin
   git rebase -S --no-autostash --no-update-refs --onto origin/<default-branch> <base-old-sha> <upper branch>
   git range-diff --no-color <base-old-sha>..<upper-old-sha> origin/<default-branch>..HEAD
   ```
3. Every `range-diff` line must be `=`, and every signed commit must still be signed. Anything else:
   `git reset --keep <upper-old-sha>`, report, stop. Name the parked patch file, so that it is not lost.
4. Apply the fixes step 3 approved (`git apply <patch path>` for the parked ones), run the repo's documented
   checks (failure: report and stop, push nothing), commit, and run the [review gate](review-gate.md) on `HEAD` before the push,
   with the default branch as the base branch. The PR on GitHub is still unchanged, so stopping here leaves nothing half done.
5. `gh pr edit <upper> --repo <owner>/<repo> --base <default-branch>`.
6. `git push --force-with-lease=refs/heads/<pr-branch>:<upper-old-sha> origin HEAD:refs/heads/<pr-branch>`. This is the
   upper PR's one wrap-up push, its round 2: run step 3 on the new head. Red CI stops it, live findings get "merge as-is / skip", and there is
   no further push.

## Pulled before the old commit was recorded

Step 7 needs the commit the default branch was on before the pull. When the pull already happened, take it from
the reflog:

```bash
git -C <primary> reflog show <default-branch> --date=iso
```

Newest first. **Identify the entry of the pull** (`pull ...: Fast-forward`, `merge origin/...`) that brought in this run's merges;
`<pre-pull-sha>` is the commit of the entry directly **below** it. Do not count: `@{1}` is only the last thing that moved the branch, and `HEAD~1` is one merge
back, not all of them. No entry fits: the commit is unknown, so show the documented post-merge steps and ask before running them.

## Session isolated in a worktree

Some harnesses refuse `git -C <path>` aimed at any other worktree of the repo the session is isolated in.
The refusal is **deferred, not unverified**. Run that repo's steps 6 and 7 at the end of step 10, once the
session's worktree is removed and the session is back in the primary checkout. Other covered repos are not
affected and are handled in order. If the session's worktree cannot be removed, the end of step 10 runs
only a branch-only sweep for that repo (step 6's finished test and delete re-check on local branches with
no worktree, plain `git` and `gh` from the current directory) and reports each worktree candidate as deferred.
