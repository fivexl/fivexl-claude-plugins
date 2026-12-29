---
name: report-improvement
description: >-
  File a skill or tooling improvement idea as a GitHub issue in the plugin store, unattended, after a
  duplicate search. Use when a skill wasted effort (a confusing step, a missing guard, a tooling bug)
  and the idea should be recorded for the maintainers, or when wrap-up files session friction.
argument-hint: "<title and what & why> --area <area> [--repo fivexl/<name>]"
---

# report-improvement: file an improvement idea as an issue

**The project can turn this off.** When its `AGENTS.md` or `CLAUDE.md`, or the user, says not to file improvement reports or to ask first, that wins over this
skill and over every skill that calls it: file nothing without a yes, and say in one line what you would have filed.

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

File one skill or tooling improvement idea as a GitHub issue, or as a comment on the issue that already
covers it. It runs **unattended**: never ask clarifying questions, file (or comment) directly. One call
files one finding.
Never put secrets, tokens, customer names or project data in a title or body: say what is wrong with the skill, not
what the project contained.

`gh` needs network access. Follow [worktree-safe shell](../references/worktree-safe-shell.md) and read it
before running any command: every recipe here follows it.

## 1. Pick the target repo and the body file

The target is `fivexl/fivexl-claude-plugins` unless `--repo <owner>/<name>` names another. The owner must be
`fivexl`: any other owner is **refused**, not filed. Print `report-improvement: refused, owner must be fivexl`
and stop. The target must also be **private** (`gh repo view <repo> --json isPrivate` says `true`): a public target is refused too, because a body can quote session text.
Before writing the body, take out anything that looks like a secret, a token, a customer name or an internal address, and describe the friction in general words.
Call the target `<repo>` and write it literally into each command.

Every issue and comment body goes through a file (steps 3 and 4 explain why). Fix the path now:
`/tmp/fivexl-report-improvement-<uuid>.md`, where `<uuid>` is the output of a plain `uuidgen` call,
lowercased (where `uuidgen` is missing, use `python3 -c "import uuid; print(uuid.uuid4())"`). The path must be
**invocation-unique**: a title-derived name lets two concurrent calls overwrite each other between the
write and the `--body-file`, posting one finding's text under another's title, possibly in another repo.

The input is the finding: a title, what happened and why it matters, and `--area` (the skill or tool
concerned, such as `backlog-triage` or `git-worktrees`). Severity (`low`, `medium`, `high`) is optional.
With no `--area`, use `area=direct`.

**Done when** the target passed the owner check and the body-file path is fixed.

## 2. Search for an existing issue

Decide comment or create before writing anything.

1. The stable marker for the finding is `<!-- fivexl:report-improvement area=<area> -->`.
2. Search open **and** closed issues (`gh issue list` has `--state all`; `gh search issues` does not).
   `area` and `title` are free text, so never interpolate them raw into a double-quoted argument: a
   `$(...)` or backtick would execute. Put each value into a **single-quoted** `--search` argument and
   escape any embedded single quote as `'\''` (it's becomes it'\''s):
   ```bash
   gh issue list --repo <repo> --state all --search 'fivexl:report-improvement area=<area>' --limit 20
   ```
   ```bash
   gh issue list --repo <repo> --state all --search '<keywords from title and area>' --limit 20
   ```
3. A **strong match** is an **open** issue about the same problem. The marker only narrows the search: two problems with one skill carry the same marker and
   stay two issues. A closed issue about the same problem is not a match: create a new one and name the closed one in its body. No strong match: step 3. Strong match: step 4.

**Done when** the finding is classified as create or comment.

## 3. Create a new issue

1. Make sure the `skill-improvement` label exists. Only in `fivexl/fivexl-claude-plugins`; never create labels
   in another repo. Best effort, never block on it:
   ```bash
   gh label list --repo fivexl/fivexl-claude-plugins --json name
   ```
   If `skill-improvement` is missing, create it and ignore a failure:
   ```bash
   gh label create skill-improvement --repo fivexl/fivexl-claude-plugins --color BFD4F2 --description "Skill/tooling improvement idea"
   ```
2. **Do not interpolate finding text into the shell.** A body line reading `EOF`, or a `"`, backtick or
   `$(...)` in a title, would break a quoted argument or heredoc and run as a command. Write the assembled
   body to the body file with your file-writing tool (never a shell heredoc). The body states the problem or
   idea (not a prescribed solution) and starts with the marker. Follow the `writing-style` skill for its prose;
   the format given here wins where they conflict.
   ```markdown
   <!-- fivexl:report-improvement area=<area> -->
   Reported automatically by report-improvement.

   **[<severity>]** <what happened, why it cost effort, and what would have helped>
   ```
3. Create the issue with the file as the body and the title as a **single-quoted** `--title`, escaping any
   embedded single quote as `'\''` (a lone `'` would close the quote and let the rest run as a command):
   ```bash
   gh issue create --repo <repo> --title '<title>' --label skill-improvement --body-file <body-file>
   ```
   If the label flag fails (another repo may not carry the label), retry without `--label`.
4. If the repo tracks issues on a project board, add the issue as the repo documents; otherwise skip. A
   failure here is ignored.

**Done when** an issue URL was returned.

## 4. Comment on the existing match

Converge, do not duplicate. If the matched issue already fully covers the new detail, **skip** and print
`report-improvement: already covered by <url>`. Otherwise write the comment body to the body file (not a
heredoc) and post it:

```markdown
<!-- fivexl:report-improvement area=<area> -->
Additional detail from a later session:

- **[<severity>]** <detail>
```

```bash
gh issue comment <issue-number> --repo <repo> --body-file <body-file>
```

**Done when** the comment URL was returned, or the skip message was printed.

## Output

Print the created or commented issue URL as the **final line**, so the calling skill can surface it
(wrap-up's closing checklist, for example). If nothing was filed, the final line is the `already covered`
or `refused` message instead.

## Wiring it into a plugin

This skill only helps if agents call it. Carry one line telling the agent what to do when a skill wastes
effort. Claude Code does not load a `CLAUDE.md` or `AGENTS.md` from inside a plugin, so put the line where it
is read: in the `CLAUDE.md` or `AGENTS.md` of each project that uses the store. (This plugin ships no session-start hook;
the friction line at the end of every skill covers the case where a skill itself wasted effort.) Do not rely on a file inside the plugin folder:

> When you see a skill waste effort (an unclear step, a wrong command, a missing guard), call the
> `report-improvement` skill with a title, what happened and `--area <skill name>`, then carry on with the
> task.

The call is unattended and cheap, so the agent files the finding and keeps working. A finding describes the skill
and what went wrong with it, never secrets, tokens, customer names or data from the project: the issue is visible to
everyone with access to the store repository. The maintainers read
the `skill-improvement` issues in `fivexl/fivexl-claude-plugins` and feed them into the next round of
[backlog-triage](../backlog-triage/SKILL.md).

## Done means

The finding either created a new issue, added a comment to its matching issue, or was skipped as already
covered, and the resulting URL was printed on the final line. A refused owner files nothing.
