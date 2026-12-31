---
name: writing-style
description: >-
  Prose style rules: agent-style's 21 rules plus one openSTE rule. Use when writing or editing a prose
  file (.md, .rst, .txt), a PR body, an issue body, or a commit message. Agent instruction files
  (SKILL.md, AGENTS.md, CLAUDE.md, agent definitions, prompts) follow fivexl-import:writing-for-agents
  instead.
---

# Writing style

Rules for prose a person reads. Apply them as you write.

## Scope

In scope: `.md`, `.rst` and `.txt` files, PR bodies, issue bodies, commit messages, and any output another
skill points here.

Out of scope: agent instruction files, because rewording an instruction changes what the agent does. They are

- `SKILL.md`, `AGENTS.md` and `CLAUDE.md`;
- agent definitions, prompt files and brief files;
- anything inside the `scripts/` directory of a skill, agent or plugin.

For those, load the `fivexl-import:writing-for-agents` skill. If it is not available, say so and give the user
the command that installs it: `claude plugin install fivexl-import@fivexl-plugins`, or in Codex
`codex plugin add fivexl-import@fivexl-plugins`.

Leave vendored files as they are. In this skill that is `references/RULES.md`, whose BAD examples must stay
intact.

**Precedence:** the explicit format of a calling skill, or the documented style of the repository, wins where it
conflicts with a rule here. `pr` and `create-issue`, for example, keep their section layouts.

<!-- BEGIN vendored agent-style v0.4.2 compact rules (agents/anthropic-skill/SKILL.md); change only by re-vendoring, see SOURCE.md -->
## The 21 Rules (Compact Directives)

Canonical rules (from Strunk & White 1959, Orwell 1946, Pinker 2014, Gopen & Swan 1990):

- **RULE-01 Curse of knowledge**: Name your intended reader; do not assume they share your tacit knowledge.
- **RULE-02 Passive voice**: Prefer active voice when the agent is known and worth naming.
- **RULE-03 Concrete language**: Prefer concrete, specific terms over abstract category words like "factors" or "aspects".
- **RULE-04 Needless words**: Cut filler phrases like "in order to", "due to the fact that", "may potentially".
- **RULE-05 Dying metaphors**: Delete clichés like "pushes the boundaries", "paradigm shift", or "state of the art".
- **RULE-06 Plain English**: Prefer "use" over "leverage", "method" over "methodology", "feature" over "functionality".
- **RULE-07 Positive form**: Prefer "trivial" to "not important", "forgot" to "did not remember"; do not stage "X, not Y" antithesis ("not just X, but Y") for emphasis.
- **RULE-08 Claim calibration**: Calibrate verbs to evidence; do not write "proves" when the evidence is "suggests".
- **RULE-09 Parallel structure**: Express coordinate ideas in the same grammatical form.
- **RULE-10 Related words together**: Keep subject close to verb and modifier close to modified; split long parentheticals.
- **RULE-11 Stress position**: Place new or important information at the end of the sentence.
- **RULE-12 Long sentences**: Split sentences over 30 words; vary length across a paragraph.

Field-observed rules (maintainer observation of LLM output, 2022-2026):

- **RULE-A Bullet overuse**: Keep prose in paragraphs when ideas connect; bullets only for genuine lists; avoid forced 3-item triads.
- **RULE-B Dash overuse**: Do not use em or en dashes as casual sentence punctuation; prefer commas, semicolons, colons, parentheses.
- **RULE-C Same-starts**: Do not open two or more consecutive sentences with the same word.
- **RULE-D Transitions**: Do not open sentences with "Additionally", "Furthermore", "Moreover", "In addition".
- **RULE-E Summary closers**: Do not end every paragraph with a sentence that restates its point.
- **RULE-F Term consistency**: Once you define a term or abbreviation, keep using it; do not alternate synonyms.
- **RULE-G Title case**: Use title case for section and subsection headings; articles and short prepositions stay lowercase.
- **RULE-H Citation discipline (critical)**: Support factual claims with verifiable citation or concrete evidence; never fabricate citations.
- **RULE-I Contractions**: Prefer "it is" / "does not" / "cannot" over "it's" / "doesn't" / "can't" in formal technical prose.

## Escape Hatch

*"Break any of these rules sooner than say anything outright barbarous."* — George Orwell, "Politics and the English Language" (1946), Rule 6. Rules are guides to clarity, not ends in themselves.
<!-- END vendored agent-style v0.4.2 compact rules -->

## openSTE Rule

- **STE-1.0 -ing forms**: Do not use -ing verb forms to describe actions in instructions; -ing is fine in headings and technical nouns. Write "When you do this procedure", not "When you are doing this procedure".

From [openSTE](https://github.com/openste/openste) guideline 1.0 (MIT).

## Current State

A README, runbook or design document describes how things are now. When something changes, rewrite the passage in place and delete what no longer holds;
add no dated "Update" paragraph. Git keeps the history. Changelogs and decision records are exempt, because history is their content.

## Full rule bodies

Each rule's directive, exceptions and BAD/GOOD pairs are in [`references/RULES.md`](references/RULES.md). Read
the rule's entry before you apply or waive it in a borderline case, such as a list that may be genuine or a
transition that may be justified.

Based on *The Elements of Agent Style* (https://github.com/yzhao062/agent-style), CC BY 4.0. Versions and the
update steps are in [`SOURCE.md`](SOURCE.md).

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, file it with the `report-skill-issue` skill without asking, then say so in one line with the issue's URL.
