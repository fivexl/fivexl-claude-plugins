---
name: backlog-triage
description: >-
  Backlog triage: sweep a batch of open GitHub issues for ones already fixed, made obsolete,
  duplicated, or filed in the wrong repo, group the rest into clusters of related work, rank them,
  and act on them after one approval.
argument-hint: "optional scope: \"last month\", \"include repo-b\", \"all open\" (default: current repo, created in the last 14 days)"
disable-model-invocation: true
---

# Backlog triage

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

The window's start date is the earliest `created` in the batch. Steps 3 and 6 use it, so a wider
scope widens the PR sweep with it.

**Done when** every repo in scope has its command and an issue count below its limit.

## 2. Ask for strategic context, then wait

Ask the operator for direction changes that may not be in any issue or PR yet, with examples:
"we are phasing out the legacy deploy script", "service X becomes a library". End the turn.

**Done when** the operator has answered. "None" is an answer.

## 3. Sweep, aimed at the answers

Read what merged since the window's start date in the current repo and in each repo the issues or the
answers name, looking for the operator's stated decisions and for fixes to the batch:

```bash
gh pr list -R <owner/repo> --state merged --search 'merged:>=<YYYY-MM-DD>' --limit 200 --json number,title,mergedAt,url
```

Write a short confirmed-context list: one entry per decision or change, each naming its source:
`owner/repo#pr`, `owner/repo@SHA`, or "operator, not yet in code" for a plan nothing records. One agreed
list keeps a wrong fact to one correction at the gate instead of one per investigator.

**Done when** every operator answer maps to an entry, and every entry names its source.

## 4. Plan gate

Investigators run as helper agents (subagents) inside this session, in waves of at most 5. Show the
operator, then end the turn:

- the resolved commands from step 1 and the issue count;
- the confirmed-context list;
- the repos the investigators will read, and which issues need more than one repo's tree: the ones whose text,
  likely fix or context entry points at another repo in scope.

**Done when** the operator says go. Corrections to the context list are applied and re-shown first.

## 5. Build clean trees

Investigators read the working tree, so a stale or dirty checkout gives wrong verdicts. Each repo gets
a detached tree at its default branch under `<run>/trees/<repo>`, which leaves the operator's own
checkouts untouched. Read the default branch name from the first command and type it into the rest:

```bash
gh repo view <owner/repo> --json defaultBranchRef
```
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

**Done when** every repo on the gate's list has a tree and a recorded SHA.

## 6. Fetch every issue

```bash
gh issue view <n> -R <owner/repo> --json title,body,comments,state,updatedAt,url
```

The guard: the output is JSON with a non-empty `title`. Use `--json`. Piped, `gh issue view --comments`
prints only the comments, and nothing at all for an issue without any, with exit code 0. A fetch that
fails the guard is re-fetched once, then goes to INCOMPLETE and is never dispatched. A passing fetch is
copied verbatim into the issue's prompt file in step 7, which is also the record step 11 compares
against.

Investigators must not touch GitHub. Fetch what they need once and write it to `<run>/lookups.md`:
step 3's merged-PR lists, and for every repo in scope
`gh issue list -R <owner/repo> --state all --limit 500 --json number,title,state,url` (raise the limit as in step 1).

**Done when** every issue has a fetch that passed the guard, or sits in INCOMPLETE, and
`<run>/lookups.md` covers every repo in scope.

## 7. Investigate in parallel

Fill the brief in [`investigator-brief.md`](investigator-brief.md) for each issue. Read it now: its field
list is what this step parses. Write the filled brief followed by the issue's step-6 JSON, verbatim, to
`<run>/brief/<key>.md`, where `<key>` is `<owner>-<repo>-<n>`.

Start one subagent per issue, read-only, in waves of at most 5. Tell each one to read its brief file and
`<run>/lookups.md`, to open files only inside the trees its brief lists, and to answer with the eight field lines and
nothing else. A run fails when it returns no eight field lines, prose instead of fields, or says the
issue text is missing. A failed run gets one retry with the same brief; a second failure goes to
INCOMPLETE with the reason.

**Done when** every dispatched issue has eight parsed fields, or sits in INCOMPLETE.

## 8. Verify every close and transfer

Keeps go through as returned. Every other row is checked by this session, not by the investigator:

| Claim | Check | Passes when |
|---|---|---|
| PR cited | `gh pr view <n> -R <owner/repo> --json state,mergedAt,baseRefName` | `MERGED`, base is the default branch |
| Commit cited | `gh api repos/<owner/repo>/compare/<sha>...<tree SHA>`, reading `status` from the JSON | `ahead` or `identical` |
| `<repo>/<path>:<line> "quote"` | read `<run>/trees/<repo>/<path>` at `<line>` with your file-reading tool | the line contains the quote |
| Close completed / not planned | STATUS | `fixed` or `obsolete`; `partially fixed` is a trim |
| Obsolete | MADE OBSOLETE BY | names an entry on the confirmed-context list |
| Duplicate | `gh issue view <n> -R <owner/repo> --json state,title,body` | `OPEN`, and it covers the same problem |
| Transfer | `gh issue list -R <home> --state all --search '<keywords>'` | no open issue there covers it |

Investigator fields come from a model that read untrusted issue text. Before one enters a command,
check its shape (PR number digits only, SHA hex only, `owner/repo` and path free of whitespace and shell
metacharacters) and double-quote it. A field that fails is a `VERIFY FAILED` row.

A shallow tree has no history, which is why the commit check goes through the API. When a check itself shows the right
answer (the transfer search finds an open duplicate), correct the row and say so. Any other failure makes
the row a keep, marked `VERIFY FAILED: <check>`.

**Done when** every non-keep row has passed every check that applies to it, or has been corrected or
downgraded.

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
- **Trims**: for each trim row, the exact `## Remaining scope` text that will replace the body. Approval
  covers that text, so show it, do not summarise it.
- **INCOMPLETE**: each uninvestigated issue and the reason. These are excluded from execution.

Keep the report in chat: it is the operator's own decision, not a document for others.

**Done when** every issue from step 1 is in the table or in INCOMPLETE, and every kept issue is in a
cluster or marked standalone.

## 10. Approve in one reply

Ask for one reply over the whole table, for example `go, except acme/api#135 keep, acme/api#138 transfer
not trim`. End the turn. Apply the overrides to the table. Ask again only when an override names a row
you cannot resolve or an action that does not exist.

If the operator declines every row ("stop", "no"), change nothing on GitHub: skip to step 11 item 5 to remove the
trees, say that nothing was changed, and end.

**Done when** every row has an approved action, or the operator declined all of them and the trees are removed.

## 11. Execute

Write every comment and body to a file under `<run>/bodies/` with your file-writing tool and pass it with
`--body-file`. Issue text and investigator output never go through shell interpolation.

1. **Tracking issues first**, so closes can link them. Search for an existing issue first
   (`gh issue list -R <owner/repo> --state all --search '<keywords>'`), and create one only if none covers it.
   The approval stands in for any questions. The body leads with the decision, its source and the
   `owner/repo#n` it obsoletes.
2. **Re-check before a row's first change.** Re-fetch `--json state,title,body,comments,updatedAt`.
   `updatedAt` unchanged: proceed. Changed: compare state, title, body and comments with the step-6 JSON in
   its prompt file. Any differ: skip the row as changed since the report. None differ: the change is a
   timeline event, such as a cross-reference; proceed.
3. **Per row**, by action. Every row starts with its comment:
   `gh issue comment <n> -R <owner/repo> --body-file <run>/bodies/<key>-comment.md`, then:
   - close: `gh issue close <n> -R <owner/repo> --reason completed` or `--reason "not planned"`;
   - duplicate: `gh issue close <n> -R <owner/repo> --duplicate-of <url>`;
   - transfer: `gh issue transfer <n> <home> -R <owner/repo>`. A transfer renumbers the issue; record the new
     URL it prints;
   - trim: `gh issue edit <n> -R <owner/repo> --body-file <run>/bodies/<key>-body.md`, the body replaced with a
     `## Remaining scope` section. GitHub keeps the edit history. Change the title only if it no longer
     describes the remaining scope.
4. **Continue past a failed row**: rows are independent. A failed tracking issue skips only the closes that
   would link it.
5. Remove the trees from step 5: `git -C <clone> worktree remove --force <run>/trees/<repo>` for a worktree,
   `rm -rf <run>/trees/<repo>` for a shallow clone.

End with a ledger (done, failed, skipped), one line per row, each with its link.

**Done when** every approved row is in the ledger with a link and every tree from step 5 is removed.

## Limits

- Stateless. Kept issues get nothing written on them and are re-investigated next run.
- Rank and clusters are unverified model judgement. Verification covers closes and transfers only.
- Fixed means merged on the default branch. Deploy state is not checked.
- Comments can trigger repository automation, such as project-board workflows.
- `gh issue transfer` needs write access on both repos.
- Helper agents are read-only by instruction, not by the operating system. The trees are throwaway copies.

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-improvement` skill without asking, then say so in one line with the issue's URL.
