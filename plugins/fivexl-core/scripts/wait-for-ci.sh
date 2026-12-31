#!/usr/bin/env bash
# Wait until the checks of a pull request have finished.
#
#   wait-for-ci.sh <owner>/<repo> <number> <head-sha> [<expected check>...]
#
# Prints one line per check, `<state>  <name>`, then one line that says why it stopped. It gives no
# verdict: finished checks can be red. Read the verdict from `gh pr view --json statusCheckRollup`.
#
# Exit: 0 finished (two equal polls in a row, nothing pending, every expected check there),
# 2 bad arguments, 3 `gh` failed three times in a row, 4 no check appeared, 5 an expected check is
# missing, 6 time is up, 7 the pull request has another head.
#
# Seconds, which tests shorten: FIVEXL_CI_POLL between polls, FIVEXL_CI_SETTLE for a missing check to
# appear once nothing is pending, FIVEXL_CI_HEAD for GitHub to show a new push, FIVEXL_CI_TOTAL in
# all. The default total stays below the 600-second limit of a tool call; run it again on exit 6.

set -uo pipefail

die() {
  echo "wait-for-ci: $*" >&2
  exit 2
}

[[ $# -ge 3 ]] || die "usage: wait-for-ci.sh <owner>/<repo> <number> <head-sha> [<expected check>...]"
[[ "$1" =~ ^[^/[:space:]]+/[^/[:space:]]+$ ]] || die "not an <owner>/<repo>: $1"
[[ "$2" =~ ^[1-9][0-9]*$ ]] || die "not a pull request number: $2"
[[ "$3" =~ ^[0-9a-f]{40}$ ]] || die "not a full commit SHA: $3"
command -v gh >/dev/null || die "gh is not on PATH"
command -v python3 >/dev/null || die "python3 is not on PATH"

# -I: without it Python imports a json.py from the current directory, which can be a stranger's branch.
exec python3 -I - "$@" <<'PY'
import json, os, subprocess, sys, time

repo, number, head, expected = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]


def seconds(name, default):
    raw = os.environ.get(name, default)
    try:
        value = float(raw)
        if 0 < value < 86400:
            return value
    except ValueError:
        pass
    print(f"wait-for-ci: {name} is not a number of seconds: {raw}", file=sys.stderr)
    sys.exit(2)


poll = seconds("FIVEXL_CI_POLL", "30")
settle = seconds("FIVEXL_CI_SETTLE", "300")
head_wait = seconds("FIVEXL_CI_HEAD", "60")
total = seconds("FIVEXL_CI_TOTAL", "540")

start = time.monotonic()
command = ["gh", "pr", "view", number, "--repo", repo, "--json", "headRefOid,statusCheckRollup"]


def started(entry):
    """Sort key of a check run. A queued one has no start time yet, or the year 1, and is the newest."""
    at = entry.get("startedAt") or ""
    return at if at > "0002" else "9999"


def read():
    """The head and its checks as sorted (name, state, pending); raises ValueError with the reason."""
    limit = max(1, min(60, start + total - time.monotonic()))
    try:
        # stdin is this program's own text, so gh must not get it.
        out = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=limit)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(str(error))
    if out.returncode:
        raise ValueError(out.stderr.strip() or f"gh exit {out.returncode}")
    try:
        data = json.loads(out.stdout)
        checks, newest = [], {}
        for entry in data["statusCheckRollup"] or []:
            if entry.get("name"):  # a check run
                key = entry.get("workflowName"), entry["name"]
                if key not in newest or started(entry) >= started(newest[key]):
                    newest[key] = entry
            else:  # a commit status
                state = entry["state"]
                checks.append((entry["context"], state, state in ("PENDING", "EXPECTED")))
        for entry in newest.values():
            pending = entry["status"] != "COMPLETED"
            state = entry["status"] if pending else entry["conclusion"]
            checks.append((entry["name"], state, pending))
        return data["headRefOid"], sorted(checks)
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ValueError(f"unexpected gh output: {error!r}")


def stop(code, reason, checks=()):
    for name, state, _ in checks:
        print(f"{state}  {name}")
    print(reason)
    sys.exit(code)


failures, previous, last, checks = 0, None, None, []  # last survives a failed poll, previous does not
quiet_since = start  # last time something was pending or changed
reason = "nothing was read"
while True:
    try:
        seen_head, checks = read()
        failures = 0
        now = time.monotonic()
        missing = [name for name in expected if name not in {c[0] for c in checks}]
        pending = [c[0] for c in checks if c[2]]
        if seen_head != head:
            reason, previous, quiet_since = f"the head is {seen_head}, not {head}", None, now
            if now - start >= head_wait:
                stop(7, f"other head: {reason}")
        else:
            if previous is not None and checks == previous and checks and not pending and not missing:
                stop(0, "finished: read the verdict from statusCheckRollup", checks)
            if pending or (last is not None and checks != last):
                quiet_since = now
            previous = last = checks
            reason = f"pending: {', '.join(pending)}" if pending else f"missing: {', '.join(missing) or 'any check'}"
            if not pending and now - quiet_since >= settle:
                if not checks:
                    stop(4, "no checks: none appeared")
                if missing:
                    stop(5, f"missing: {', '.join(missing)}", checks)
    except ValueError as error:
        failures, previous, reason = failures + 1, None, f"gh failed: {error}"
        if failures == 3:
            stop(3, reason)
    if time.monotonic() - start + poll > total:
        stop(6, f"time is up after {total:g}s; {reason}", checks)
    time.sleep(poll)
PY
