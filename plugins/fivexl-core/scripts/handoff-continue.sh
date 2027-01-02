#!/usr/bin/env bash
# Continue a handoff in a fresh Claude Code session in cmux.
#
#   handoff-continue.sh new-tab|reset|command <doc> <start dir> [<tab title>] [<prompt>]
#
#   new-tab  open a tab beside this one and start `claude <prompt>` in <start dir>
#   reset    the same, then close this tab, which ends this session (`claude --resume` restores it)
#   command  print the line to paste into a terminal; opens nothing
#
# Remote Control connected in this session is turned on in the new one too, in every mode.
#
# Prints `started <surface>`, or `failed|unknown: <reason>` then `paste: <line>`; new-tab and reset
# also log each status line to <doc minus .md>.continue.log.
# Exit: 0 started or printed, 1 failed, 2 bad arguments (nothing opened), 3 unknown (may have
# started), 4 not Claude Code inside cmux, 5 reset started the session but this tab stayed open.
# "Started" means the new session's transcript holds Read results that cover all of <doc>.

set -uo pipefail

die() {
  echo "handoff-continue: $*" >&2
  exit 2
}

[[ $# -ge 3 && $# -le 5 ]] ||
  die "usage: handoff-continue.sh new-tab|reset|command <doc> <start dir> [<tab title>] [<prompt>]"
mode="$1" doc="$2" start="$3"
title="$(printf '%s' "${4:-}" | LC_ALL=C tr -cd 'A-Za-z0-9 ._-' | cut -c1-40)"
title="${title:-handoff}"
case "$mode" in new-tab|reset|command) ;; *) die "unknown mode: $mode" ;; esac

[[ "$doc" == /* ]] || doc="$PWD/$doc"
[[ "$start" == /* ]] || start="$PWD/$start"
# The new session is recognised by its Read of the document, so the prompt names that tool.
prompt="${5:-Read the handoff at $doc with the Read tool and follow its next action. Ask before acting on anything it lists as pending.}"

[[ "$doc$start$prompt" =~ [[:cntrl:]] ]] && die "control characters in the doc path, start directory or prompt"
# cmux send turns \n, \r and \t in its text into keystrokes.
if [[ "$mode" != command && "$doc$start$prompt" == *\\* ]]; then
  die "backslash in the doc path, start directory or prompt; use command mode"
fi
[[ -f "$doc" && -s "$doc" && -r "$doc" ]] || die "doc missing, empty or unreadable: $doc"
[[ -d "$start" ]] || die "start directory does not exist: $start"
limit="${FIVEXL_CONTINUE_TIMEOUT:-180}" # tests shorten it
[[ "$limit" =~ ^[1-9][0-9]*$ ]] || die "FIVEXL_CONTINUE_TIMEOUT is not a number of seconds: $limit"

# Single quotes, not %q: bash 3.2's %q splits multibyte characters and leaves `#` bare, which
# zsh's extendedglob then treats as a pattern.
sq() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }
# No --session-id here: the id of a session that did start cannot be used a second time.
# Claude Code sets this variable only while Remote Control is connected. The flag goes last: it takes
# an optional name and would swallow a prompt that follows it.
remote=""
[[ -n "${CLAUDE_CODE_BRIDGE_SESSION_ID:-}" ]] && remote=" --remote-control"
line="cd $(sq "$start") && claude $(sq "$prompt")$remote"

if [[ "$mode" == command ]]; then
  echo "$line"
  exit 0
fi

log="${doc%.md}.continue.log"
note() { echo "$(date '+%F %T') $mode $*" 2>/dev/null >>"$log"; }
report() {
  echo "$*"
  note "$*"
}
paste_and_exit() {
  report "$2"
  echo "paste: $line"
  exit "$1"
}

[[ -n "${CLAUDE_CODE_SESSION_ID:-}" ]] || paste_and_exit 4 "failed: not a Claude Code session"
[[ -n "${CMUX_SURFACE_ID:-}" ]] || paste_and_exit 4 "failed: not inside a cmux terminal"
command -v cmux >/dev/null || paste_and_exit 4 "failed: cmux not on PATH"
session="$(python3 -c 'import uuid; print(uuid.uuid4())')" || paste_and_exit 1 "failed: python3 does not run"

# macOS ships no `timeout`. Runs "$@" with a deadline: TERM, then KILL 2s later; a killed call exits
# 143 or 137. The watchdog's output goes to /dev/null so its sleep cannot hold a $(...) capture open.
deadline() {
  local secs="$1"
  shift
  "$@" &
  local pid=$!
  ( sleep "$secs" && kill "$pid" && sleep 2 && kill -9 "$pid" ) >/dev/null 2>&1 &
  local watchdog=$!
  wait "$pid"
  local rc=$?
  pkill -P "$watchdog" 2>/dev/null
  kill "$watchdog" 2>/dev/null
  wait "$watchdog" 2>/dev/null
  return "$rc"
}

# One continue per tab at a time. A lock with no pid yet belongs to a run between its mkdir and its
# pid write, so it counts as held.
locks="$HOME/.agents/claude/.locks"
mkdir -p "$locks" || paste_and_exit 1 "failed: cannot create $locks"
lock="$locks/continue-$CMUX_SURFACE_ID"
if ! mkdir "$lock" 2>/dev/null; then
  holder="$(cat "$lock/pid" 2>/dev/null)"
  if [[ -z "$holder" ]] || kill -0 "$holder" 2>/dev/null; then
    paste_and_exit 1 "failed: another continue is running for this tab (pid ${holder:-unknown}, lock $lock)"
  fi
  # Never taken over: two runs could find the same dead lock and both go on.
  paste_and_exit 1 "failed: a stopped continue left its lock behind; remove $lock to use this script in this tab again"
fi
echo $$ >"$lock/pid" || paste_and_exit 1 "failed: cannot write $lock/pid"
release() { [[ "$(cat "$lock/pid" 2>/dev/null)" == "$$" ]] && rm -rf "$lock"; }
trap release EXIT

# Capture this tab before anything else changes focus.
ident="$(deadline 10 cmux identify --surface "$CMUX_SURFACE_ID")" || paste_and_exit 1 "failed: cmux identify"
read -r self pane workspace < <(printf '%s' "$ident" | python3 -c '
import json, sys
c = json.load(sys.stdin)["caller"]
print(c["surface_ref"], c["pane_ref"], c["workspace_ref"])') || paste_and_exit 1 "failed: cannot parse cmux identify"

# Never retried: a timed-out new-surface may still have opened a tab.
out="$(deadline 15 cmux new-surface --type terminal --pane "$pane" --workspace "$workspace" \
  --working-directory "$start" --focus true 2>&1)"
rc=$?
new="$(printf '%s' "$out" | sed -n 's/^OK \(surface:[0-9][0-9]*\).*/\1/p')"
[[ -n "$new" ]] || paste_and_exit 3 "unknown: new-surface rc=$rc output: $out; look for a new tab before pasting"

deadline 10 cmux reorder-surface --surface "$new" --after "$self" --workspace "$workspace" >/dev/null 2>&1
deadline 10 cmux send --surface "$new" --workspace "$workspace" \
  "cd $(sq "$start") && claude --session-id $session $(sq "$prompt")$remote"$'\n' >/dev/null ||
  paste_and_exit 3 "unknown: send to $new timed out or failed; look at that tab before pasting"
deadline 10 cmux rename-tab --surface "$new" --workspace "$workspace" "$title" >/dev/null 2>&1

# The prompt on the screen proves nothing: a trust dialog, a login or an API error can follow it.
# Both config directories are searched, because the new tab may not inherit CLAUDE_CONFIG_DIR.
why="$(python3 - "$session" "$doc" "$limit" <<'PY'
import glob, json, os, sys, time

session, doc, limit = sys.argv[1], sys.argv[2], int(sys.argv[3])
roots = {os.environ.get("CLAUDE_CONFIG_DIR") or "", os.path.expanduser("~/.claude")} - {""}


def same(path):
    try:
        return os.path.samefile(path, doc)
    except (OSError, TypeError, ValueError):
        return False


def lines_read(line):
    """The document's line numbers that this transcript entry shows, and its total; None for any other entry."""
    try:
        entry = json.loads(line)
        result = entry["toolUseResult"]
        blocks = entry["message"]["content"]
        shown = result["file"]
        if (
            entry["type"] == "user"
            and not entry.get("isSidechain")
            and result["type"] == "text"
            and same(shown["filePath"])
            and any(b["type"] == "tool_result" and not b.get("is_error") for b in blocks)
        ):
            first = int(shown["startLine"])
            return range(first, first + int(shown["numLines"])), int(shown["totalLines"])
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def read_whole(transcript):
    """A long document can take several reads; a partial one may miss a blocker near its end."""
    covered = set()
    for line in transcript:
        part = lines_read(line)
        if part:
            covered.update(part[0])
            if covered.issuperset(range(1, part[1] + 1)):
                return True
    return False


end, seen = time.time() + limit, False
while True:
    for root in roots:
        for path in glob.glob(os.path.join(glob.escape(root), "projects", "*", session + ".jsonl")):
            seen = True
            try:
                with open(path, encoding="utf-8", errors="replace") as transcript:
                    if read_whole(transcript):
                        sys.exit(0)
            except OSError:
                pass
    if time.time() >= end:
        break
    time.sleep(min(1, max(0, end - time.time())))
print("the session started but has not read the whole document" if seen else "no session transcript appeared")
sys.exit(1)
PY
)" || paste_and_exit 3 "unknown: ${why:-the transcript check failed} within ${limit}s; look at $new before pasting"
report "started $new"
[[ "$mode" == reset ]] || exit 0

# Closing this tab kills this session mid-call, so nothing may follow that has to happen.
# A plain close is refused while claude runs here, which it always does; --force needs the proof above.
note "closing $self"
release
if ! err="$(deadline 10 cmux close-surface --surface "$self" --workspace "$workspace" 2>&1)"; then
  note "plain close refused: $err"
  err="$(deadline 10 cmux close-surface --surface "$self" --workspace "$workspace" --force 2>&1)" ||
    note "forced close failed: $err"
fi
sleep 5 # an accepted close ends this script here
report "still open: $self; the new session runs in $new, close this tab by hand${err:+ (cmux: $err)}"
exit 5
