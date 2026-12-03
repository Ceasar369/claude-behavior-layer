#!/usr/bin/env python3
"""handed.py — a turn handing me words for a session its seat drives is held once.

A Stop hook, on every turn's end, with no skill behind it. A seat drives
the sessions it took, lib/successor.py's taken(). Their words are typed
by the seat, never handed to me, as .claude/skills/session-control/SKILL.md
rules at its opening.

    held:   "Send to session 05." above a copy block, the seat driving 05.
    held:   "Action: paste the message above into session 05's pane."
    held:   a copy block, and session 05 named anywhere in the turn,
            under any move: a Ruling, an Answer. A name inside a
            fence or the copy block, or under Done or Running, hands nothing.
    passes: "Action: type `/9-session-stop` in session 05." A stop is mine.
    passes: "Action: on 1100, agree session 05's wave 1, then Send."
            A press on its own wave or page is mine, never its words.
    passes: any of these, for a session the seat does not drive.

A turn held once ends the second time, so it never loops.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import registry  # noqa: E402
import successor  # noqa: E402
from sentences import outside  # noqa: E402

# The hand-off shape: "Send to session 05."
SHAPE = re.compile(r"\bSend to session (\d{2})\b")
# A move giving my hands a send: "Action: on 1100, send session 05 the fixes."
MOVE = re.compile(r"^\W*Action:([^\n]*)$", re.M | re.I)
SEND = re.compile(r"\b(?:send|paste|type)\b", re.I)
SESSION = re.compile(r"\bsession (\d{2})\b", re.I)
# A stop is mine to give, unless my drive already gave it.
STOP = re.compile(r"9-session-stop|reaper|\bstop\b", re.I)
# A press on a session's own wave or page is mine: "session 05's wave 1".
PRESS = re.compile(r"\bsession (\d{2})['’]s (?:wave|page)\b", re.I)
# The marker opening a copy block, as talking.md lays one out.
COPY = "START COPY"
# A section's bold label, alone on its line; Done and Running report, and hand nothing.
LABEL = re.compile(r"^\s*\*\*([^*\n]+)\*\*\s*$")
REPORTS = {"done", "running"}


def told(said: str) -> str:
    """A turn's lines that may hand me words: all but its fences, its copy
    blocks, and its Done and Running sections, each up to the next label."""
    out, report = [], False
    for line in outside(said):
        if m := LABEL.match(line):
            report = m.group(1).strip().lower() in REPORTS
        if not report:
            out.append(line)
    return "\n".join(out)


def handed(said: str) -> set:
    """The sessions whose words a turn hands me to send."""
    found = set(SHAPE.findall(said))
    if COPY in said:
        found |= set(SESSION.findall(told(said)))
    for line in MOVE.findall(said):
        if SEND.search(line) and not STOP.search(line):
            found |= set(SESSION.findall(line)) - set(PRESS.findall(line))
    return found


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if event.get("stop_hook_active"):
        sys.exit(0)
    me = registry.number_of(event.get("session_id") or "", registry.entries())
    if not me:
        sys.exit(0)
    them = sorted(handed(event.get("last_assistant_message") or "") & set(successor.taken(me)))
    if not them:
        sys.exit(0)
    names = " and ".join(them)
    print(json.dumps({"decision": "block", "reason":
        f"You drive session{'s' if len(them) > 1 else ''} {names}. Type its words yourself, with "
        f"`python3 .claude/tools/panes.py say --to NN --line \"…\"`, and show them under Done. "
        "Drop the hand-off and its copy block. Then end your turn."}))


if __name__ == "__main__":
    main()
