---
name: cross-review
description: >-
  Review the code change set with parallel review lenses plus an independent Codex cross-read, merge
  the findings, and apply the behavior-preserving fixes (or only report them when asked). Use for any request to review what was just
  built, however phrased, with or without a named count or a mention of Codex, including as a trailing
  clause on a larger instruction ("...when done run 2-3 subagents for review and /codex, then PR").
  A code review ask that names Codex belongs here, not a bare `codex` consult.
---

# Cross-review (review lenses + Codex)

The workflow below turns the request into checkable review steps. The behavior contract is
authoritative; which lenses to run is your call. Follow [worktree-safe shell](../references/worktree-safe-shell.md)
for every command.

## Before anything else

1. Read **`AGENTS.md`** (repo root). If it is missing, use **`README.md`** as the project contract. Follow
   every rule stated there.
2. Identify the **change set**: prefer `git diff`, `git status` and the user's stated scope. Lenses focus on
   **touched or logically related** files unless the user asks for a wider audit. For uncommitted work that is
   `git diff HEAD` plus `git ls-files --others --exclude-standard` for untracked files; a plain `git diff`
   misses everything already staged.

**Done when** the contract file is read and the change set is listed.

## 1. Launch the review lenses and the cross-read

Pick the **1-3 lenses** that fit this change and start them **in parallel** as in-session subagents; if the
user names a count, honor it. Report which you picked and why. A one-line docs fix does not earn a panel; a
change touching four modules and a migration does. Simplification and dead code are worth checking on most
changes; past that, pick what this diff calls for. Lenses overlap: past the third, breadth mostly returns
findings another lens already filed.

Give every lens the same **behavior contract**:

- **Never change what the code does, only how it does it.** All original features, outputs and behaviors
  must remain intact.
- If a fix would need **logic or semantics** changes, **do not apply it**: report it for the user to decide.
- Align suggestions with **best practices** and **official documentation** for the stack in this repo.
- Return one of: concrete findings, safe fixes to apply, blocked decisions for the user, or an explicit
  `no findings`.

Lenses are **read-only**: use a read-only subagent type where available so reviews do not race on writes, and
brief each to reply with its findings inline. You, the parent, apply edits after merging. Name the change
scope and the specific worry each lens is aimed at.

Enter any worktree **before** dispatching, never while subagents are running: a subagent started before
`EnterWorktree` keeps a stale isolation view and can lose Bash entirely.

**The `/codex` cross-read always runs as well, alongside the lenses, outside the count and never one of them.**
It sends the change set to another company, so the consent rule of the `codex` skill applies before the first cross-read: ask once per session, and always when the repository holds
customer data or the operator has said that code must not leave. A "no" is treated like a missing CLI (skipped, with the labelled fallback below).
Codex starts with none of this conversation and comes from another vendor, so it inherits neither your
framing nor your model family's blind spots. Brief it deliberately **un-framed**: the change set and what it
is meant to do, not your reading of it. Your lens selection is your blind spot, so the cross-read is the only
pass over the diff that selection cannot bias.

If the `codex` CLI is missing, say the cross-read is **skipped**, and add one extra in-session subagent with
the same un-framed brief as a clearly labelled **fallback** (same vendor, so weaker independence). Never drop
the cross-read silently, and never retry a missing CLI.

**Done when** the chosen lenses and the cross-read (or its labelled fallback) have all been started.

## 2. Merge findings

Consolidate into one structured summary:

- **Cross-read outcome**: ran, or skipped with the reason and the fallback used.
- **Lens outcomes**: confirm every lens satisfied the outcome rule above. If one returns free-form output,
  normalize it or ask the same lens to clarify before dropping it. If a lens fails, times out or returns
  nothing, retry it once; if it still fails, list it as **blocked** with the reason. A blocked lens means the
  review did not fully happen, so say so rather than calling the change reviewed.
- **Safe fixes applied** (or queued): behavior-preserving refactors, docs, and removals of dead code
  **verified** unused.
- **Proposed but blocked** (needs the user): any change that would alter logic, API contracts or observable
  outputs.
- **Docs/test/demo gaps** with concrete file paths and suggested edits.

Deduplicate overlapping advice across the lenses and the cross-read. Where Codex and the lenses disagree,
surface the disagreement rather than averaging it away: two independent reads splitting on the same code is
signal.

**Done when** every lens and the cross-read has an outcome in the summary.

## 3. Apply fixes

**Report-only mode.** If the user asked for findings only ("report only", "don't apply", "don't change anything"), skip this step:
list the safe fixes as **proposed, not applied**, change no file, and say in the closeout that this was report-only. Never apply fixes the user ruled out.

Otherwise implement the **safe** items yourself in the main session:

- Preserve behavior. Run **tests** when a command exists (`AGENTS.md`, `package.json`, `Makefile`, CI). If
  none exists, note that gap and continue.
- Docs: remove docs for removed features; add or update docs for new ones.

Do **not** "fix" failing tests by changing expectations when that would hide a behavior change: escalate to
the user.

**Done when** every safe fix is applied or listed as not applied with the reason (in report-only mode: listed as proposed).

## 4. User decisions

Anything that needs **logic or product** judgment is left for the user. List each with severity, file and
the question, in chat.

## 5. Closeout

Short summary: what was fixed (or proposed, in report-only mode), what remains user-owned, and whether tests ran (command and result).

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-improvement` skill.
