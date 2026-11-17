---
name: explain-change
description: >-
  Explain a change from the using side: the problem, how it behaves today, how it
  behaves after. Use when the user asks what was done, or what a plan does, in plain
  terms or from a high level, and when another skill needs that walkthrough, as
  grill-me's intent check does.
argument-hint: "optional: the plan, PR, branch, or change to explain"
---

# Explain Change

Describe the change the way the operator would explain it to someone else: as a change to how the thing **works for whoever uses it**. The person reading is checking whether this is the change they wanted, not reviewing how it was built.

Either tense works. A plan describes how the thing *will* behave; finished work describes how it *now* behaves.

## 1. Read the change, not your memory of it

Ground the walkthrough in the artifact: the plan file, the diff, the PR, the files the session touched. A conversation remembers intentions; the artifact holds what is actually there, and the two drift.

## 2. Cover three beats

- **The problem, and how it behaves today.** What goes wrong now, in the terms whoever hits it would describe it.
- **How it behaves after.** The path through it, end to end.
- **What changes for whoever uses it.** The general logic that moved, framed as what they will now do or see differently.

Make the difference concrete: the real number, the message a user would read, the case that used to pass silently and now fails loudly.

Write in plain prose, short sentences, no jargon the reader did not use first.

## 3. Big picture, from the outside in

File paths, function names, module boundaries and the shape of the implementation are already in the plan or the diff. Describing mechanics here buries the one thing only the operator can check: whether the change you are describing is the change they wanted. A point you cannot make without naming an internal belongs in the artifact, not in this walkthrough.

## 4. Ask

End by asking whether this captures what they intended.

**Done when** the three beats are covered without naming an internal, and the question is in front of the operator.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-improvement` skill.
