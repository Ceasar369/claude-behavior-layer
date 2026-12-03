#!/usr/bin/env python3
"""warm.py — the keep-warm timer: one line typed into a quiet session, so its cache never expires.

Claude Code keeps a session's conversation cached for one hour after its
last answer. Past it, my next message makes the session read everything
again, at twenty times the price of a cached read. An answer inside the
hour renews it. So 1100 types one fixed line, LINE, into a session whose
last answer is 50 minutes old, and the session answers one word.

    session 08 answered at 21:00 · 21:50 the line · 21:50 "Warm." · 22:40 the line

Every open session gets its lines, for as long as it stays open.

No line goes to a session that works, has stopped, is held by a dialog or
an error, or sits on an account past its plan's limit: there Claude Code
caches for five minutes only, and each line would read everything again.
None goes to one already cold either: nothing is left to keep.

The line and its answer are an exchange of nobody's. lib/transcripts.py
drops it from every reader, so it wakes no session following or driving
the warmed one, and my transcript page shows no turn of mine for it. The
hooks that speak to each message of mine pass it by.

Time passing writes no file, so this is a timer: one pass a minute, on a
thread 1100 alone starts, tools/sessions-dashboard.py's.

Imported, never run. LINE is read by hooks on every message, so this file
loads nothing of lib/ until a pass runs.
"""

import os
import time
import traceback

LINE = "Keep-warm line, from my timer. Reply with one word: Warm."

# Seconds after a session's last answer before its line is typed.
QUIET = 50 * 60
# Seconds after its last answer once nothing is left to keep.
COLD = 60 * 60
# Seconds a line just typed is given to be answered, before another may go.
ANSWERING = 10 * 60

# The finishes a session sits open at its prompt on, lib/finish.py's.
OPEN = ("idle", "asking", "waits", "done")

STATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "keep-warm")
LOG = "typed.log"
# Each session whose last line failed: {"08": {"at": 1795280000, "why": "..."}}.
# A line typed clears its session's. The Transcript tab's Info panel reads it.
FAILED = "failed.json"
STAMP = "%Y-%m-%dT%H:%M:%S"


def why_not(s: dict, now: float) -> str:
    """Why session S gets no line now, or "" when its line is due.

    S holds `kind`, its finish; `called`, its last answer, in epoch
    seconds; and `past`, whether its account sits past its limit.
    """
    if not s.get("called"):
        return "it never answered"
    quiet = now - s["called"]
    if quiet < QUIET:
        return f"it answered {int(quiet // 60)} minutes ago"
    if s["kind"] not in OPEN:
        return f"it is {s['kind']}"
    if s.get("past"):
        return "its account is past its limit"
    if quiet >= COLD:
        return "it is already cold"
    return ""


def called(path: str) -> int:
    """When the session writing this transcript last answered, a keep-warm
    answer too, in epoch seconds. 0 before its first."""
    import context
    return context.kept(path, "called", lambda: next((when for _, _, when in context.points(path)), 0)) or 0


def facts(nn: str, rec: dict) -> dict:
    """What why_not() reads of session NN."""
    import finish
    import transcripts
    path = rec.get("transcript", "")
    return {"kind": finish.read(nn)["kind"] if transcripts.closed_at(path) else "working",
            "called": called(path), "past": finish.past(str(rec.get("account", "")))}


def standing(now: float = 0) -> dict:
    """Every session, by number, as (its facts, why it gets no line now)."""
    import registry
    now = now or time.time()
    out = {}
    for nn, rec in registry.entries().items():
        s = facts(nn, rec)
        out[nn] = (s, why_not(s, now))
    return out


def log(line: str) -> None:
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, LOG), "a") as f:
        f.write(f"{time.strftime(STAMP)} {line}\n")


def failed() -> dict:
    """Each session whose last line failed, by number: when, and why."""
    import json
    try:
        with open(os.path.join(STATE, FAILED)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def mark(nn: str, why: str, now: float) -> None:
    """Keep session NN's failure, or clear it when `why` is empty. Written
    only when it changes, so a pass that changes nothing redraws no page."""
    import json
    import registry
    got = failed()
    if why:
        if got.get(nn, {}).get("why") == why:
            return
        got[nn] = {"at": int(now), "why": why}
    elif nn not in got:
        return
    else:
        del got[nn]
    os.makedirs(STATE, exist_ok=True)
    registry.write_whole(os.path.join(STATE, FAILED), json.dumps(got, indent=1) + "\n")


def next_line(nn: str, rec: dict, now: float = 0) -> tuple:
    """Session NN's keep-warm, as its Info panel shows it: (when its next
    line goes, in epoch seconds, or 0; why none goes; its last failure, or {})."""
    now = now or time.time()
    s = facts(nn, rec)
    why = why_not(s, now)
    at = s["called"] + QUIET if (not why or why.startswith("it answered")) else 0
    fail = failed().get(nn) or {}
    return at, ("" if at else why), (fail if fail.get("at", 0) >= s["called"] else {})


def once(typed: dict, now: float = 0) -> list:
    """One pass: the line typed into each session it is due in. `typed`
    holds when each last got one, so a slow answer gets no second line.
    Returns the sessions typed into. A line iTerm never took counts for
    nothing, and is tried again on the next pass."""
    import page
    import panes
    import registry
    now = now or time.time()
    sent = []
    for nn, rec in registry.entries().items():
        # Most sessions answered inside the hour: one cached read says so.
        if now - called(rec.get("transcript", "")) < QUIET or now - typed.get(nn, 0) < ANSWERING:
            continue
        s = facts(nn, rec)
        if why_not(s, now):
            continue
        refused, _, pane = page.typable(nn, ("idle",))
        if refused or not panes.say(pane, LINE):
            why = refused or "iTerm did not take the line"
            log(f"{nn} not typed: {why}")
            mark(nn, why, now)
            continue
        mark(nn, "", now)
        typed[nn] = now
        sent.append(nn)
        log(f"{nn} typed, {int((now - s['called']) // 60)} minutes after its last answer")
    return sent


def watch(every: int = 60) -> None:
    """1100's keep-warm timer, for good: one pass each `every` seconds."""
    typed: dict = {}
    while True:
        try:
            once(typed)
        except Exception:
            traceback.print_exc()
        time.sleep(every)
