"""Tests for session-prs.py.

Run from the repository root:
    uv run --with pytest==9.2.0 python -m pytest -q plugins/fivexl-core/scripts/tests
Fixture records mirror real Claude Code, Codex and Cursor transcripts, trimmed.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "session-prs.py"
_spec = importlib.util.spec_from_file_location("session_prs", SCRIPT)
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

URL1 = "https://github.com/acme/widgets/pull/12"
URL2 = "https://ghe.example.com/acme/gadgets/pull/7"
PROSE = "https://github.com/acme/widgets/pull/99"


def write(tmp_path: Path, records: list[dict]) -> str:
    path = tmp_path / "t.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return str(path)


def run(path: str, home: Path | None = None) -> subprocess.CompletedProcess:
    # USERPROFILE is what expanduser("~") reads on Windows.
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)} if home else None
    return subprocess.run([sys.executable, str(SCRIPT), path], capture_output=True, text=True, env=env)


# --- Claude Code -----------------------------------------------------------

def c_use(uid: str, command: str) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": uid, "name": "Bash", "input": {"command": command}}]}}


def c_res(uid: str, content, is_error: bool = False) -> dict:
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": uid, "content": content, "is_error": is_error}]}}


def c_text(text: str) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def test_claude_success_failure_help_prose_duplicate(tmp_path):
    path = write(tmp_path, [
        {"type": "permission-mode", "permissionMode": "default"},
        c_use("a", "git push -u origin feat\ngh pr create --title t --body-file /tmp/b.md"),
        c_res("a", URL1),
        c_use("b", "rtk gh pr create --title again"),
        c_res("b", "Exit code 1\n" + URL2, is_error=True),
        c_use("c", "gh pr create --help"),
        c_res("c", "see " + URL2),
        c_use("d", "gh pr view 99"),
        c_res("d", PROSE),
        c_text("Opened " + PROSE + " via gh pr create"),
        c_use("e", "cd repo && gh pr create --fill"),
        c_res("e", [{"type": "text", "text": "Warning: 1 uncommitted change\n" + URL1}]),
    ])
    result = run(path)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [URL1]


def test_claude_grep_for_create_string_is_not_a_create(tmp_path):
    path = write(tmp_path, [c_use("a", "grep -rn 'gh pr create' skills/"), c_res("a", URL1)])
    assert sp.session_prs(path) == []


def test_claude_no_prs_is_empty_success(tmp_path):
    result = run(write(tmp_path, [c_text("nothing to see")]))
    assert result.returncode == 0
    assert result.stdout == ""


def test_claude_keeps_first_seen_order(tmp_path):
    path = write(tmp_path, [
        c_use("a", "gh pr create -f"), c_res("a", URL2),
        c_use("b", "gh pr create -f"), c_res("b", URL1 + "\n" + URL2),
    ])
    assert sp.session_prs(path) == [URL2, URL1]


# --- Codex -----------------------------------------------------------------

META = {"type": "session_meta", "payload": {"id": "x", "cwd": "/repo"}}


def x_call(cid: str, cmd: str) -> dict:
    return {"type": "response_item", "payload": {
        "type": "function_call", "name": "exec_command", "call_id": cid, "arguments": json.dumps({"cmd": cmd})}}


def x_out(cid: str, code: int, text: str) -> dict:
    return {"type": "response_item", "payload": {
        "type": "function_call_output", "call_id": cid,
        "output": f"Chunk ID: 1\nProcess exited with code {code}\nOutput:\n{text}\n"}}


def x_item(argv: list[str], code: int, out: str) -> dict:
    return {"type": "event_msg", "payload": {"type": "item_completed", "item": {
        "type": "CommandExecution", "command": argv, "exit_code": code,
        "status": "completed" if code == 0 else "failed", "aggregated_output": out}}}


def test_codex_function_call_pairs(tmp_path):
    path = write(tmp_path, [
        META,
        x_call("1", "rtk gh pr create --base main --title t"), x_out("1", 1, "error connecting " + URL2),
        x_call("2", "gh pr create -h"), x_out("2", 0, URL2),
        x_call("3", "gh pr list"), x_out("3", 0, PROSE),
        x_call("4", "gh pr create --fill"), x_out("4", 0, "ok created #12 " + URL1),
        x_call("5", "gh pr create --fill"), x_out("5", 0, URL1),
        {"type": "event_msg", "payload": {"type": "agent_message", "message": "gh pr create made " + PROSE}},
    ])
    result = run(path)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [URL1]


def test_codex_command_execution_items(tmp_path):
    path = write(tmp_path, [
        META,
        x_item(["/bin/zsh", "-lc", "rtk gh pr create --title t"], 1, "error " + URL2),
        x_item(["/bin/zsh", "-lc", "rtk gh pr create --title t"], 0, "ok created #12 " + URL1),
        x_item(["/bin/zsh", "-lc", "gh pr view 12"], 0, PROSE),
    ])
    assert sp.session_prs(path) == [URL1]


def test_codex_js_exec_cell(tmp_path):
    js = 'const r = await tools.exec_command({cmd:"rtk gh pr create --title \\"x\\""});'
    ok = json.dumps({"exit_code": 0, "output": "ok created #7 " + URL2 + "\n"})
    path = write(tmp_path, [
        META,
        {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "j", "input": js}},
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "j", "output": [
            {"type": "input_text", "text": "Script completed\n"}, {"type": "input_text", "text": ok}]}},
        {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "k", "input": js}},
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "k",
                                              "output": "aborted by user after 3s " + URL1}},
    ])
    assert sp.session_prs(path) == [URL2]


# --- Session id instead of a path -------------------------------------------

SESSION_ID = "session-under-test"


def test_session_id_finds_the_transcript(tmp_path):
    project = tmp_path / ".claude" / "projects" / "-repo"
    project.mkdir(parents=True)
    for name, url in ((SESSION_ID, URL1), ("another-session", URL2)):
        records = [c_use("a", "gh pr create --fill"), c_res("a", url)]
        (project / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    result = run(SESSION_ID, home=tmp_path)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [URL1]


@pytest.mark.parametrize("has_projects", [True, False])
def test_unknown_session_id_exits_nonzero(tmp_path, has_projects):
    if has_projects:
        (tmp_path / ".claude" / "projects").mkdir(parents=True)
    result = run(SESSION_ID, home=tmp_path)
    assert result.returncode == 2
    assert f"cannot read {SESSION_ID}" in result.stderr
    assert result.stdout == ""


# --- Failures --------------------------------------------------------------

def test_unreadable_file_exits_nonzero(tmp_path):
    result = run(str(tmp_path / "missing.jsonl"))
    assert result.returncode == 2
    assert "cannot read" in result.stderr
    assert result.stdout == ""


def test_directory_is_unreadable(tmp_path):
    result = run(str(tmp_path))
    assert result.returncode == 2
    assert "cannot read" in result.stderr


def test_cursor_transcript_is_unknown_format(tmp_path):
    path = write(tmp_path, [
        {"role": "user", "message": {"content": [{"type": "text", "text": "open a PR"}]}},
        {"role": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Shell", "input": {"command": "gh pr create --fill"}}]}},
    ])
    result = run(path)
    assert result.returncode == 2
    assert "cursor" in result.stderr


@pytest.mark.parametrize("body", ["", "not json\n", json.dumps({"foo": 1}) + "\n"])
def test_unknown_format_exits_nonzero(tmp_path, body):
    path = tmp_path / "t.jsonl"
    path.write_text(body)
    result = run(str(path))
    assert result.returncode == 2
    assert "no Claude Code or Codex records" in result.stderr


@pytest.mark.parametrize("command, expected", [
    ("gh pr create", True),
    ("FOO=1 gh pr create --fill", True),
    ("echo x; gh pr create -t a", True),
    ("url=$(gh pr create --fill)", True),
    ("gh pr create --help", False),
    ("gh pr create -h && echo done", False),
    ("gh pr create -h && gh pr create --fill", True),
    ("gh pr view 1", False),
    ("echo 'gh pr create'", False),
])
def test_runs_pr_create(command, expected):
    assert sp.runs_pr_create(command) is expected
