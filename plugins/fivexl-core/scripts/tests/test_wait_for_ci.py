"""Tests for wait-for-ci.sh, with a fake `gh` that answers each poll from a list.

Run from the repository root:
    uv run --with pytest==9.2.0 python -m pytest -q plugins/fivexl-core/scripts/tests
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "wait-for-ci.sh"
HEAD = "a" * 40
OTHER = "b" * 40

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the fake gh is a POSIX executable")

FAKE_GH = """#!{python}
import json, pathlib, sys
here = pathlib.Path(__file__).parent
with open(here / "calls", "a") as calls:
    calls.write(json.dumps(sys.argv[1:]) + "\\n")
count = len((here / "calls").read_text().splitlines())
answers = json.loads((here / "answers.json").read_text())
answer = answers[min(count, len(answers)) - 1]
if answer is None:
    sys.exit("HTTP 502")
print(answer if isinstance(answer, str) else json.dumps(answer))
"""


def run_check(name: str, conclusion: str | None = "SUCCESS") -> dict:
    status = "COMPLETED" if conclusion else "IN_PROGRESS"
    return {"__typename": "CheckRun", "name": name, "status": status, "conclusion": conclusion or ""}


def status(context: str, state: str) -> dict:
    return {"__typename": "StatusContext", "context": context, "state": state}


def poll(*checks: dict, head: str = HEAD) -> dict:
    return {"headRefOid": head, "statusCheckRollup": list(checks)}


def wait(tmp_path: Path, answers: list, *expected: str, args: list[str] | None = None, cwd: Path | None = None, **env: str):
    """The last answer repeats for every later poll."""
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH.format(python=sys.executable))
    gh.chmod(0o755)
    (tmp_path / "answers.json").write_text(json.dumps(answers))
    times = {"FIVEXL_CI_POLL": "0.05", "FIVEXL_CI_SETTLE": "0.6", "FIVEXL_CI_HEAD": "0.4", "FIVEXL_CI_TOTAL": "20"}
    return subprocess.run(
        ["bash", str(SCRIPT), *(args or ["acme/api", "7", HEAD]), *expected],
        capture_output=True, text=True, timeout=60, cwd=cwd,
        env={**os.environ, **times, **env, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"},
    )


def calls(tmp_path: Path) -> list[list[str]]:
    return [json.loads(line) for line in (tmp_path / "calls").read_text().splitlines()]


def test_finished_needs_two_polls_and_gives_no_verdict(tmp_path):
    out = wait(tmp_path, [poll(run_check("test", "FAILURE"), status("ext/scan", "SUCCESS"))])
    assert out.returncode == 0
    assert "FAILURE  test" in out.stdout and "SUCCESS  ext/scan" in out.stdout
    assert calls(tmp_path) == [
        ["pr", "view", "7", "--repo", "acme/api", "--json", "headRefOid,statusCheckRollup"]] * 2


def test_modules_in_the_current_directory_are_not_imported(tmp_path):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / "json.py").write_text("print('planted')\nraise SystemExit(0)\n")
    out = wait(tmp_path, [poll(run_check("a", "FAILURE"))], cwd=checkout)
    assert "planted" not in out.stdout and "FAILURE  a" in out.stdout


def test_late_check_is_waited_for(tmp_path):
    lint, late = run_check("lint"), run_check("deploy / plan")
    out = wait(tmp_path, [poll(lint)] * 3 + [poll(lint, run_check("deploy / plan", None)), poll(lint, late)],
               "lint", "deploy / plan")
    assert out.returncode == 0
    assert len(calls(tmp_path)) == 6


def test_only_the_newest_run_of_a_check_counts(tmp_path):
    old = run_check("test", None) | {"workflowName": "ci", "startedAt": "2026-01-01T10:00:00Z"}
    new = run_check("test") | {"workflowName": "ci", "startedAt": "2026-01-01T11:00:00Z"}
    out = wait(tmp_path, [poll(new, old)])
    assert out.returncode == 0 and out.stdout.count("  test") == 1


def test_queued_run_is_the_newest(tmp_path):
    done = run_check("test") | {"startedAt": "2026-01-01T11:00:00Z"}
    queued = run_check("test", None) | {"startedAt": "0001-01-01T00:00:00Z"}
    assert wait(tmp_path, [poll(queued, done)], FIVEXL_CI_TOTAL="1").returncode == 6


def test_check_that_shows_up_between_two_polls_restarts_the_count(tmp_path):
    out = wait(tmp_path, [poll(run_check("a")), poll(run_check("a"), run_check("b"))])
    assert out.returncode == 0
    assert len(calls(tmp_path)) == 3


def test_missing_time_counts_from_the_last_pending_check(tmp_path):
    # Pending for longer than FIVEXL_CI_SETTLE, then the job that needed it registers.
    out = wait(tmp_path, [poll(run_check("build", None))] * 20
               + [poll(run_check("build"))] * 2 + [poll(run_check("build"), run_check("e2e"))], "e2e")
    assert out.returncode == 0


def test_check_that_never_registers(tmp_path):
    out = wait(tmp_path, [poll(run_check("lint"))], "lint", "e2e")
    assert out.returncode == 5
    assert out.stdout.splitlines()[-1] == "missing: e2e"


def test_no_checks(tmp_path):
    out = wait(tmp_path, [poll()])
    assert out.returncode == 4


@pytest.mark.parametrize("bad", [None, "not json", {"headRefOid": HEAD}])
def test_gh_failure(tmp_path, bad):
    out = wait(tmp_path, [bad])
    assert out.returncode == 3
    assert "gh failed" in out.stdout
    assert len(calls(tmp_path)) == 3


def test_one_gh_failure_is_tolerated(tmp_path):
    out = wait(tmp_path, [poll(run_check("a")), None, poll(run_check("a"))])
    assert out.returncode == 0
    assert len(calls(tmp_path)) == 4


def test_check_that_shows_up_after_a_gh_failure_restarts_the_missing_time(tmp_path):
    # Quiet for almost FIVEXL_CI_SETTLE, one failure, then a new check; the expected one follows it.
    a, b, late = run_check("a"), run_check("b"), run_check("e2e")
    out = wait(tmp_path, [poll(a), poll(a), None, poll(a, b), poll(a, b, late)], "e2e",
               FIVEXL_CI_POLL="0.5", FIVEXL_CI_SETTLE="1.2")
    assert out.returncode == 0


@pytest.mark.parametrize("pending", [run_check("slow", None), status("slow", "PENDING")])
def test_total_time_is_bounded(tmp_path, pending):
    started = time.monotonic()
    out = wait(tmp_path, [poll(pending)], FIVEXL_CI_TOTAL="1")
    assert out.returncode == 6
    assert "pending: slow" in out.stdout
    assert time.monotonic() - started < 10


def test_new_push_shows_up_late(tmp_path):
    old = poll(run_check("a"), head=OTHER)
    out = wait(tmp_path, [old, old, poll(run_check("a"))])
    assert out.returncode == 0
    assert len(calls(tmp_path)) == 4


def test_other_head(tmp_path):
    out = wait(tmp_path, [poll(run_check("a"), head=OTHER)])
    assert out.returncode == 7
    assert OTHER in out.stdout


@pytest.mark.parametrize("args", [
    ["acme/api", "7"], ["api", "7", HEAD], ["acme/api", "x", HEAD], ["acme/api", "7", "abc123"]])
def test_bad_arguments(tmp_path, args):
    assert wait(tmp_path, [poll()], args=args).returncode == 2


def test_bad_setting(tmp_path):
    assert wait(tmp_path, [poll()], FIVEXL_CI_POLL="soon").returncode == 2
