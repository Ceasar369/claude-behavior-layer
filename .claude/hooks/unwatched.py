#!/usr/bin/env python3
"""unwatched.py — a seat ending its turn with no wait on what it drives or follows gets one, armed for it."""

# Without its one wait, nothing wakes the seat when what it drives finishes or sits idle.
# `arm` is settings.json's. Bare, a session started on older settings is held once instead.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import follow  # noqa: E402
import handover  # noqa: E402
import ports  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
from sentences import UNSEEN  # noqa: E402

WAIT = "transcript.py wait"


def waits(pid: int) -> list:
    """What each wait under Claude Code process `pid` covers: the numbers it names, or None for all."""
    procs, found = ports.table(), []
    for p, (parent, command) in procs.items():
        # A wait for helpers, --all, covers no drive and no follow.
        if WAIT not in command or " --all" in command.split(WAIT, 1)[1]:
            continue
        seen = set()
        while parent and parent not in seen:
            if parent == pid:
                named = re.findall(r"(?<=\s)(\d{1,2})(?=\s|$)", command.split(WAIT, 1)[1].split(" --", 1)[0])
                found.append({f"{int(n):02d}" for n in named} or None)
                break
            seen.add(parent)
            parent = procs.get(parent, (0, ""))[0]
    return found


def began(transcript: str):
    """When the transcript's last turn began, or None; the whole file is read only past its tail."""
    if not os.path.isfile(transcript):
        return None
    for records in (registry.tail(transcript), transcripts.records(transcript)):
        found = None
        for d in records:
            if transcripts.opener(d):
                found = d
        if found:
            return transcripts.moment(found)
    return None


def handing_over(me: str, transcript: str) -> bool:
    """Whether seat ME saved its newest copy for a successor this turn."""
    names = handover.copies(me)
    if not names:
        return False
    try:
        saved = os.path.getmtime(os.path.join(registry.folder(me), handover.HANDOVERS, names[-1]))
    except OSError:
        return False
    at = began(transcript)
    return at is not None and saved >= at.timestamp()


def arm(session_id: str) -> None:
    """Becomes the seat's one wait, under the same Claude process: its exit 2 wakes the seat, asyncRewake's way."""
    os.environ["CLAUDE_CODE_SESSION_ID"] = session_id
    tool = os.path.join(registry.ROOT, ".claude", "tools", "transcript.py")
    os.execv(sys.executable, [sys.executable, tool, "wait", "--awake", "--rewake"])


def main() -> None:
    arms = sys.argv[1:] == ["arm"]
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if not arms and event.get("stop_hook_active"):
        sys.exit(0)
    held = registry.entries()
    me = registry.number_of(event.get("session_id") or "", held)
    if not me or drive.state(me) == "paused" or handover.progress(me).get("step") in handover.STEPS:
        sys.exit(0)
    live = registry.claude_records()
    watched = successor.watching(me, held)
    running = [n for n in watched if held[n].get("session_id") in live]
    # One driven that stopped while this turn ran, its last wait already over: only the next wait tells it.
    running += [n for n, r in sorted(successor.taken(me).items())
                if n != me and n not in watched and not follow.same(r, held.get(n), n)]
    if not running:
        sys.exit(0)
    mine = live.get(held[me].get("session_id")) or {}
    if not mine.get("pid"):
        sys.exit(0)
    covers = waits(int(mine["pid"]))
    named = {c for got in covers if got for c in got}
    uncovered = [] if None in covers else [n for n in running if n not in named]
    if not uncovered or handing_over(me, event.get("transcript_path") or held[me].get("transcript", "")):
        sys.exit(0)
    if arms:
        arm(event["session_id"])
    them = " and ".join(uncovered)
    print(json.dumps({"decision": "block", "reason":
                      f"You drive or follow session{'s' if len(uncovered) > 1 else ''} {them}, and no wait covers "
                      f"{'them' if len(uncovered) > 1 else 'it'}. Arm your one wait now, in the background: "
                      f"`{successor.WAIT}`. {UNSEEN}"}))


if __name__ == "__main__":
    main()
