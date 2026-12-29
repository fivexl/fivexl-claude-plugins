"""Checks of the plugin store that need nothing but Python. Run from the repository root:  python scripts/check_repo.py

Errors (exit code 1): invalid JSON, a skill without a name or description, a name that differs from its folder, the Claude Code and
Codex manifests disagreeing on the version, a marketplace entry that points nowhere, a skill missing from the README table, a skill without the friction line, or text that
must not appear in this repository.
Warnings (exit code 0): very long skills, mentions of Cursor, and `/name` references to skills that do not exist.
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
USER_RUN = {"backlog-triage", "create-issue", "grill-me", "implement-plan", "pr", "wrap-up", "writing-great-skills"}
KNOWN_COMMANDS = {"tmp", "goal", "mcp", "plugin", "help", "clear", "loop", "model", "compact", "init", "review"}


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors.append(f"{path.relative_to(ROOT)}: cannot read as JSON ({exc})")
        return None


def frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    if not match:
        return None
    data, key = {}, None
    for line in match.group(1).splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            data[key] = m.group(2).strip().lstrip(">-").strip()
        elif key and line.startswith((" ", "\t")):
            data[key] = (data[key] + " " + line.strip()).strip()
    return data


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
        meta = frontmatter(text)
        rel = skill_md.relative_to(ROOT)
        if meta is None:
            errors.append(f"{rel}: no frontmatter")
            continue
        if meta.get("name") != folder:
            errors.append(f"{rel}: name '{meta.get('name')}' differs from the folder '{folder}'")
        if not meta.get("description"):
            errors.append(f"{rel}: no description")
        elif len(meta["description"]) > 1024:
            errors.append(f"{rel}: description is {len(meta['description'])} characters (limit 1024)")
        tail = text.split("## If this skill wasted your time")[-1] if "## If this skill wasted your time" in text else ""
        if folder != "report-improvement" and "report-improvement" not in tail:
            errors.append(f"{rel}: must end with the friction line that points to report-improvement")
        header = text.replace("\r\n", "\n").split("\n---\n")[0]
        user_run = "disable-model-invocation: true" in header
        if folder in USER_RUN and not user_run:
            errors.append(f"{rel}: a skill that changes things must set disable-model-invocation: true")
        if folder not in USER_RUN and user_run:
            errors.append(f"{rel}: is marked 'you run it' but is not in USER_RUN of scripts/check_repo.py (update the list and the README table)")
        if folder in skill_names:
            errors.append(f"{rel}: skill name '{folder}' is also used in {skill_names[folder]}")
        skill_names[folder] = plugin.name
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

# Text that must not appear, and Cursor mentions.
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
    if "cursor" in low and rel not in {"NOTICE.md", "AGENTS.md"}:
        warnings.append(f"{rel}: mentions Cursor (the store supports Claude Code and Codex)")

# `/name` references to skills that do not exist.
for plugin in plugins:
    for skill_md in (plugin / "skills").rglob("*.md"):
        for ref in set(re.findall(r"`/([a-z][a-z0-9-]+)`", skill_md.read_text(encoding="utf-8"))):
            if ref not in skill_names and ref not in KNOWN_COMMANDS:
                warnings.append(f"{skill_md.relative_to(ROOT)}: refers to `/{ref}`, which is not a skill here")

for w in sorted(set(warnings)):
    print("warning:", w)
for e in errors:
    print("ERROR:", e)
print(f"{len(skill_names)} skills in {len(plugins)} plugins, {len(errors)} errors, {len(set(warnings))} warnings")
sys.exit(1 if errors else 0)
