---
name: grill-me
description: A relentless interview to sharpen a plan or design, ending at a plan file and a choice of next step.
disable-model-invocation: true
---

# Grill Me

> **Source & credit.** Adapted for FivexL from Matt Pocock's [`grill-me`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grill-me) and [`grilling`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grilling) skills (MIT, see NOTICE.md). The interview methodology is his; the context-gathering prelude, the review lenses and the handoff terminus are tuned to the FivexL loop.

This skill interviews, then hands off. Alignment is its **terminus**, not a green light: reaching it ends your turn with a plan file and a question about which next step to take. Sliding from alignment into editing files is the one failure this skill exists to prevent.

Follow [worktree-safe shell](../references/worktree-safe-shell.md) for every command and read it before running one.

## 1. Gather context proportionately

Before asking anything, ground yourself in the plan so your questions land. Pull in as much relevant context as the plan warrants, and stop once more digging stops changing the questions you would ask.

- **Current repo, always.** Read the files, docs and prior art the plan touches.
- **Other repos and past decisions, when the plan touches them.** Use `gh` (`gh search code`, `gh issue list`, `gh pr list`) and any search or infrastructure tools the session has.
- **The web, when the plan leans on external practices.** Search for best practices and library docs that sharpen the design.
- **A spike, when the plan turns on how something actually behaves.** Reading tells you what someone wrote down; a spike tells you what the machine does. Write the throwaway script, run the command against a copy, call the API, time the slow path, then read the output.

**A spike is thrown away.** What survives is the observation, not the code. It is never a head start on the implementation. Run it in your scratchpad; when it needs the repo's own tree, use a worktree and leave the tree clean. Spike when the answer would change a decision and the run is cheap. Ask the operator first only when it would touch something outside your scratchpad that others can see. If a few minutes in it is still not answering, stop and carry the question into the interview.

**Record the shape of output the code will parse.** When a spike touches a CLI or API whose output the implementation reads, save from the real response the exact paths of the fields, their types and units, the value that means "missing" or "unfinished", and the request settings the result depended on. Record shapes, not secret values. Otherwise the implementer has to guess them.

**When the plan replaces a mechanism, find out why the old one was chosen.** Read the git history and comments of the trigger, guard or ordering that goes away. Each reason becomes a requirement for the replacement: check the new design against it and write it into the plan, never as mere background.

Look up any fact you can reach in the repo, with `gh`, on the web, or by running it, and only ask the user what you cannot find.

Surface context only where it stays uncertain: if the sweep turns up conflicting signals, ambiguity, or a gap you could not resolve, flag it before continuing. A spike whose output contradicts the docs, the code comments or the operator's own account always goes to them. Otherwise let the context feed sharper questions and start grilling.

## 2. Grill relentlessly

Interview the user relentlessly about every aspect of this plan until you reach a shared understanding. Walk down each branch of the design tree, resolving dependencies between decisions one by one. For each question, give your recommended answer, and word the question so that a plain "yes" accepts it: "Shall we keep the old format (recommended), instead of converting it?", not "Keep it or convert it?". Word questions to follow `writing-style`; the format rules here win where they conflict.

Ask the questions one at a time and wait for the answer before the next. A batch of questions at once is bewildering.

**Ask for what the operator wants; spike what the system does.** Scope, priority and which tradeoff they will live with are theirs, so ask. The behaviour, the timing, the format and whether the approach works at all are the system's, so run it: their recollection is slower and less reliable than the run. A question that comes back after a spike comes back sharper, with the observation in it.

**Every question carries its own context.** The operator takes decisions all day and keeps no index of yours. Anything they would have to look up ("decision 4", "lens 2", "the open question above", an issue named by number and not by title) is a question they cannot answer, and a plan that arrived from a handoff or an earlier round is one they may never have read. Put the substance in the question: what happens today, what each option makes happen instead, and a concrete example of the difference, such as the real number, the file that changes, or the string a user would see. If answering means opening the plan file, the question is not finished.

The decisions are the user's. Put each one to them and wait for their answer.

## 3. Test the alignment before you declare it

When you judge that no open branches remain, what you have is a *candidate* alignment. Test it before putting it to the operator.

1. **Write the draft.** Run `bash <skill base dir>/../../scripts/agent-doc-path.sh plan <short slug>` once and record the path it prints as `<plan-path>`. In Claude Code it survives a reboot; elsewhere it is in the OS temp directory. Write the draft there, with the contents listed in section 4. Every lens critiques this one artifact, so they all read identical text.

2. **Walk the operator through the plan in their terms.** Before any reviewer runs, use the **`explain-change`** skill on the draft: the problem and how the feature behaves today, how it behaves once the plan ships, and what changes for whoever uses it, from the outside in. It ends by asking whether this captures their intent: wait for that answer before step 3.

   A draft that has drifted from the operator's intent is not worth a reviewer's tokens. Correct it and walk them through it again before going on. Do this after **every** iteration of the draft, the round-2 rewrite in step 5 included.

3. **Ask whether to run the reviewers.** Ask neutrally and present running as the default. Never argue for skipping, and never volunteer that a plan looks too small to review: the operator decides that, not you. If they skip, go to step 6.

4. **Run the lenses in parallel**, each pointed at the draft. If one will check facts against other repos, `git fetch` those first and name the refs to read (`origin/<default branch>`): a read-only lens cannot fetch, and a stale checkout makes it report errors that are not there.

   - **Gap hunter: the `codex` skill, always, and outside the count below.** What was never asked? Unresolved branches, unstated assumptions, success criteria nobody defined, decisions resting on an unexamined premise. This lens goes to Codex specifically because Codex did not sit through the interview: an in-session subagent inherits the very framing a gap hunter has to question. Name the draft's absolute path in the prompt file, since it sits outside the repo, and ask for the gap-hunt verdict line of the `codex` skill (`VERDICT: GAPS` or `VERDICT: NO GAPS`). The consent note of the `codex` skill applies before the first Codex call. If the `codex` CLI is missing or the consult fails (that skill defines a failed consult), follow [Standing in for Codex](../cursor/SKILL.md#standing-in-for-codex) in the `cursor` skill, down to its last rung, a labelled in-session subagent. If the operator refuses to send the plan outside, go straight to that last rung and try no other vendor. The report names who answered, so the operator knows when the gap hunt came from inside the conversation.
   - **1-3 review lenses, chosen to fit this plan**, run as read-only in-session subagents. Decide what this particular draft needs and brief each one yourself; if the operator names a count, honor it. Report which you picked and why. A plan that adds a paragraph to a README does not earn the panel that a plan touching four skills and an unattended merge button does. Past runs have drawn on codebase reality, failure modes and the simpler alternative: starting points, not a roster to work through.

   Lenses overlap: past the third, breadth mostly returns findings another lens already filed.

   Each subagent has none of this conversation, so its brief carries the worry it is aimed at, the draft's path, and what a useful answer looks like. A read-only subagent returns its findings inline, so tell it to reply with them and not to write a file.

   An in-session lens that fails gets one retry; a second failure is reported as blocked with the reason, so a short panel is visible as one.

5. **Triage, then ask.** Discard false positives yourself and report how many you discarded. Where a finding turns on how the code actually behaves, a spike decides it: the lens's theory and your rebuttal are both guesses until one of you runs it. Put each survivor to the operator as its own question with a recommended answer, one at a time, exactly as in section 2.

   If the answers **materially changed the approach** (a changed decision, not a clarification or a confirmed detail), update the draft, walk the operator through the new version as in step 2, and run the lenses once more. Round 2 picks its lenses the same way round 1 did: aim them at what the change actually disturbed rather than re-running the round-1 set by reflex. Two rounds is the hard cap; after that, proceed regardless of what a third round might find.

6. **Get the confirmation.** Ask the operator to confirm the alignment. You do not declare it; they do.

**Done when** every surviving finding has been put to the operator and answered, and the operator has confirmed.

## 4. Write the plan, then stop

Overwrite `<plan-path>` with the final plan, following `writing-style`; the format rules here win where they conflict:

- Goal and non-goals
- Root cause or motivating problem, where there is one
- Decisions made, each with what was chosen
- For each mechanism the plan replaces: why the old one was chosen, and how the replacement meets that reason
- Rejected options, each with why it lost
- Files expected to change
- **Test scenarios**: how we will know it works, each as what to run or check and the result expected (required: the session that builds the plan proves its work with them). No step may print a live secret: screen each for commands whose normal output is one (`env`, `cat` of a token file, `security ... -w`, `aws configure export-credentials`) and rewrite it to observe the behaviour without the value
- **Done when**: the observable end state, in one or two sentences
- **Decided without asking**: the judgment calls you made yourself, so the operator can audit them
- **Settled by spike**: what you ran and what it showed, for each fact the plan rests on that you checked rather than assumed, with the recorded shape of any output the code will parse
- Open risks and unresolved questions

Then stop. Report the plan path, the chosen approach, the confirmed constraints and the unresolved items. Ask which next step to take. In Claude Code inside cmux (`printenv CLAUDE_CODE_SESSION_ID` and `printenv CMUX_SURFACE_ID` both print a value) offer:

```
implement, reset this tab   a fresh session reads the handoff and starts building at once; this tab closes (default)
implement, new tab          the same, and this tab stays open
handoff only                write the handoff and the line that starts the build; start nothing
create-issue                file the plan on GitHub
keep grilling               branches still open
```

The first three run the `handoff` skill as your last action, with these arguments:

- `continue: reset implement the plan at <plan-path>`
- `continue: new-tab implement the plan at <plan-path>`
- `continue: none implement the plan at <plan-path>`

`handoff` builds the first prompt, offers another choice when a reset would lose a running job, and prints a line to paste when no tab is opened. `create-issue` is for the operator to start: give them `/create-issue` with the plan path. For another next action, name it in place of "implement the plan at".

In Claude Code outside cmux, leave out the first two choices; "handoff only" is the default and prints the line that starts the next session. In any other client, offer "handoff only" (default), `create-issue` and keep grilling; `handoff` then reports the first prompt for the operator to give a new session.

The operator may direct something else. Choosing "implement" is the go for the **new** session, which builds without asking again. It is never permission to edit files in this one, and neither is their confirmation in section 3. If the operator directs implementation in this session, the interview is over: say that you are leaving `grill-me`, and proceed outside it.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
