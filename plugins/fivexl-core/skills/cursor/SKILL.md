---
name: cursor
description: >-
  Consult Cursor's `cursor-agent` CLI for a read-only opinion from a named outside model: on a plan, a
  design question, a debugging theory, or as the stand-in when Codex cannot answer. Use when the user
  asks what Cursor or one of its models (Gemini, a pinned model id) says, or when another skill needs a
  stand-in for Codex. Grok's own CLI has the `grok` skill; a code review ask belongs to `cross-review`.
---

# cursor: cross-model consult

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

Runs `cursor-agent` as a one-shot, read-only consult on one pinned model and brings its answer back. Cursor is consulted only:
nothing here makes it a tool to work in.

`<script>` below is `<skill base dir>/../../scripts/cursor-lenses.sh`, where the base directory is the one printed when this skill loaded.
Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command.

## Consent

Cursor is optional. Run `command -v cursor-agent` first: when it prints nothing, ask no consent question and go to "When it is unavailable".

The consent rule of the [`codex`](../codex/SKILL.md) skill applies, with one difference: consent is given **per vendor**. A yes to Codex is not a yes to Cursor.
Name both companies that will see the code: Cursor, and the maker of the pinned model.

## 1. Pick a model outside your own family

`cursor-agent --list-models` prints the current ids. They change often, so never use one from memory.

- **Pin an id, never `auto`.** `auto` can route to the same model family as this session, and the independence is then gone. The script refuses it.
- In a Claude session, skip every `claude-*` id. In a Codex session, skip every `gpt-*` id. If the user named a model, use that one, and say so when it is from your own family.
- Without a named model, take the newest general model of another vendor at medium or high effort, and not a `-fast` variant.

## 2. Probe it by id

```bash
bash <script> probe --model <id>
```

It sends no code and prints one line:

| Line | Meaning | Do |
|---|---|---|
| `ok <id>` | the model answers | use this id for the rest of the session |
| `unavailable cursor-agent: <reason>` | not installed or not logged in | no model will work; go to "When it is unavailable" |
| `unavailable <id>: <reason>` | this model refused, for example out of usage | probe an id from another vendor, three ids at most |

Usage limits are per model, so one refusal says nothing about the next id. Report each refusal with the id that refused.

## 3. Ask

Write the prompt with your file-writing tool to `/tmp/fivexl-cursor-<uuid>.md`, then run in the foreground with a 10-minute shell timeout:

```bash
bash <script> run --workspace <abs dir> --model <id> --answer /tmp/fivexl-cursor-<uuid>-answer.md --attach <file> /tmp/fivexl-cursor-<uuid>.md
```

- **Attach what it must judge:** the diff, the plan. Do not ask it to run `git diff`: its shell can be blocked in read-only mode. `--attach` can be repeated or left out.
- **`--workspace`** is the smallest folder that answers the question. The model can read everything in it.
- The prompt must stand on its own: the question, the constraints and what a useful answer looks like. Tell it not to run skills or workflows and not to ask questions.
  Add the date sentence and, for a review or gap hunt, the verdict line, both from "Writing the prompt" in the [`codex`](../codex/SKILL.md) skill.
- **Read-only here means the model declines to write** (`--mode ask`); the operating system does not block it, as it does for Codex. Check `git status` afterwards when the workspace is a repository.

The last line is `ok <id>: answered by <model>: <answer file>`, or `failed|empty|timed-out <id>: <reason>` with exit code 1.
Anything but `ok` is a **failed consult**, and so is an `ok` answer that "A failed consult" in the [`codex`](../codex/SKILL.md) skill rules out, such as a review without its verdict line. Neither ever means "no findings". Retry once, then report it as failed.

## Standing in for Codex

Another skill sends you here when its Codex consult could not run or failed (the `codex` skill defines a failed consult). Go down this ladder and stop at the first rung that answers:

1. **The operator refused to send code outside:** go straight to rung 3. Do not ask about, probe or call another vendor.
2. **Cursor, on a pinned model outside the host session's family.** Not installed or not logged in: go to rung 3 without a question. Otherwise pick and probe as above (neither sends code), get consent for Cursor and the maker of that model, then run it with the brief Codex would have had.
   Attach the saved review files that brief names: the whole diff or plan, untracked files included, any fix patches, and the changed-file list. Never attach a file from the working tree: it can be a symbolic link to something private. Label the result: "Cursor (`<model>`) stood in for Codex: `<reason>`".
3. **A read-only in-session subagent** with the same brief. Label it: "in-session reviewer, same model family, not an outside read: `<reason>`".

Never drop the consult silently, and never present one rung as another. If rung 3 fails as well, the consult is **blocked**.

## When it is unavailable

Say that the consult is skipped, what it would have covered, and the reason with the name of the CLI or model that refused. `cursor-agent login` signs in; the user runs it, not you.
A calling skill decides on its own fallback.

## Reporting back

Name the model from the `answered by` part of the last line. Give its actual position, not a smoothed version, and say plainly where it disagrees with this session.
Flag anything it asserts that you can see is wrong about the repo.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
