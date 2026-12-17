#!/usr/bin/env python3
"""prototype-builder.py — my words, or a mission, move a winner's builder."""

# A builder marked only by a session remembering prototype.py build leaves built winners unmarked.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import prototypes  # noqa: E402
import typed  # noqa: E402
import warm  # noqa: E402


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict) or not os.path.isdir(prototypes.APP):
        sys.exit(0)
    prompt = (event.get("prompt") or "").strip()
    if not prompt or prompt.startswith(("/",) + typed.NOTICES) or prompt == warm.LINE:
        sys.exit(0)
    moved = prototypes.told(prompt, event.get("session_id") or "")
    if not moved:
        sys.exit(0)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": " ".join(
            f"{f'Session {nn}' if nn else 'This session'} is now the builder of the winner {subject}: "
            f"once all of it is live, its builder runs /prototype-remove {subject}."
            for subject, nn in moved),
    }}))


if __name__ == "__main__":
    main()
