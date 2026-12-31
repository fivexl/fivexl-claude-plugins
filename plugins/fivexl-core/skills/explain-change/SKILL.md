---
name: explain-change
description: >-
  Explain a plan or change in plain terms: the problem, how it behaves today, how it behaves after.
  Use when the user asks what was done or what a plan does, in plain terms or from a high level,
  and when another skill needs the walkthrough as an intent check.
argument-hint: "optional: the plan, PR, branch, or change to explain"
---

# Explain Change

Two words are used throughout. **The reader** is the person you are talking to, who is checking that this is the change they wanted.
**The user of the change** is whoever will use the thing afterwards, which may be the reader's customers, colleagues or the reader.
Describe the change as it works **from the outside in**, for the user of the change. The reader is not reviewing how it was built.

Either tense works: a plan describes how the thing *will* behave, finished work how it *now* behaves.

## 1. Read the change, not your memory of it

Find the artifact, in this order: the one the user named, a plan file from this session, the open pull request, the diff of the current branch.
Say which one you used. A conversation remembers intentions, and the artifact holds what is actually there, so read **the whole plan, or every file in the diff**.

**Done when** the whole artifact has been read.

## 2. Say it in two or three beats

- **The problem, and how it behaves today.** What goes wrong now, in the words whoever hits it would use.
  If nothing exists yet, say what is missing and who needs it.
- **How it behaves after.** The path through it, end to end, concrete: the real number, the message a user would read, the case that used to pass silently and now fails loudly.
- **The difference, in one sentence,** only if it is not already obvious from the two beats above.

Describe only what the user of the change sees, does or reads. For a change with no user-facing surface (a refactor, infrastructure, a build step) describe what the people
who run it will notice instead: commands, settings, output, failures, cost. File paths, function names and the shape of the implementation are in the artifact already,
and they bury the one thing only the reader can check.

Plain prose, short sentences, the reader's own words, about three short paragraphs. Go longer only for a large plan.
Follow the `writing-style` skill; the format given here wins where they conflict.

## 3. Ask

End by asking whether this captures what they intended. If another skill called this one and asks that question itself, skip it.

**Done when** the beats are covered, nothing is described by its internals, and the question is in front of the reader (or the caller asks it).

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
