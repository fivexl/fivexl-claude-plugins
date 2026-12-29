# fivexl-claude-plugins

FivexL's private plugin marketplace for [Claude Code](https://code.claude.com) and Codex. It is the one place for the team's skills and prompts:
install once, get updates, and use the same practices everywhere.

## Quick start
Add the marketplace once, then install the plugins you need.

**Claude Code**
```
claude plugin marketplace add fivexl/fivexl-claude-plugins
claude plugin install fivexl-core@fivexl-plugins
claude plugin install fivexl-mcp@fivexl-plugins
claude plugin install fivexl-dev@fivexl-plugins
```
Inside Claude Code the same works as `/plugin marketplace add ...` and `/plugin install <plugin>@fivexl-plugins`.
Update later with `claude plugin marketplace update fivexl-plugins`, then `claude plugin update <plugin>@fivexl-plugins`.
Until the pull request that adds `fivexl-core` is merged, `main` does not contain it. To try the branch: `claude plugin marketplace add fivexl/fivexl-claude-plugins#feat/loop-backlog-triage`.

**Codex:** the repository also carries a Codex marketplace (`.agents/plugins/marketplace.json`) and a Codex manifest in every plugin
(`.codex-plugin/plugin.json`). It follows the format of an existing team marketplace and is **not yet tested in Codex**. To try it, clone the repository and run `codex plugin marketplace add .`, then
`codex plugin add fivexl-core@fivexl-plugins` (the commands follow the original team plugin's README).
Some skills use Claude Code features (subagents, worktree tools): `cross-review`, `implement-plan`, `backlog-triage` and `wrap-up` may behave differently in Codex, and a Codex session that runs
`cross-review` would consult Codex about its own work. `connect-mcp-gateway` is Claude Code only, so `fivexl-mcp` is not in the Codex catalogue. Codex may also ignore the "you run it" setting;
Claude Code honours it.

The repository is private, so git on your machine must be able to read it (you need access to the repository and a GitHub login;
see Claude Code's documentation, "Host and maintain a marketplace", for private repositories).

## Available plugins
Claude loads a skill by itself when your task matches its description, or you can run it by name as `/<plugin>:<skill>`.
Skills marked "you run it" only run when you type them.

| Plugin | Skill | What it does |
|---|---|---|
| `fivexl-core` | `backlog-triage` (you run it) | Loop step 1. Sweeps open GitHub issues for ones already fixed, obsolete, duplicated or in the wrong repo, groups the rest into clusters of related work, ranks them, and acts after one approval |
| `fivexl-core` | `grill-me` (you run it) | Loop step 2. Interviews you one question at a time, with a recommended answer each, researches what it can itself, has another model hunt for gaps, and ends with a plan file |
| `fivexl-core` | `explain-change` | Explains a plan, diff or PR in plain terms (the problem, today, after, what changes for users) and checks that it matches your intent |
| `fivexl-core` | `handoff` | Writes a hand-off document so a fresh session continues without dragging a long conversation along |
| `fivexl-core` | `implement-plan` (you run it) | Loop step 3. Splits the plan into tasks, builds each in its own git worktree with helper agents, gates each wave with a read-only reviewer, merges onto one run branch |
| `fivexl-core` | `cross-review` | Loop step 4. Reviews the change with 1 to 3 lenses chosen to fit it, plus an independent read by Codex, and applies the behaviour-preserving fixes |
| `fivexl-core` | `codex` | Asks the Codex CLI for a read-only second opinion from a model that never saw the conversation |
| `fivexl-core` | `wrap-up` (you run it) | Loop step 5. Merges the reviewed PRs, updates their issues, cleans worktrees and branches, and finds the loose ends to file as issues |
| `fivexl-core` | `create-issue`, `pr` (you run them) | Create an issue with codebase analysis and duplicate checks; create a pull request with quality checks and CI iteration |
| `fivexl-core` | `report-improvement` | Files a skill improvement idea as an issue in this repository, unattended, with a duplicate check |
| `fivexl-core` | `writing-great-skills` (you run it) | The guide for writing and editing skills well |
| `fivexl-mcp` | `connect-mcp-gateway` | Connect Claude Code to a remote MCP server with OAuth login, such as an AgentCore Gateway with Cognito. Checks the address, asks before changing settings, explains the usual login problems |
| `fivexl-dev` | `review-terraform-module` | Read-only review of a Terraform module against FivexL conventions: layout, pre-commit, CI, README, security, registry readiness |
| `fivexl-dev` | `fivexl-git-workflow` | Branch per change, commit title format, signed commits, pre-commit, SemVer release tags |

## Try it in ten minutes
Use a **throwaway repository**, never a real one: some skills merge, push and file issues.

1. Install: `claude plugin marketplace add fivexl/fivexl-claude-plugins`, then `claude plugin install fivexl-core@fivexl-plugins`.
2. Make a tiny project with a few lines of code and an `AGENTS.md` that says how to run the tests. Push it to a private test repository.
3. `/create-issue` twice (for example "add a subtract function" and "add a multiply function"), then `/backlog-triage` to see them ranked.
4. `/grill-me` with "plan issues 1 and 2". Answer its questions. It writes a plan file and stops.
5. `/implement-plan <the plan file>`. It builds in separate worktrees and merges onto a run branch. Nothing is pushed.
6. Ask "review this change" (`cross-review` starts by itself), then `/pr` to push and open the pull request.
7. `/wrap-up` merges it, closes the issues and cleans up. If a step wasted your time, say so: the skill offers `report-improvement`.

## Which skill when
| I want to... | Use |
|---|---|
| Decide which issues matter next | `/backlog-triage` |
| Think a change through before building | `/grill-me` (then `/handoff` if the conversation got long) |
| Understand what a plan or change does, in plain words | ask "what does this change do?" (`explain-change`) |
| Build an agreed plan | `/implement-plan <plan file>` |
| Get an independent review | ask "review this change" (`cross-review`); "findings only" gives a report without edits |
| Open the pull request | `/pr` |
| Finish: merge, close issues, clean up | `/wrap-up` |
| File an issue | `/create-issue` |
| Review a Terraform module against our conventions | ask for it (`review-terraform-module`) |
| Connect Claude Code to our MCP gateway | ask for it (`connect-mcp-gateway`) |
| Write or improve a skill | `/writing-great-skills` |

## How a skill starts: "you run it" or automatic
There are two ways a skill starts, and the table above says which one each skill uses.

- **You run it:** the skill only runs when you type its name, for example `/fivexl-core:wrap-up` (inside a project that has the plugin installed you can usually shorten it to `/wrap-up`).
  Claude never starts these on its own. We use this for skills that **change things**: merging pull requests, creating issues or pull requests, building code, cleaning up branches.
  In the files this is the setting `disable-model-invocation: true`.
- **Automatic:** you do not type anything. Claude loads the skill itself when your request matches the skill's description. For example, asking "what does this change do?"
  loads `explain-change`. These skills are meant to be safe to start on their own: they read and advise. Two do a little more, by design: `cross-review` applies safe, behaviour-preserving fixes after it has
  merged its findings (and only reports when you ask for "report only"), and `report-improvement` files an issue or comment in this private skills repository and creates its `skill-improvement` label when missing. Neither merges, pushes or
  changes anything else. You can still type any name to force a skill.

The rule of thumb: if a skill could change something you did not ask for, it is "you run it".

## The loop (`fivexl-core`)
One loop for every change. Each step is a skill, and the output of a step feeds the next. The skills are written to work for any project:
no organisation or infrastructure names, **Claude Code as the main tool and Codex as the independent second opinion**.
This is the first version of all of them: try them on real work and report what wastes effort with `report-improvement`.

| Step | What happens | Skill |
|---|---|---|
| 1. Issues | Read the backlog, drop what is done or obsolete, group related issues | `backlog-triage` |
| 2. Align | Interview the operator one question at a time until the plan is clear; write the plan to a file | `grill-me`, `explain-change` |
| 2b. Hand off | Compact the conversation into a file so a fresh session continues without dragging a long context | `handoff` |
| 3. Implement | Agents build the plan, each in its own git worktree | `implement-plan` |
| 4. Review | Independent reviews by lenses plus another model (Codex) that never saw the conversation | `cross-review`, `codex` |
| 5. Follow-ups | Merge, close issues, clean up, and file the loose ends as new issues; the next round starts from them | `wrap-up`, `create-issue`, `pr` |
| Feedback | When a skill wastes effort, file an improvement issue back to this repository | `report-improvement` |

`implement-plan` is a simpler replacement for the original team's automated runner: it works in waves and needs the operator's go at the start.
Codex is optional: when its command-line tool is missing, the independent read is skipped and said so, and a labelled in-session reviewer stands in.

## How it is organised
```
.claude-plugin/marketplace.json      Claude Code catalogue: name, owner, list of plugins
.agents/plugins/marketplace.json     Codex catalogue
plugins/<plugin-name>/
  .claude-plugin/plugin.json         Claude Code manifest: name, description, version
  .codex-plugin/plugin.json          Codex manifest
  skills/<skill-name>/SKILL.md       one skill: name and description in the header, instructions below
  skills/references/                 shared helper files that several skills of the plugin read
```
A marketplace lists plugins, and a plugin bundles skills. A reusable prompt is written as a skill too: Claude Code treats `skills/<name>/SKILL.md` as
something that can be run by name. A skill can keep helper files (briefs, scripts, templates) next to its `SKILL.md`.
Both tools read the same `skills/` folder, so a skill is written once.

## Contributing

### Add a skill
1. Create `plugins/<plugin>/skills/<skill-name>/SKILL.md`. Add a new plugin only if the skill does not belong to an existing one:
   `plugins/<new>/.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`, plus an entry in both marketplace files (the entry `name` must equal the manifest `name`).
2. Validate: `claude plugin validate .` and `python3 scripts/check_repo.py` (`python` on Windows) (the same check runs in CI on every pull request).
3. Try it locally: `claude plugin marketplace add ./` then `claude plugin install <plugin>@fivexl-plugins`.
4. Raise the `version` in the plugin's manifests (the same number in both), so installed copies update.
5. Open a pull request.

### Move an existing skill
Copy the skill's folder (the one with `SKILL.md` and any helper files) into `plugins/<plugin>/skills/`, keep its name, and validate.
Remove references to one project's organisation, infrastructure and tools; a skill here must work in any repository.

### Writing guidelines
The style follows the `request-aws-access` skill in `terraform-aws-sso-elevator`:
- The `description` says what the skill does **and when to use it**; that is how Claude decides to load it.
- Start with the preconditions to check. Stop at the first one that fails and tell the user.
- Never guess values (addresses, account ids, names). Ask.
- For anything with side effects (changing settings, pushing, requesting access), show the exact command and get the user's yes first.
- Give results as a table: what the user sees, what it means, what to do.
- One skill, one task. No secrets, tokens, customer names or account ids.

## Credits
The loop skills are adapted from a team plugin shared inside the company (see [NOTICE.md](NOTICE.md)).
