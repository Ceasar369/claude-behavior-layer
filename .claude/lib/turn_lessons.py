#!/usr/bin/env python3
"""turn_lessons.py — the one lesson line a held turn leaves its session.

hooks/turn-shape.py leaves it when it holds a turn. hooks/turn-reminder.py
takes it, once, onto my next message to that session. It sits in
.claude/state/turn-shape/lessons.json, one line per session id. A failure
loses the lesson, never the hold or the message.
"""

import json
import os

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _path() -> str:
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(CLAUDE)
    return os.path.join(project, ".claude", "state", "turn-shape", "lessons.json")


def _read() -> dict:
    try:
        with open(_path(), encoding="utf-8") as f:
            held = json.load(f)
        return held if isinstance(held, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(held: dict) -> None:
    import registry
    registry.write_whole(_path(), json.dumps(held, indent=2) + "\n")


def leave(session_id: str, line: str) -> None:
    """Keep this session's lesson, over any it held before."""
    if not session_id:
        return
    try:
        held = _read()
        held[session_id] = line
        _write(held)
    except Exception:
        pass


def take(session_id: str) -> str:
    """This session's lesson, removed as it is read, or nothing."""
    try:
        held = _read()
        line = held.pop(session_id, "") if session_id else ""
        if line:
            _write(held)
        return line
    except Exception:
        return ""
