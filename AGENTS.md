# fivexl-claude-plugins: instructions for agents and contributors

This repository is a **private plugin marketplace** for Claude Code and Codex: manifests, skills and documentation. There is no application code and no
package to build. Its job is to give the whole team the same good skills; read `README.md` for the list.

## Rules

- Skills are plain Markdown in `plugins/<plugin>/skills/<skill>/SKILL.md`. Match the style of the existing ones (see "Writing guidelines" in `README.md`).
- A skill must work in **any** repository: no customer, project or personal names, no account ids, no secrets.
- Claude Code and Codex are the supported tools. Do not add Cursor-specific instructions.
- Every skill except `report-improvement` ends with the friction line that points to `report-improvement`. Copy it from an existing skill.
- Keep skills short. Put rarely used detail into a reference file next to `SKILL.md` and link it.
- A skill that changes something (merges, creates issues or pull requests, builds code) sets `disable-model-invocation: true`, so it only runs when a person types it.
  Two exceptions are by design: `cross-review` (applies safe fixes to local files, or only reports when asked) and `report-improvement` (files an issue in this skills repository).
  `scripts/check_repo.py` holds the expected list.
- Credit the sources of adapted skills in `NOTICE.md`.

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
