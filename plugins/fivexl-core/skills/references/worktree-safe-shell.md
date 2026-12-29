# Worktree-safe shell

Claude Code's worktree isolation guard refuses any command it cannot statically show is not git aimed
outside the session's worktree. Heredocs, `$(...)`, shell variables, `&&`/`||` chains, pipelines, redirects and
jq templates all fall in that bucket, and the refusal costs a turn each time. These rules hold in every session,
so a recipe written once works in and out of a worktree.

## Rules

- **Bodies go through a file.** Write each commit message, PR body or issue body with the file-writing tool to an
  OS-temp file named for that artifact, for example `/tmp/<repo>-pr-<branch>-body.md` (the Write tool overwrites
  only a file it has read, so read an existing one first). Then pass the file:
  `git commit -S -F <file>`, `gh pr create --body-file <file>`, `gh issue create|edit|comment --body-file <file>`.
- **One plain command per call.** No `&&`/`||`, no `|`, no `$(...)` in arguments, no `VAR=...` meant for a later
  call (separate calls do not share variables anyway). Read a value with a plain command (`git branch
  --show-current`, `git rev-parse <ref>`, `gh ... --json <fields>`) and write it literally into the next command.
- **Output to a file uses the tool's own flag**, for example `git diff --output=<path>`, never `>`.
- **Read `gh ... --json` output directly.** No `-q`/`--jq` string templates.
- **Scripts are for non-git orchestration only.** The guard accepts `bash /abs/script.sh ...` without reading the
  file, which is exactly why git must not move into one. Git stays a visible top-level command, so the guard
  still sees, and refuses, git aimed at another checkout (`git -C <primary> ...` from a worktree).

## Forks and exceptions

- **Name the repository in every `gh` call** (`--repo <owner>/<repo>`). In a clone of a fork, `gh` resolves to the fork, not to the upstream repository, and a call without
  `--repo` reads or changes the wrong one.
- **Exception to "no redirects":** `codex exec` always gets its stdin from a redirect, `< <file>` or `< /dev/null`. The guard accepts both. Nothing else uses `<`.
- **Exception to "no variables":** `GIT_INDEX_FILE=<abs path> git ...`, written in front of one git command, makes that command use a scratch index instead of the real one.
  The guard accepts it. `cross-review` uses it to save what it reviewed.

## Temp files: `/tmp/...` means the OS temp directory

Skills here name temp files as `/tmp/fivexl-<name>-<uuid>.md`. Read `/tmp` as **the temp directory of the user's OS**: `/tmp` on macOS and Linux; on Windows the folder in
the `TEMP` environment variable, written as an absolute path with forward slashes (for example `C:/Users/<name>/AppData/Local/Temp/fivexl-<name>-<uuid>.md`).
Use the **same absolute path** for the file-writing tool and for the command that reads the file. On Windows a bare `/tmp/...` can mean one folder to the file tool and another to
the shell (Git Bash), and the command then reads a file that is not there.

## Recorded values

A value a later step depends on (a pre-rebase SHA, a pre-pull tip, a worktree path) is recorded by the agent from
a command's output and typed literally into every later command. Copy it character for character. On the
destructive paths (rebase, `--force-with-lease`, `worktree remove`) a transcription slip is the costliest mistake
available, so re-read the recorded value against the command before running it.
