# fivexl-claude-plugins

FivexL's plugin marketplace for [Claude Code](https://code.claude.com) and Codex. It is the one place for the team's skills and prompts:
install once, get updates, and use the same practices everywhere.

## Quick start
Add the marketplace once, then install the plugins you need.

**Claude Code**
```
claude plugin marketplace add fivexl/fivexl-claude-plugins
claude plugin install fivexl-core@fivexl-plugins
claude plugin install fivexl-mcp@fivexl-plugins
claude plugin install fivexl-dev@fivexl-plugins
claude plugin install fivexl-import@fivexl-plugins
```
Inside Claude Code the same works as `/plugin marketplace add ...` and `/plugin install <plugin>@fivexl-plugins`.
Update later with `claude plugin marketplace update fivexl-plugins`, then `claude plugin update <plugin>@fivexl-plugins`.

**Codex**
```
codex plugin marketplace add fivexl/fivexl-claude-plugins
codex plugin add fivexl-core@fivexl-plugins
codex plugin add fivexl-dev@fivexl-plugins
codex plugin add fivexl-import@fivexl-plugins
```
Codex 0.180 loads the skills and never starts a "you run it" skill by itself; type `$` and its name instead.
The skills are written for Claude Code first. `cross-review`, `repo-issue-triage` and `wrap-up` use its helper agents and worktree tools, so they may behave
differently in Codex, and in a Codex session a second opinion from Codex comes from the same model family.
`connect-mcp-gateway` is Claude Code only, so `fivexl-mcp` is not in the Codex catalogue.

### Updating to `fivexl-core` 0.5.0
Two skills have a new name and one is gone. The old names do nothing after the update.

| Before | Now |
|---|---|
| `/backlog-triage` | `/repo-issue-triage` |
| `report-improvement` | `report-skill-issue`. Change the name in your project's `AGENTS.md` or `CLAUDE.md` too, if you added it there |
| `/implement-plan <plan file>` | choose "implement" ("handoff only" outside cmux) at the end of `/grill-me`, or ask a session to implement the plan file |

Update `fivexl-core`, `fivexl-dev` and `fivexl-mcp` together, because all three point to `report-skill-issue`. Then restart the client.

```
claude plugin marketplace update fivexl-plugins
claude plugin update fivexl-core@fivexl-plugins
claude plugin update fivexl-dev@fivexl-plugins
claude plugin update fivexl-mcp@fivexl-plugins
```
In Codex: `codex plugin marketplace upgrade fivexl-plugins`.

Coming from 0.1.0, also note:
- **`writing-great-skills` is gone.** Its replacement, `writing-for-agents`, is in the new plugin `fivexl-import`, which an update does not install for you:
  `claude plugin install fivexl-import@fivexl-plugins`.
- **`/wrap-up` merges without a question** when `cross-review` finished in the same session and everything it raised is settled. In 0.1.0 it asked before every merge.

## Available plugins
Claude loads a skill by itself when your task matches its description, or you can run it by name as `/<plugin>:<skill>`.
Skills marked "you run it" only run when you type them.

| Plugin | Skill | What it does |
|---|---|---|
| `fivexl-core` | `repo-issue-triage` (you run it) | Loop step 1. Sweeps open GitHub issues for ones already fixed, obsolete, duplicated or in the wrong repo, groups the rest into clusters of related work, ranks them, and acts after one approval of a report that shows each comment it will post |
| `fivexl-core` | `grill-me` (you run it) | Loop step 2. Interviews you one question at a time, with a recommended answer each, researches what it can itself, has another model hunt for gaps, ends with a plan file, and offers to start a fresh session that implements it |
| `fivexl-core` | `explain-change` | Explains a plan, diff or PR in plain terms (the problem, today, after, what changes for users) and checks that it matches your intent |
| `fivexl-core` | `handoff` | Writes a hand-off document so a fresh session continues without dragging a long conversation along. In [cmux](https://cmux.com) it also starts that session, and by default closes the old tab once the new session has read the document |
| `fivexl-core` | `cross-review` | Loop step 4. Reviews the change with 1 to 3 lenses chosen to fit it, plus an independent read by Codex, and applies the behaviour-preserving fixes |
| `fivexl-core` | `codex` | Asks the Codex CLI for a read-only second opinion from a model that never saw the conversation |
| `fivexl-core` | `cursor` | The same through Cursor's `cursor-agent` CLI, for a model or vendor you name. Stands in for Codex in `cross-review` and `grill-me` when Codex is missing or fails |
| `fivexl-core` | `grok` | The same through xAI's `grok` CLI, only when you ask for it <!-- grok --> |
| `fivexl-core` | `wrap-up` (you run it) | Loop step 5. Publishes and merges this session's reviewed work, updates the issues, cleans worktrees and branches, and finds the loose ends to file as issues |
| `fivexl-core` | `create-issue`, `pr` (you run them) | Create an issue with codebase analysis and duplicate checks, shown in full before it is filed; create or update a pull request with quality checks and CI iteration, and merge the checked commit after your yes |
| `fivexl-core` | `report-skill-issue` | Files a skill improvement idea as a public issue in this repository, unattended, with a duplicate check and without local details |
| `fivexl-core` | `writing-style` | Style rules for prose that people read: documents, issue and pull request text, commit messages |
| `fivexl-mcp` | `connect-mcp-gateway` | Connect Claude Code to a remote MCP server with OAuth login, such as an AgentCore Gateway with Cognito. Checks the address, asks before changing settings, explains the usual login problems |
| `fivexl-dev` | `review-terraform-module` | Read-only review of a Terraform module against FivexL conventions: layout, pre-commit, CI, README, security, registry readiness, and breaking changes since the latest release |
| `fivexl-dev` | `fivexl-git-workflow` | Branch per change, commit title format, signed commits, pre-commit, SemVer release tags |
| `fivexl-import` | `writing-for-agents` | How to write what an agent reads: skills, `AGENTS.md`, `CLAUDE.md`. By Matt Pocock, copied unchanged |

## Try it in ten minutes
Use a **throwaway repository**, never a real one: some skills merge, push and file issues.

1. Install: `claude plugin marketplace add fivexl/fivexl-claude-plugins`, then `claude plugin install fivexl-core@fivexl-plugins`.
2. Make a tiny project with a few lines of code and an `AGENTS.md` that says how to run the tests. Push it to a private test repository.
3. `/create-issue` twice (for example "add a subtract function" and "add a multiply function"), then `/repo-issue-triage` to see them ranked.
4. `/grill-me` with "plan issues 1 and 2". Answer its questions. It writes a plan file and asks how to continue: choose "implement" in cmux, "handoff only" elsewhere.
5. A fresh session builds the plan. In cmux it starts by itself; elsewhere you start it with the line or prompt that the handoff prints.
6. In that session, ask "review this change" (`cross-review` starts by itself), then `/pr` to push and open the pull request.
7. `/wrap-up`, in the same session as the review, merges it, closes the issues and cleans up. If a step wastes effort, the skill files a public report about it by itself (see "Improvement reports").

## Which skill when
| I want to... | Use |
|---|---|
| Decide which issues matter next | `/repo-issue-triage` |
| Think a change through before building | `/grill-me` (it offers to hand the plan to a fresh session) |
| Understand what a plan or change does, in plain words | ask "what does this change do?" (`explain-change`) |
| Build an agreed plan | choose "implement" ("handoff only" outside cmux) at the end of `/grill-me`, or ask a session to implement the plan file |
| Get an independent review | ask "review this change" (`cross-review`); "findings only" gives a report without edits |
| Ask another model | ask "what does Codex think?" (`codex`), or name Cursor (`cursor`) |
| Ask Grok | ask "what does Grok think?" (`grok`) <!-- grok --> |
| Stop here and continue in a fresh session | `/handoff` |
| Open the pull request | `/pr` |
| Finish: merge, close issues, clean up | `/wrap-up` |
| File an issue | `/create-issue` |
| Review a Terraform module against our conventions | ask for it (`review-terraform-module`) |
| Connect Claude Code to our MCP gateway | ask for it (`connect-mcp-gateway`) |
| Write or improve a skill | ask for it (`writing-for-agents`, in `fivexl-import`) |

## How a skill starts: "you run it" or automatic
There are two ways a skill starts, and the table above says which one each skill uses.

- **You run it:** the skill only runs when you type its name, for example `/fivexl-core:wrap-up` (inside a project that has the plugin installed you can usually shorten it to `/wrap-up`).
  Claude never starts these on its own. We use this for skills that **change things**: merging pull requests, creating issues or pull requests, cleaning up branches.
  In the files this is `disable-model-invocation: true` for Claude Code, and `policy.allow_implicit_invocation: false` in `agents/openai.yaml` for Codex.
- **Automatic:** you do not type anything. Claude loads the skill itself when your request matches the skill's description. For example, asking "what does this change do?"
  loads `explain-change`. These skills are meant to be safe to start on their own: they read and advise. Three do a little more, by design:
  - `cross-review` applies safe, behaviour-preserving fixes after it has merged its findings. Ask for "report only" to get findings alone.
    Reviewers tag how likely each finding is in your repository. A `rare` one is only listed, unless it is about security: then you are asked.
  - `handoff` starts a new session and closes the old tab, after you choose that. When the new session starts with a "you run it" skill, the question names the command, so your choice starts it.
  - `report-skill-issue` files a public issue or comment in this skills repository, without local details, and creates its `skill-improvement` label when missing.

  None of them merges, pushes or changes anything else. You can still type any name to force a skill.

The rule of thumb: if a skill could change something you did not ask for, it is "you run it".

### What typing `/wrap-up` allows
Typing it is your yes to push, merge and clean up, including deleting the remote branch of a pull request it merged. That holds only when `cross-review` finished in the same session over
the same change, and everything it raised is settled: fixed, waived by you, not a defect, or dropped as rare. Fixes for the review's own findings and a clean rebase do not need a second review. It asks you first when:

- there was no such review, for example because you started a new session after it;
- the change differs from what was reviewed in any other way;
- the repository has neither CI nor tests to run.

It stops for red CI, findings that are not settled and a deploy precondition stated in the pull request. A merge can start a deployment, so write such a precondition in the pull request body.

## The loop (`fivexl-core`)
One loop for every change. Each step is a skill, and the output of a step feeds the next. The skills are written to work for any project:
no organisation or infrastructure names, **Claude Code as the main tool and Codex as the independent second opinion**. Try them on real work; what wastes effort is reported back by itself (see "Improvement reports").

| Step | What happens | Skill |
|---|---|---|
| 1. Issues | Read the backlog, drop what is done or obsolete, group related issues | `repo-issue-triage` |
| 2. Align | Interview the operator one question at a time until the plan is clear; write the plan to a file | `grill-me`, `explain-change` |
| 2b. Hand off | Compact the conversation into a file so a fresh session continues without dragging a long context | `handoff` |
| 3. Implement | The fresh session reads the handoff and builds the plan. Choosing "implement" at the end of step 2 is the go | none |
| 4. Review | Independent reviews by lenses plus another model (Codex, or Cursor in its place) that never saw the conversation | `cross-review`, `codex`, `cursor` |
| 5. Follow-ups | Merge, close issues, clean up, and file the loose ends as new issues; the next round starts from them | `wrap-up`, `create-issue`, `pr` |
| Feedback | When a skill wastes effort, a public improvement issue is filed in this repository without asking | `report-skill-issue` |

Codex, Cursor and Grok are all optional, and no skill asks about a tool you do not have. When Codex is missing or fails, `cursor-agent` stands in if it is installed, with a model from outside the
session's own family. Otherwise a labelled in-session reviewer does. You are asked before code goes to each vendor. If you refuse to send code outside, no vendor is called.

**Where documents are kept.** In Claude Code, plans, handoffs and review records are written to `~/.agents/claude/<project>/<date>/`, so they survive a reboot. In other tools they go to the
temp directory of the operating system. Nothing deletes them for you.

### Improvement reports
When a step of a skill was unclear, missing or wasted effort, the agent files an issue in this repository without asking and gives you the link. **The issue is public.** `/wrap-up` does the same for
what it finds at the end of a session. Reports carry the label `skill-improvement`, a second report of the same problem becomes a comment, and `/repo-issue-triage` ranks them.

- **What a report may say:** what went wrong with the skill, in general words. The skill tells the agent to leave out names, paths, URLs,
  code, logs and everything else from your project, and to file nothing when the finding needs them. This is an instruction to the agent, not a technical filter.
- **To report problems outside a skill run too,** add this line to your project's `AGENTS.md` or `CLAUDE.md`: "When you see a skill waste effort, call the `report-skill-issue` skill with
  a title, what happened and `--area <skill name>`, then carry on with the task."
- **To turn reports off in a project,** add this line instead: "Never file improvement reports from this project; ask me first."

`fivexl-dev` and `fivexl-mcp` skills still ask before they file, and the skills in `fivexl-import` do not report at all.

## How it is organised
```
.claude-plugin/marketplace.json      Claude Code catalogue: name, owner, list of plugins
.agents/plugins/marketplace.json     Codex catalogue
plugins/<plugin-name>/
  .claude-plugin/plugin.json         Claude Code manifest: name, description, version
  .codex-plugin/plugin.json          Codex manifest
  skills/<skill-name>/SKILL.md       one skill: name and description in the header, instructions below
  skills/<skill-name>/agents/openai.yaml   Codex settings of a skill; required for "you run it" skills
  skills/references/                 shared helper files that several skills of the plugin read
  scripts/                           shared scripts that skills run
```
A marketplace lists plugins, and a plugin bundles skills. A reusable prompt is written as a skill too: Claude Code treats `skills/<name>/SKILL.md` as
something that can be run by name. A skill can keep helper files (briefs, scripts, templates) next to its `SKILL.md`.
Both tools read the same `skills/` folder, so a skill is written once.

## Contributing

### Add a skill
1. Create `plugins/<plugin>/skills/<skill-name>/SKILL.md`. Add a new plugin only if the skill does not belong to an existing one:
   `plugins/<new>/.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`, plus an entry in both marketplace files (the entry `name` must equal the manifest `name`).
2. Raise the `version` in the plugin's manifests (the same number in both), so installed copies update. The check below fails when a plugin's files changed and its version did not.
3. Validate: `claude plugin validate .` and `python3 scripts/check_repo.py` (`python` on Windows) (the same check runs in CI on every pull request).
4. Try it locally: `claude plugin marketplace add ./` then `claude plugin install <plugin>@fivexl-plugins`.
5. Open a pull request.

### Move an existing skill
Copy the skill's folder (the one with `SKILL.md` and any helper files) into `plugins/<plugin>/skills/`, keep its name, and validate.
Remove references to one project's organisation, infrastructure and tools; a skill here must work in any repository.

### Import a skill unchanged
A skill by another author that we do not want to change goes into `plugins/fivexl-import/skills/`. Copy the whole folder byte for byte and add a `SOURCE.md` with the repository, path,
commit and licence. Credit it in [NOTICE.md](NOTICE.md). To change such a skill, change it upstream, or adapt it into a FivexL plugin under another name.

### Writing guidelines
The style follows the `request-aws-access` skill in `terraform-aws-sso-elevator`:
- The `description` says what the skill does **and when to use it**; that is how Claude decides to load it.
- Start with the preconditions to check. Stop at the first one that fails and tell the user.
- Never guess values (addresses, account ids, names). Ask.
- For anything with side effects (changing settings, pushing, requesting access), show the exact command and get the user's yes first.
  Three exceptions: typing `/wrap-up` is the yes, within the limits described above, typing `/pr` is the yes for the push and the pull request but not for the merge, and `report-skill-issue` files public issues in this repository without asking.
- Give results as a table: what the user sees, what it means, what to do.
- One skill, one task. No secrets, tokens, customer names or account ids.

## Credits
The loop skills are adapted from a team plugin shared inside the company (see [NOTICE.md](NOTICE.md)).

## Licence
[Apache-2.0](LICENSE), except the parts by other authors, which keep their own licences (MIT and CC BY 4.0). [NOTICE.md](NOTICE.md) lists them.
