---
name: implement-plan
description: >-
  Implement a finished plan (the grill-me plan file): split it into tasks, build each in its own
  git worktree with helper agents, check each wave with a read-only reviewer, and merge onto one
  run branch.
argument-hint: "<path-to-plan-file> [--resume <run-dir>] [First read the handoff at <document>.]"
disable-model-invocation: true
---

# Implement a plan

Step 3 of the loop. The plan was decided in step 2 (`grill-me`), so this step is execution, not design.
With a good plan and test scenarios the building is the easy part: stay on the plan, and stop and ask
the moment reality disagrees with it.

This is a deliberately simple version: it runs in waves, one at a time, with the operator's approval at the
start. It does not supervise stalled agents or relay context by itself. At a wave boundary, if the session is
long, run `/handoff` and continue in a fresh session with `--resume <run-dir>`.

Keep every run file in one scratch directory, `<run>`: the session scratchpad if the harness gives one, else
the path `mktemp -d` prints. If the run may be resumed in a later session, use a persistent path instead (a folder the operator names, outside the repository), because a session scratchpad
and the worktrees under it can be cleaned up. Follow [worktree-safe shell](../references/worktree-safe-shell.md): one plain
command per call, bodies through files, recorded values typed literally.

Never push, never force anything, never touch the default branch, never delete a worktree that holds
uncommitted work.

## 1. Preconditions

**A handoff named in the arguments** ("First read the handoff at <document>.") comes before everything else: read it with the Read tool, because the session that started this one waits
for that read. Use its decisions, start directory, blockers and pending items as context. It is not the operator's go: step 2 still shows the table and waits. If it
cannot be read, stop and tell the operator.

Then check each precondition; stop at the first that fails and tell the operator what to fix.

- The plan file exists and is readable. Read it fully. It must contain: the goal, the scope, a task list (or
  enough to derive one), **test scenarios** and what "done" looks like. A plan without test scenarios or a
  done criterion goes back to `/grill-me`.
- The working tree is clean (`git status --short` prints nothing) and `git worktree list` works.
- The repo's own commands are known: read `AGENTS.md`, `CLAUDE.md` or the README for how to run tests, lint and
  pre-commit hooks. If none can be found, ask once.
- **Setup for a fresh worktree** is known: a new worktree has the source but not the installed dependencies, build output or generated files. Find the setup command
  (install, build, generate) in the same files, record it in `<run>/state.md`, and have each helper run it first inside its worktree. If there is none and the tests
  need one, ask once.
- Helpers may be unable to `cd` into a worktree. Tell them to point the tool at the worktree path instead (`git -C <worktree>`, `python -m unittest discover -s <worktree>`,
  or the tool's own directory flag) rather than stopping.
- `--resume <run-dir>`: read `<run-dir>/state.md`. Switch to the run branch it names (`git switch run/<short-plan-name>`) and check that `git branch --show-current`
  prints it **before anything else**, so merges never land on another branch. Reuse the task worktrees the state file lists instead of creating them again (if one is gone, run `git worktree prune` and add it again from its existing task branch), then
  continue from step 4 with the tasks it lists as pending. If the run directory or the run branch is gone, stop and tell the operator.

**Done when** every precondition holds, and the test and lint commands are written down in `<run>/state.md`.

## 2. Build the task table

Turn the plan into tasks. Each task needs: an id, a one-line goal, the files it may touch, the test that proves
it, and the tasks it depends on. Two tasks that touch the same file are never in the same wave. A task that
needs a design decision the plan does not make is not a task yet: stop and ask.

Show the operator the table with the waves (tasks with no open dependency form wave 1, and so on), and end the
turn. **Done when** the operator says go. Corrections are applied and re-shown first.

## 3. Create the run branch

Record the base SHA (`git rev-parse HEAD`) and the current branch name. Create the run branch from it:

```bash
git switch -c run/<short-plan-name>
```

Record the run branch name in `<run>/state.md`.

**Done when** the run branch exists and the base SHA is recorded.

## 4. Dispatch a wave

For each task in the next wave (at most 5 at once), create its worktree on its own branch from the run
branch's current tip, then start one helper agent (subagent) that works only inside that worktree:

```bash
git worktree add <run>/wt/<task-id> -b task/<short-plan-name>/<task-id> run/<short-plan-name>
```

Record each task's branch and the **absolute** path of its worktree in `<run>/state.md`: after a handoff the run directory can be elsewhere.

Give each helper: the task row, the plan file path, the test and lint commands, and these rules.

- Write the tests for the task first, from the plan's test scenarios, then the code.
- Touch only the files listed for the task. If another file must change, stop and report it instead.
- Run the tests and lint and quote the final output. Commit on the task branch with a message that names the task and follows the repo's commit rules from `AGENTS.md` (title format, signing).
  If signing is required and fails, stop and report: never commit unsigned or skip hooks. No push.
- Do not make decisions the plan did not make. Report them as open questions.

**Done when** every task of the wave has a finished helper report: commit SHA, test output, open questions.

## 5. Gate the wave

For each finished task, start one **read-only reviewer** (a fresh subagent that did not write the code). It reads
the task row, the diff (`git diff run/<short-plan-name>...task/<short-plan-name>/<task-id>`) and the quoted test
output, and answers with these lines and nothing else:

```text
TASK: <id>
CRITERIA MET: yes | no, and which part is missing
TESTS: ran and passed | not run | failed
OUT OF SCOPE FILES: none | <paths>
SECRETS OR CREDENTIALS IN DIFF: none | <where>
VERDICT: pass | fail
```

A `fail` gets one fix attempt: a fresh helper in the same worktree, given the reviewer's findings, then one more
review. A second `fail`, or any open question from a helper, makes the task **blocked**: record it in
`<run>/state.md` and ask the operator before anything else is merged.

**Done when** every task of the wave is `pass` or blocked-and-reported.

## 6. Merge back

Merge each passed task branch into the run branch, one at a time, in dependency order:

```bash
git merge --no-ff -S task/<short-plan-name>/<task-id>
```

On a conflict, stop and show it to the operator; never resolve a conflict by guessing. After the wave, run the
repo's tests and lint on the run branch. A failure there is a blocked wave: report it, do not start the next one.
Then remove the worktrees of the merged tasks (`git worktree remove <the path in state.md>`), and keep any that are
blocked. Update `<run>/state.md`: each task done, blocked or pending, with its commit.

If tasks remain, go back to step 4 for the next wave.

**Done when** every wave is merged, or the run is stopped with a stated reason in `<run>/state.md`.

## 7. Finish

Report: the run branch and its base SHA, each task and its outcome, the final test and lint result, every open
question and every blocked task. Then name the next steps: `/cross-review` to check the change independently, then
`/wrap-up` to merge and clean up. The run branch is not pushed and not merged: those stay with the operator.

**Done when** the report is shown and `<run>/state.md` is complete.

## Limits

- Helper agents are told to stay in their worktree and in scope, and the reviewer checks it, but nothing
  enforces it at operating-system level.
- Tasks that depend on each other run in later waves, not in parallel.
- No automatic recovery from a stalled agent: stop the run and use `--resume`.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
