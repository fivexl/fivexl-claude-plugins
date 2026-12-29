#!/usr/bin/env bash
# One read-only cursor-agent consult on a pinned model, or a probe of that model.
# cursor-agent takes prompt and attachments only as one stdin stream, which needs a pipeline that
# the worktree guard refuses inline. `auto` is refused: it can route to the caller's own model family.
#
#   cursor-lenses.sh probe --model <id>
#   cursor-lenses.sh run --workspace <abs dir> --model <id> --answer <new file> [--attach <file>]... [--timeout <s>] <prompt-file>

set -uo pipefail
umask 077

work="" child=""

cleanup() {
  if [[ -n "$child" ]] && kill -0 "$child" 2>/dev/null; then
    pkill -P "$child" 2>/dev/null
    kill "$child" 2>/dev/null
  fi
  [[ -z "$work" ]] || rm -rf "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

die() {
  echo "cursor-lenses: $*" >&2
  exit 2
}

usage() {
  sed -n '6,7p' "$0" | sed 's/^# *//' >&2
  exit 2
}

need_value() {
  [[ $# -ge 2 && -n "$2" && "$2" != --* ]] || die "$1 needs a value"
}

check_model() {
  [[ -n "$1" ]] || die "--model is required (cursor-agent --list-models prints the ids)"
  [[ "$1" != auto ]] || die "pin a model id; auto can pick the caller's own model family"
}

# TERM, then KILL after 3 seconds: a child that ignores TERM would make `wait` hang.
stop_child() {
  pkill -P "$child" 2>/dev/null
  kill "$child" 2>/dev/null
  for _ in 1 2 3; do
    kill -0 "$child" 2>/dev/null || return 0
    sleep 1
  done
  pkill -9 -P "$child" 2>/dev/null
  kill -9 "$child" 2>/dev/null
}

# Sets $status, $code, $answered_by and $reason. The input is $work/in, the answer goes to $work/answer.
consult() {
  local workspace=$1 model=$2 left=$3 timed_out=0
  cursor-agent -p --mode ask --trust --workspace "$workspace" --model "$model" \
    --output-format stream-json <"$work/in" >"$work/out" 2>"$work/err" &
  child=$!
  # Polls instead of forking a sleeping watcher, which would hold the caller's stdout open.
  while kill -0 "$child" 2>/dev/null; do
    if [[ $left -le 0 ]]; then
      timed_out=1
      stop_child
      break
    fi
    sleep 1
    left=$((left - 1))
  done
  wait "$child" 2>/dev/null
  code=$?
  child=""

  answered_by=$(python3 -I - "$work/out" "$work/answer" "$work/error" <<'PY'
import json, sys
model, answer, error = "", "", ""
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    try:
        event = json.loads(line)
    except ValueError:
        continue
    if not isinstance(event, dict):
        continue
    if event.get("subtype") == "init":
        model = event.get("model") or model
    if event.get("type") == "result" and not event.get("is_error"):
        answer = str(event.get("result") or "").strip()
    elif event.get("type") == "result":
        error = str(event.get("result") or "").strip()
if error:
    with open(sys.argv[3], "w", encoding="utf-8") as out:
        out.write(error + "\n")
if answer:
    with open(sys.argv[2], "w", encoding="utf-8") as out:
        out.write(answer + "\n")
print(model)
PY
  )
  # Errors are plain text, and a bad model id dumps the whole roster, so keep only the start.
  [[ -e "$work/error" ]] || : >"$work/error"
  reason=$(cat "$work/error" "$work/err" "$work/out" | tr '\n' ' ' | cut -c1-300)

  if [[ $timed_out -eq 1 ]]; then
    status="timed-out"
  elif [[ $code -ne 0 ]]; then
    status="failed"
  elif [[ -s "$work/answer" ]]; then
    status="ok"
  else
    status="empty"
  fi
}

new_work_dir() {
  local root="${TMPDIR:-/tmp}"
  work=$(mktemp -d "${root%/}/fivexl-cursor.XXXXXX") || die "cannot create a temp directory"
}

cmd_probe() {
  local model="" login
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --model) need_value "$@"; model="$2"; shift 2 ;;
      *) usage ;;
    esac
  done
  check_model "$model"

  if ! command -v cursor-agent >/dev/null 2>&1; then
    echo "unavailable cursor-agent: not on PATH"
    return 0
  fi
  login=$(cursor-agent status --format json 2>/dev/null </dev/null)
  if ! [[ "$login" =~ \"isAuthenticated\"[[:space:]]*:[[:space:]]*true ]]; then
    echo "unavailable cursor-agent: not logged in (cursor-agent login)"
    return 0
  fi

  # An empty workspace: a probe must not show the model any code.
  new_work_dir
  mkdir "$work/empty"
  echo "Reply with the word ok." >"$work/in"
  consult "$work/empty" "$model" 60
  if [[ "$status" == ok ]]; then
    echo "ok $model"
  else
    echo "unavailable $model: $status, exit $code: $reason"
  fi
}

cmd_run() {
  local workspace="" model="" answer="" prompt="" timeout=540 file
  local attach=()
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --workspace) need_value "$@"; workspace="$2"; shift 2 ;;
      --model) need_value "$@"; model="$2"; shift 2 ;;
      --answer) need_value "$@"; answer="$2"; shift 2 ;;
      --attach) need_value "$@"; attach+=("$2"); shift 2 ;;
      --timeout) need_value "$@"; timeout="$2"; shift 2 ;;
      --*) usage ;;
      *) [[ -z "$prompt" ]] || die "only one prompt file"; prompt="$1"; shift ;;
    esac
  done
  check_model "$model"
  [[ "$workspace" == /* && -d "$workspace" ]] || die "--workspace must be an existing absolute directory"
  [[ "$answer" == /* ]] || die "--answer must be an absolute path"
  # An old answer must never pass for this run's answer.
  [[ ! -e "$answer" ]] || die "answer file already exists: $answer"
  [[ "$timeout" =~ ^[0-9]+$ ]] || die "--timeout must be whole seconds"
  [[ -n "$prompt" ]] || die "a prompt file is required"
  for file in "$prompt" ${attach[@]+"${attach[@]}"}; do
    [[ -f "$file" && -r "$file" ]] || die "not readable: $file"
  done
  command -v cursor-agent >/dev/null 2>&1 || die "cursor-agent not on PATH"

  new_work_dir
  cat "$prompt" >"$work/in"
  for file in ${attach[@]+"${attach[@]}"}; do
    printf '\n\n--- attached: %s ---\n' "$(basename "$file")" >>"$work/in"
    cat "$file" >>"$work/in"
  done

  consult "$workspace" "$model" "$timeout"
  if [[ "$status" != ok ]]; then
    echo "$status $model: exit $code: $reason"
    return 1
  fi
  cp "$work/answer" "$answer" || die "cannot write $answer"
  echo "ok $model: answered by ${answered_by:-unknown}: $answer"
}

command -v python3 >/dev/null 2>&1 || die "python3 not on PATH"
case "${1:-}" in
  probe) shift; cmd_probe "$@" ;;
  run) shift; cmd_run "$@" ;;
  *) usage ;;
esac
