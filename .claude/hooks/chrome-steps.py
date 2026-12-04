#!/usr/bin/env python3
"""chrome-steps.py — a turn handing me steps in my Chrome is held once.

A Stop hook, on every turn's end, with no skill behind it. A step in my
Chrome is drive-chrome's, never mine, as .claude/rules/talking.md rules:
only a password, a passkey, a card, my phone's approval, an agreement in
my name, a delete, or a send a real person reads stays in my hands. On
27 November session 30 handed me two sign-in codes to type at
login.example.com/device; a session driving my Chrome could have.

    held:   an Action move, its turn naming login.example.com/device
    held:   an Action move, its turn saying "open it in a fresh tab"
    passes: "Action: press Launch on 1100."
    passes: a turn saying a session drives or clicks in my Chrome, or naming drive-chrome
    held:   "Action: press Send the message", its email read by nobody but me
    passes: a step that needs my password, passkey, card, phone, agreement,
            a delete, or a send a real person reads

Only an Action move is read: a Ruling, an Answer or a Wait hands me no
step. 1100's own pages are mine to read, and pass. A turn held once ends
the second time, so it never loops.
"""

import json
import re
import sys

# A web address, or a bare site and its path: "login.example.com/device".
ADDRESS = re.compile(r"\bhttps?://[^\s)>\"'`*]+|\b(?:[a-z0-9-]+\.)+(?:com|ca|net|org|io|dev|app)(?:/[^\s)>\"'`*]*)?", re.I)
# This Mac's own pages, mine to read: 1100 and band 00's.
OURS = re.compile(r"(?:localhost|127\.0\.0\.1)(?::\d+)?|\b1100\b", re.I)
# A tab I would open.
TAB = re.compile(r"\b(?:in|open) (?:a |any |the same |a fresh |a new )?(?:fresh |new )?tab\b", re.I)
# What a clicking session cannot take: it stays in my hands.
HANDS = re.compile(r"\b(?:password|passkey|card|phone|agreement|delet\w*|real person)\b", re.I)
# A turn already giving the step to a clicking session.
CLICKING = re.compile(r"drive-chrome|(?:clicks in|drives) your Chrome|clicking session", re.I)
# The move's label, then its first words.
MOVE = re.compile(r"\*\*Your move\*\*\s*\n+\s*(\w+)", re.I)


def handed(text: str) -> list:
    """Each web address or tab an Action move's turn hands me, or none."""
    move = MOVE.search(text)
    if not move or move.group(1).lower() != "action" or CLICKING.search(text) or HANDS.search(text):
        return []
    found = [m.group(0).rstrip(".,;:") for m in ADDRESS.finditer(text) if not OURS.search(m.group(0))]
    found += [m.group(0) for m in TAB.finditer(text)]
    return list(dict.fromkeys(found))


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict) or event.get("stop_hook_active"):
        sys.exit(0)
    found = handed(event.get("last_assistant_message") or "")
    if found:
        print(json.dumps({"decision": "block", "reason": (
            f"Your move hands me steps in my Chrome: {', '.join(found)}. A step in my Chrome is "
            "`drive-chrome`'s: run it, and take them yourself. Only a password, a passkey, "
            "a card, my phone's approval, an agreement in my name, a delete, or a send a real person "
            "reads stays mine. Then end your turn.")}))


if __name__ == "__main__":
    main()
