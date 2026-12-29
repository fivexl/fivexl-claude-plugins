"""Checks of the plugin store that need nothing but Python. Run from the repository root:  python scripts/check_repo.py

Errors (exit code 1): invalid JSON, a skill header that is not valid YAML, a skill without a name or description, a name that differs from its folder,
a "you run it" skill that Codex may start by itself, the Claude Code and Codex manifests disagreeing on the version, a marketplace entry that points
nowhere, a skill missing from the README table, a FivexL skill without the friction line, an imported skill without a SOURCE.md, or text that must not
appear in this repository.
Warnings (exit code 0): very long skills, instructions for running skills inside Cursor, and `/name` references to skills that do not exist.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors, warnings = [], []

# Words that must not appear anywhere in the repository (project-, person- or customer-specific names).
# Written in pieces so this file does not spell out the names it forbids.
FORBIDDEN = ["si" + "rob", "get" + "boris", "cursor" + "-setup", "bhav" + "ika"]
# Plugins that are deliberately not in the Codex catalogue (they only work in Claude Code).
CODEX_EXEMPT = {"fivexl-mcp"}
# Documents that may talk about these on purpose.
FORBIDDEN_EXEMPT = {"scripts/check_repo.py"}
LONG_SKILL_LINES = 450
# Skills that change things and must only run when a person types them (disable-model-invocation: true). All others are automatic.
USER_RUN = {"backlog-triage", "create-issue", "grill-me", "implement-plan", "pr", "wrap-up"}
# Holds skills by other authors, copied unchanged: they follow their author's conventions, not this store's.
IMPORT_PLUGIN = "fivexl-import"
# Vendored files inside our own plugins.
VENDORED = {"plugins/fivexl-core/skills/writing-style/references/RULES.md"}
# Cursor may be consulted (`cursor-agent`), but no skill may assume that it runs inside Cursor.
RUNS_IN_CURSOR = re.compile(r"\.cursor(?:rules\b|-plugin\b|/)|required_permissions|\bCursor(?:'s)? (?:sandbox|rules?|plugins?|hooks?|IDE|editor)\b")
KNOWN_COMMANDS = {"tmp", "goal", "mcp", "plugin", "help", "clear", "loop", "model", "compact", "init", "review"}


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors.append(f"{path.relative_to(ROOT)}: cannot read as JSON ({exc})")
        return None


class HeaderError(ValueError):
    """The text is outside the strict YAML subset that skill headers may use."""


def yaml_scalar(value):
    """Return a one-line YAML scalar as text, or raise HeaderError where a YAML parser would fail or cut the value short."""
    if value.startswith('"'):
        m = re.fullmatch(r'"((?:[^"\\]|\\(?:[0abtnvfre "/\\N_LP]|x[0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}))*)"(?:\s+#.*)?', value)
        if not m:
            raise HeaderError("a double-quoted value is not closed or has an unknown escape")
        return m.group(1).replace('\\"', '"')
    if value.startswith("'"):
        m = re.fullmatch(r"'((?:[^']|'')*)'(?:\s+#.*)?", value)
        if not m:
            raise HeaderError("a single-quoted value is not closed")
        return m.group(1).replace("''", "'")
    if value.startswith(("[", "{")):
        raise HeaderError("inline lists and maps are not supported here; quote the value or use a block")
    if value[:1] in set("&*!|>%@`,]}#") or re.match(r"[-?:](\s|$)", value):
        raise HeaderError(f"an unquoted value cannot start with '{value[0]}'")
    if re.search(r":(\s|$)", value):
        raise HeaderError("an unquoted value contains ': ', which YAML reads as a new key; use a block scalar (>-)")
    if re.search(r"\s#", value):
        raise HeaderError("an unquoted value contains ' #', which YAML reads as a comment; use a block scalar (>-)")
    return {"true": True, "false": False}.get(value, value)


def parse_yaml(lines):
    """Parse the YAML that skill headers and openai.yaml use: maps, lists of scalars, quoted, plain and block scalars."""
    data, i = {}, 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$", line)
        if not m:
            raise HeaderError(f"cannot read the line '{line.strip()[:60]}'")
        key, value = m.group(1), (m.group(2) or "").strip()
        if key in data:
            raise HeaderError(f"'{key}' appears twice")
        if value.startswith("#"):
            value = ""
        block = []
        while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
            block.append(lines[i])
            i += 1
        filled = [b for b in block if b.strip()]
        if any("\t" in b[: len(b) - len(b.lstrip())] for b in filled):
            raise HeaderError(f"'{key}' is indented with a tab")
        indent = len(filled[0]) - len(filled[0].lstrip()) if filled else 0
        try:
            if re.fullmatch(r"[>|][+-]?(?:\s+#.*)?", value):
                if any(len(b) - len(b.lstrip()) < indent for b in filled):
                    raise HeaderError("a line of the block is indented less than its first line")
                data[key] = " ".join(b.strip() for b in filled)
            elif not value and not filled:
                data[key] = ""
            elif value:
                data[key] = yaml_scalar(" ".join([value] + [b.strip() for b in filled]))
            elif all(b[indent:].startswith("- ") for b in filled):
                data[key] = [yaml_scalar(b[indent + 2 :].strip()) for b in filled]
            else:
                if any(len(b) - len(b.lstrip()) < indent for b in filled):
                    raise HeaderError("the indentation is uneven")
                data[key] = parse_yaml([b[indent:] for b in block])
        except HeaderError as exc:
            raise HeaderError(f"{key}: {exc}") from None
    return data


def frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    return parse_yaml(match.group(1).split("\n")) if match else None


def is_vendored(rel):
    in_import = rel.startswith(f"plugins/{IMPORT_PLUGIN}/skills/") and not rel.endswith("/SOURCE.md")
    return in_import or rel in VENDORED


def codex_starts_it(skill_dir):
    """Codex ignores disable-model-invocation; only agents/openai.yaml keeps it from starting a skill by itself."""
    path = skill_dir / "agents" / "openai.yaml"
    try:
        policy = parse_yaml(path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")).get("policy")
    except (OSError, HeaderError):
        return True
    return not (isinstance(policy, dict) and policy.get("allow_implicit_invocation") is False)


marketplace = load_json(ROOT / ".claude-plugin" / "marketplace.json")
codex_marketplace = load_json(ROOT / ".agents" / "plugins" / "marketplace.json")

plugins = sorted(p for p in (ROOT / "plugins").iterdir() if p.is_dir())
skill_names = {}
for plugin in plugins:
    claude = load_json(plugin / ".claude-plugin" / "plugin.json")
    codex = None if plugin.name in CODEX_EXEMPT else load_json(plugin / ".codex-plugin" / "plugin.json")
    if claude and codex:
        if claude.get("version") != codex.get("version"):
            errors.append(f"{plugin.name}: version differs between .claude-plugin ({claude.get('version')}) and .codex-plugin ({codex.get('version')})")
        if claude.get("name") != plugin.name or codex.get("name") != plugin.name:
            errors.append(f"{plugin.name}: the manifests must use the folder name as the plugin name")
    for skill_md in sorted((plugin / "skills").glob("*/SKILL.md")):
        folder = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8")
        rel = skill_md.relative_to(ROOT)
        skill_names.setdefault(folder, plugin.name)
        try:
            meta = frontmatter(text)
        except HeaderError as exc:
            errors.append(f"{rel}: the header is not valid YAML ({exc})")
            continue
        if meta is None:
            errors.append(f"{rel}: no frontmatter")
            continue
        if meta.get("name") != folder:
            errors.append(f"{rel}: name '{meta.get('name')}' differs from the folder '{folder}'")
        if not isinstance(meta.get("description"), str) or not meta["description"]:
            errors.append(f"{rel}: no description")
        elif len(meta["description"]) > 1024:
            errors.append(f"{rel}: description is {len(meta['description'])} characters (limit 1024)")
        tail = text.split("## If this skill wasted your time")[-1] if "## If this skill wasted your time" in text else ""
        if plugin.name == IMPORT_PLUGIN:
            if not (skill_md.parent / "SOURCE.md").is_file():
                errors.append(f"{rel}: an imported skill needs a SOURCE.md with its repository, path, commit and licence")
        elif folder != "report-improvement" and "report-improvement" not in tail:
            errors.append(f"{rel}: must end with the friction line that points to report-improvement")
        user_run = meta.get("disable-model-invocation") is True
        if folder in USER_RUN and not user_run:
            errors.append(f"{rel}: a skill that changes things must set disable-model-invocation: true")
        if folder in USER_RUN and codex_starts_it(skill_md.parent):
            errors.append(f"{rel}: a skill that changes things needs agents/openai.yaml with policy.allow_implicit_invocation: false")
        if folder not in USER_RUN and user_run:
            errors.append(f"{rel}: is marked 'you run it' but is not in USER_RUN of scripts/check_repo.py (update the list and the README table)")
        if skill_names[folder] != plugin.name:
            errors.append(f"{rel}: skill name '{folder}' is also used in {skill_names[folder]}")
        lines = text.count("\n") + 1
        if lines > LONG_SKILL_LINES:
            warnings.append(f"{rel}: {lines} lines (long skills cost attention; split rarely used parts into a reference file)")

# Marketplace entries must point at real plugin folders, and the names must match the manifests.
for plugin in plugins:
    if not (plugin / "skills").is_dir():
        errors.append(f"{plugin.name}: has no skills folder")
for entry in (marketplace or {}).get("plugins", []):
    manifest = ROOT / entry["source"] / ".claude-plugin" / "plugin.json"
    if manifest.is_file() and json.loads(manifest.read_text(encoding="utf-8")).get("name") != entry["name"]:
        errors.append(f".claude-plugin/marketplace.json: entry '{entry['name']}' does not match the name in its plugin.json")
for entry in (marketplace or {}).get("plugins", []):
    if not (ROOT / entry["source"]).is_dir():
        errors.append(f".claude-plugin/marketplace.json: '{entry['name']}' points at {entry['source']}, which does not exist")
for entry in (codex_marketplace or {}).get("plugins", []):
    if not (ROOT / entry["source"]["path"]).is_dir():
        errors.append(f".agents/plugins/marketplace.json: '{entry['name']}' points at {entry['source']['path']}, which does not exist")
listed = {e["name"] for e in (marketplace or {}).get("plugins", [])}
codex_listed = {e["name"] for e in (codex_marketplace or {}).get("plugins", [])}
for plugin in plugins:
    if plugin.name not in listed:
        errors.append(f"{plugin.name}: not listed in .claude-plugin/marketplace.json")
    if plugin.name not in codex_listed and plugin.name not in CODEX_EXEMPT:
        errors.append(f"{plugin.name}: not listed in .agents/plugins/marketplace.json")

# Every skill must appear in the README table.
readme = (ROOT / "README.md").read_text(encoding="utf-8")
for name in skill_names:
    if f"`{name}`" not in readme:
        errors.append(f"README.md: skill '{name}' is not mentioned")

# Text that must not appear, and instructions for running inside Cursor.
for path in ROOT.rglob("*"):
    rel = path.relative_to(ROOT).as_posix()
    if not path.is_file() or ".git/" in rel + "/" or rel in FORBIDDEN_EXEMPT or path.suffix in {".png", ".jpg", ".zip"}:
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    low = text.lower()
    for word in FORBIDDEN:
        if word in low:
            errors.append(f"{rel}: contains '{word}'")
    if path.suffix in {".md", ".json", ".py", ".yml"} and re.search(r"(?<![0-9])[0-9]{12}(?![0-9])", text):
        warnings.append(f"{rel}: contains a 12-digit number (an AWS account id?)")
    if not is_vendored(rel) and rel != "NOTICE.md" and RUNS_IN_CURSOR.search(text):
        warnings.append(f"{rel}: assumes it runs inside Cursor (Cursor may only be consulted; the skills run in Claude Code and Codex)")

# `/name` references to skills that do not exist.
for plugin in plugins:
    for skill_md in (plugin / "skills").rglob("*.md"):
        if is_vendored(skill_md.relative_to(ROOT).as_posix()):
            continue
        for ref in set(re.findall(r"`/([a-z][a-z0-9-]+)`", skill_md.read_text(encoding="utf-8"))):
            if ref not in skill_names and ref not in KNOWN_COMMANDS:
                warnings.append(f"{skill_md.relative_to(ROOT)}: refers to `/{ref}`, which is not a skill here")

for w in sorted(set(warnings)):
    print("warning:", w)
for e in errors:
    print("ERROR:", e)
print(f"{len(skill_names)} skills in {len(plugins)} plugins, {len(errors)} errors, {len(set(warnings))} warnings")
sys.exit(1 if errors else 0)
