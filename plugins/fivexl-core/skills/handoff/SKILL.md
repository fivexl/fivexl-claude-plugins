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

Write a handoff document summarizing the current conversation so a fresh agent can continue the work. Save it to the temporary directory for the user's OS (`/tmp/fivexl-handoff-<uuid>.md`), not the current workspace, unless a calling skill names the target (see Background jobs). Write it in plain prose. Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command and read it before running one.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the document accordingly.

## Include

- current goal and status
- relevant decisions already made
- files, branches, PRs, issues, plans (such as a grill-me plan file), or other artifacts to inspect next
- PRs created this session, see below
- background jobs, settled before writing, see below
- remaining work and known blockers
- verification already run and verification still needed
- suggested skills the next agent should invoke
- current session ID and transcript location
- complete oldest-to-newest lineage of explicitly referenced prior handoffs and their sessions, marking the first session `initial` and the current session `current`; apply both markers when they are the same session

Carry lineage forward only from the prior handoff used for this session, retaining explicit `unavailable` values; do not infer it by scanning temporary files. Let each client resolve its own session metadata. If either current value cannot be determined, ask the user only for the session ID, use it to locate the transcript, and mark any unresolved value `unavailable`.

Do not duplicate content already captured in other artifacts such as plans, ADRs, issues, commits or diffs. Reference them by path or URL instead.

Keep required session IDs and transcript paths intact. Redact other sensitive information, including API keys, passwords, tokens, account identifiers when unnecessary, private customer data and personally identifiable information.

## PRs created this session

List the PRs you opened, from GitHub and not from recall alone. Find the repo with `gh repo view --json nameWithOwner`, then run `gh pr list --repo <owner>/<repo> --author "@me" --state all --search "created:>=<YYYY-MM-DD>" --json number,title,state,url,createdAt`, with the date the session started. Read the JSON directly.

- Keep only PRs this session opened: match them against the branches you pushed and what the conversation shows. List each as `<owner/repo>#<n> <title> - <STATE>`, whatever the state.
- Add PRs you remember opening in another repo or another way, labelled `(from recall)`, and check each with `gh pr view <url> --json state,title`. A lookup that fails with `NOT_FOUND` is dropped; any other failure is marked `unverified`.
- Nothing found and nothing recalled: `none found`. A `gh` failure (not logged in, no network): `unavailable (<reason>)`, never "none".
- State the known misses next to the list: PRs opened by subagents in their own sessions and PRs in repos you did not search.

## Background jobs

Before writing, list every job this session started that is still running (background shell commands, monitors, background subagents), each with its command, from the harness's own task list. Never scan the machine for processes. Then settle them by mode:

- **Relay** (a calling skill names the write target): ask nothing and stop nothing. Also list the processes the caller says it owns, labelled "owned by the calling skill; kept running across the relay".
- **Interactive** (every other call): with running jobs, ask one question: stop all, or name the ones to keep. Stop the rest through the harness and confirm each stopped; a failed stop stays listed as still running. No running jobs means no question.

In the document:

- Stopped jobs: named as stopped.
- Kept or still running: PID, what it waits for, and the exact stop command. No PID means flag it "stoppable only from this session", since harness task ids do not survive into the next one.
- Nothing running: `none running`. The client cannot list its jobs: `unavailable (<reason>)`; a list you know is incomplete: mark it `partial`. Neither case is ever `none running`.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-improvement` skill.
