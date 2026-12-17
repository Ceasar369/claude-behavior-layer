"""sendnow.py — a line typed into a working session, read at once rather than once its running call ends."""
# Claude Code holds a typed line until the running tool calls end. Its send-now key, Ctrl+X Ctrl+S,
# moves a running command or subagent to the background and hands the session its queued lines in the same turn.
# The key cuts an answer the session is only writing, so after() presses it NOW seconds after the line,
# and only while the line is still queued, a call runs, and every running call is one the key moves, MOVES.
# Never for a slash command, which waits for its turn's end.
# Never while a dialog shows in the pane: the key would answer it. It is held, looked at every LOOK seconds,
# and pressed once the dialog goes; a dialog still there after HOLD seconds keeps it unpressed.
# lib/panes.py's say() calls it after each line it sends.

import os
import threading
import time

import registry
import transcripts

# Seconds a line waits before its key: a call this short delivers it itself.
NOW = 3
# The calls the key moves to the background: a shell command, a subagent.
MOVES = {"Bash", "Agent", "Task"}
# Seconds between looks at a pane a dialog holds.
LOOK = 1
# Seconds the key is held behind a dialog, at most. A session's command
# typing the line waits on this thread, and never passes 60 seconds.
HOLD = 50


def plain(text) -> str:
    return " ".join(str(text or "").split())


def waits(records: list, line: str) -> bool:
    """Whether `line` is still queued behind calls the key moves, in a conversation's RECORDS."""
    queued, calls = [], {}
    for d in records:
        if d.get("isSidechain"):
            continue
        if d.get("type") == "queue-operation":
            transcripts.queued(queued, d.get("operation"), d.get("content"))
            continue
        content = (d.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                calls[b.get("id")] = b.get("name")
            elif isinstance(b, dict) and b.get("type") == "tool_result":
                calls.pop(b.get("tool_use_id"), None)
    return plain(line) in map(plain, queued) and bool(calls) and set(calls.values()) <= MOVES


def busy(pane: str) -> dict:
    """The working session whose pane this is, its record, or {}."""
    live = registry.claude_records()
    return next((r for r in registry.entries().values() if r.get("pane") == pane
                 and (live.get(r.get("session_id")) or {}).get("status") == "busy"), {})


def asking(session_id: str) -> bool:
    """Whether a dialog waits in the session's pane: Claude Code's status "waiting", read fresh."""
    return (registry.claude_records(fresh=True).get(session_id) or {}).get("status") == "waiting"


def after(pane: str, line: str):
    """The key, NOW seconds on, in a thread of its own; None when the line needs none."""
    mine = {} if line.startswith("/") else busy(pane)
    path = mine.get("transcript", "")
    if not os.path.isfile(path):
        return None

    def run() -> None:
        import panes  # panes imports this module
        time.sleep(NOW)
        until = time.monotonic() + HOLD
        while asking(mine.get("session_id", "")):
            if time.monotonic() >= until:
                return
            time.sleep(LOOK)
        if waits(registry.tail(path), line):
            panes.press(pane, "send-now")
    t = threading.Thread(target=run)
    t.start()
    return t
