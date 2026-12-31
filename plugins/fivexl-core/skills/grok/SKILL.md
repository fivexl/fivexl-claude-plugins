---
name: grok
description: >-
  Consult xAI's Grok Build CLI (`grok`) for a read-only second opinion on a plan, a design question or a
  debugging theory. Use when the user asks what Grok thinks. A code review ask belongs to `cross-review`.
---

# grok: cross-model consult

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

Runs xAI's `grok` CLI as a one-shot, read-only consult and brings its answer back. Grok is consulted only, and only when the user asks for it.

Grok has not seen this conversation, but it does load the user's global Claude Code setup (instructions, permission rules, MCP servers, plugin skills and hooks; `grok inspect` lists them).
Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command.

## Consent

Run `command -v grok` first: when it prints nothing, ask no consent question and go to "When Grok is unavailable".

The consent rule of the [`codex`](../codex/SKILL.md) skill applies, **per vendor**: a yes to Codex or Cursor is not a yes to xAI.
Say also that Grok can read any file on the machine, not only the folder it is pointed at.
The first line of `grok models` names the login. When it is another company's (`You are logged in with cursor.com`), name that company too.

## Invocation

Write the prompt with your file-writing tool to `/tmp/fivexl-grok-<uuid>.md`. Run this exact line in the foreground with a 10-minute shell timeout:

```bash
grok --prompt-file /tmp/fivexl-grok-<uuid>.md --cwd <abs dir> --tools read_file,grep,list_dir --disallowed-tools search_tool,use_tool --disable-web-search --max-turns 30 --output-format json
```

- **Every flag is part of the read-only gate; never drop one.** Plain headless `grok` writes files and runs commands without asking, and `--permission-mode plan` does not stop it.
  `--tools` removes the shell and edit tools. `--disallowed-tools` removes the bridge to the user's MCP servers, some of which can write.
- **Hooks still run.** The flags limit the model's tools, not Grok's own hooks. Never mark a repository as trusted in Grok for a consult: its hooks would run too.
- **It may need the agent's sandbox off.** Grok writes its session under `~/.grok/` first; when a sandbox blocks that, it reports `You are not authenticated` or `Permission denied`.
  Neither proves a logout. Ask the user before rerunning this same line outside the sandbox.
- **The prompt goes in the file, never on stdin**, which headless `grok` ignores. Name other files by absolute path in the prompt.
- Add `-m <id>` only when the user names a model; `grok models` lists them.

The prompt must stand on its own: the question, the constraints and what a useful answer looks like. Tell it not to run skills or workflows and not to ask questions.
Add the date sentence and, for a review or gap hunt, the verdict line, both from "Writing the prompt" in the [`codex`](../codex/SKILL.md) skill.

## Reading the output

- The answer is `text`. It can start with narration ("I'll read the plan..."); read past it. The model that answered is the key of `modelUsage`.
- Success is exit code 0 **and** `"stopReason":"end_turn"` **and** a `text` that answers. Anything else is a **failed consult**, never "no findings".
  So is a `text` that "A failed consult" in the [`codex`](../codex/SKILL.md) skill rules out, such as a review without its verdict line.
- `Error: max turns reached` means the turn limit cut it off: relay what `text` holds and say so.

## When Grok is unavailable

It is not on `PATH`, `grok models` does not say `You are logged in`, or the usage limit is reached. Say that the consult is skipped, why, and what it would have covered.
Do not switch to another vendor on your own. `grok login` signs in; the user runs it, not you.

## Reporting back

Give Grok's actual position, not a smoothed version, name the model, and say plainly where it disagrees with this session. Flag anything it asserts that you can see is wrong about the repo.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
