#!/usr/bin/env python3
"""wave-open.py — while a session's clarify wave is open, my message reaches it with the wave named, so I can answer in chat."""

# Without it, a wave I answered, or moved on from, in chat stays on my page unfolded.
# A failure says nothing: this runs on every message of every session.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import registry  # noqa: E402
import typed  # noqa: E402
import waves  # noqa: E402


def line(prompt: str, session_id: str) -> str:
    """The line my message carries, or nothing."""
    if not typed.mine(prompt) or prompt.startswith("/clarify-items"):
        return ""
    number = registry.number_of(session_id)
    if not number or not os.path.isdir(os.path.join(registry.folder(number), registry.WAVES)):
        return ""
    wave, head, left = waves.open_wave(number)
    if not wave or " ".join(prompt.split()) == waves.typed(head):
        return ""
    turn = f"Before anything else, run `{waves.then(head)}` through the Skill tool, as Send would"
    if head.get("sent"):
        return f"Wave {wave} was sent on my page, and never folded. {turn}: it folds what I sent."
    waits = (f"Wave {wave} waits on my page, unanswered there: {'; '.join(left)}." if left
             else f"Wave {wave} waits on my page, every item drafted there, unsent.")
    return (f"{waits} Does my message answer all of it, some, or none? {turn}. "
            "clarify-items Step 1 judges my message against the wave.")


def main() -> None:
    try:
        event = json.load(sys.stdin)
        said = line((event.get("prompt") or "").strip(), event.get("session_id") or "")
    except Exception:
        sys.exit(0)
    if said:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit", "additionalContext": said}}))


if __name__ == "__main__":
    main()
