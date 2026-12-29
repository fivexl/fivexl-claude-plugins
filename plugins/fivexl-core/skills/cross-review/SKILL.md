---
name: cross-review
description: >-
  Review the code change set with parallel review lenses plus an independent Codex cross-read, merge
  the findings, and apply the behavior-preserving fixes (or only report them when asked). Use for any request to review what was just
  built, however phrased, with or without a named count or a mention of Codex, including as a trailing
  clause on a larger instruction ("...when done run 2-3 subagents for review and /codex, then PR").
  A code review ask that names Codex or Cursor belongs here, not a bare `codex` or `cursor` consult.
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
3. If the work needs a worktree, enter it now, before the next step.
4. **Save the change set** as [review-record.md](review-record.md) says ("Before the review"). Everyone below reviews that saved patch, and `wrap-up` later
   compares against it. The record lives outside the repository, so it is written in report-only mode as well.

**A change that spans two repositories** gets one record and one patch per repository. Every lens gets both patches and both absolute paths. The cross-read is one
consult over both: its working root is one repository, and the brief names the absolute path of the other repository and of its patch (with Cursor, attach both patches).

**Done when** the contract file is read, the change set is listed and its patch is saved.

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
scope, the path of the saved patch and the specific worry each lens is aimed at.

Never enter or leave a worktree while subagents are running: a subagent started before
`EnterWorktree` keeps a stale isolation view and can lose Bash entirely.

**The `/codex` cross-read always runs as well, alongside the lenses, outside the count and never one of them.**
It sends the change set to another company, so the consent rule of the `codex` skill applies before the first cross-read: ask once per session, and always when the repository holds
customer data or the operator has said that code must not leave.
Codex starts with none of this conversation and comes from another vendor, so it inherits neither your
framing nor your model family's blind spots. Brief it deliberately **un-framed**: the change set and what it
is meant to do, not your reading of it. Your lens selection is your blind spot, so the cross-read is the only
pass over the diff that selection cannot bias.

Run it as the `codex` skill says, with the saved patch on stdin. That skill also defines a **failed** consult; an empty answer is a failure, never `no findings`.
When Codex is missing or failed, or the operator refused, follow "Standing in for Codex" in the [`cursor`](../cursor/SKILL.md) skill.
Never drop the cross-read silently.

**The user named Cursor or Grok** ("review this with Cursor"): run that consult on the saved patch as well, as its own skill says and with its own consent, and record it
as one more lens.

**Done when** the chosen lenses and the cross-read (or its labelled stand-in) have all been started.

## 2. Merge findings

Consolidate into one structured summary:

- **Cross-read outcome**: who answered (Codex, or the labelled stand-in and its model) and why any earlier choice did not. No answer from any of them means **blocked**.
- **Lens outcomes**: confirm every lens satisfied the outcome rule above. If one returns free-form output,
  normalize it or ask the same lens to clarify before dropping it. If a lens fails, times out or returns
  nothing, retry it once; if it still fails, list it as **blocked** with the reason. A blocked lens means the
  review did not fully happen, so say so rather than calling the change reviewed.
- **Safe fixes applied** (or queued): behavior-preserving refactors, docs, and removals of dead code
  **verified** unused.
- **Proposed but blocked** (needs the user): any change that would alter logic, API contracts or observable
  outputs.
- **Docs/test/demo gaps** with concrete file paths and suggested edits.

Deduplicate overlapping advice across the lenses and the cross-read. Where the cross-read and the lenses disagree,
surface the disagreement rather than averaging it away: two independent reads splitting on the same code is
signal.

Give every finding an id and a row in the record, those you judge to be no defect included.

**Done when** every lens and the cross-read has an outcome, and every finding a row, in the summary and the record.

## 3. Apply fixes

**Report-only mode.** If the user asked for findings only ("report only", "don't apply", "don't change anything"), skip this step:
list the safe fixes as **proposed, not applied**, change no file in the repository, leave their rows `open`, and say in the closeout that this was report-only. Never apply fixes the user ruled out.

Otherwise implement the **safe** items yourself in the main session:

- One finding at a time, saving each fix as its own patch ([review-record.md](review-record.md), "While fixing").
- Preserve behavior. Run **tests** when a command exists (`AGENTS.md`, `package.json`, `Makefile`, CI). If
  none exists, note that gap and continue.
- Docs: remove docs for removed features; add or update docs for new ones.

Do **not** "fix" failing tests by changing expectations when that would hide a behavior change: escalate to
the user.

**Done when** every safe fix is applied or listed as not applied with the reason (in report-only mode: listed as proposed).

## 4. User decisions

Anything that needs **logic or product** judgment is the user's, and so is every blocked lens. In report-only mode list them and go to step 5.

Otherwise say how many there are, then ask them **one at a time**, most severe first, and wait for the answer before the next. Each question stands on its own: the file, what happens
today, what each option makes happen instead, a concrete example of the difference, and your recommendation. Never ask the user to answer by number or to look something up.

- **Fix it:** apply it as in step 3, with its own patch.
- **Leave it:** the finding or lens is `waived`, and the record quotes the user's message.
- No answer: it stays `open` or `blocked`.

A check you run or hand to the user never prints a live secret. Rewrite a command whose output is a token, password or key so that it shows the behaviour without the value.

**Done when** every decision is answered or recorded as open.

## 5. Closeout

Finish the record: every lens outcome, every disposition, the waiver quotes and the status. Then give a short summary: what was fixed (or proposed, in report-only
mode), what remains user-owned, and whether tests ran (command and result).

The last line of the output is `Review record: <absolute path>`, with every path on that line when there are two.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
