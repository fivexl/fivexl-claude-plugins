# fivexl-claude-plugins

A private plugin marketplace for Claude Code. It holds FivexL's skills and prompts so the whole team installs and updates them from one place.

> Work in progress (first version, 9 November 2026). Layout follows Claude Code's plugin marketplace documentation.

## Use it (team members)
Add the marketplace once, then install what you need:
```
claude plugin marketplace add <owner>/fivexl-claude-plugins
claude plugin install fivexl-mcp@fivexl-plugins
claude plugin install fivexl-dev@fivexl-plugins
```
Inside Claude Code the same works as `/plugin marketplace add ...` and `/plugin install <plugin>@fivexl-plugins`.
A skill runs by name with the plugin as prefix, for example `/fivexl-mcp:connect-mcp-gateway`, and Claude also uses it by itself when the task matches its description.
The repository is private, so git on your machine must be able to read it (you must have access to the repository and be logged in to GitHub; see Claude Code's documentation "Host and maintain a marketplace" for private repositories).
Update with `claude plugin marketplace update fivexl-plugins`.

## What is in it
| Plugin | Skill | What it does |
|---|---|---|
| `fivexl-mcp` | `connect-mcp-gateway` | Connect Claude Code (or Cursor) to a remote MCP server with OAuth login, such as an AgentCore Gateway with Cognito. Checks first, asks before changing settings, explains the usual login problems |
| `fivexl-dev` | `review-terraform-module` | Read-only review of a Terraform module against FivexL conventions (layout, pre-commit, CI, README, security, registry readiness) |
| `fivexl-dev` | `fivexl-git-workflow` | Branch per change, commit title format, signed commits, pre-commit, SemVer release tags |

These three skills work and can be installed and used today. They are first versions: more skills, including FivexL's existing ones, will be added.
The checklists in the two `fivexl-dev` skills come from FivexL's public Terraform repositories and the `AGENTS.md` of `terraform-aws-sso-elevator`. Treat points marked "(check)" as unconfirmed until the team agrees.

## Skills and prompts
Claude Code treats a reusable prompt as a skill: put it in `skills/<name>/SKILL.md` and it can be run by name (`/<plugin>:<name>`).
The older `commands/` folder still works but new prompts should be skills. A skill can also carry helper files next to `SKILL.md`.

## Layout
```
.claude-plugin/marketplace.json      the catalogue: name, owner, list of plugins
plugins/<plugin-name>/
  .claude-plugin/plugin.json         name, description, version
  skills/<skill-name>/SKILL.md       one skill: name and description in the header, instructions below
```

## Writing a skill (guidelines for authors)
This section is for people who write skills; it is not a skill itself. The style follows FivexL's own `request-aws-access` skill in `terraform-aws-sso-elevator`, which is not part of this store yet:
- The `description` says what it does **and when to use it**; that is how Claude decides to load it.
- Start with the preconditions to check; stop at the first one that fails and tell the user.
- Never guess values (addresses, account ids, names). Ask.
- For anything with side effects (changing settings, pushing, requesting access) show the exact command and get the user's yes first.
- Give results as a table: what the user sees, what it means, what to do.
- One skill, one task. No secrets, tokens, customer names or account ids.

## Add or move a skill
1. Create `plugins/<plugin>/skills/<skill-name>/SKILL.md`. Make a new plugin only if it does not belong to an existing one
   (`plugins/<new>/.claude-plugin/plugin.json` plus an entry in `.claude-plugin/marketplace.json`; the entry `name` must equal the manifest `name`).
2. To move an existing skill, copy its folder (the one with `SKILL.md` and any helper files) and keep its name.
3. Check: `claude plugin validate .`
4. Try locally: `claude plugin marketplace add ./` then `claude plugin install <plugin>@fivexl-plugins`.
5. Raise the `version` in `plugin.json` when you change a plugin, so installed copies update.
