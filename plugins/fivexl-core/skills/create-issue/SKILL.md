---
name: create-issue
description: >-
  GitHub issue: create or update an issue with codebase analysis, duplicate checks and labels, and add
  it to a project board when the repo uses one. Use when /create-issue is invoked or the user
  explicitly asks to file or update an issue.
disable-model-invocation: true
---

# GitHub issue workflow

> `/tmp/...` in this skill means the temp directory of the OS, as an absolute path (see [worktree-safe shell](../references/worktree-safe-shell.md), "Temp files").

Create or update a GitHub issue with thorough documentation. The target is the current repo unless the
user names another (`gh repo view --json nameWithOwner` gives it).

Follow these steps precisely. Before running any shell recipe, read
[worktree-safe shell](../references/worktree-safe-shell.md): every recipe here follows it. Every `gh`
command needs network access.

**First: detect an existing issue**
- If the prompt contains a GitHub issue URL or a reference such as `#123` with repo context, fetch it:
  ```bash
  gh issue view <issue-number> --repo <owner/repo> --json title,body,labels,state,projectItems
  ```
  and switch to **UPDATE MODE** (follow the steps below, applying the lines marked [UPDATE]).
- Otherwise continue in **CREATE MODE**.

## 1. Scan the codebase first

Straight after the prompt, search the project code for:
- relevant files, functions or modules mentioned or implied;
- related error messages or log patterns (for bugs);
- existing implementations of the topic;
- configuration or dependencies that may matter.

Note the specific files and code sections found. This analysis shapes every later question.

**Done when** the relevant files are listed, or you can say none were found.

## 2. Search for existing issues

Put keywords, titles and labels in **single quotes** in every command here: a `$(...)` or a backtick inside double quotes would run. Write an embedded single quote as `'\''`.

Search open and closed issues related to the request. `gh search issues` has no `--state all`, so search
open and closed separately, or use `gh issue list`, which does support it:

```bash
gh issue list --repo <owner/repo> --state all --search '<keywords>' --limit 20
```
```bash
gh search issues '<keywords>' --repo <owner/repo> --state closed --limit 20
```

If the work may belong in more than one repo, search each of them. Review the matches for:
- **Duplicates**: an open issue covering the same problem or feature.
- **Related closed issues**: was something similar addressed, and how?
- **Context**: background or requirements worth carrying over.

If a potential duplicate exists, show it: "I found an existing issue that may cover this: #123 - <title>.
Is this a duplicate, or is your request different?" A duplicate means suggesting a comment on, or a reopen
of, the existing issue instead. A different request means linking the related issue in the new one.

**Done when** every match is classified as duplicate, related or irrelevant.

## 3. Ask targeted questions with proposed answers

Base the questions on what you found, and offer options instead of open questions:
- "These files look related: `file1.py` (authentication), `file2.py` (sessions). Which one, or something else?"
- "The current behavior does X. Should it instead do Y, Z, or something else?"
- "A closed issue #45 covers X. Does your request build on it or is it separate?"
- Propose the issue type ("this sounds like a **Bug**; confirm, or Feature/Task") and the target repo
  ("the code is in `src/tools/`, so I suggest filing in <owner/repo>").

Keep questions minimal: confirm your understanding rather than asking for elaboration.

**[UPDATE]** Show the current issue and ask what to change. Propose improvements ("it lacks code
references; add the files I found?") and ask whether to change the title, enrich the description or add
missing sections.

**Done when** the user has confirmed or corrected the repo, type and scope.

## 4. Determine the repository

Choose the repo where the relevant code lives, propose it and ask the user to confirm. If the issue spans
repos, ask which is primary.

**Done when** the user has confirmed the repo.

## 5. Determine the issue type

Classify as `Bug` (unexpected behavior), `Feature` (new capability) or `Task` (a specific piece of work).
Propose it and ask for confirmation. The type is not a label. Use it as a project field or issue type only
if the repo has one; otherwise mention it in the title or description wording.

**Done when** the user has confirmed the type.

## 6. Select labels

List the repo's labels: `gh label list --repo <owner/repo>`. Propose 1-3 that fit the code you analysed
and ask the user to confirm or adjust. Use only labels that exist; if the repo has none, skip.
**[UPDATE]** Show the current labels and ask whether to change them.

**Done when** the labels are confirmed, or the repo has none.

## 7. Compose the issue

- **[CREATE]** A clear, concise title that summarises the issue, with no type prefix.
- **[UPDATE]** Keep the existing title unless the user wants it changed.
- Write the description with this structure (or enhance the existing one). Follow the `writing-style` skill; the
  format given here wins where they conflict.

  ```markdown
  ## Problem Statement
  <What is happening or missing?>

  ## Expected Behavior / Desired Outcome
  <What should happen, or what capability is needed?>

  ## Context
  <Why it matters: the motivation or business context.>

  ## Relevant Code
  - `path/to/file.py` - <why it is relevant>
  - `path/to/another/file.py:123-145` - <why it is relevant>

  ## Related Issues
  - #123 - <how it relates>
  - #456 (closed) - <prior resolution, if relevant>

  ## Additional Information
  <Error messages, logs, references.>
  ```

- The body documents the problem or request, clearly and completely, and holds no solution. A fix that is
  **already known** (the user named it, or the code shows it) goes into a separate comment that starts
  "Suggestion only, not a decision". Without one, write no comment.

**Done when** the body has every section filled or removed with a reason, and a known fix has its comment text.

## 8. Show it, then create or update the issue

Write the body with the file-writing tool to `/tmp/fivexl-issue-<uuid>.md`, and a suggestion comment to
`/tmp/fivexl-issue-<uuid>-comment.md`. Show the repo, the title, the labels, the full body and the full comment, ask
**"File this?"**, and end the turn. A change the user asks for is applied and shown again. Only after a yes:

- **[CREATE]**
  ```bash
  gh issue create --repo <owner/repo> --title '<Issue title>' --label '<label1>' --label '<label2>' --body-file /tmp/fivexl-issue-<uuid>.md
  ```
- **[UPDATE]**
  ```bash
  gh issue edit <issue-number> --repo <owner/repo> --title '<Updated title if changed>' --body-file /tmp/fivexl-issue-<uuid>.md
  ```
  Labels: `gh issue edit <issue-number> --repo <owner/repo> --add-label '<label>'` or `--remove-label '<label>'`.

Capture the issue URL from the output, then post the suggestion comment, if there is one:
```bash
gh issue comment <issue-number> --repo <owner/repo> --body-file /tmp/fivexl-issue-<uuid>-comment.md
```

**Done when** the user said yes to the text that was posted, and the issue URL is recorded.

## 9. Project board (optional)

Only if the repo uses a GitHub project board (the user says so, or `projectItems` on related issues shows
one); otherwise skip this step and say you skipped it.

- **[UPDATE]** If the issue is already on the board, skip adding it and only update fields that need it.
- **[CREATE]** Add it: `gh project item-add <project-number> --owner <owner> --url <issue-url>`.
- Set the Type or Status field only if the board has one and the user wants it: read ids with
  `gh project field-list <project-number> --owner <owner> --format json` and
  `gh project item-list <project-number> --owner <owner> --format json`, then
  `gh project item-edit --project-id <id> --id <item-id> --field-id <field-id> --single-select-option-id <option-id>`.
  Ask before moving the issue to a "next up" style status.
- If a project command fails with "missing required scopes", tell the user `gh` needs
  `gh auth refresh -s read:project -s project`, give the manual steps (open the issue, add it to the
  board, set the fields), and carry on. Project operations never block the issue.

**Done when** the board step is done, skipped with a reason, or handed to the user as manual steps.

## 10. Confirm completion

Show the final issue URL and summarise: **[CREATE]** title, repo, labels, type, board status;
**[UPDATE]** what changed (title, labels, sections, type, board status).

**Done when** the user has the URL and the summary.

Notes:
- Scan the codebase and search existing issues before asking any question.
- Check for duplicates before creating.
- Labels categorise by area; the type (Bug/Feature/Task) is separate from labels.
- Link related issues in the body for traceability.
- Bodies go through `--body-file`, never shell interpolation.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
