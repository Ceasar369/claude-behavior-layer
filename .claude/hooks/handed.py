#!/usr/bin/env python3
"""handed.py — a turn handing me words for a session its seat drives, or for my co-founder, is held once."""

# A driven session's words are typed by its seat, never handed to me: team-drive's SKILL.md rules it.
# What my co-founder and I settle is an almanac open point, as talking.md rules, never a message.
# A turn held once ends the second time, so it never loops.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
from sentences import UNSEEN, SEND_TO, outside  # noqa: E402

# The hand-off shape: "Send to session NN."
SHAPE = re.compile(rf"\b{SEND_TO}\b")
# A move giving my hands a send: "Action: on 1100, send session NN the fixes."
MOVE = re.compile(r"^\W*Action:([^\n]*)$", re.M | re.I)
SEND = re.compile(r"\b(?:send|paste|type)\b", re.I)
SESSION = re.compile(r"\bsession (\d{2})\b", re.I)
# A stop is mine to give, unless my drive already gave it.
STOP = re.compile(r"\bstop\b", re.I)
# A press on a session's own wave or page is mine: "session NN's wave 1".
PRESS = re.compile(r"\bsession (\d{2})['’]s (?:wave|page)\b", re.I)
# The marker opening a copy block, as talking.md lays one out.
COPY = "START COPY"
# A section's bold label, alone on its line; Done and Running report, and hand nothing.
LABEL = re.compile(r"^\s*\*\*([^*\n]+)\*\*\s*$")
REPORTS = {"done", "running"}
# Words for my co-founder: a move sending them, or a copy block under a line naming them its reader.
CO_FOUNDER = re.compile(
    r"^\**Action:(?![^\n]*\b(?:send|paste|type) (?:to )?session \d)[^\n]*\b(?:send|e-?mail|text|message|forward|paste)\b"
    r"(?:[^.\n]*\b(?:to|for))? your co-founder\b(?!['’]s)"
    r"|^[^\n]*\bco-founder\b[^\n]*\n\s*▼*\s*START COPY", re.M | re.I)


def told(said: str) -> str:
    """A turn's lines that may hand me words: all but its fences, copy blocks, Done and Running."""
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
    if hook.again(event):
        sys.exit(0)
    if CO_FOUNDER.search(event.get("last_assistant_message") or ""):
        print(json.dumps({"decision": "block", "reason":
            "Your turn hands me words for my co-founder. What we must settle is an open point of the almanac, on "
            "its flow, never a message: talking.md, \"What my co-founder and I settle goes to the almanac\". Open "
            "each there, and drop the words. My own words asked for a message settling nothing → it stays. "
            f"{UNSEEN}"}))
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
        f"Drop the hand-off and its copy block. {UNSEEN}"}))


if __name__ == "__main__":
    main()
