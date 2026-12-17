#!/usr/bin/env python3
"""prototype-hold.py — a session holds a prototype subject the moment it writes a generation, and ends no turn on a round its check never read, or refused."""

# A write is the first trigger, so nothing is typed and no turn is spent. A turn's end is the second: a round
# shows on my Prototype tab, whatever way it came, so every way to show me one passes here.

import io
import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402

PATTERN = rf"/code/prototypes/({prototypes.SUBJECT.pattern})/g\d+\.json$"


def drawing(event: dict) -> bool:
    """Whether an agent this session sent still runs: its turn ends on a wait, and its round shows later."""
    import transcripts
    import wake
    rec = registry.claude_records().get(event.get("session_id"))
    return bool(rec) and any("asked" in call  # an Agent call's own key
                             for call in transcripts.thread(event.get("transcript_path") or "").running(wake.started(rec)))


def stopped(event: dict) -> None:
    import prototype_shown
    number = registry.number_of(event.get("session_id") or "")
    if not number or not prototype_shown.answers_for(number) or drawing(event):
        return
    if why := prototype_shown.holds(number, hook.again(event)):
        print(json.dumps({"decision": "block", "reason": why}))


def main() -> None:
    said = sys.stdin.read()
    try:
        event = json.loads(said)
    except ValueError:
        sys.exit(0)
    if isinstance(event, dict) and event.get("hook_event_name") == "Stop":
        return stopped(event)
    sys.stdin = io.StringIO(said)
    found, event = hook.written(PATTERN)
    number = registry.number_of(event.get("session_id", ""))
    if number and found.group(1) not in prototypes.TAKEN:
        prototypes.hold(number, found.group(1))


if __name__ == "__main__":
    main()
