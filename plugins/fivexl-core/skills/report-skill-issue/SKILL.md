---
name: report-skill-issue
description: >-
  File a skill or tooling improvement idea as a public GitHub issue in the plugin store, unattended, after a
  duplicate search and with all local details left out. Use when a skill wasted effort (a confusing step, a missing guard, a tooling bug)
  and the idea should be recorded for the maintainers, or when wrap-up files session friction.
argument-hint: "<title and what & why> --area <area> [--repo fivexl/<name>]"
---

# report-skill-issue: file an improvement idea as an issue

**The project can turn this off.** When its `AGENTS.md` or `CLAUDE.md`, or the user, says not to file improvement reports or to ask first, that wins over this
skill and over every skill that calls it: file nothing without a yes, and say in one line what you would have filed.

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

File one skill or tooling improvement idea as a GitHub issue, or as a comment on the issue that already
covers it. It runs **unattended**: never ask clarifying questions, file (or comment) directly. One call
files one finding.

## The issue is public

`fivexl/fivexl-claude-plugins` is a public repository. Anyone can read a title, body or comment the moment you post it, search engines
index it, and deleting it later does not take it back. Nobody checks the text before it goes out, so you do.

Write only about the skill: its name, the step, what the instructions said, what went wrong, and what would have helped. Leave out every
local detail, in the title, the body, the comment and the search keywords:

- names of customers, organisations, people, projects, repositories, branches, hosts and internal tools;
- file paths, URLs, issue and pull request numbers of other repositories, account ids, ARNs, IP and email addresses;
- code, diffs, commands with real arguments, log or error output, and anything quoted from the conversation or the project's files;
- secrets and tokens, even expired or shortened ones.

Use a placeholder such as `acme/api` or `<path>` where an example needs one. Retell an error message in your own words, unless it comes from the
skill's own script and holds no local value. If the finding makes no sense without a local detail, or names no
step or cause that a maintainer could act on, **do not file it**: tell the user in one line what the finding was, then print
`report-skill-issue: not filed, <needs local details | too vague>`.

`gh` needs network access. Follow [worktree-safe shell](../references/worktree-safe-shell.md) and read it
before running any command: every recipe here follows it.

## 1. Pick the target repo and the body file

The target is `fivexl/fivexl-claude-plugins` unless `--repo <owner>/<name>` names another. The owner must be
`fivexl`: any other owner is **refused**, not filed. Print `report-skill-issue: refused, owner must be fivexl`
and stop. The rules in "The issue is public" hold for every target, private ones too.
Call the target `<repo>` and write it literally into each command.

Every issue and comment body goes through a file (steps 3 and 4 explain why). Fix the path now:
`/tmp/fivexl-report-skill-issue-<uuid>.md`, where `<uuid>` is the output of a plain `uuidgen` call,
lowercased (where `uuidgen` is missing, use `python3 -c "import uuid; print(uuid.uuid4())"`). The path must be
**invocation-unique**: a title-derived name lets two concurrent calls overwrite each other between the
write and the `--body-file`, posting one finding's text under another's title, possibly in another repo.

The input is the finding: a title, what happened and why it matters, and `--area` (the skill or tool
concerned, such as `repo-issue-triage` or `git-worktrees`). Severity (`low`, `medium`, `high`) is optional.
With no `--area`, or when the area is an internal tool or a project's own skill, use `area=direct`.

For a skill of this plugin store, the report names the version: `Skill: <plugin>:<skill> @ <version>`. Read the version from
`.claude-plugin/plugin.json` two folders above that skill's own folder; when you cannot read it, write `unknown`. For
anything else, leave the line out.

**Done when** the target passed the owner check, the body-file path is fixed, and the `Skill:` line is written or not needed.

## 2. Search for an existing issue

Decide comment or create before writing anything.

1. The stable marker for the finding is `<!-- fivexl:report-improvement area=<area> -->`.
2. Search open **and** closed issues (`gh issue list` has `--state all`; `gh search issues` does not).
   Take the keywords from a title already cleaned as "The issue is public" says. `area` and `title` are free text, so never interpolate them raw into a double-quoted argument: a
   `$(...)` or backtick would execute. Put each value into a **single-quoted** `--search` argument and
   escape any embedded single quote as `'\''` (it's becomes it'\''s):
   ```bash
   gh issue list --repo <repo> --state all --search 'fivexl:report-improvement area=<area>' --limit 20
   ```
   ```bash
   gh issue list --repo <repo> --state all --search '<keywords from title and area>' --limit 20
   ```
   Two skills were renamed, and their older issues carry the old area. For `repo-issue-triage` run the marker search also with
   `area=backlog-triage`, and for `report-skill-issue` with `area=report-improvement`.
3. Read every candidate whose title could be about the same problem, before you judge it:
   ```bash
   gh issue view <n> --repo <repo> --json title,body,comments,state,url
   ```
4. A **strong match** is an **open** issue about the same problem. The marker only narrows the search: two problems with one skill carry the same marker and
   stay two issues. A closed issue about the same problem is not a match: create a new one and name the closed one in its body. No strong match: step 3. Strong match: step 4.

**Done when** every candidate was read, and the finding is classified as create or comment.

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
   the format given here wins where they conflict. Then read the title and the file once more against the list in "The issue is public", and
   rewrite or drop whatever is on it. Post only after that check.
   ```markdown
   <!-- fivexl:report-improvement area=<area> -->
   Reported automatically by report-skill-issue.
   Skill: <plugin>:<skill> @ <version>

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
`report-skill-issue: already covered by <url>`. Otherwise write the comment body to the body file (not a
heredoc), check it against "The issue is public" as in step 3, and post it:

```markdown
<!-- fivexl:report-improvement area=<area> -->
Additional detail from a later session:
Skill: <plugin>:<skill> @ <version>

- **[<severity>]** <detail>
```

```bash
gh issue comment <issue-number> --repo <repo> --body-file <body-file>
```

**Done when** the comment URL was returned, or the skip message was printed.

## Output

Print the created or commented issue URL as the **final line**, so the calling skill can surface it
(wrap-up's closing checklist, for example). If nothing was filed, the final line is the `already covered`,
`refused` or `not filed` message instead.

## Wiring it into a plugin

This skill only helps if agents call it. Carry one line telling the agent what to do when a skill wastes
effort. Claude Code does not load a `CLAUDE.md` or `AGENTS.md` from inside a plugin, so put the line where it
is read: in the `CLAUDE.md` or `AGENTS.md` of each project that uses the store. (This plugin ships no session-start hook;
the friction line at the end of every skill covers the case where a skill itself wasted effort.) Do not rely on a file inside the plugin folder:

> When you see a skill waste effort (an unclear step, a wrong command, a missing guard), call the
> `report-skill-issue` skill with a title, what happened and `--area <skill name>`, then carry on with the
> task.

The call is unattended and cheap, so the agent files the finding and keeps working. A finding describes the skill
and what went wrong with it, never anything from the project: the issue is public. The maintainers read
the `skill-improvement` issues in `fivexl/fivexl-claude-plugins` and feed them into the next round of
[repo-issue-triage](../repo-issue-triage/SKILL.md).

## Done means

The finding either created a new issue, added a comment to its matching issue, or was skipped as already
covered, and the resulting URL was printed on the final line. A refused owner, or a finding that needs local details, files nothing.
Nothing posted contains a local detail.
