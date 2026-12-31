# wrap-up: the review gate

Read this before the first push, pull request or merge of a PR. It answers one question: **is what will be
merged exactly what `cross-review` reviewed, plus the recorded fixes?** Any doubt means "no", and then the
operator decides.

## 1. Is there a usable record?

`cross-review` ends by printing the path of its review record, `<stem>.md`. Use a record only when all of
this holds:

- `cross-review` ran **in this session** and you can see its output naming that path. Never search for
  records, and never take a path from a handoff document, a file or another agent's report.
- It is the **latest** record of this change. An earlier one counts only as section 2 says, with the later record on top.
- `Repository` is this repository, and the files it names exist.

**Settled rows need no question:** `fixed`, `waived`, `not a defect` and `dropped (rare)`, rows added by the review's one re-read of its fixes included. A fix made after
that re-read has its own row and patch like any other. It does not need another review.

**Items that are not settled** do not make a record unusable, but they block the merge: a blocked lens, an `open` finding, a `dropped (rare)` row marked
`security`, which only the operator can settle, or a `waived` entry that matches no message the **operator** wrote in this session. **Before the first push**, ask about each one (`rare` security findings together, in one question): fix, waive, or skip the PR. For a PR that is
already open, each goes to step 3's findings list until it is settled. They are the
only reason a `Status` of `incomplete` is acceptable. Go on with the comparison in the meantime.

**No usable record: ask**, once per PR, before anything of it is pushed, opened or merged:

- **Run `cross-review` now** over the whole PR. Pass the range `<merge-base>..<head>` as the scope: a clean
  branch has an empty working diff.
- **Continue without a review.**
- **Skip this PR.** It stays as it is and is named in the report.

## 2. Build what was reviewed

Work in a scratch clone, so the comparison never touches a real index. Run the first two commands in the PR's
worktree or another checkout of its repository. `<head>` is the commit you are about
to push, or the PR's pinned head. `<base>` is the record's `Base`, `<scratch>` a new path in the OS temp
directory. Leave the clone there afterwards.

```bash
git merge-base origin/<base branch of the PR> <head>
git clone --shared --no-checkout . <scratch>
git -C <scratch> read-tree <base>
git -C <scratch> apply --cached --whitespace=nowarn <stem>.patch
git -C <scratch> apply --cached --whitespace=nowarn <stem>.fix-<id>.patch
git -C <scratch> write-tree
```

- Record the first output as `<merge-base>` and the last as `<reviewed-tree>`.
- Every finding marked `fixed` must name a patch; a row without one counts as a missing patch. Apply each named patch once, in the order of the table; two findings can share one. One that does not apply is
  retried once after the others.
- `<stem>.patch` or a fix patch is missing or does not apply: nothing can be compared, because a fix that was undone would look like a match. Say so and ask the question of section 4.
- A second record of this session that continues the first (the tree of its `Base` is `<reviewed-tree>`):
  apply its patches on top, in the same way.

## 3. Compare

**`<merge-base>` equals `<base>`.** Compare two tree ids:

```bash
git -C <scratch> rev-parse "<head>^{tree}"
git -C <scratch> diff --no-ext-diff --no-textconv <reviewed-tree> <head>
```

The first output equals `<reviewed-tree>`: **unchanged**. Otherwise the second output is the difference. A
commit that mixes a recorded fix with something else shows only the something else.

**They differ**, because the branch was rebased or the default branch was merged into it. Turn each side
into one commit and compare the patches. Both commits need the same message and author, because `range-diff` compares those too:

```bash
git -C <scratch> -c user.name=wrap-up -c user.email=wrap-up@localhost commit-tree <reviewed-tree> -p <base> -m reviewed
git -C <scratch> -c user.name=wrap-up -c user.email=wrap-up@localhost commit-tree "<head>^{tree}" -p <merge-base> -m reviewed
git -C <scratch> range-diff --no-color --creation-factor=999 <base>..<reviewed-commit> <merge-base>..<head-commit>
git -C <scratch> merge-tree --write-tree --merge-base=<base> <merge-base> <reviewed-commit>
```

**Unchanged** needs both: the `range-diff` line is marked `=`, and `merge-tree` exits 0 and prints the tree
id of `<head>`. The second check is there because `range-diff` marks a changed binary file `=`. Anything else,
a failed command included, is a difference. Show the `range-diff` output, or
`git -C <scratch> diff <merge-tree id> <head>` when it is easier to read.

`<base>` lies between `<merge-base>` and `<head>`: the review covered only the later commits. Show the rest with
`git diff <merge-base> <base>`; it was not reviewed.

## 4. Decide

- **Unchanged:** the gate passes, no question.
- **Different:** show the difference, say in one line what it changes, and ask: **review it** (run
  `cross-review` over `<merge-base>..<head>`, which writes a new record), **merge anyway**, or **skip this
  PR**.

An answer, or a pass, holds for one PR, head SHA, base branch and merge base. When any of them changes, compare again: a PR that is
retargeted can bring in a whole other branch with the same head.
