# fivexl-claude-plugins: instructions for agents and contributors

This repository is a **public plugin marketplace** for Claude Code and Codex: manifests, skills and documentation. There is no application code and no
package to build. Its job is to give the whole team the same good skills; read `README.md` for the list.

## Rules

- Skills are plain Markdown in `plugins/<plugin>/skills/<skill>/SKILL.md`. Match the style of the existing ones (see "Writing guidelines" in `README.md`).
- A skill must work in **any** repository: no customer, project or personal names, no account ids, no secrets. The same goes for commit messages, issues and pull requests here: everything is public.
- Claude Code and Codex are the supported tools: every skill runs in them. Cursor is consulted only, through the `cursor` skill. Never write a skill that assumes it runs inside Cursor.
- Grok is consulted only, through the `grok` skill. <!-- grok -->
- Every FivexL skill except `report-improvement` ends with the friction line that points to `report-improvement`. Copy it from an existing `fivexl-core` skill, where it files the report without asking.
- Keep skills short. Put rarely used detail into a reference file next to `SKILL.md` and link it.
- A skill that changes something (merges, creates issues or pull requests, builds code) sets `disable-model-invocation: true`, so it only runs when a person types it. Codex ignores
  that setting, so the skill also needs `agents/openai.yaml` with `policy.allow_implicit_invocation: false`. Two exceptions are by design: `cross-review` (applies safe fixes to local files, or only reports when asked) and `report-improvement` (files a public issue in this skills repository).
  `scripts/check_repo.py` holds the expected list.
- Credit the sources of adapted and imported skills in `NOTICE.md`.
- Never edit the files in `plugins/fivexl-import/skills/` or `writing-style/references/RULES.md`. They are copies; the `SOURCE.md` beside them says how to update them.

## Store conventions

Load `fivexl-import:writing-for-agents` before you write or edit a skill (if it is missing: `claude plugin install fivexl-import@fivexl-plugins`). These are the conventions it does not know:

- Helper files live next to `SKILL.md`. Files that several skills read, such as `worktree-safe-shell.md`, live in `skills/references/`, and shared scripts in the plugin's `scripts/`.
- A header value that contains `: ` or ` #` must be quoted or written as a block scalar (`>-`). Otherwise it is not valid YAML, even when Claude Code accepts it.
- End each step with a "Done when ..." line that the agent can check.
- One skill, one task. Examples use placeholders such as `acme/api`.
- Never guess a value (an address, an account id, a name): ask.
- Anything with side effects (pushing, merging, changing settings) shows the exact command and gets a yes first. Two exceptions: `report-improvement` files public issues in this repository without asking, and typing `/wrap-up` authorises publishing,
  merging and cleanup when `cross-review` finished in the same session over that change and every item it raised is settled (fixed, waived, not a defect, or dropped as rare). In every other case `/wrap-up` asks.
- A skill can call only an automatic skill. For a "you run it" skill, tell the operator to type it.

## Before every commit

```bash
python3 scripts/check_repo.py     # (python on Windows) manifests, names, versions, README, forbidden words
claude plugin validate .          # Claude Code's own validation
```

CI runs `scripts/check_repo.py` on every pull request. Fix errors; read warnings.

## Merging

Merge pull requests with **squash**, so the history of the main branch stays free of the work-in-progress commits.

## Versions

A branch that changes shipped plugin content bumps the version of each changed plugin **once** (SemVer, patch by default), in **both** manifests
(`.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`). Do not bump again for later commits on the same branch. The check script fails when the
two manifests disagree.

## Testing a skill

Before a skill is released, run it on a real task and write down what it did and what wasted time. One quick way: install from a local copy,

```bash
claude plugin marketplace add ./
claude plugin install <plugin>@fivexl-plugins
```

then use the skill in a real project. Skills that merge, file issues or open pull requests are tried on a throwaway repository first.
