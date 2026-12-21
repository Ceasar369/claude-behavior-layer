#!/usr/bin/env python3
"""turn_lessons.py — the lessons a turn's wording leaves its session, read back with its next message."""
# One file per lesson, in .claude/state/turn-shape/lessons/<session id>/, named by the lesson's own digest:
# two hooks ending one turn together never overwrite each other, and a lesson left twice is kept once.
# A failure loses the lesson, never the turn or the message.

import hashlib
import os

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _folder(session_id: str) -> str:
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(CLAUDE)
    return os.path.join(project, ".claude", "state", "turn-shape", "lessons", session_id)


def leave(session_id: str, *lines: str) -> None:
    """Keep each line as a lesson for this session, each once."""
    if not session_id or "/" in session_id:
        return
    try:
        import registry
        for line in dict.fromkeys(x for x in lines if x):
            registry.write_whole(os.path.join(_folder(session_id), hashlib.sha1(line.encode()).hexdigest() + ".txt"), line)
    except Exception:
        pass


def take(session_id: str) -> str:
    """This session's lessons, oldest first, joined and removed as they are read, or nothing."""
    if not session_id or "/" in session_id:
        return ""
    folder, found = _folder(session_id), []
    try:
        for name in os.listdir(folder):
            if not name.endswith(".txt"):
                continue
            path = os.path.join(folder, name)
            try:
                with open(path, encoding="utf-8") as f:
                    found.append((os.stat(path).st_mtime, name, f.read().strip()))
                os.remove(path)
            except OSError:
                continue
    except OSError:
        return ""
    return " ".join(line for _, _, line in sorted(found) if line)
