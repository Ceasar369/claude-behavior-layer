"""sendnow.py — a line typed into a working session, read at once rather than once its running call ends.

Claude Code holds a typed line until the tool calls running end. Its
send-now key, Ctrl+X Ctrl+S, moves a running command or subagent to the
background, where it runs on, and hands the session its queued lines in
the same turn. On 3 December my words waited behind session 32's own
foreground wait until I pressed Escape, which ended that call.

The key cuts an answer the session is only writing. So after() presses it
NOW seconds after the line, and only while all of this holds, read from
the session's conversation: the line is still queued, a call runs, and
every running call is one the key moves, MOVES. Never for a slash
command, which waits for its turn's end.

lib/panes.py's say() calls it after each line it sends, so panes.py say,
my pages and my timers all do. Imported, never run.
"""

import os
import threading
import time

import registry

# Seconds a line waits before its key: a call this short delivers it itself.
NOW = 3
# The calls the key moves to the background: a shell command, a subagent.
MOVES = {"Bash", "Agent", "Task"}


def plain(text) -> str:
    return " ".join(str(text or "").split())


def waits(records: list, line: str) -> bool:
    """Whether `line` is still queued behind calls the key moves, in a
    conversation's RECORDS."""
    queued, calls = [], {}
    for d in records:
        if d.get("isSidechain"):
            continue
        if d.get("type") == "queue-operation":
            said = plain(d.get("content"))
            if d.get("operation") == "enqueue":
                queued.append(said)
            elif said in queued:
                queued.remove(said)
            elif queued and not said:
                queued.pop(0)
            continue
        content = (d.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                calls[b.get("id")] = b.get("name")
            elif isinstance(b, dict) and b.get("type") == "tool_result":
                calls.pop(b.get("tool_use_id"), None)
    return plain(line) in queued and bool(calls) and set(calls.values()) <= MOVES


def busy(pane: str) -> dict:
    """The working session whose pane this is, its record, or {}."""
    live = registry.claude_records()
    return next((r for r in registry.entries().values() if r.get("pane") == pane
                 and (live.get(r.get("session_id")) or {}).get("status") == "busy"), {})


def after(pane: str, line: str):
    """The key, NOW seconds on, in a thread of its own, returned: None when
    the line needs none."""
    path = "" if line.startswith("/") else busy(pane).get("transcript", "")
    if not os.path.isfile(path):
        return None

    def run() -> None:
        import panes  # panes imports this module
        time.sleep(NOW)
        if waits(registry.tail(path), line):
            panes.press(pane, "send-now")
    t = threading.Thread(target=run)
    t.start()
    return t
