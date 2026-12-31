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

1. Read **`AGENTS.md`** and **`CLAUDE.md`** in the repo root, whichever exist; `README.md` only when both are missing. They are the
   project contract: follow every rule stated there.
2. Identify the **change set**: prefer `git diff`, `git status` and the user's stated scope. Lenses focus on
   **touched or logically related** files unless the user asks for a wider audit. For uncommitted work that is
   `git diff HEAD` plus `git ls-files --others --exclude-standard` for untracked files; a plain `git diff`
   misses everything already staged.
3. If the work needs a worktree, enter it now, before the next step.
4. **Save the change set** as [review-record.md](review-record.md) says ("Before the review"). Everyone below reviews that saved patch, and `wrap-up` later
   compares against it. The record lives outside the repository, so it is written in report-only mode as well.
5. **An earlier `cross-review` of this change in this session:** read its record now, for "Settled earlier" and "Still open earlier" in step 2. Leave it out of the briefs, so the reviewers stay un-framed.

**A change that spans two repositories** gets one record and one patch per repository. Every lens gets both patches and both absolute paths. The cross-read is one
consult over both: its working root is one repository, and the brief names the absolute path of the other repository, of both patches and of both file lists (with Cursor, attach them all).

**Done when** the contract files are read, and the patch and the changed-file list are saved.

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

Every brief, the cross-read's included, also carries:

- **The four likelihood tags**, copied from [finding-likelihood.md](../references/finding-likelihood.md), "The tags". Each finding gets one tag, judged for this repository, names its trigger,
  and says whether it is a security finding as "What happens to a `rare` finding" there defines it (copy that definition too).
- **The path of the changed-file list.** The reviewer ends with the listed files whose changes it did not read, or `all files read`.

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

Run it as the `codex` skill says, with the absolute paths of the saved patch and the changed-file list in the prompt file. It is a review call, so that skill's verdict line applies. That skill also
defines a **failed** consult, which never means `no findings`.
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
  outputs, and every security finding.
- **Dropped as rare**: one line each, with `file:line`.
- **Files nobody read**: compare the reviewers' lists of unread files. Ask a reviewer that gave none for it once; without one, count its files as unread. Send a file that no reviewer read back to one of them, once. Still unread, it gets an `open` row.
- **Docs/test/demo gaps** with concrete file paths and suggested edits.

Deduplicate overlapping advice across the lenses and the cross-read. Where the cross-read and the lenses disagree,
surface the disagreement rather than averaging it away: two independent reads splitting on the same code is
signal.

**Likelihood** follows [finding-likelihood.md](../references/finding-likelihood.md): the reviewer's tag stands, and `rare` findings are dropped, except security ones.

**Settled earlier.** A finding that the earlier record of this change already settled stays settled, unless the difference between that record's `Tree after the fixes` and the new reviewed tree touches it.
Look again when a reviewer reports it anew: a `fixed` one stays settled only when the code now shows the problem gone, and a dropped one only when no reviewer now gives it a likelier tag or calls it security.
Otherwise it is a new finding. A settled one's new row repeats the old disposition and waiver quote. One that was `fixed` becomes `not a defect`, with the reason "fixed earlier" and the earlier record's path, because its patch is already in the code.

**Still open earlier.** Copy every `open` finding and `blocked` lens of the earlier record into the new one, unless this review answers it. They are asked about in step 4 like the rest.

Give every finding an id and a row in the record, those you judge to be no defect or drop included.

**Done when** every lens and the cross-read has an outcome, every finding has a tag and a row, and every changed file was read or has an `open` row.

## 3. Apply fixes

**Report-only mode.** If the user asked for findings only ("report only", "don't apply", "don't change anything"), skip this step:
list the safe fixes as **proposed, not applied**, change no file in the repository, leave their rows `open` (`rare` ones are still dropped, security ones stay `open`), and say in the closeout that this was report-only. Never apply fixes the user ruled out.

Otherwise implement the **safe** items yourself in the main session. Dropped findings are left alone, and security findings wait for step 4.

- One finding at a time, saving each fix as its own patch ([review-record.md](review-record.md), "While fixing").
- Preserve behavior. Run **tests** when a command exists (`AGENTS.md`, `package.json`, `Makefile`, CI). If
  none exists, note that gap and continue.
- Docs: remove docs for removed features; add or update docs for new ones.

Do **not** "fix" failing tests by changing expectations when that would hide a behavior change: escalate to
the user.

**Done when** every safe fix is applied or listed as not applied with the reason (in report-only mode: listed as proposed).

## 4. User decisions

Anything that needs **logic or product** judgment is the user's, and so is every blocked lens, security finding and unread file. In report-only mode list them and go to step 6.

Otherwise say how many there are, then ask them **one at a time**, most severe first, and wait for the answer before the next. Each question stands on its own: the file, what happens
today, what each option makes happen instead, a concrete example of the difference, and your recommendation. Never ask the user to answer by number or to look something up.

- **Fix it:** apply it as in step 3, with its own patch.
- **Leave it:** the finding or lens is `waived`, and the record quotes the user's message.
- **An unread file:** the choices are to read it yourself now, or to leave it unread, which waives the row. After reading it, close the row as `not a defect` with the reason "read in this session", and give each problem you found its own row.
- No answer: it stays `open` or `blocked`.

After these, put all `rare` security findings into **one question**, as [finding-likelihood.md](../references/finding-likelihood.md) says.

A check you run or hand to the user never prints a live secret. Rewrite a command whose output is a token, password or key so that it shows the behaviour without the value.

**Done when** every decision is answered or recorded as open.

## 5. Re-read the fixes, once

Run this step only when a fix from step 4 changed what the code does, and no earlier review of this change in this session has a re-read with the outcome `done`. Otherwise go to step 6.

Send **one** consult, Codex or its stand-in as in step 1, over those fixes only. The brief names their `<stem>.fix-<id>.patch` files by absolute path, what each is meant to do, and the files they touch, listed in the brief itself. The lenses do not run again.

Record it as the lens `re-read of fixes <ids>`. Its findings go through steps 2 to 4 with **new ids, rows and patches**, so the review gate of `wrap-up` can still rebuild the tree. Their fixes are checked by the tests and by you
only: there is no second re-read, and the closeout says so.

**Done when** the re-read has an outcome and each of its findings a disposition, or the step did not apply.

## 6. Closeout

Finish the record: every lens outcome, every disposition, the waiver quotes, the tree after the fixes and the status. Then give a short summary: what was fixed (or proposed, in report-only
mode), what was dropped as rare (one line each, `file:line`), what was left as it is (waived, or not a defect with the reason), what remains user-owned, which fixes no outside reviewer saw because they came after the re-read, and whether tests ran (command and result).

The last line of the output is `Review record: <absolute path>`, with every path on that line when there are two.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
