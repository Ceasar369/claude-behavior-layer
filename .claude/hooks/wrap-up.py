#!/usr/bin/env python3
"""wrap-up.py — a working session past its handover threshold is told to wrap up its turn."""

# A session working one long turn never finishes, so nothing could hand it over; its words ride
# beside a tool's result, so nothing interrupts it and no turn is spent.
# A subagent's call is passed over: its session's context moves only once the subagent answers.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import context  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict) or event.get("agent_id"):
        sys.exit(0)
    got = context.last(event.get("transcript_path") or "")
    pct = context.share(*got) if got else 0
    # Every tool call runs this, so no seat's record is read under the threshold.
    if pct < (limit := context.threshold()):
        sys.exit(0)
    held = registry.entries()
    nn = registry.number_of(event.get("session_id") or "", held)
    if not nn:
        sys.exit(0)
    past = f"Your context is at {pct}%, past {limit}%. Finish the step you are on, then "
    if by := successor.driven(nn, held):
        words = past + f"end your turn, and say why. Session {by} drives you, and hands you over."
    elif successor.driving(nn, held):
        words = past + "hand yourself over, as `team-drive` Step 6 says. Never mid-turn."
    else:
        words = past + "end your turn, and say why. Your seat then hands itself over, once I pause: ask me nothing for it. " \
            "Building by a checklist, run `session-handover` yourself instead, once your line is green."
    words += " Inside a group's close, keep your seat, and say your percent once."
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": event.get("hook_event_name") or "PostToolUse",
        "additionalContext": words}}))


if __name__ == "__main__":
    main()
