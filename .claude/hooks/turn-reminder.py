#!/usr/bin/env python3
"""turn-reminder.py — each message I type reaches its session with the turn's shape, in one line.

A UserPromptSubmit hook, with no skill behind it. CLAUDE.md, under
Communication, sets the turn's shape; hooks/turn-shape.py holds a turn that
breaks it. This line names its limits before the turn is written:

    Title: five words. Sentences: nine words. Body: eight sentences, covering all the answer needs, else clarify-items first. Your move: last.

Before writing, the session decides: an answer eight sentences cover whole
goes in chat; one they cannot goes into clarify-items first, one idea per
item, on my page.

A message opening with "tell me more", "explain more", "more detail" or
"go deeper" also hands the session to the skill clarify-items: an
explanation is items I read one by one, and chat keeps their titles.

A session whose last turn was held also gets that hold's lesson, once,
from lib/turn_lessons.py.

The line ends on my clock's time, this Mac's, so a session never guesses
the hour, nor writes one in UTC.

A task's notice or an agent's report, which Claude Code queues as prompts,
carries none: I typed neither. Nor does the keep-warm timer's line,
lib/warm.py's: its answer is one word. A failure says nothing.
"""

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import turn_lessons  # noqa: E402
import warm  # noqa: E402

LINE = "Title: five words. Sentences: nine words. Body: eight sentences, covering all the answer needs, else clarify-items first. Your move: last."
# My asking for more, at a message's start.
MORE = re.compile(r"^\s*(?:tell me more|explain more|more details?|go deeper)\b", re.I)
ROUTE = ("My words ask for more → invoke the skill clarify-items now, on the subject they name, "
         "else your last turn's, as items I read to understand. Chat keeps each item's title.")

# What a notice opens with. I typed none of them.
NOTICE = ("<task-notification", "<agent-message", "Another Claude session sent a message")


def main() -> None:
    try:
        event = json.load(sys.stdin)
        prompt = (event.get("prompt") or "").strip()
    except Exception:
        sys.exit(0)
    if prompt and not prompt.startswith(NOTICE) and prompt != warm.LINE:
        held = turn_lessons.take(event.get("session_id") or "")
        more = ROUTE if MORE.match(prompt) else ""
        clock = time.strftime("My clock reads %H:%M, %A %-d %B. Every time you write is on it, never UTC.")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": " ".join(x for x in (LINE, held, more, clock) if x)}}))


if __name__ == "__main__":
    main()
