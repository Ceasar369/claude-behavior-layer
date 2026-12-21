#!/usr/bin/env python3
"""skill-once.py — a skill a session calls again, unchanged since it loaded, is answered "already above", in one line."""

# No session compacts, so a skill's first text stays in its conversation to its end.

import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402

SKILLS = os.path.join(hook.ROOT, ".claude", "skills")


def loaded(transcript: str, name: str) -> float:
    """When NAME's text last entered this conversation, in seconds, or 0."""
    mark, last = re.compile(rb"Base directory for this skill: [^\n]*?/skills/" + re.escape(name.encode()) + rb"(?=\\n|\")"), b""
    try:
        with open(transcript, "rb") as f:
            for line in f:
                if mark.search(line) and b'"isMeta":true' in line:
                    last = line
        return datetime.datetime.fromisoformat(json.loads(last)["timestamp"]).timestamp() if last else 0
    except (OSError, ValueError, KeyError):
        return 0


def changed(name: str) -> float:
    """When any file of the skill last changed."""
    return max((os.path.getmtime(os.path.join(base, f)) for base, _, files in os.walk(os.path.join(SKILLS, name))
                for f in files), default=float("inf"))


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    call = event.get("tool_input") or {}
    name = str(call.get("skill") or "").lstrip("/")
    # A helper's own conversation holds none of its caller's skills.
    if event.get("tool_name") != "Skill" or event.get("agent_id") or not os.path.isdir(os.path.join(SKILLS, name)):
        sys.exit(0)
    if loaded(event.get("transcript_path") or "", name) > changed(name):
        hook.answering = "PreToolUse"
        words = " ".join(str(call.get("args") or "").split())
        hook.done(f"{name} is already above in this conversation, unchanged. Follow it again from its first step"
                  + (f", with these words: {words}" if words else "."))


if __name__ == "__main__":
    main()
