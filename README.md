# fivexl-claude-plugins

A private plugin marketplace for Claude Code. It holds FivexL's skills and prompts so the whole team installs and updates them from one place.

> Work in progress (first version, 5 November 2026). Layout follows Claude Code's plugin marketplace documentation.

## Use it (team members)
Add the marketplace once, then install what you need:
```
claude plugin marketplace add <owner>/fivexl-claude-plugins
claude plugin install fivexl-mcp@fivexl-plugins
```
Inside Claude Code the same works as `/plugin marketplace add ...` and `/plugin install fivexl-mcp@fivexl-plugins`.
Skills are then available with the plugin name as prefix, for example `/fivexl-mcp:connect-mcp-gateway`.
The repository is private, so git must be able to read it (your normal GitHub login for the organisation is enough).
Update with `claude plugin marketplace update fivexl-plugins`.

## What is in it
| Plugin | Skills | Purpose |
|---|---|---|
| `fivexl-mcp` | `connect-mcp-gateway`, `review-terraform-module` | Connect Claude Code to a remote MCP server (AgentCore Gateway with Cognito login); review a Terraform module against FivexL's conventions |

## Layout
```
.claude-plugin/marketplace.json      the catalogue: name, owner, list of plugins
plugins/<plugin-name>/
  .claude-plugin/plugin.json         name, description, version
  skills/<skill-name>/SKILL.md       one skill: a name and description in the header, instructions below
```

## Add a skill
1. Create `plugins/<plugin>/skills/<skill-name>/SKILL.md` with a header (`name`, `description`) and the instructions.
   The description decides when Claude uses the skill, so say what it does and when to use it.
2. Add a new plugin only if the skill does not belong to an existing one: create `plugins/<new-plugin>/.claude-plugin/plugin.json`
   and add an entry to `.claude-plugin/marketplace.json` (`name` and `source`; the plugin name must match its `plugin.json`).
3. Check it: `claude plugin validate .`
4. Try it locally before pushing: `claude plugin marketplace add ./` then `claude plugin install <plugin>@fivexl-plugins`.
5. Raise the `version` in `plugin.json` when you change a plugin, so installed copies update.

## Move existing skills here
Copy each existing skill folder (the one with `SKILL.md`) into `plugins/<plugin>/skills/`, keep its name, and validate.
Skills that need helper files (scripts, templates) keep them next to `SKILL.md`.

## Rules
- Never put secrets, tokens, customer names or account IDs in skills or prompts.
- Keep a skill small and about one task.
