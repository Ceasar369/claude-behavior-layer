#!/usr/bin/env python3
"""chrome-steps.py — a turn handing me steps in my Chrome, or asking me what a dashboard shows, is held once."""

# A step in my Chrome is session-chrome's, never mine, as talking.md rules; a piece a session can read, it reads.
# A link inside a copy block is text I paste, never a step. A turn held once ends the second time.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import transcripts  # noqa: E402
from sentences import UNSEEN, outside  # noqa: E402

# A web address, or a bare site and its path: "login.example.com/device". An email's domain is none.
ADDRESS = re.compile(r"\bhttps?://[^\s)>\"'`*]+|(?<![@\w.-])(?:[a-z0-9-]+\.)+(?:com|ca|net|org|io|dev|app)\b"
                     r"(?:/[^\s)>\"'`*]*)?", re.I)
# This Mac's own pages, mine to read: 1100 and band 00's.
OURS = re.compile(r"(?:localhost|127\.0\.0\.1)(?::\d+)?|\b1100\b|sessions dashboard", re.I)
# A tab I would open.
TAB = re.compile(r"\b(?:in|open) (?:a |any |the same |a fresh |a new )?(?:fresh |new )?tab\b", re.I)
# What a clicking session cannot take: it stays in my hands, whole.
HANDS = re.compile(r"\b(?:passkey|phone|agreement|real person)\b", re.I)
# What stays in my hands as its last press alone.
LAST_PRESS = re.compile(r"\b(?:password|card|delet\w*)\b", re.I)
# A turn already giving the steps to a clicking session.
CLICKING = re.compile(r"session-chrome|clicks in your Chrome|clicking session", re.I)
# A dashboard an Answer asks me to read: what it shows. Our own Dashboard's look is mine to rule.
DASHBOARD = re.compile(r"\bdashboards?\b", re.I)
READ = re.compile(r"\b(?:shows?|says?|reads?|records?|lists?|values?|displays?)\b", re.I)


def addresses(text: str) -> list:
    """Each web address TEXT names, but this Mac's own."""
    return [m.group(0).rstrip(".,;:") for m in ADDRESS.finditer(text) if not OURS.search(m.group(0))]


def handed(text: str) -> list:
    """Each web address, tab or dashboard the turn's move hands me, outside its copy blocks, or none."""
    text = "\n".join(outside(text))
    move = transcripts.move(text)
    kind = (re.match(r"\w+", move) or [""])[0].lower()
    if CLICKING.search(text):
        return []
    if kind == "answer":
        found = addresses(move) + ([m.group(0) for m in DASHBOARD.finditer(OURS.sub("", move))]
                                   if READ.search(move) else [])
    elif kind == "action" and not HANDS.search(text):
        found = addresses(text) + [m.group(0) for m in TAB.finditer(text)]
    else:
        return []
    return list(dict.fromkeys(found))


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict) or hook.again(event):
        sys.exit(0)
    text = event.get("last_assistant_message") or ""
    found = handed(text)
    if not found:
        return
    press = LAST_PRESS.search("\n".join(outside(text)))
    last = (f" Only its last press, the {press.group(0).lower()}, stays mine: run `session-chrome` "
            "up to it, and leave that press alone to me.") if press else ""
    print(json.dumps({"decision": "block", "reason": (
        f"Your move hands me steps in my Chrome: {', '.join(found)}. A step in my Chrome is "
        "`session-chrome`'s, and a dashboard's value is yours to read: run `session-chrome`, "
        f"and take them yourself.{last} talking.md's Your move names what stays "
        f"in my hands. {UNSEEN}")}))


if __name__ == "__main__":
    main()
