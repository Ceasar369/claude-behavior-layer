#!/usr/bin/env python3
"""turn-reminder.py — each message I type reaches its session with the turn's shape, in one line."""

# The line names the limits before the turn is written, so turn-shape.py rarely holds one.
# It ends on my clock's time, this Mac's, so a session never guesses the hour, nor writes one in UTC.

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import registry  # noqa: E402
import roads  # noqa: E402
import turn_lessons  # noqa: E402
import typed  # noqa: E402
from sentences import BODY_MAX, SENTENCE_MAX, TITLE_MAX, buttoned  # noqa: E402

LINE = (f"Title: {TITLE_MAX} words. Sentences: {SENTENCE_MAX} words. Body: {BODY_MAX} sentences, "
        "covering all the answer needs, else clarify-items first. Your move: last.")
# My asking for more, at a message's start.
MORE = re.compile(r"^\s*(?:tell me more|explain more|more details?|go deeper)\b", re.I)
ROUTE = ("My words ask for more → invoke the skill clarify-items now, on the subject they name, "
         "else your last turn's, as items I read to understand. Chat keeps each item's title.")
# My words correcting a break.
CORRECTION = re.compile(r"\b(?:never|again|why did you|I told you)\b", re.I)
ENFORCE = ("My words may correct a break → fix it first, then name the rule and the step you skipped. "
           "Propose nothing more: no hook, no test.")
# The hour past which the night run's word is due: tools/push-watch.py's NIGHT_HOUR.
NIGHT_HOUR = 3


def morning(title: str, now=None) -> str:
    """The advisor's first turn past NIGHT_HOUR, each day, opens on the night run's line."""
    now = now or time.localtime()
    if not advising.seated(title) or advising.second(title) or now[3] < NIGHT_HOUR:
        return ""
    mark, day = os.path.join(roads.STATE, "night-said"), time.strftime("%Y-%m-%d", now)
    try:
        with open(mark) as f:
            if f.read().strip() == day:
                return ""
    except OSError:
        pass
    registry.write_whole(mark, day + "\n")
    return f"Open this turn with the night run's line, first: {roads.night_line()}"


def main() -> None:
    try:
        event = json.load(sys.stdin)
        prompt = (event.get("prompt") or "").strip()
    except Exception:
        sys.exit(0)
    if typed.mine(prompt):
        held = turn_lessons.take(event.get("session_id") or "")
        more = ROUTE if MORE.match(prompt) else ""
        fix = ENFORCE if CORRECTION.search(prompt) and not buttoned(prompt) else ""
        clock = time.strftime("My clock reads %H:%M, %A %-d %B. Every time you write is on it, never UTC.")
        nn = registry.number_of(event.get("session_id") or "")
        night = morning(registry.entries().get(nn or "", {}).get("title", "")) if nn else ""
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": " ".join(x for x in (night, LINE, held, more, fix, clock) if x)}}))


if __name__ == "__main__":
    main()
