# Review record

The record says exactly what was reviewed and what became of each finding. `wrap-up` reads it to decide whether a merge needs a question, and compares
patches with it, so a patch that holds more or less than was reviewed gives a wrong answer. It is proof only in the session that wrote it.

`<stem>` is the record's path without `.md`. The files next to it: `<stem>.patch`, `<stem>.files`, `<stem>.fix-<id>.patch` and `<stem>.index` (scratch).
Run every command from the repository root, one per call, with literal values. None of them touches the real index or the working tree.

## Before the review: save what will be reviewed

1. Get the path: `bash <skill base dir>/../../scripts/agent-doc-path.sh review <slug>`. With two repositories, put the repository's name in each slug.
2. Read the values. The base of a branch is its merge base with the branch it will merge into: the pull request's `baseRefName`, or the one the
   operator names, otherwise the default branch. When only uncommitted work is reviewed it is `HEAD`.

   ```bash
   git merge-base origin/<base branch> HEAD
   git rev-parse HEAD
   git rev-parse --path-format=absolute --git-path index
   git ls-files --others --exclude-standard
   ```

3. Write `<stem>.md` in the format below with status `incomplete`. This also creates the folder.
4. Copy the index and bring the copy up to the working tree. Name each in-scope untracked file yourself; never add a file that holds secrets.
   Leave the third command out when there are none.

   ```bash
   cp <index path> <stem>.index
   GIT_INDEX_FILE=<stem>.index git add -u
   GIT_INDEX_FILE=<stem>.index git add -- <untracked file> <untracked file>
   GIT_INDEX_FILE=<stem>.index git write-tree
   ```

   The last command prints the **reviewed tree**. It covers committed, staged, unstaged and the named untracked changes, as the files are on disk now.
5. Save the patch. The flags keep the user's diff settings from producing a patch that does not apply:

   ```bash
   git diff --binary --full-index --no-color --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/ --output=<stem>.patch <base> <reviewed tree>
   ```

6. Save the changed-file list for the briefs. `--stat` is no substitute: it shortens paths.

   ```bash
   git diff --name-status --no-color --no-ext-diff --output=<stem>.files <base> <reviewed tree>
   ```

   When the scope is only some paths, add the same `-- <path> <path>` at the end of both commands and list them under `Scope`.
   When the user asked for a **commit range**, skip step 4 and use its two ends: for `A..B` the base is `A`, for `A...B` their merge base, and the reviewed tree is `B`, also when `B` is checked out: uncommitted edits are
   not part of the request and must not reach a reviewer. If you then fix something, make the scratch index first with `GIT_INDEX_FILE=<stem>.index git read-tree <tip>`.

## While fixing: one patch per finding

Before **every** fix, run `git add -u` and `git write-tree` on the scratch index again. A tree that differs from the last one means that somebody changed the files
during the review, for example while a question was open. Show that difference to the operator and review it first; otherwise it hides in the next fix patch and
counts as reviewed.

Then fix one finding at a time. After each fix:

```bash
GIT_INDEX_FILE=<stem>.index git add -u
GIT_INDEX_FILE=<stem>.index git add -- <file the fix created>
GIT_INDEX_FILE=<stem>.index git write-tree
```

and save the difference between the previous tree and the new one with the `git diff --binary` command above, as `--output=<stem>.fix-<id>.patch <previous tree> <new tree>`.
**Read the saved patch before you record it.** It must hold your edit and nothing else; anything else was changed by somebody else in the meantime and is
reviewed first, as above. The new tree is the previous tree of the next fix. When one change fixes two findings, both rows name the same patch.
After each fix, update `Tree after the fixes` and the status in the record. An edit that belongs to no finding (a doc update, a formatter run) gets its own finding row and patch, or it counts later as unreviewed.

Findings of the re-read continue the numbering: a new id, a new row at the end of the table, and a fix in its own `<stem>.fix-<id>.patch`. Leave the earlier patches as they are, because `wrap-up` applies them all in table order.

## Format

```markdown
# Review record: <what was reviewed>

## Repository
<owner>/<repo>, <absolute path of the checkout>

## Base
<full SHA>

## Head
<full SHA of HEAD when the review started>

## Scope
<committed range, staged, unstaged; each untracked file by name; any path limit; what was left out and why>

## Reviewed patch
<stem>.patch
Reviewed tree: <tree id>
Tree after the fixes: <the last tree id; the reviewed tree when nothing was fixed>

## Lenses
| Lens | Ran by | Outcome |
|---|---|---|
| <lens> | in-session subagent | done |
| cross-read | Codex, or the labelled stand-in | done |
| re-read of fixes <ids>, only when it ran | Codex, or the labelled stand-in | done |

## Findings
| Id | Finding | Likelihood | Disposition | Fix patch |
|---|---|---|---|---|
| 1 | <file, line, what is wrong, the trigger> | likely | fixed | <stem>.fix-1.patch |
| 2 | <...> | plausible | waived | |
| 3 | <...> | rare | dropped (rare) | |
| 4 | <...> | rare, security | waived | |

Waiver of finding 2: "<the operator's own message>"
Waiver of finding 4: "<the operator's own message>"

## Status
complete
```

- **Outcome** is `done`, `blocked` or `waived`. **Disposition** is `fixed`, `waived`, `not a defect`, `dropped (rare)` or `open`.
- **Likelihood** is the tag from [finding-likelihood.md](../references/finding-likelihood.md), with `, security` added for a security finding. It is `-` for a person's pull request comment and for a row that is no
  reviewer's finding, such as an unread file or a formatter run.
- A **waiver**, of a finding or a blocked lens, quotes the operator's own message on a line below the table. Without that message it stays `open` or `blocked`.
- `not a defect` needs its reason in the finding cell.
- **Status** is `complete` only when no lens is `blocked` and no finding is `open`; otherwise `incomplete`.
