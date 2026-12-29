# Credits and licences

- The skills in `plugins/fivexl-core` are adapted from an internal team plugin that Andrey Devyatkin shared on
  10 November 2026 so the skills can be used across the company.
  They are rewritten to be generic: no organisation or project names, Claude Code and Codex instead of Cursor.
- The design of the loop (issues, align, implement, review, follow-ups) is from Andrey Devyatkin's talk
  "From Autocomplete to Autonomous".
- **Matt Pocock's skills** (https://github.com/mattpocock/skills, MIT licence):
  - `plugins/fivexl-core/skills/writing-great-skills` (including `GLOSSARY.md`) is based on his `writing-great-skills` skill (the upstream repository has since renamed or replaced it; the closest current skill is `writing-for-agents`).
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

## Changes from the original team plugin
The skills of `fivexl-core` were adapted from the team plugin Andrey Devyatkin shared. Besides removing organisation and project names, these changes were made on purpose. They are listed so a comparison with the original shows no surprises.

- **`wrap-up` asks before it merges.** The original says typing `/wrap-up` is the authorisation to merge the in-scope pull requests that pass the gates. This version authorises only cleanup and issue updates, and ends step 1 with a plan and a question. This is the biggest behaviour change and is open for Andrey's decision.
- **Guards of the original that are not ported:** the shell guard scripts (`cwd-in-use.sh`, `session-prs.py`, `cursor-lenses.sh`), the live-lock check for worktrees that another session may use, the reflog recovery of the pre-pull commit, and the rule that a blocked review lens stops an unattended merge. `handoff` now lists pull requests with `gh pr list` instead of reading the session transcript.
- **`implement-plan` replaces `goal-run`.** `goal-run` needs cmux and its control program; `implement-plan` is a lighter skill written for this store.
- **`cross-review`:** a "report only" mode and a consent note before code goes to another vendor were added. The style lens, the backend choice and the Cursor cross-read were removed.
- **`codex`:** a consent section was added. The `cursor` and `grok` consult skills are not part of this store.
- **`grill-me`:** plans must now contain test scenarios and a done criterion, because `implement-plan` refuses plans without them.
- **`explain-change`** was rewritten (one vocabulary, completion checks, a size limit).
- **`wrap-up` step 9** files loose ends from handoffs, and has a path for repositories without CI and for remote branches of merged pull requests.
- **`report-improvement`** files only into private `fivexl` repositories.
- **Every skill** ends with a short line that offers `report-improvement`.
- **`backlog-triage`:** the investigators no longer run through the `cursor-agent` backend and its probe (they are read-only subagents), clusters of related issues were added, there is a path for "decline every row", and tracking issues use a plain search instead of `create-issue`. Remnants of the original's multi-repository workspace layout ("trees root") are still in the text; a single repository works as described.
- **`allowed-tools` lists** of the original skills were not carried over, so Claude Code asks for each command until the user allows it.
- **`create-issue`:** the fixed project board and its "position in the backlog" question became an optional step. **`pr`:** the audit of the PR body by `style-review` is gone (that skill is not ported).
- **`report-improvement`:** the consolidated `--from <run-dir>` mode was removed; it also creates its `skill-improvement` label when missing. **`grill-me`:** the backend question and the Cursor fallback were removed.
- **`wrap-up` asks before it files** session friction and loose ends, where the original filed friction without asking. **`handoff`** keeps the original's relay mode, but no skill in this store uses it.
- **Not ported:** `daily-status`, `sentry-triage`, `sso-elevator`, `style-review`, `teach`, `writing-style`, the `code-simplifier` agent and the Cursor hooks.
