---
name: codex
description: >-
  Consult the Codex CLI for an independent cross-model read: a second opinion on a plan, a design
  question, a review, or a debugging theory. Use when an outside model would catch what this session
  cannot, when the user asks what Codex thinks, or when another skill needs a reviewer that has not
  seen the conversation.
---

# codex: cross-model consult

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

Runs OpenAI's Codex CLI as a one-shot, read-only consult and brings its answer back.

The value is **independence**: Codex has not seen this conversation, so it does not inherit its framing,
assumptions or blind spots. Reach for it when that outside view is the point. A consult that only
re-derives what this session already believes was not worth the call.

Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command.

## Consent: your code leaves the machine

A Codex consult reads the folder it is pointed at and sends what it reads to OpenAI. Read-only stops it from writing, not from reading: it can read every file, including ignored and untracked
ones such as `.env`. So, before the first consult in a session, say that once and ask, unless the operator has already agreed in this session. Always ask when the repository holds customer
data or secrets, or the operator has said code must not leave. A "no" is treated like a missing CLI: the consult is skipped and the calling skill uses its labelled fallback.
Point `-C` at the smallest folder that answers the question, not at the repository root, and pass the files that matter on stdin.

## Invocation

```bash
codex exec --sandbox read-only --skip-git-repo-check -C <ABS_REPO_ROOT> "<prompt>"
```

- **`--sandbox read-only` is not optional.** A consult answers a question; it must not change the repo as
  a side effect. Never pass `--dangerously-bypass-approvals-and-sandbox` or `-s workspace-write`.
- **`-C <ABS_REPO_ROOT>`** sets the working root, which grounds Codex's relative paths. Pass the repo you
  want it to reason about (the current repo by default).
- **`--skip-git-repo-check`** lets the root be a folder that holds several repos but is not one itself.
  Codex refuses such a folder by default. A read-only sandbox makes no edits, so the check guards nothing here.
- **Do not use `--add-dir`.** It grants writable directories, which is useless under `read-only` and the
  opposite of what a consult wants.
- **Pass file content on stdin** when the file sits outside the working root, for example a plan under
  `/tmp`. Codex appends piped stdin to the prompt as a `<stdin>` block:

  ```bash
  codex exec --sandbox read-only --skip-git-repo-check -C <ABS_REPO_ROOT> "<prompt>" < /tmp/fivexl-codex-<uuid>.md
  ```

## Writing the prompt

Codex has none of this conversation's context, and a vague prompt wastes the call. State the question, the
constraints it must respect and what a useful answer looks like. Where a claim can be checked against the
repo, ask it to cite files rather than opine.

## When Codex is unavailable

If `codex` is not on `PATH`, do not silently drop the consult. Say it is skipped, name what it would have
covered, and let the caller decide how to proceed: a calling skill may have its own fallback. Install
with `npm install -g @openai/codex`.

## Reporting back

Give the caller Codex's actual position, not a smoothed version. Where Codex disagrees with this session's
conclusions, say so plainly and keep the disagreement legible: that friction is the reason to consult an
outside model. Flag anything Codex asserts that you can see is wrong about the repo.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-improvement` skill.
