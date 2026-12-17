#!/usr/bin/env python3
"""prototype-route.py — while a session holds a prototype subject, my message reaches /4-prototype, word for word."""

# A session picks a skill from my phrasing, so a casual "I prefer v2" would run none, and the family's
# guards lapse. Claude Code lets a hook add a line, never replace my message, so the session makes the call.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import prototypes  # noqa: E402
import registry  # noqa: E402
import typed  # noqa: E402
import warm  # noqa: E402


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    prompt = (event.get("prompt") or "").strip()
    if not prompt or prompt.startswith(("/",) + typed.NOTICES) or prompt == warm.LINE:
        sys.exit(0)
    number = registry.number_of(event.get("session_id") or "")
    subject = prototypes.subject_of(number) if number else ""
    if not subject or prototypes.builds(number, subject):
        sys.exit(0)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": (
            f"You hold the prototype {subject}. My message is about it → "
            "invoke the 4-prototype skill now, with my message as its args, "
            "word for word: nothing added, dropped or retold. Build nothing "
            "outside it. My message is about something else → answer it as "
            "usual."),
    }}))


if __name__ == "__main__":
    main()
