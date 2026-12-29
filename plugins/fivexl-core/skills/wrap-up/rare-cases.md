# wrap-up: rare cases

Read this only when one of these cases applies. Everything here keeps wrap-up's safety rules: no merge
without a yes, no force-push except the one lease push below, nothing deleted without proof.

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
gh run view <run-id> --log-failed
gh run rerun <run-id> --failed
```

`<run-id>` is in the check's `detailsUrl` (`/actions/runs/<id>`). If no job is in a failed state, use
`gh run rerun <run-id>`. Every other red check is a verdict, including an external check with no readable log.

## Stacked PRs

A PR whose base is another branch. Order the stack bottom-up. After the base has merged (in this run or
earlier), each upper PR needs the following. A stopped upper PR, and anything stacked on it, is skipped with
its reason; independent items continue.

1. Record two SHAs and type them literally from here on: `<base-old-sha>`, the base's final pre-squash head
   (`gh pr view <base> --json headRefOid`, read just before the base merged, or from GitHub for an earlier
   merge), and `<upper-old-sha>`, the upper's current head (`git rev-parse <upper branch>`).
2. `gh pr edit <upper> --base <default-branch>`.
3. In the upper PR's worktree, with a clean tree. Park any uncommitted cross-review fixes first as a patch,
   one file per PR, `/tmp/fivexl-wrap-up-<owner>-<repo>-pr-<number>.patch`, as three separate commands:
   `git add -A`, then `git diff --cached --binary --output=<that path>`, then `git reset --hard`. A failed
   fetch or a rebase conflict (`git rebase --abort`): report and stop that PR.
   ```bash
   git fetch origin
   git rebase --onto origin/<default-branch> <base-old-sha> <upper branch>
   git range-diff <base-old-sha>..<upper-old-sha> origin/<default-branch>..HEAD
   ```
4. Every `range-diff` line must be `=`. Anything else: `git reset --keep <upper-old-sha>`, report, stop.
5. Apply the fixes step 3 approved (`git apply <patch path>` for the parked ones), run the repo's documented
   checks (failure: `git reset --keep <upper-old-sha>`, report, stop), then commit.
6. `git push --force-with-lease=<pr-branch>:<upper-old-sha> origin HEAD:<pr-branch>`. This is the upper
   PR's one wrap-up push, its round 2: red CI stops it, live findings get "merge as-is / skip", and there is
   no further push.

## Session isolated in a worktree

Some harnesses refuse `git -C <path>` aimed at any other worktree of the repo the session is isolated in.
The refusal is **deferred, not unverified**. Run that repo's steps 6 and 7 at the end of step 10, once the
session's worktree is removed and the session is back in the primary checkout. Other covered repos are not
affected and are handled in order. If the session's worktree cannot be removed, the end of step 10 runs
only a branch-only sweep for that repo (step 6's finished test and delete re-check on local branches with
no worktree, plain `git` and `gh` from the current directory) and reports each worktree candidate as deferred.

## Locked worktrees

A worktree with a `locked` line in `git worktree list --porcelain` is left alone and reported as locked.
Unlock and remove a lock only when the operator confirms the lock text names a session that has ended
(for example a lock whose owner process no longer exists); any other lock text means leave it.
