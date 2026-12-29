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

Run `command -v codex` first: when it prints nothing, ask no consent question and go to "When Codex is unavailable".

A Codex consult reads the folder it is pointed at and sends what it reads to OpenAI. Read-only stops it from writing, not from reading: it can read every file, including ignored and untracked
ones such as `.env`. So, before the first consult in a session, say that once and ask, unless the operator has already agreed in this session. Always ask when the repository holds customer
data or secrets, or the operator has said code must not leave. A "no" means no code leaves: the consult is skipped, no other vendor is asked instead, and a calling skill uses its labelled in-session reviewer.
Point `-C` at the smallest folder that answers the question, and pass the files that matter on stdin.

## Invocation

```bash
codex exec --sandbox read-only --skip-git-repo-check -C <abs dir> --output-last-message /tmp/fivexl-codex-<uuid>-answer.md "<prompt>" < /dev/null
```

Run it in the foreground with a 10-minute shell timeout. A consult started as a background command can end with exit code 0 and no answer.

- **`--sandbox read-only` is not optional.** A consult answers a question; it must not change the repo as
  a side effect. Never pass `--dangerously-bypass-approvals-and-sandbox` or `-s workspace-write`.
- **`--output-last-message`** puts the answer alone in its own file; read that file, not the printed transcript. Use a fresh `<uuid>` per
  run, so an old answer cannot pass for a new one.
- **Stdin is always redirected.** With nothing to attach it is `< /dev/null`; otherwise Codex can wait forever for input. To attach a diff
  or a plan, redirect that file instead: `< <file>`. Codex appends it to the prompt as a `<stdin>` block.
- **`-C <abs dir>`** sets the working root, which grounds Codex's relative paths.
- **`--skip-git-repo-check`** lets the root be a folder that is not a repo. A read-only sandbox makes no edits, so the check guards nothing here.
- **Do not use `--add-dir`.** It grants writable directories, the opposite of what a consult wants.

## Writing the prompt

Codex has none of this conversation's context, and a vague prompt wastes the call. State the question, the
constraints it must respect and what a useful answer looks like. Where a claim can be checked against the
repo, ask it to cite files rather than opine.

Start every prompt with: "Do this yourself. Do not run skills, plugins or review workflows, do not start subagents, and do not ask questions: nobody can
answer. If something is unclear, state your assumption and continue." Codex may have these same skills installed and would otherwise start one of them.

**Facts about another repo:** Codex cannot fetch in a read-only sandbox. Run `git -C <repo> fetch origin` yourself for each repo it will check, and tell it to
read `origin/<default-branch>` (`git show origin/<default-branch>:<path>`), not the checkout. If a fetch fails or is refused, say in the prompt and in your report how old the refs are.

## A failed consult

A consult **failed** when the exit code is not zero, the answer file is missing or empty, or the answer is only a question or a request to proceed. A failed consult never
means "no findings". Retry once; after a second failure treat Codex as unavailable.

## When Codex is unavailable

It is not on `PATH`, not logged in, or it failed twice. Do not silently drop the consult: say it is skipped, why, and what it would have covered. Never retry a missing CLI.
A calling skill continues with "Standing in for Codex" in the [`cursor`](../cursor/SKILL.md) skill. In a direct consult, offer Cursor as a choice only when `command -v cursor-agent` finds it.
Install with `npm install -g @openai/codex`.

## Reporting back

Give the caller Codex's actual position, not a smoothed version. Where Codex disagrees with this session's
conclusions, say so plainly and keep the disagreement legible: that friction is the reason to consult an
outside model. Flag anything Codex asserts that you can see is wrong about the repo.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
