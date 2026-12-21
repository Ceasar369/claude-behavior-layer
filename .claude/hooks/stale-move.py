#!/usr/bin/env python3
"""stale-move.py — a turn whose move asks a Ruling my agree already covers is held once."""

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import covered  # noqa: E402
import hook  # noqa: E402
import registry  # noqa: E402
import sentences  # noqa: E402
from transcripts import MOVE  # noqa: E402


def held(text: str, session_id: str, path: str) -> str:
    """The hold's reason when the turn's move asks again what I agreed, or ""."""
    lines = sentences.outside(text)
    at = next((i for i in range(len(lines) - 1, -1, -1) if MOVE.match(lines[i])), None)
    if at is None or not path:
        return ""
    asked = " ".join(" ".join([MOVE.sub(r"\1", lines[at]), *lines[at + 1:]]).replace("**", "").split())
    if not asked.lower().startswith("ruling") or not covered.covers(asked, text, registry.number_of(session_id) or "", path):
        return ""
    return (f"Your move asks: \"{asked}\" My agree already covers it. Do it now, in this turn, and never ask it again. "
            f"A tool refused it since → quote its refusal, and ask that alone.\n{sentences.UNSEEN}")


def main() -> None:
    try:
        event = json.load(sys.stdin)
        reason = "" if hook.again(event) else held(
            event.get("last_assistant_message") or "", event.get("session_id") or "", event.get("transcript_path") or "")
    except Exception:
        sys.exit(0)
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
