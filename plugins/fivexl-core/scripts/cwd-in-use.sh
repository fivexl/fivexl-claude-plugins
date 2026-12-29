#!/usr/bin/env bash
# Print every process whose working directory is, or is under, one of the given paths.
#
#   cwd-in-use.sh <path>...
#
# Output: one `<pid>\t<command>\t<cwd>` line per process; none when nothing is in use (exit 0).
# A fourth column `own` marks a process that the agent running this check started.
# Non-zero means "unknown" (no lsof, bad path, unreadable record): callers must remove nothing.
# Without root, lsof may not show processes of other users.
#
# Left out: this check with its parent shells, the agent process (claude or codex) that runs it, and
# that agent's keep-awake helper. Every other job of the same session is printed.

set -uo pipefail
# One spelling of names on every machine, and a byte-wise [:print:] below.
export LC_ALL=C

die() {
  echo "cwd-in-use: $*" >&2
  exit 2
}

[[ $# -ge 1 ]] || die "usage: cwd-in-use.sh <path>..."
command -v lsof >/dev/null 2>&1 || die "lsof not found"

# lsof reports resolved paths (/private/tmp, not /tmp), so resolve the arguments the same way.
paths=()
for arg in "$@"; do
  resolved="$(realpath "$arg" 2>/dev/null)" || die "cannot resolve: $arg"
  [[ -n "$resolved" ]] || die "cannot resolve: $arg"
  # lsof escapes these characters in its output, so such a path would silently never match.
  [[ "$resolved" =~ [^[:print:]] || "$resolved" == *\\* ]] && die "unsupported characters in path: $arg"
  paths+=("${resolved%/}")
done

# Walk up to the nearest agent. Shells above it (the operator's terminal) are not part of this check.
ignored=" $$ "
agent=""
chain=" "
pid="$PPID"
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do
  [[ "$pid" =~ ^[0-9]+$ && "$pid" -gt 1 ]] || break
  chain+="$pid "
  comm="$(ps -o comm= -p "$pid" 2>/dev/null)" || break
  case "${comm##*/}" in
    claude | codex) agent="$pid"; break ;;
  esac
  pid="$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')"
done
[[ -n "$agent" ]] && ignored="$ignored$chain"

# True only for `caffeinate -i -t <seconds>` started by the agent itself: with a command to run,
# or under another parent, caffeinate is somebody's job.
is_keep_awake() {
  [[ -n "$agent" && "$2" == caffeinate ]] || return 1
  local parent args
  parent="$(ps -o ppid= -p "$1" 2>/dev/null | tr -d ' ')"
  args="$(ps -o args= -p "$1" 2>/dev/null)"
  [[ "$parent" == "$agent" && "$args" =~ ^([^ ]*/)?caffeinate\ -i\ -t\ [0-9]+\ *$ ]]
}

# True when the agent is among the ancestors of the process.
is_own() {
  [[ -n "$agent" ]] || return 1
  local up="$1"
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do
    up="$(ps -o ppid= -p "$up" 2>/dev/null | tr -d ' ')"
    [[ "$up" == "$agent" ]] && return 0
    [[ "$up" =~ ^[0-9]+$ && "$up" -gt 1 ]] || return 1
  done
  return 1
}

out="$(mktemp "${TMPDIR:-/tmp}/cwd-in-use.XXXXXX")" || die "mktemp failed"
trap 'rm -f "$out"' EXIT

# In the background so that $! is lsof's own pid. One machine-wide read; `lsof +D` walks every file.
lsof -a -d cwd -Fcn >"$out" 2>/dev/null &
lsof_pid=$!
wait "$lsof_pid" || die "lsof failed"
[[ -s "$out" ]] || die "lsof printed nothing"
ignored="$ignored$lsof_pid "

pid="" cmd=""
while IFS= read -r line; do
  value="${line:1}"
  case "$line" in
    p*)
      [[ "$value" =~ ^[0-9]+$ ]] || die "unreadable record: $line"
      pid="$value" cmd=""
      ;;
    c*) cmd="$value" ;;
    f*) ;;
    n*)
      [[ -n "$pid" ]] || die "unreadable record: $line"
      [[ "$ignored" == *" $pid "* ]] && continue
      for p in "${paths[@]}"; do
        # Match on a path boundary: /a/wt covers /a/wt/x, never /a/wt2.
        if [[ "$value" == "$p" || "$value" == "$p/"* ]]; then
          if ! is_keep_awake "$pid" "$cmd"; then
            own=""
            is_own "$pid" && own=$'\town'
            printf '%s\t%s\t%s%s\n' "$pid" "$cmd" "$value" "$own"
          fi
          break
        fi
      done
      ;;
    *) die "unreadable record: $line" ;;
  esac
done <"$out"

exit 0
