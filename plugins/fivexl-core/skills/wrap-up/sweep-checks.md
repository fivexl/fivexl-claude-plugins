# wrap-up: can this finished worktree go?

Run every check on every worktree that passed the finished test, and on your own worktree in step 10. One
failed or unclear check keeps the worktree. Run them again immediately before the removal.

## In use

```bash
bash <skill base dir>/../../scripts/cwd-in-use.sh <path>...
```

It prints `<pid>`, `<command>` and `<cwd>` for each process working in or below a path. It already leaves out
this session's own agent process, that agent's keep-awake helper and the check itself. Run it as a plain
command: a pipe would add processes.

- A line under the path: keep, "in use by `<command>`", whatever the lock says. This includes other jobs of
  this session, such as a background server.
- **Your own worktree in step 10, and every line ends in `own`** (a process that this session's agent started: a connected tool, a terminal helper, a job): show each with
  `ps -o pid=,args= -p <pid>` and ask "remove the worktree anyway / keep it". No answer keeps it.
- Non-zero exit (no `lsof`, for example): the answer is unknown. Remove **no** worktree in this pass.

## Locked

The `locked` line of `git worktree list --porcelain`. For a text like
`claude session <name> (pid <pid> start <date>)` or `claude agent <name> (pid ...)`, run
`ps -o pid=,lstart=,command= -p <pid>`:

- The process is alive, is `claude`, and the minutes and seconds of its start match the lock (the hour may
  differ by time zone): **live**. Keep, "live lock".
- `ps` ran and shows no such process, or another command or start time: **stale**. `git -C <primary> worktree unlock
  <path>` right before the removal.
- Any other lock text, or `ps` could not run: keep. Unlock only when the operator confirms the owner is gone.

## Files that would be lost

```bash
git -C <path> status
git -C <path> status --porcelain --ignored=matching --untracked-files=normal --ignore-submodules=none
git -C <path> ls-files -v
```

The third shows edits that `status` hides: keep the worktree when a line starts with a lowercase letter, or with `S` while that file exists on disk.
The first output names a rebase, merge, cherry-pick or bisect in progress: keep. In the second, sort each line:

- **Known cache:** an ignored (`!!`) or untracked (`??`) path that is, or lies inside, a directory named
  `node_modules`, `.venv`, `__pycache__`, `.terraform`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`,
  `.nox`, `.turbo` or `.parcel-cache`. It may go.
- **Any other ignored or untracked path:** keep. It may exist nowhere else. An ignored `.env`, `notes/raw.md`
  or `dist/` counts, and so does a directory that you cannot tell is only a cache.
- **Tracked change:** keep. One exception is described under "Submodules".

**Ask once**, for all worktrees kept for these two reasons together: list the files per worktree and ask which
ones may be dropped. No clear yes for a worktree keeps it, "local files kept".

## Submodules

```bash
git -C <path> submodule status --recursive
git -C <path> rev-parse --absolute-git-dir
```

List `<that git dir>/modules` as well. A repository in there that belongs to no initialised line of the first output is left over from a removed submodule, and it is
deleted with the worktree: keep. No such folder and no output means nothing to check. Otherwise, per line:

- **Leading `-`** (not initialised): `ls -A <path>/<submodule>` must print nothing or report that the
  directory does not exist. Git does not report files in there, and a plain `worktree remove` deletes them.
- **Leading `U`:** keep.
- **Any other line** (initialised). Every nested one gets the same five commands:
  ```bash
  git -C <path>/<submodule> status --porcelain --ignored=matching --untracked-files=normal --ignore-submodules=none
  git -C <path>/<submodule> ls-files -v
  git -C <path>/<submodule> stash list
  git -C <path>/<submodule> fetch --all --prune
  git -C <path>/<submodule> log --oneline HEAD --branches --tags --not --remotes
  ```
  Keep when the status shows anything but known caches, `ls-files` shows a hidden edit (see above), a stash exists, the fetch fails, or the log lists a
  commit. A worktree's submodule repositories are deleted with it, local branches, tags and stashes included.

A line ` M <submodule>` in a parent's status is not an edit when the submodule passed all of the above and its
own line starts with `+`: only the pointer moved, to a commit that is on its remote. Name that commit in the report.

## Remove

`git -C <primary> worktree remove <path>`. Add `--force` only when one of these needs it, and nothing else is there:
untracked known caches, files the operator agreed to drop, or initialised submodules that passed (git refuses
any worktree with one).
