---
name: handoff
description: >-
  Handoff: compact this conversation into a document a fresh agent continues from.
  Use when the user asks to hand off to a new session, or when another skill needs
  one, such as grill-me's last step or a long implement-plan run at a wave boundary.
argument-hint: "What will the next session be used for?"
---

# Handoff

> **Source & credit.** Adapted for FivexL from Matt Pocock's [`handoff`](https://github.com/mattpocock/skills/tree/main/skills/productivity/handoff) skill (MIT, see NOTICE.md).

Write a handoff document that lets a fresh agent continue this work, then offer to start that agent. Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command and read it before running one.

Arguments may open with `continue: reset|new-tab|none`, which answers the question in step 2 up front. The rest describes what the next session will focus on: tailor the document to it.

## 1. Settle background jobs

List every job this session started that is still running (background shell commands, monitors, background subagents), each with its command, from the harness's own task list. Never scan the machine for processes.

With running jobs, ask one question: stop all, or name the ones to keep. Stop the rest through the harness and confirm each stopped. A failed stop stays listed as still running. No running jobs means no question.

Record them in the document:

- Stopped jobs: named as stopped.
- Kept or still running: PID, what it waits for, and the exact stop command. No PID means flag it "stoppable only from this session", since harness task ids do not survive into the next one.
- Nothing running: `none running`. The client cannot list its jobs: `unavailable (<reason>)`. A list you know is incomplete: mark it `partial`. Neither case is ever `none running`.

## 2. Ask how to continue

Only in Claude Code inside cmux: `printenv CLAUDE_CODE_SESSION_ID` and `printenv CMUX_SURFACE_ID` both print a value. Anywhere else skip the question and use **none**.

Ask one question, in this order, unless a leading `continue:` answered it. **When the first prompt will start a skill (step 4), the question names that command and what it does without asking again**, for example "the new session starts with `/fivexl-core:wrap-up`, which cleans up finished branches and asks before it merges, because the review happened in this session". Choosing a tab is then the operator's own start of that skill. If a leading `continue:` answered the question and the command is anything but a new `implement-plan` run (one with `--resume` starts building at once), still ask for a yes to the command.

1. **Reset** (default): open a fresh session in a new tab and close this tab once that session has read the document.
2. **New tab**: the same, and this tab stays open.
3. **None**: only write the document.

Reset ends this session and anything it still runs. Offer it only when **both** hold; otherwise offer new tab or none and say why. A leading `continue: reset` meets the same rule.

- The jobs entry is `none running`, or every job is confirmed stopped. A kept job, a failed stop, or an `unavailable` or `partial` list rules reset out.
- Everything the next session needs is saved (see "What to point at, what to copy").

## 3. Write the document

Run `bash <skill base dir>/../../scripts/agent-doc-path.sh handoff <short slug>` and write the document to the path it prints. In Claude Code that is a dated folder under `~/.agents` that survives a reboot; elsewhere it is the OS temp directory. Follow `writing-style` for the prose; the format rules here win where they conflict.

Include:

- current goal and status
- **the next action**, its prerequisites, and any decision still pending. The new session is told to follow this entry and to ask before acting on anything pending
- **the start directory**: the absolute path of the folder to start the next session in. When the next action is in another repo, that is the other repo's checkout
- relevant decisions already made
- files, branches, PRs, issues, plans (such as a grill-me plan file) or other artifacts to inspect next
- PRs created this session, see below
- background jobs, from step 1
- remaining work and known blockers
- verification already run and verification still needed
- suggested skills the next agent should invoke
- current session ID, transcript location and the line `claude --resume <id>` with the id written out (Claude Code). Add the session's agent name when the client shows one (Claude Code: `ListAgents`), because other sessions can message it only by that name
- complete oldest-to-newest lineage of explicitly referenced prior handoffs and their sessions, marking the first session `initial` and the current session `current`; apply both markers when they are the same session

Carry lineage forward only from the prior handoff used for this session, retaining explicit `unavailable` values; do not infer it by scanning temporary files. If the current session ID or transcript cannot be determined, ask the user only for the session ID, use it to locate the transcript, and mark any unresolved value `unavailable`.

Keep required session IDs and transcript paths intact. Redact other sensitive information, including API keys, passwords, tokens, account identifiers when unnecessary, private customer data and personally identifiable information.

### Facts and identifiers

The reader cannot tell what you checked from what you remember, so the document says which is which.

- **A fact the next step rests on** carries the command that showed it and when it ran. Otherwise mark it `unverified` and name a check that tells true from false. The next session runs that check before it asks the user.
- **An identifier that a destructive step uses** (key id, ARN, resource id, secret name) also carries this instruction in the document: "re-derive from live state before acting".
- **Issue and PR numbers** are read from GitHub (`gh issue view <n> --repo <owner>/<repo> --json number,title`) and written with their titles. Never infer a number from an order or a range.
- **Worktree cleanup** left for the next session points to `/wrap-up`. `ExitWorktree` does nothing for a worktree that an earlier session created.

### What to point at, what to copy

Reference plans, ADRs, issues, commits and diffs by path or URL instead of repeating them. Data the remaining work needs (dumps, fixtures, reports) is given by its literal absolute path, never as "in the transcript". If you do not know the path, say so.

A file under the OS temp directory or the session scratchpad may be gone when the next session looks. Summarise what is needed from it inline and mark its path `ephemeral`. An unapplied patch, or other content that a summary would lose, goes in verbatim or is copied to a file beside the handoff document. If neither is possible, list it as a blocker and do not offer reset.

### During an `implement-plan` run

Give the exact line that continues the run: `/fivexl-core:implement-plan <absolute plan path> --resume <absolute run dir>` (in Codex `$implement-plan ...`).

First check that the run directory is durable, so not under the OS temp directory or the session scratchpad. If it is not, copy everything in it except `wt/` to a folder beside the handoff document and use that folder in the line. The task worktrees stay where they are; list them as `ephemeral`. Work committed on their branches is safe. Uncommitted work in them is an unapplied patch, handled as above.

### PRs created this session

Take this list from the session transcripts, not from recall alone. Run `python3 <skill base dir>/../../scripts/session-prs.py <transcript>` (`python` on Windows) once for the current session and once for every lineage transcript that is not `unavailable`. It prints the URL of each successful `gh pr create`, in any repo. For the current session, `<transcript>` is:

- Claude Code: the value of `$CLAUDE_CODE_SESSION_ID`, written out. The script finds the file.
- Codex: the path of the newest `~/.codex/sessions/**/*.jsonl` whose first `session_meta` record has this session's `cwd`.

**Fallback, when the script exits non-zero for a session:** search GitHub for that session's PRs. Find the repo with `gh repo view --json nameWithOwner`, then run `gh pr list --repo <owner>/<repo> --author "@me" --state all --search "created:>=<YYYY-MM-DD>" --json number,title,state,url,createdAt`, with the date that session started. Keep only PRs that session opened: match them against the branches it pushed and what the conversation or its handoff shows.

Then build the list, reading all JSON directly:

- Check each URL with `gh pr view <url> --json state,title` and list it as `<owner/repo>#<n> <title> - <STATE>`, whatever the state. A lookup that fails with `NOT_FOUND` or "Could not resolve to a PullRequest" is dropped; any other failure is marked `unverified`.
- Drop a PR that session did not open. The script can also pick up a URL that another command in the same call printed, or one that `gh` reported as already existing.
- Add PRs you remember opening another way (web UI, MCP), labelled `(from recall)`, and check them the same way.
- List each PR once, even when several transcripts, the fallback or recall name it. Use the label only when recall is the sole source.
- Nothing found and nothing recalled: `none found in transcript`, or `none found` when the fallback was used. When the fallback fails too (not logged in, no network): `unavailable (<the script's reason>; <the gh reason>)` for that session, never "none".
- State the known misses next to the list: PRs opened by subagents (they have their own transcripts), PRs opened by a `gh pr create` that ran inside a script or in the background, or that was written `gh -R <repo> pr create`, and, when the fallback was used, PRs in repos you did not search.

## 4. Continue

**The first prompt.** By default the script tells the new session to read the document and follow its next action. When the next action is a skill that only a person may start (`implement-plan`, `create-issue`, `pr`, `wrap-up` and the like), pass a prompt that starts it: `/<plugin>:<skill> <arguments> First read the handoff at <document> with the Read tool.` For a plan that is `/fivexl-core:implement-plan <absolute plan path> First read the handoff at <document> with the Read tool.` In Codex a skill starts with `$<skill>` instead of `/<plugin>:<skill>`.

**Reset or new tab:** with the document complete, run this as the turn's last action, with a tool timeout of 300 seconds. It waits up to 180 seconds for the new session to read the document.

```bash
bash <skill base dir>/../../scripts/handoff-continue.sh reset|new-tab "<document>" "<start directory>" "<short tab title>" "<first prompt>"
```

Leave out the last argument for the default prompt. Then act on what it prints:

- `started <surface>`: report the document and the tab, then stop working. The new session owns the work. A reset that succeeds closes this tab, so nothing after it runs.
- `still open` (exit 5): the new session runs in the named tab. Report it and ask the operator to close this tab by hand. Give no paste line.
- `unknown` (exit 3): a session may be running or waiting at a trust or permission prompt. Never run the script again. Give the reason and the `paste:` line, and tell the operator to look at the new tab first and to paste only if no session is there, so that two agents never start on the same work.
- `failed` (exit 1 or 4): nothing was started. Give the reason and the `paste:` line.
- `handoff-continue:` message (exit 2): nothing was opened. Fix the arguments and run it again. For a backslash in a path or prompt, use **none**.
- The tool call timed out: treat it as `unknown`; the reason is in the `.continue.log` file beside the document.

**None, in Claude Code:** run the script with `command` as its first argument and the same other arguments, and report the line it prints for the operator to paste. **In any other client:** report the document path, the start directory and the first prompt.

**Done when** the document path is reported, and either `started` or `still open` was seen or the operator has what they need to start the next session by hand.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
