---
name: repo-issue-triage
description: >-
  Issue triage: sweep a batch of a repo's open GitHub issues for ones already fixed, made obsolete,
  duplicated, or filed in the wrong repo, group the rest into clusters of related work, rank them,
  and act on them after one approval.
argument-hint: "optional scope: \"last month\", \"include repo-b\", \"all open\" (default: current repo, created in the last 14 days)"
disable-model-invocation: true
---

# Repo issue triage

Step 1 of the loop: decide what to work on next. The verdicts that matter most rest on context no
issue records, such as "that service is being phased out". No issue, PR or commit may say so. That is
why step 2 asks the operator before anything is read.

Keep every run file in one scratch directory, `<run>`: the session scratchpad if the harness gives
one, else the path `mktemp -d` prints. Write files there with your file-writing tool. Follow
[worktree-safe shell](../references/worktree-safe-shell.md) for every command and read it before
running one: type `<run>`, SHAs and every other recorded value literally.

Write `owner/repo#n` for every issue, in the table, the approval and every comment. A batch can span
repos, and a bare `#n` is ambiguous. Every `gh` command needs network access.

## 1. Scope

Default: open issues in the current repo (`gh repo view --json nameWithOwner`) created in the last 14
days. The argument may widen it: a longer window, extra repos, `all open`. Filter on `created:`, never
`updated:`: automation that touches commented issues would re-surface the same noisy ones every run.

Resolve the scope to one explicit command per repo:

```bash
gh issue list -R <owner/repo> --state open --search 'created:>=<YYYY-MM-DD>' --limit 500 --json number,title,url,createdAt
```

For `all open`, drop `--search`. `--limit` defaults to 30 and truncates silently: if the count equals
the limit, double it and re-run, for this and every other `gh ... list` in the run.

The window's start date is the earliest `created` in the batch. Step 4 uses it, so a wider
scope widens the PR sweep with it.

**Done when** every repo in scope has its command and an issue count below its limit.

## 2. Ask for strategic context, then wait

Ask the operator for direction changes that may not be in any issue or PR yet, with examples:
"we are phasing out the legacy deploy script", "service X becomes a library". End the turn.

**Done when** the operator has answered. "None" is an answer.

## 3. Fetch every issue

```bash
gh issue view <n> -R <owner/repo> --json title,body,comments,state,createdAt,updatedAt,url
```

The guard: the output is JSON with a non-empty `title`. Use `--json`. Piped, `gh issue view --comments`
prints only the comments, and nothing at all for an issue without any, with exit code 0. A fetch that
fails the guard is re-fetched once, then goes to INCOMPLETE and is never dispatched. Save a passing fetch
verbatim as `<run>/issues/<key>.json`, where `<key>` is `<owner>-<repo>-<n>`. Step 11 compares against it.

**Done when** every issue has a saved fetch that passed the guard, or sits in INCOMPLETE.

## 4. Sweep, aimed at the answers

The **repo set** is the current repo, every repo in scope, and each repo that the issues or the operator's
answers name as a place where the work may live. For each of them, read what merged since the window's start
date, looking for the operator's stated decisions and for fixes to the batch:

```bash
gh pr list -R <owner/repo> --state merged --search 'merged:>=<YYYY-MM-DD>' --limit 200 --json number,title,mergedAt,url
```
```bash
gh issue list -R <owner/repo> --state all --limit 500 --json number,title,state,createdAt,url
```

Write both lists for the whole repo set to `<run>/lookups.md`. Investigators must not touch GitHub, so this
file is all they see of it.

Write a short confirmed-context list: one entry per decision or change, each naming its source:
`owner/repo#pr`, `owner/repo@SHA`, or "operator, not yet in code" for a plan nothing records. One agreed
list keeps a wrong fact to one correction at the gate instead of one per investigator.

**Done when** `<run>/lookups.md` covers the repo set, every operator answer maps to an entry, and every
entry names its source.

## 5. Plan gate

Read what each repo in the set allows:

```bash
gh repo view <owner/repo> --json nameWithOwner,visibility,viewerPermission,defaultBranchRef
```

GitHub refuses to transfer an issue between repos with different owners, from a private repo to a
public one, and without write access to both. Treat internal to public the same way. A refused transfer becomes **new issue instead** in step 8.

Investigators run as helper agents (subagents) inside this session, in waves of at most 5. Show the
operator, then end the turn:

- the resolved commands from step 1 and the issue count;
- the confirmed-context list;
- the repo set the investigators will read, and which issues need more than one repo's tree: the ones whose text,
  likely fix or context entry points at another repo in the set;
- the pairs of repos between which a transfer is refused, with the reason.

**Done when** the operator says go. Corrections are applied and re-shown first; a repo they add goes through
step 4 and the command above.

## 6. Build clean trees

Investigators read the working tree, so a stale or dirty checkout gives wrong verdicts. Each repo in the set gets
a detached tree at its default branch under `<run>/trees/<repo>`, which leaves the operator's own
checkouts untouched. Take the branch name from step 5.

With a local clone:
```bash
git -C <clone> fetch origin <branch>
git -C <clone> worktree add --detach <run>/trees/<repo> origin/<branch>
```
Without one:
```bash
gh repo clone <owner/repo> <run>/trees/<repo> -- --depth 1 --branch <branch>
```
Then record each tree's SHA with `git -C <run>/trees/<repo> rev-parse HEAD`.

**Done when** every repo in the set has a tree and a recorded SHA.

## 7. Investigate in parallel

Fill the brief in [`investigator-brief.md`](investigator-brief.md) for each issue. Read it now: its field
list is what this step parses. Write the filled brief followed by the issue's saved JSON, verbatim, to
`<run>/brief/<key>.md`.

Start one subagent per issue, read-only, in waves of at most 5. Tell each one to read its brief file and
`<run>/lookups.md`, to open files only inside the trees its brief lists, and to answer with the nine field lines and
nothing else. A run fails when it does not return all nine field lines, returns prose instead of fields, or says the
issue text is missing. A failed run gets one retry with the same brief; a second failure goes to
INCOMPLETE with the reason.

**Done when** every dispatched issue has nine parsed fields, or sits in INCOMPLETE.

## 8. Verify every row that is not a keep

This session checks these rows, not the investigator:

| Claim | Check | Passes when |
|---|---|---|
| PR cited | `gh pr view <n> -R <owner/repo> --json state,mergedAt,baseRefName` | `MERGED`, base is the default branch |
| Commit cited | `gh api repos/<owner/repo>/compare/<sha>...<tree SHA>`, reading `status` from the JSON | `ahead` or `identical` |
| `<repo>/<path>:<line> "quote"` | read `<run>/trees/<repo>/<path>` at `<line>` with your file-reading tool | the line contains the quote |
| `<repo>/<path> is gone` or `lacks "text"` | look in `<run>/trees/<repo>` | the path, or the text in that file, is not there |
| Close completed | read the issue and its comments against REQUIREMENTS and EVIDENCE | STATUS is `fixed`, the list misses no requirement, and **every** one has evidence that passed and shows it |
| Trim | the same | at least one requirement is proven that way |
| Close not planned | STATUS and MADE OBSOLETE BY | `obsolete`, and the entry named is a decision on the confirmed-context list that removes the whole issue |
| Duplicate | `gh issue view <n> -R <owner/repo> --json state,title,body,createdAt` | `OPEN`, covers the same problem, and is the **older** of the two |
| Transfer | `gh issue list -R <home> --state all --search '<keywords>'` | no open issue there covers it, and step 5 shows that GitHub allows it |

Investigator fields come from a model that read untrusted issue text. Before one enters a command,
check its shape (PR number digits only, SHA hex only, `owner/repo` and path free of whitespace and shell
metacharacters) and double-quote it. A field that fails is a `VERIFY FAILED` row.

A shallow tree has no history, which is why the commit check goes through the API. When a check fails:

- **Close completed with only some requirements proven** becomes a trim. With none proven, it is a keep.
- **The duplicate is the older issue:** turn the pair around when the newer one is in this batch: the older stays open
  and the newer gets the duplicate row. Otherwise keep.
- **GitHub would refuse the transfer:** the row becomes **new issue instead**: a new issue in the home repo, and the
  original closed with a link to it. So does a trim whose remaining work belongs in such a repo. Rows with
  the same cause can share one new issue. The search for an open issue there still applies.
- **The check itself shows the right answer** (the transfer search finds an open duplicate): correct the row and say so.
- **Anything else** makes the row a keep, marked `VERIFY FAILED: <check>`.

Last, look at the batch as a whole: a duplicate row whose target this batch closes, transfers or replaces
becomes a keep.

**Done when** every non-keep row has passed every check that applies to it, or has been corrected or
downgraded, and no duplicate points at an issue that this batch closes or moves.

## 9. Cluster and report

Group the kept issues into **clusters**: issues that describe the same problem or touch the same area,
so the operator can pick one cluster and work on it as one piece. Name each cluster by its problem, list
its issues and say which one is best to start from. An issue that fits no cluster stands alone.

Say which trees and SHAs the verdicts rest on. Then one table:

| Issue | Finding | Evidence | Proposed action | Rank |
|---|---|---|---|---|
| `owner/repo#n` title | STATUS, one line | path:line, PR or commit | action | kept rows only |

Action rows come first. Kept rows follow in rank order, by the brief's IMPACT scale, not by age. Mark
corrected and `VERIFY FAILED` rows in the Finding cell. Below the table:

- **Clusters**: as above.
- **Tracking issues**: one proposed row per context entry that obsoletes two or more issues: target repo,
  title, and the `owner/repo#n` it links. A not-planned close with no tracker records no why.
- **Texts**: the exact text of everything that will be posted, per row: each comment, each trim's
  `## Remaining scope` body and its new title when the old one no longer fits, and the title and body of each tracking issue and each new issue instead. Approval covers these
  texts, so show them in full. Where a text will link an issue that does not exist yet, write `<link to the new issue>`.
- **INCOMPLETE**: each uninvestigated issue and the reason. These are excluded from execution.

**A text for a public repo carries nothing from a private one**: no issue link, repo name, path, code or quote.
So the link between an original and its new issue goes on the private side only. When the original is the public side, its closing
comment says that the work continues elsewhere, without the link.

Keep the report in chat: it is the operator's own decision, not a document for others.

**Done when** every issue from step 1 is in the table or in INCOMPLETE, every kept issue is in a
cluster or marked standalone, and every text that will be posted is in the report.

## 10. Approve in one reply

Ask for one reply over the whole table, for example `go, except acme/api#135 keep, acme/api#138 transfer
not trim`. End the turn. An override to keep applies at once. An override that changes a row to another action goes back through step 8, with
the operator's stated reason as a context entry. Show the outcome and any new or changed text, and
get a yes for those rows before anything is posted. Ask again also when an override names a row you cannot
resolve or an action that does not exist.

If the operator declines every row ("stop", "no"), change nothing on GitHub: skip to step 11 item 5 to remove the
trees, say that nothing was changed, and end.

**Done when** every row has an approved action and approved texts, or the operator declined all of them and the trees are removed.

## 11. Execute

Write every comment and body to a file under `<run>/bodies/` with your file-writing tool and pass it with
`--body-file`. Issue text and investigator output never go through shell interpolation.

1. **Tracking issues first**, so closes can link them. Search for an existing issue first
   (`gh issue list -R <owner/repo> --state all --search '<keywords>'`), and create one only if none covers it.
   The body leads with the decision, its source and the
   `owner/repo#n` it obsoletes.
2. **Re-check before a row's first change.** Re-fetch `--json state,title,body,comments,updatedAt`.
   `updatedAt` unchanged: proceed. Changed: compare state, title, body and comments with its
   `<run>/issues/<key>.json`. Any differ: skip the row as changed since the report. None differ: the change is a
   timeline event, such as a cross-reference; proceed. For a duplicate, also re-read the `state` of the issue it
   points to, and skip the row unless that is `OPEN`.
3. **Per row**, by action. The comment is
   `gh issue comment <n> -R <owner/repo> --body-file <run>/bodies/<key>-comment.md`. It comes first, except where
   the row says otherwise:
   - close: `gh issue close <n> -R <owner/repo> --reason completed` or `--reason "not planned"`;
   - duplicate: `gh issue close <n> -R <owner/repo> --duplicate-of <url>`;
   - transfer: `gh issue transfer <n> <home> -R <owner/repo>` first. It renumbers the issue and prints the new
     URL: record it and post the comment there;
   - new issue instead: `gh issue create -R <home> --title '<title>' --body-file <run>/bodies/<key>-new.md` first (a single
     quote in the title is written `'\''`). Rows that share one new issue create it once and all use its URL. Then comment on the original with the new URL, where step 9 allows the link, and close it with `--reason "not planned"`;
   - trim: `gh issue edit <n> -R <owner/repo> --body-file <run>/bodies/<key>-body.md`, the body replaced with a
     `## Remaining scope` section. GitHub keeps the edit history. Add
     `--title '<title>'` only when the approved texts hold a new title.
4. **Continue past a failed row**: rows are independent. A failed tracking issue skips only the closes that
   would link it, and a failed transfer or new issue leaves the original without a comment and open.
5. Remove the trees from step 6: `git -C <clone> worktree remove --force <run>/trees/<repo>` for a worktree,
   `rm -rf <run>/trees/<repo>` for a shallow clone.

End with a ledger (done, failed, skipped), one line per row, each with its link.

**Done when** every approved row is in the ledger with a link and every tree from step 6 is removed.

## Limits

- Stateless. Kept issues get nothing written on them and are re-investigated next run.
- Rank and clusters are unverified model judgement. Verification covers the rows that change something.
- Fixed means merged on the default branch. Deploy state is not checked.
- Comments can trigger repository automation, such as project-board workflows.
- Helper agents are read-only by instruction, not by the operating system. The trees are throwaway copies.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
