#!/usr/bin/env python3
"""turn-reminder.py — each message I type reaches its session with the turn's shape, in one line."""

# The line names the limits before the turn is written, so a wording slip rarely happens.
# It ends on my clock's time, this Mac's, so a session never guesses the hour, nor writes one in UTC.

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import night  # noqa: E402
import registry  # noqa: E402
import roads  # noqa: E402
import successor  # noqa: E402
import turn_lessons  # noqa: E402
import typed  # noqa: E402
import wake  # noqa: E402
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


def closer(nn: str) -> str:
    """The line telling driven session NN how its finished work ends, or ""."""
    seat = successor.driven(nn)
    if seat and nn in successor.launched(seat, why=("help",)):
        return (f"Session {seat} launched and drives you. Finished → `python3 .claude/tools/mission-close.py {nn}` "
                "files your report, then you stop yourself, as its --help says. Type no report.")
    return f"Session {seat} drives you. Finished → your move is \"Wait: session {seat}, my driver, closes me.\"" \
        if seat else ""


# The most wakes one message names; older ones are in its seat's wakes.log.
NAMED = 20


def handled(path: str, prompt: str) -> str:
    """The line asking the list of what this seat handled with no words since my last message, or ""."""
    found = wake.silent(path, prompt)
    return ("Since my last message you handled these wakes with no words: "
            + "; ".join(line.rstrip(".") for line in found[-NAMED:])
            + ". Say what happened once, in one short list under Done.") if found else ""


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
        checks = morning(registry.entries().get(nn or "", {}).get("title", "")) if nn else ""
        driver = closer(nn) if nn else ""
        sleep = night.hear(nn, prompt) if nn else ""
        quiet = handled(event.get("transcript_path") or "", prompt)
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": " ".join(x for x in (checks, sleep, LINE, held, more, fix, driver, quiet, clock) if x)}}))


if __name__ == "__main__":
    main()
