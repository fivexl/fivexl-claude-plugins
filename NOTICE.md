# Credits and licences

This repository is licensed under [Apache-2.0](LICENSE), except the parts by other authors named below, which keep their own licences.

- The skills in `plugins/fivexl-core` are adapted from an internal team plugin that Andrey Devyatkin shared on
  10 November 2026 so the skills can be used across the company.
  They are rewritten to be generic: no organisation or project names, and they run in Claude Code and Codex.
  They match **version 1.16.0** of that plugin, at commit `a9977df` (2026-12-05). Start the next comparison from there.
- The design of the loop (issues, align, implement, review, follow-ups) is from Andrey Devyatkin's talk
  "From Autocomplete to Autonomous".
- **Matt Pocock's skills** (https://github.com/mattpocock/skills, MIT licence):
  - `plugins/fivexl-import/skills/writing-for-agents` is an unchanged copy of his [`writing-for-agents`](https://github.com/mattpocock/skills/tree/main/skills/productivity/writing-for-agents) skill; its `SOURCE.md` names the commit.
  - `plugins/fivexl-core/skills/grill-me` is adapted from his [`grill-me`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grill-me) and [`grilling`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grilling) skills: the interview methodology is his.
  - `plugins/fivexl-core/skills/handoff` is adapted from his [`handoff`](https://github.com/mattpocock/skills/tree/main/skills/productivity/handoff) skill.

  The licence of that work, which applies to those parts:

  ```
  MIT License

  Copyright (c) 2026 Matt Pocock

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.

  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  SOFTWARE.
  ```

- ***The Elements of Agent Style*** by yzhao062 (https://github.com/yzhao062/agent-style), licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): `plugins/fivexl-core/skills/writing-style` contains its `RULES.md` and its
  compact rules, both unchanged. The scope, the precedence rule and the openSTE rule around them are not part of that work.
- **openSTE** (https://github.com/openste/openste, MIT licence): one rule in `writing-style` is reworded from its guideline 1.0.

## Changes from the original team plugin

These differences are on purpose. They are listed so that the next comparison with the original shows no surprises.

**Not ported**
- `goal-run`, which needs cmux and its own control program. The relay mode of `handoff` went with it. No skill replaces it: a fresh session implements the plan after the handoff.
  Versions before 0.5.0 had a lighter skill for this, `implement-plan`.
- `daily-status`, `sentry-triage`, `sso-elevator`, `style-review`, `teach`, the `code-simplifier` agent and the Cursor hooks. Without `style-review`, `cross-review` has no style lens and
  `pr` does not audit the pull request body.
- The original's own import plugin (`codebase-design`, `domain-modeling`).
- The Cursor cross-read in every review, and the question which backend runs the lenses, in `cross-review` and `grill-me`.
- The `cursor-agent` backend of `repo-issue-triage` (`backlog-triage` in the original); its investigators are read-only subagents.
- The consolidated `--from <run-dir>` mode of `report-skill-issue` (`report-improvement` in the original).
- The `allowed-tools` lists, so Claude Code asks for each command until the user allows it.

**Different behaviour**
- `wrap-up` merges without a question only against a review record that `cross-review` wrote in the same session, and compares the pull request with the patch in that record. It asks before it
  files loose ends as issues. In a repository without CI it runs the local tests.
- `wrap-up` keeps a worktree that holds any ignored or untracked file outside known caches.
- `handoff` lists closing the old tab as its first and default choice, and closes it only after the new session has read the document.
- `cross-review`, `wrap-up` and `pr` drop findings tagged `rare`, except security ones, and `cross-review` re-reads its own fixes at most once.
- `cross-review` has a "report only" mode, writes the review record, and asks before code goes to each vendor.
- `cursor` stands in for Codex on a pinned model from outside the session's own family, never on automatic model choice.
- `grill-me` plans must contain test scenarios and a done criterion, because the session that implements the plan has not seen the interview and needs a way to prove its work.
- `explain-change` was rewritten: one vocabulary, completion checks, a size limit.
- `repo-issue-triage` groups related issues into clusters, has a path for "decline every row", and creates tracking issues after a plain search instead of through `create-issue`.
- `create-issue` treats the project board as an optional step.
- `report-skill-issue` files only into `fivexl` repositories, treats every report as public and leaves out local details, and creates its `skill-improvement` label when it is missing.
- `writing-for-agents` replaces the original's `writing-great-skills`, which its author has renamed and rewritten.
- Every FivexL skill except `report-skill-issue` ends with a short line that points to it; the `fivexl-core` skills file the report without asking.
