# Review comments on a pull request

How `pr` and `wrap-up` read what reviewers and review bots wrote on a pull request, and which of it is still live.
The REST list of pull request comments does not say which threads are resolved, so the threads come from GraphQL.

## Read both sources

Inline threads, with the owner, name and number typed as literals. GraphQL variables contain `$`, which the [worktree guard](worktree-safe-shell.md) can refuse:

```bash
gh api graphql -f query='query { repository(owner: "<owner>", name: "<repo>") { pullRequest(number: <number>) { reviewThreads(first: 100) { pageInfo { hasNextPage endCursor } nodes { isResolved isOutdated path line comments(first: 50) { pageInfo { hasNextPage } nodes { author { login __typename } body url } } } } } } }'
```

Conversation comments and review summaries, which belong to no thread:

```bash
gh pr view <number> --repo <owner>/<repo> --json comments,reviews
```

- **More pages:** while the threads' `hasNextPage` is `true`, run the query again with `reviewThreads(first: 100, after: "<endCursor>")`. For a thread whose own comments have more pages, read the rest at its `url`.
- **A failed query, an `errors` field or an unread page is not a clean result.** Say what was not read; never report "no findings" from it.
- `line` is `null` when the commented line is no longer in the diff. Find the code by `path` and the comment's text.
- `__typename` is `Bot` for most review bots. Some post from an ordinary account, so judge by the author, not by this field alone.

## Which findings are live

Go through every finding, in the threads and in the conversation comments and summaries:

1. **Resolved thread:** skip it.
2. **Outdated but unresolved thread:** not fixed until the code at the pull request's head shows it; until then points 4 and 5 apply. `isOutdated` only says that the lines moved.
3. **Fixed already:** the code at the head shows it. Name the commit that answers it.
4. **Churn:** a finding unrelated to anything the pull request changes or affects, or one that repeats a finding already waived, already fixed as point 3 shows, or, from a review bot, already recorded as `not a defect`. Name it in the report, with the recorded reason; do not chase it.
   A row that says "fixed earlier" counts as fixed, so point 3 applies to it.
   A security finding that was only judged `not a defect` is not churn: the operator is asked.
   A first-time finding on a file the pull request changes is **live**, also when the last push did not touch that file. So is one about a file that the pull request breaks without changing it.
5. **Everything else is live, unless it is `rare`.** Give each untagged review bot finding a tag from [finding-likelihood.md](finding-likelihood.md). When its trigger is a claim you cannot check here, tag it as if the claim were true and say in the question that it is unconfirmed.
   A `rare` one is named in the report with its `file:line`, neither fixed nor asked about,
   except a `rare` security finding, which goes to the operator as that file says. A person's comment gets no tag: it is always live.

**Done when** every page of both sources is read, and every finding is skipped, answered, churn, dropped as rare, or on the list of live findings.
