---
name: grill-me
description: A relentless interview to sharpen a plan or design, ending at a plan file and a choice of next step.
disable-model-invocation: true
---

# Grill Me

> **Source & credit.** Adapted for FivexL from Matt Pocock's [`grill-me`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grill-me) and [`grilling`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grilling) skills (MIT, see NOTICE.md). The interview methodology is his; the context-gathering prelude, the review lenses and the handoff terminus are tuned to the FivexL loop.

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

This skill interviews, then hands off. Alignment is its **terminus**, not a green light: reaching it ends your turn with a plan file and a question about which next step to take. Sliding from alignment into editing files is the one failure this skill exists to prevent.

Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command and read it before running one.

## 1. Gather context proportionately

Before asking anything, ground yourself in the plan so your questions land. Pull in as much relevant context as the plan warrants, and stop once more digging stops changing the questions you would ask.

- **Current repo, always.** Read the files, docs and prior art the plan touches.
- **Other repos and past decisions, when the plan touches them.** Use `gh` (`gh search code`, `gh issue list`, `gh pr list`) and any search or infrastructure tools the session has.
- **The web, when the plan leans on external practices.** Search for best practices and library docs that sharpen the design.
- **A spike, when the plan turns on how something actually behaves.** Reading tells you what someone wrote down; a spike tells you what the machine does. Write the throwaway script, run the command against a copy, call the API, time the slow path, then read the output.

**A spike is thrown away.** What survives is the observation, not the code. It is never a head start on the implementation. Run it in your scratchpad; when it needs the repo's own tree, use a worktree and leave the tree clean. Spike when the answer would change a decision and the run is cheap. Ask the operator first only when it would touch something outside your scratchpad that others can see. If a few minutes in it is still not answering, stop and carry the question into the interview.

Look up any fact you can reach in the repo, with `gh`, on the web, or by running it, and only ask the user what you cannot find.

Surface context only where it stays uncertain: if the sweep turns up conflicting signals, ambiguity, or a gap you could not resolve, flag it before continuing. A spike whose output contradicts the docs, the code comments or the operator's own account always goes to them. Otherwise let the context feed sharper questions and start grilling.

## 2. Grill relentlessly

Interview the user relentlessly about every aspect of this plan until you reach a shared understanding. Walk down each branch of the design tree, resolving dependencies between decisions one by one. For each question, give your recommended answer.

Ask the questions one at a time and wait for the answer before the next. A batch of questions at once is bewildering.

**Ask for what the operator wants; spike what the system does.** Scope, priority and which tradeoff they will live with are theirs, so ask. The behaviour, the timing, the format and whether the approach works at all are the system's, so run it: their recollection is slower and less reliable than the run. A question that comes back after a spike comes back sharper, with the observation in it.

**Every question carries its own context.** The operator takes decisions all day and keeps no index of yours. Anything they would have to look up ("decision 4", "lens 2", "the open question above", an issue named by number and not by title) is a question they cannot answer, and a plan that arrived from a handoff or an earlier round is one they may never have read. Put the substance in the question: what happens today, what each option makes happen instead, and a concrete example of the difference, such as the real number, the file that changes, or the string a user would see. If answering means opening the plan file, the question is not finished.

The decisions are the user's. Put each one to them and wait for their answer.

## 3. Test the alignment before you declare it

When you judge that no open branches remain, what you have is a *candidate* alignment. Test it before putting it to the operator.

1. **Write the draft.** Write the plan file to `/tmp/fivexl-grill-<uuid>.md`, with the contents listed in section 4. Every lens critiques this one artifact, so they all read identical text.

2. **Walk the operator through the plan in their terms.** Before any reviewer runs, use the **`explain-change`** skill on the draft: the problem and how the feature behaves today, how it behaves once the plan ships, and what changes for whoever uses it, from the outside in.

   A draft that has drifted from the operator's intent is not worth a reviewer's tokens. Correct it and walk them through it again before going on. Do this after **every** iteration of the draft, the round-2 rewrite in step 5 included.

3. **Ask whether to run the reviewers.** Ask neutrally and present running as the default. Never argue for skipping, and never volunteer that a plan looks too small to review: the operator decides that, not you. If they skip, go to step 6.

4. **Run the lenses in parallel**, each pointed at the draft:

   - **Gap hunter: the `codex` skill, always, and outside the count below.** What was never asked? Unresolved branches, unstated assumptions, success criteria nobody defined, decisions resting on an unexamined premise. This lens goes to Codex specifically because Codex did not sit through the interview: an in-session subagent inherits the very framing a gap hunter has to question. Pass the draft on stdin, since it sits outside the repo. The consent note of the `codex` skill applies before the first Codex call. If the `codex` CLI is missing, say the consult is skipped and run the lens as an in-session subagent, clearly labelled in the report as the fallback, so the operator knows the gap hunt came from inside the conversation.
   - **1-3 review lenses, chosen to fit this plan**, run as read-only in-session subagents. Decide what this particular draft needs and brief each one yourself; if the operator names a count, honor it. Report which you picked and why. A plan that adds a paragraph to a README does not earn the panel that a plan touching four skills and an unattended merge button does. Past runs have drawn on codebase reality, failure modes and the simpler alternative: starting points, not a roster to work through.

   Lenses overlap: past the third, breadth mostly returns findings another lens already filed.

   Each subagent has none of this conversation, so its brief carries the worry it is aimed at, the draft's path, and what a useful answer looks like. A read-only subagent returns its findings inline, so tell it to reply with them and not to write a file.

   A lens that fails gets one retry; a second failure is reported as blocked with the reason, so a short panel is visible as one.

5. **Triage, then ask.** Discard false positives yourself and report how many you discarded. Where a finding turns on how the code actually behaves, a spike decides it: the lens's theory and your rebuttal are both guesses until one of you runs it. Put each survivor to the operator as its own question with a recommended answer, one at a time, exactly as in section 2.

   If the answers **materially changed the approach** (a changed decision, not a clarification or a confirmed detail), update the draft, walk the operator through the new version as in step 2, and run the lenses once more. Round 2 picks its lenses the same way round 1 did: aim them at what the change actually disturbed rather than re-running the round-1 set by reflex. Two rounds is the hard cap; after that, proceed regardless of what a third round might find.

6. **Get the confirmation.** Ask the operator to confirm the alignment. You do not declare it; they do.

**Done when** every surviving finding has been put to the operator and answered, and the operator has confirmed.

## 4. Write the plan, then stop

Overwrite `/tmp/fivexl-grill-<uuid>.md` with the final plan, in plain prose:

- Goal and non-goals
- Root cause or motivating problem, where there is one
- Decisions made, each with what was chosen
- Rejected options, each with why it lost
- Files expected to change
- **Test scenarios**: how we will know it works, each as what to run or check and the result expected (`implement-plan` refuses a plan without them)
- **Done when**: the observable end state, in one or two sentences
- **Decided without asking**: the judgment calls you made yourself, so the operator can audit them
- **Settled by spike**: what you ran and what it showed, for each fact the plan rests on that you checked rather than assumed
- Open risks and unresolved questions

Then stop. Report the chosen approach, the confirmed constraints and the unresolved items. The plan file is the input of `implement-plan` (it reads it in step 3 of the loop) and of `handoff`. Ask which next step to take:

```
implement-plan <plan-path>   implement the plan in waves, after your go
handoff                      handoff doc for another agent, pointing at the plan
create-issue                 file the plan on GitHub
keep grilling                branches still open
```

These are suggestions, and the operator may direct something else. What you must never do is treat their confirmation in step 3 as permission to start editing: alignment ends your turn. If the operator does direct implementation, the interview is over: say that you are leaving `grill-me`, and proceed outside it.


## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-improvement` skill.
