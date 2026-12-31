#!/usr/bin/env python3
"""dropped-calls.py — a turn ending with a call a landing message dropped, never taken up again, is held once."""

# A message sent into a working session drops each call still waiting to run. Claude Code answers that call with
# "STOP what you are doing", as if I had said it, and marks its record MARK, which the session never sees.
# A stop of mine leaves its own line, STOPPED, which wins over any MARK. A guard's refusal carries neither.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
from sentences import UNSEEN  # noqa: E402

MARK = "interruptedBySendNow"
STOPPED = "[Request interrupted by user"
# How much of a dropped call the session reads back.
SHOWN = 160


def left(records: list) -> list:
    """This turn's calls a landing message dropped, and the session never made again."""
    calls, gone, landing = {}, [], False
    for d in records:
        if d.get("isSidechain") or d.get("type") not in ("user", "assistant"):
            continue
        content = (d.get("message") or {}).get("content")
        blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
        if d["type"] == "assistant":
            # Words end a turn; a call leaves it open, so a message landing then opens no new one.
            landing = any(b.get("type") == "tool_use" for b in blocks)
            for b in blocks:
                if b.get("type") == "tool_use":
                    calls[b.get("id")] = made = (b.get("name"), b.get("input") or {})
                    gone = [c for c in gone if c != made]
        elif transcripts.held(d) or transcripts.texts(d.get("message") or {}).startswith(STOPPED):
            gone, landing = [], False
        elif d.get(MARK):
            landing = True
            gone += [calls[b["tool_use_id"]] for b in blocks if b.get("tool_use_id") in calls]
        elif transcripts.opener(d) and not landing:
            gone = []
    return gone


def turn(path: str) -> list:
    """The records holding the whole turn: the tail, or every one when the turn began before it."""
    near = registry.tail(path)
    return near if not near or any(transcripts.opener(d) for d in near) else list(transcripts.records(path))


def named(call: tuple) -> str:
    """One call, as its session knows it."""
    name, given = call
    said = " ".join(str(given.get("command") or given.get("file_path") or given.get("skill") or json.dumps(given)).split())
    return f"{name}: {said[:SHOWN]}"


def main() -> None:
    try:
        event = json.load(sys.stdin)
        gone = [] if hook.again(event) else left(turn(event.get("transcript_path") or ""))
    except Exception:
        sys.exit(0)
    if gone:
        listed = "\n".join(f"- {named(c)}" for c in gone)
        print(json.dumps({"decision": "block", "reason": (
            f"That \"STOP\" was not mine. A message landed while these calls waited to run, and Claude Code dropped them to "
            f"hand it to you:\n{listed}\nThat message decides first: it asks you to stop, wait or change course → follow "
            f"it. Otherwise take each one up now, by your usual rules, and ask me nothing about it. One already done "
            f"another way, or no longer needed, stays as it is.\n{UNSEEN}")}))


if __name__ == "__main__":
    main()
