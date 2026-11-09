# fivexl-claude-plugins

FivexL's private plugin marketplace for [Claude Code](https://code.claude.com). It is the one place for the team's skills and prompts:
install once, get updates, and use the same practices everywhere.

## Quick start
Add the marketplace once, then install the plugins you need:
```
claude plugin marketplace add fivexl/fivexl-claude-plugins
claude plugin install fivexl-mcp@fivexl-plugins
claude plugin install fivexl-dev@fivexl-plugins
```
Inside Claude Code the same works as `/plugin marketplace add ...` and `/plugin install <plugin>@fivexl-plugins`.
Update later with `claude plugin marketplace update fivexl-plugins`.

The repository is private, so git on your machine must be able to read it (you need access to the repository and a GitHub login;
see Claude Code's documentation, "Host and maintain a marketplace", for private repositories).

## Available plugins
Claude loads a skill by itself when your task matches its description, or you can run it by name as `/<plugin>:<skill>`.

| Plugin | Skill | What it does |
|---|---|---|
| `fivexl-mcp` | `connect-mcp-gateway` | Connect Claude Code (or Cursor) to a remote MCP server with OAuth login, such as an AgentCore Gateway with Cognito. Checks the address, asks before changing settings, explains the usual login problems |
| `fivexl-dev` | `review-terraform-module` | Read-only review of a Terraform module against FivexL conventions: layout, pre-commit, CI, README, security, registry readiness |
| `fivexl-dev` | `fivexl-git-workflow` | Branch per change, commit title format, signed commits, pre-commit, SemVer release tags |

These are the first skills. More will be added, including FivexL's existing ones.
The checklists in the two `fivexl-dev` skills come from FivexL's public Terraform repositories and the `AGENTS.md` of `terraform-aws-sso-elevator`;
points marked "(check)" are not confirmed by the team yet.

## How it is organised
```
.claude-plugin/marketplace.json      the catalogue: name, owner, list of plugins
plugins/<plugin-name>/
  .claude-plugin/plugin.json         name, description, version
  skills/<skill-name>/SKILL.md       one skill: name and description in the header, instructions below
```
A marketplace lists plugins, and a plugin bundles skills. A reusable prompt is written as a skill too: Claude Code treats `skills/<name>/SKILL.md` as
something that can be run by name. A skill can keep helper files (scripts, templates) next to its `SKILL.md`.

## Contributing

### Add a skill
1. Create `plugins/<plugin>/skills/<skill-name>/SKILL.md`. Add a new plugin only if the skill does not belong to an existing one:
   `plugins/<new>/.claude-plugin/plugin.json` plus an entry in `.claude-plugin/marketplace.json` (the entry `name` must equal the manifest `name`).
2. Validate: `claude plugin validate .`
3. Try it locally: `claude plugin marketplace add ./` then `claude plugin install <plugin>@fivexl-plugins`.
4. Raise the `version` in the plugin's `plugin.json`, so installed copies update.
5. Open a pull request.

### Move an existing skill
Copy the skill's folder (the one with `SKILL.md` and any helper files) into `plugins/<plugin>/skills/`, keep its name, and validate.

### Writing guidelines
The style follows the `request-aws-access` skill in `terraform-aws-sso-elevator`:
- The `description` says what the skill does **and when to use it**; that is how Claude decides to load it.
- Start with the preconditions to check. Stop at the first one that fails and tell the user.
- Never guess values (addresses, account ids, names). Ask.
- For anything with side effects (changing settings, pushing, requesting access), show the exact command and get the user's yes first.
- Give results as a table: what the user sees, what it means, what to do.
- One skill, one task. No secrets, tokens, customer names or account ids.
