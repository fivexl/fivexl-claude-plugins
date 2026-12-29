#!/usr/bin/env python3
"""Print the PR URLs a session created with `gh pr create`, one per line.

Usage: session-prs.py <transcript.jsonl | claude-session-id>

Only a successful `gh pr create` call's own result counts: prose, `--help`, and
URLs printed by other commands are ignored, so the handoff can trust the list.
Exit 0 with possibly empty output; unreadable file or unknown format exits 2
with the reason on stderr.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Iterator

# `gh` in command position: start, after a shell separator, or after `rtk`/env prefixes.
CREATE_RE = re.compile(
    r"(?:^|[;&|(\n]|\$\()\s*(?:[A-Za-z_]\w*=\S*\s+)*(?:rtk\s+)?(?:command\s+)?gh\s+pr\s+create\b"
)
SEGMENT_END_RE = re.compile(r"&&|\|\||[;|\n]")
PR_URL_RE = re.compile(r"https?://[A-Za-z0-9.-]+(?::\d+)?/[\w.-]+/[\w.-]+/pull/\d+\b")
EXIT_CODE_RES = (
    re.compile(r"Process exited with code (\d+)"),
    re.compile(r'"exit_code"\s*:\s*(\d+)'),
)
JS_CMD_RE = re.compile(r'\bcmd\s*:\s*("(?:\\.|[^"\\])*")')
CODEX_TYPES = {"session_meta", "response_item", "event_msg", "turn_context"}
CODEX_SHELL_CALLS = {"exec_command", "shell", "container.exec", "local_shell"}


class FormatError(Exception):
    pass


def home() -> Path:
    return Path(os.path.expanduser("~"))


def iter_jsonl(path: str | os.PathLike) -> Iterator[dict]:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


def claude_transcript(session_id: str, root: Path | None = None) -> Path | None:
    """Find ``<session-id>.jsonl`` under ~/.claude/projects."""
    root = root or (home() / ".claude" / "projects")
    if not session_id or not root.exists():
        return None
    target = f"{session_id}.jsonl"
    matches = [p for p in root.rglob("*.jsonl") if p.name == target]
    if not matches:
        return None
    return max(matches, key=lambda p: p.stat().st_mtime)


def runs_pr_create(command: str) -> bool:
    for m in CREATE_RE.finditer(command):
        rest = command[m.end():]
        end = SEGMENT_END_RE.search(rest)
        args = (rest[: end.start()] if end else rest).split()
        if "--help" not in args and "-h" not in args:
            return True
    return False


def argv_to_command(argv) -> str:
    if isinstance(argv, str):
        return argv
    if not isinstance(argv, list):
        return ""
    argv = [str(a) for a in argv]
    if len(argv) >= 3 and argv[-2] in ("-c", "-lc"):
        return argv[-1]
    return shlex.join(argv)


def text_of(content) -> str:
    """Flatten a tool result (string, or list of text / input_text blocks)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(b.get("text", "") if isinstance(b, dict) else b) for b in content)
    return ""


def exited_zero(output: str) -> bool:
    codes = [int(c) for rx in EXIT_CODE_RES for c in rx.findall(output)]
    return bool(codes) and all(c == 0 for c in codes)


def detect(path: str) -> str:
    for obj in iter_jsonl(path):
        if not isinstance(obj, dict):
            continue
        if obj.get("type") in CODEX_TYPES:
            return "codex"
        if obj.get("type") in ("user", "assistant") and isinstance(obj.get("message"), dict):
            return "claude"
        if "type" not in obj and obj.get("role") and isinstance(obj.get("message"), dict):
            raise FormatError("cursor agent transcript records tool calls but no tool results")
    raise FormatError("no Claude Code or Codex records found")


def claude_pairs(path: str):
    calls = {}
    for obj in iter_jsonl(path):
        content = (obj.get("message") or {}).get("content") if isinstance(obj, dict) else None
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == "Bash":
                calls[block.get("id")] = str((block.get("input") or {}).get("command", ""))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                if not block.get("is_error"):
                    yield calls[block["tool_use_id"]], text_of(block.get("content"))


def codex_call_command(payload: dict) -> list[str]:
    if payload.get("type") == "custom_tool_call":
        # JS `exec` cell: pull each tools.exec_command({cmd:"..."}) string out.
        commands = []
        for literal in JS_CMD_RE.findall(str(payload.get("input", ""))):
            try:
                commands.append(json.loads(literal))
            except ValueError:
                continue
        return commands
    if payload.get("name") not in CODEX_SHELL_CALLS:
        return []
    try:
        args = json.loads(payload.get("arguments") or "{}")
    except ValueError:
        return []
    if not isinstance(args, dict):
        return []
    return [argv_to_command(args.get("cmd") or args.get("command"))]


def codex_pairs(path: str):
    calls = {}
    for obj in iter_jsonl(path):
        payload = obj.get("payload") if isinstance(obj, dict) else None
        if not isinstance(payload, dict):
            continue
        kind = payload.get("type")
        item = payload.get("item")
        if kind == "item_completed" and isinstance(item, dict) and item.get("type") == "CommandExecution":
            if item.get("exit_code") == 0 and item.get("status") == "completed":
                yield argv_to_command(item.get("command")), str(item.get("aggregated_output") or item.get("stdout") or "")
        elif kind in ("function_call", "custom_tool_call"):
            calls[payload.get("call_id")] = codex_call_command(payload)
        elif kind in ("function_call_output", "custom_tool_call_output") and payload.get("call_id") in calls:
            output = text_of(payload.get("output"))
            if exited_zero(output):
                for command in calls[payload["call_id"]]:
                    yield command, output


def session_prs(path: str) -> list[str]:
    try:
        with open(path, "rb"):
            pass
    except OSError as exc:
        raise FormatError(f"cannot read {path}: {exc.strerror or exc}") from exc
    pairs = claude_pairs if detect(path) == "claude" else codex_pairs
    urls: list[str] = []
    for command, output in pairs(path):
        if runs_pr_create(command):
            urls.extend(u for u in PR_URL_RE.findall(output) if u not in urls)
    return urls


def resolve(arg: str) -> str:
    if os.path.exists(arg) or os.sep in arg or arg.endswith(".jsonl"):
        return arg
    found = claude_transcript(arg)
    return str(found) if found else arg


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: session-prs.py <transcript.jsonl | claude-session-id>", file=sys.stderr)
        return 2
    try:
        urls = session_prs(resolve(argv[1]))
    except FormatError as exc:
        print(f"session-prs: {exc}", file=sys.stderr)
        return 2
    for url in urls:
        print(url)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
