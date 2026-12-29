# Source

Where the vendored content of `writing-style` comes from, and how to update it.

## agent-style

- Repository: https://github.com/yzhao062/agent-style
- Tag: `v0.4.2`
- Commit: `05fc6c8a77d4a8efc08ddfdc4d01534cb98ed2c8`
- Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Attribution: based on *The Elements of Agent Style* (https://github.com/yzhao062/agent-style), CC BY 4.0

Both copies are byte-for-byte:

| Upstream path | Here |
|---|---|
| `RULES.md` | `references/RULES.md` |
| `agents/anthropic-skill/SKILL.md`, from `## The 21 Rules (Compact Directives)` through the `## Escape Hatch` paragraph | `SKILL.md`, between the `BEGIN vendored` and `END vendored` comments |

Not taken: the self-verification handshake and load statement, and the `style-review` skill.

## openSTE

- Repository: https://github.com/openste/openste
- Commit: `19f01781a6162246ac56d4cab84835842609a31c`
- Path: `guidelines/gl-1_0.md` ("Limit -ing verb forms to technical terms")
- Licence: MIT

One rule is taken, reworded as a single line under "openSTE Rule" in `SKILL.md`.

## To update

1. Check out the new upstream tag. Copy `RULES.md` and the compact block again.
2. Update the tag and commit above, and the version in the two marker comments of `SKILL.md`.
3. Compare the new `RULES.md` with the old one for renamed or added rules. The number of rules also appears in the
   `description` of `SKILL.md`.
