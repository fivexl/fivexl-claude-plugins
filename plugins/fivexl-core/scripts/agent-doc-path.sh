#!/usr/bin/env bash
# Print a fresh absolute path for a document: a grill-me plan, a handoff or a review record.
#
#   agent-doc-path.sh plan|handoff|review [<slug>]
#
# In Claude Code (CLAUDE_CODE_SESSION_ID set): ~/.agents/claude/<project>/<YYYY-MM-DD>/, which
# survives a reboot. Elsewhere: the OS temp directory. Creates the directory, never the file.

set -uo pipefail

die() {
  echo "agent-doc-path: $*" >&2
  exit 2
}

# The file-writing tool on Windows needs C:/..., not the /c/... that Git Bash uses.
show() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi
}

new_uuid() {
  uuidgen 2>/dev/null ||
    python3 -c 'import uuid; print(uuid.uuid4())' 2>/dev/null ||
    python -c 'import uuid; print(uuid.uuid4())' 2>/dev/null
}

kind="${1:-}"
case "$kind" in
  plan|handoff|review) ;;
  *) die "usage: agent-doc-path.sh plan|handoff|review [<slug>]" ;;
esac
slug="$(printf '%s' "${2:-}" | tr '[:upper:]' '[:lower:]' | LC_ALL=C tr -cs 'a-z0-9' '-' | sed 's/^-*//; s/-*$//' | cut -c1-40)"
slug="${slug%-}"

if [[ -z "${CLAUDE_CODE_SESSION_ID:-}" ]]; then
  tmp="${TMPDIR:-${TEMP:-/tmp}}"
  [[ "$tmp" == / ]] || tmp="${tmp%/}"
  [[ -d "$tmp" ]] || die "temp directory does not exist: $tmp"
  uuid="$(new_uuid | tr '[:upper:]' '[:lower:]')"
  [[ -n "$uuid" ]] || die "cannot make a uuid: neither uuidgen nor python works"
  show "$tmp/fivexl-$kind-$uuid.md"
  exit 0
fi

# The first `worktree` record is the primary checkout, so all worktrees of a repo share one project
# directory. This also holds in a submodule, where the common dir's parent would be `.git/modules`.
if primary="$(git worktree list --porcelain 2>/dev/null | sed -n '1s/^worktree //p')" && [[ -n "$primary" ]]; then
  project="$(basename "$primary")"
else
  project="$(basename "$PWD")"
fi
[[ -n "$project" && "$project" != / ]] || die "cannot name the project from $PWD"

# One clock read, so a call at midnight cannot pair one day's directory with the next day's time.
read -r day hhmm < <(date '+%Y-%m-%d %H%M')
dir="$HOME/.agents/claude/$project/$day"
mkdir -p "$dir" || die "cannot create $dir"

# A review record has a patch beside it, so a stem with either file is taken.
base="$dir/$hhmm-$kind-${CLAUDE_CODE_SESSION_ID:0:8}${slug:+-$slug}"
stem="$base"
n=2
while [[ -e "$stem.md" || -e "$stem.patch" ]]; do
  stem="$base-$n"
  n=$((n + 1))
done
show "$stem.md"
