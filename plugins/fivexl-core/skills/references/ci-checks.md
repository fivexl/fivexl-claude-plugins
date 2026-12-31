# Checks on a pull request

How `pr` and `wrap-up` wait for the checks of a pull request and decide whether they are green. Always name the pull request by number: a bare
command takes the one of the current branch.

## Which checks to expect

Checks register one by one after a push, so "nothing is pending" can mean "not there yet". Collect the names to expect from recent merged pull requests:

```bash
gh pr list --repo <owner>/<repo> --state merged --limit 5 --json number,statusCheckRollup
```

A check's name is its `name`, else its `context`. Add the jobs of each workflow at the pull request's head that runs on pull requests, new ones included.
Leave out a check that those workflows no longer run, or whose path filter this pull request does not match.

## Wait

With a tool timeout of 600 seconds, and with each expected name in single quotes. Whoever writes the workflow picks the name, so write a single quote inside it as `'\''`:

```bash
bash <skill base dir>/../../scripts/wait-for-ci.sh <owner>/<repo> <number> <head-sha> '<check>' '<check>'
```

| Exit | Meaning | Do |
|---|---|---|
| 0 | every check finished | read the verdict below |
| 2 | a bad argument or setting, or `gh` or `python3` is missing | read the message and fix it |
| 3 | `gh` failed | report the reason and stop this pull request |
| 4 | no check appeared | "No checks reported" below |
| 5 | an expected check never appeared | ask: name it, and say whether a workflow at the head should run it |
| 6 | time is up | the last line says what it waits for: run it again, at most three times, then report that |
| 7 | the pull request has another head | somebody else pushed: never merge that head on the old result |

## Verdict

The script says only that the checks ended. Read the commit and its checks **in one call**, so that both belong together:

```bash
gh pr view <number> --repo <owner>/<repo> --json headRefOid,statusCheckRollup
```

**Green** means that `headRefOid` is the commit you waited for, every expected check is there, at least one check succeeded, and none failed or is pending.
Failed means `FAILURE`, `ERROR`, `CANCELLED`, `TIMED_OUT`, `ACTION_REQUIRED`, `STARTUP_FAILURE` or `STALE`.
**Only the newest run of a check counts:** of the entries with the same `workflowName` and `name`, judge the one with the latest `startedAt`; one that has not started yet is the newest. When that one is cancelled or timed out, the code
is not proven bad: see "CI run without a verdict" in [rare-cases.md](../wrap-up/rare-cases.md).
Take the verdict only from this JSON: a shell hook can rewrite the text of `gh pr checks`, which also hides cancelled, skipped and timed-out checks.

A `SKIPPED` or `NEUTRAL` check counts as neutral when it ended the same way on the recent merged pull requests, such as a deploy job that runs only on the default branch. Otherwise ask.

## No checks reported

Checks can come from outside GitHub Actions, with no workflow file and no Actions run. So "no CI" is a claim you prove, after the script's exit 4. Read:

```bash
gh run list --repo <owner>/<repo> --commit <head-sha> --json databaseId,status,conclusion
```

- It lists a run: wait again and gate on it.
- Nothing, because **no check applies**: every workflow at the head is excluded by its own `paths`, `paths-ignore` or `branches` filter, and the checks on recent merged pull requests came only from those
  workflows. Go on as for a repo without CI, and say "no check applies to this pull request" instead of "no CI".
- Nothing, but otherwise recent merged pull requests had checks, or the head has a file in `.github/workflows/` that runs on pull requests or on a push to this branch: CI is
  missing here, not absent. Report and stop this pull request.
- Nothing, and recent merged pull requests had none either (or there are none): the repo has **no CI**. Any failed lookup means you do not know: report and stop.

**No CI: the repo's own tests are the gate.** They run the pull request's code on this machine, with the user's credentials in reach. When its author (`gh pr view <number> --repo <owner>/<repo> --json author`)
is not the user (`gh api user`), name the author and the test command and ask before running them. Without a yes, no tests ran. Run what its `AGENTS.md`, `CLAUDE.md`, `README.md` or build files name as tests,
on exactly the head: in a worktree whose `HEAD` is `<head-sha>` and whose `git status --porcelain` is
empty, otherwise in a fresh scratch clone (`git clone --shared --no-checkout . <new path>`, then
`git -C <new path> checkout --detach <head-sha>`). Pass: the CI gate passes; say "no CI, local
tests passed" in the report. Fail: report and stop. No tests, or they cannot run here: ask "No CI and no tests
ran. Merge / skip?".
