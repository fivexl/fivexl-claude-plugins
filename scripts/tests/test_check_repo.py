"""Tests of the version, link and mention checks: each runs check_repo.py in a small git repository."""

import json
import pathlib
import shutil
import subprocess
import sys

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "check_repo.py"
SKILL = """---
name: alpha
description: A sample skill.
---
# Alpha

## If this skill wasted your time
File it with `report-skill-issue`.
"""


def git(repo, *args):
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", "-C", str(repo), *identity, *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "change")


def set_version(repo, version, plugin="one"):
    for client in ("claude", "codex"):
        path = repo / "plugins" / plugin / f".{client}-plugin" / "plugin.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"name": plugin, "version": version}))


def add_plugin(repo, plugin, skill):
    set_version(repo, "0.9.0", plugin)
    folder = repo / "plugins" / plugin / "skills" / skill
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(SKILL.replace("alpha", skill))


def list_plugins(repo, *names):
    for path, source in ((".claude-plugin", str), (".agents/plugins", lambda s: {"path": s})):
        (repo / path).mkdir(parents=True, exist_ok=True)
        entries = [{"name": n, "source": source(f"./plugins/{n}")} for n in names]
        (repo / path / "marketplace.json").write_text(json.dumps({"plugins": entries}))


def check(repo, *args):
    done = subprocess.run([sys.executable, str(repo / "scripts/check_repo.py"), *args], capture_output=True, text=True)
    return done.returncode, done.stdout


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts")
    add_plugin(tmp_path, "one", "alpha")
    add_plugin(tmp_path, "two", "report-skill-issue")
    list_plugins(tmp_path, "one", "two")
    (tmp_path / "README.md").write_text("`alpha` and `report-skill-issue`\n")
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path)
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path


def skill(repo):
    return repo / "plugins/one/skills/alpha/SKILL.md"


def test_unchanged_repo_passes(repo):
    assert check(repo) == (0, "2 skills in 2 plugins, 0 errors, 0 warnings\n")


@pytest.mark.parametrize("committed", [True, False])
def test_change_needs_a_higher_version(repo, committed):
    skill(repo).write_text(SKILL + "More.\n")
    if committed:
        commit(repo)
    code, out = check(repo)
    assert code == 1 and "one changed since" in out and "two changed since" not in out
    set_version(repo, "0.8.0")
    assert check(repo)[0] == 1
    set_version(repo, "0.10.0")
    assert check(repo)[0] == 0


def test_new_and_deleted_files_count(repo):
    extra = repo / "plugins/one/skills/alpha/extra.md"
    extra.write_text("Extra.\n")
    assert check(repo)[0] == 1
    set_version(repo, "0.10.0")
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    extra.unlink()
    assert "one changed since" in check(repo)[1]


def test_new_and_removed_plugins_pass(repo):
    add_plugin(repo, "three", "beta")
    list_plugins(repo, "two", "three")
    shutil.rmtree(repo / "plugins/one")
    (repo / "README.md").write_text("`beta` and `report-skill-issue`\n")
    assert check(repo)[0] == 0


def test_push_is_compared_with_the_commit_before(repo):
    before = git(repo, "rev-parse", "HEAD")
    skill(repo).write_text(SKILL + "More.\n")
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert check(repo)[0] == 0
    assert check(repo, "--base", before)[0] == 1


def test_empty_codex_manifest_is_reported(repo):
    set_version(repo, "0.10.0")
    (repo / "plugins/one/.codex-plugin/plugin.json").write_text("{}")
    assert "one: version differs" in check(repo)[1]


def test_missing_base_is_reported(repo):
    assert check(repo, "--base", "")[0] == 1
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    code, out = check(repo)
    assert code == 0 and "version check NOT RUN" in out
    for base in ("origin/main", "", "0" * 40):
        assert check(repo, "--base", base)[0] == 1


def test_link_to_a_missing_file(repo):
    readme = repo / "README.md"
    good = readme.read_text() + "[a](scripts/check_repo.py#x) [b](https://example.com) [c](#top) `[d](no.md)`\n```\n[e](no.md)\n```\n"
    readme.write_text(good)
    assert check(repo)[0] == 0
    readme.write_text(good + "[f](docs/gone.md#part)\n")
    code, out = check(repo)
    assert code == 1 and "links to docs/gone.md#part" in out


@pytest.mark.parametrize("link", ["[a][x]\n\n[x]: gone.md", "[a](readme.md)", "[a](/gone.md)", "[a](ignored.md)", "[a](../gone.md)"])
def test_other_forms_of_missing_links(repo, link):
    (repo / ".gitignore").write_text("ignored.md\n")
    (repo / "ignored.md").write_text("local only\n")
    readme = repo / "README.md"
    good = readme.read_text() + "[a](/README.md) [b](scripts) [c](./scripts/) [d](.)\n"
    readme.write_text(good)
    assert check(repo)[0] == 0
    readme.write_text(good + link + "\n")
    assert "which does not exist" in check(repo)[1]


@pytest.mark.parametrize("mention", ["the `gone` skill", "the **`gone`** skill", "run `/gone`", "run `$gone now`", "skill `gone`", "/fivexl-core:gone", "| `fivexl-core` | `alpha`, `gone` |"])
def test_mention_of_a_missing_skill(repo, mention):
    readme = repo / "README.md"
    readme.write_text(readme.read_text() + mention + "\n")
    code, out = check(repo)
    assert code == 1 and "gone', which does not exist" in out


@pytest.mark.parametrize("text", ["set `$repo` first", "type `/config`", "| `gh` | needed |", "hand it to `gone`"])
def test_ordinary_names_pass(repo, text):
    readme = repo / "README.md"
    readme.write_text(readme.read_text() + text + "\n")
    assert check(repo)[0] == 0


@pytest.mark.parametrize("mention", ["hand it to `alpha`", "type `$alpha now`"])
def test_plain_mention_of_a_removed_skill(repo, mention):
    git(repo, "mv", "plugins/one/skills/alpha", "plugins/one/skills/beta")
    (repo / "plugins/one/skills/beta/SKILL.md").write_text(SKILL.replace("alpha", "beta"))
    set_version(repo, "0.10.0")
    readme = repo / "README.md"
    readme.write_text("`beta` and `report-skill-issue`\n")
    assert check(repo)[0] == 0
    readme.write_text(readme.read_text() + mention + "\n")
    assert "mentions the skill 'alpha'" in check(repo)[1]


def test_upgrade_note_and_notice_may_name_removed_skills(repo):
    (repo / "NOTICE.md").write_text("the `gone` skill\n")
    readme = repo / "README.md"
    readme.write_text(readme.read_text() + "### Updating\nthe `gone` skill\n")
    assert check(repo)[0] == 0
    readme.write_text(readme.read_text() + "## Next\nthe `gone` skill\n")
    assert check(repo)[0] == 1
