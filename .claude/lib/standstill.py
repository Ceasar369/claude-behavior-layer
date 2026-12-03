#!/usr/bin/env python3
"""standstill.py — the bell for a drive standing still: one line typed into the session above, its driver told, my phone buzzed.

A driven session ends its turn waiting on the session above it: its
report, or a Wait naming that seat. The seat's own wait should wake on
it within seconds. When it has not, three minutes on, both sit waiting
on each other, and nothing moves until somebody looks:

    15:10:03  session 20 ends its turn on its wait
    15:11:23  session 22 ends its turn on "Wait: session 20, my team's lead, checks B2."
    15:14:23  no wake of session 20's wait names 22: the bell rings

A hang is the other way a drive stops: a session mid-turn, no command of
its own running, its conversation silent ten minutes. It never reaches
its turn's end, so its last line names nobody.

A drive idle is the third, read without a word: every session of one
drive has ended its turn, none runs a command of its own, its wait aside,
and its top seat's move is a Wait, asking me nothing. Three minutes on,
each seat driving another is told. On 27 November sessions 99, 01 and 08
sat so from 21:04 to 21:08: 08's "Wait: your last step comes next."
named no seat, so no standstill rang.

A late run is the fourth, and any session's, driven or not: a proof, a
whole test run or a deploy it runs or waits on, past twice its usual
time, or ten minutes in with none kept, as tools/tests-page.py's
late_runs() reads it. Its own session is told, once, and reads the
run's log. On 28 November session 18's deploy waited at its door from
13:13 on a commit never pushed: that command counted as its work, so no
drive idle rang, and two sessions waited behind it.

The bell is plain code that decides nothing. It types one line into the
seat above, tells every seat above that one up to the drive's driver,
which owns what happens next, and buzzes my phone. Each standstill
rings once.

It reads a closed turn's last line, the seat above's wakes.log and its
own clock. It never reads what lib/told.py tells a wait, so one failing
never silences the other. A session waiting on its own running work, on
a session it drives, or on me, is left alone.

Time passing writes no file, so this is a timer: one pass a minute, on a
thread 1100 alone starts, tools/sessions-dashboard.py's.

Imported, never run.
"""

import os
import re
import time
import traceback

# Seconds two sessions wait on each other before the bell rings.
STILL = 3 * 60
# Seconds a session mid-turn may stay silent, no command of its own
# running. On 23 November 2026, over 86 turns of one drive, the longest
# such silence was 3 minutes 12, a session waiting on Claude's advisor.
HUNG = 10 * 60

STATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "standstill")
LOG = "rung.log"
STAMP = "%Y-%m-%dT%H:%M:%S"

# One wake in a seat's wakes.log, as tools/transcript.py writes it:
# "2026-11-23T15:28:53 woke on 22 · 22 done", "… woke on 21, 23, idle · …".
WOKE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d) woke on ([\d, ]+)")


def epoch(stamp: str) -> float:
    """A bookmark, this Mac's clock to the second, in epoch seconds. 0 for none."""
    return time.mktime(time.strptime(stamp, STAMP)) if stamp else 0.0


def hour(at: float) -> str:
    return time.strftime("%H:%M", time.localtime(at))


def woke(lines: list) -> dict:
    """When a seat's wait last woke on each session, from its wakes.log lines: {"22": epoch}."""
    out = {}
    for line in lines:
        if got := WOKE.match(line):
            for n in re.findall(r"\d{2}", got.group(2)):
                out[n] = max(out.get(n, 0.0), epoch(got.group(1)))
    return out


def waits_on(nn: str, move: str, ups: list) -> str:
    """The seat above session NN its closed turn's last line waits on, or "".

    `ups` holds the seats above NN, nearest first. A report waits on the
    seat driving it. A Wait naming a seat above waits on that seat. A
    line asking me, or a Wait naming no seat above, waits on nobody here.
    """
    import finish
    import follow
    if not ups or not move:
        return ""
    if finish.DONE.search(move):
        return ups[0]
    if not finish.WAIT.search(move):
        return ""
    return next((u for u in ups if follow.names(u, move)), "")


def stills(sessions: dict, now: float) -> list:
    """Every standstill in the picture, as (session, the seat it waits on, since when).

    `sessions` holds each session of a running drive by number: `ups`,
    the seats above it; `closed` and `said`, when its turn ended and when
    its last words were written, 0 while a turn runs; `move`, that
    turn's last line; `woke`, when its own wait last woke on each session.
    Since is the later of the two turns' ends.
    """
    out = []
    for nn, s in sorted(sessions.items()):
        if not s.get("closed"):
            continue
        up = waits_on(nn, s.get("move", ""), s.get("ups", []))
        above = sessions.get(up)
        if not above or not above.get("closed"):
            continue
        if above.get("woke", {}).get(nn, 0.0) >= s["said"]:
            continue
        since = max(s["closed"], above["closed"])
        if now - since >= STILL:
            out.append((nn, up, since))
    return out


def idles(sessions: dict, now: float) -> list:
    """Every drive idle in the picture, as (its top seat, the seats driving
    another, since when): each of its sessions `closed`, none `busy`,
    `pending` or `behind`, its top seat's `move` a Wait, STILL seconds on.
    Since is the latest of their turns' ends. No word is read but the top
    seat's move."""
    import finish
    out = []
    for top, s in sorted(sessions.items()):
        if s.get("ups"):
            continue
        drive = [top] + [nn for nn, d in sorted(sessions.items()) if d.get("ups") and d["ups"][-1] == top]
        if len(drive) < 2 or not finish.WAIT.search(s.get("move") or ""):
            continue
        if any(not sessions[nn].get("closed") or sessions[nn].get(k) for nn in drive
               for k in ("busy", "pending", "behind")):
            continue
        since = max(sessions[nn]["closed"] for nn in drive)
        if now - since >= STILL:
            seats = sorted({sessions[nn]["ups"][0] for nn in drive if sessions[nn].get("ups")})
            out.append((top, seats, since))
    return out


def hangs(sessions: dict, now: float) -> list:
    """Every hang in the picture, as (session, since when): `busy`, Claude
    Code reads it mid-turn; no turn end told; `pending`, no command of its
    own running; `failed`, no API error holding it; and its conversation,
    `grew`, silent HUNG seconds."""
    return [(nn, s["grew"]) for nn, s in sorted(sessions.items())
            if s.get("busy") and not s.get("closed") and not s.get("pending") and not s.get("failed")
            and s.get("grew") and now - s["grew"] >= HUNG]


def lines(kind: str, nn: str, up: str, since: float, ups: list) -> list:
    """Whom the bell tells, and its words, as [(seat, line)]: the seat
    above first, then every seat above that one, up to the drive's driver."""
    at = hour(since)
    if kind == "idle":
        return [(u, f"My timer: your whole drive sits idle since {at}.") for u in ups]
    if kind == "hang":
        return [(u, f"My timer: session {nn} is silent since {at}, in the middle of a turn.") for u in ups]
    rest = ups[ups.index(up) + 1:] if up in ups else []
    return [(up, f"My timer: session {nn} waits on you since {at}.")] + [
        (u, f"My timer: session {nn} waits on session {up} since {at}.") for u in rest]


def late_line(what: str, since: float, usually: str) -> str:
    """The bell's words for a session whose own run is late: which run,
    its start, and its usual time as the Tests tab says it, "" for none kept."""
    usual = f"usually takes {usually}" if usually else "no usual time is kept for it"
    return (f'My timer: your run "{what}" is late: it started at {hour(since)}, and {usual}. '
            "Read its log now, and tell me what holds it.")


def pending(tail: list) -> bool:
    """Whether a transcript's last records hold a call still unanswered:
    a command, an agent or a tool of the session's own, still running."""
    asked, answered = set(), set()
    for d in tail:
        content = (d.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                asked.add(b.get("id"))
            elif isinstance(b, dict) and b.get("type") == "tool_result":
                answered.add(b.get("tool_use_id"))
    return bool(asked - answered)


def picture() -> dict:
    """Every session of a running drive, as stills() and hangs() read it.
    A paused drive's sessions are left out: nothing is typed into them."""
    import drive
    import finish
    import registry
    import successor
    import transcripts
    import wake
    held, live = registry.entries(), registry.claude_records()
    over = successor.driven_all(held)

    def ups(nn: str) -> list:
        found = []
        while (nn := over.get(nn, "")) and nn not in found:
            found.append(nn)
        return found

    out = {}
    for nn in sorted(set(over) | set(over.values())):
        rec, chain = held.get(nn) or {}, ups(nn)
        if any(drive.state(u) == "paused" for u in [nn, *chain]):
            continue
        path = rec.get("transcript", "")
        claude = live.get(rec.get("session_id")) or {}
        closed = transcripts.closed_at(path) if os.path.isfile(path) else None
        said, at, move = transcripts.last_said(path) if closed else ("", {}, "")
        try:
            with open(os.path.join(registry.folder(nn), wake.LOG)) as f:
                log = f.read().splitlines()
        except OSError:
            log = []
        tail = registry.tail(path)
        out[nn] = {"ups": chain, "closed": epoch(closed or ""), "said": epoch(transcripts.stamp(at)) if said else 0.0,
                   "move": move, "woke": woke(log), "busy": claude.get("status") == "busy",
                   "behind": wake.working(int(claude.get("pid") or 0)),
                   "grew": os.path.getmtime(path) if os.path.isfile(path) else 0.0,
                   "pending": pending(tail), "failed": bool(finish.failed(tail))}
    return out


def log(line: str) -> None:
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, LOG), "a") as f:
        f.write(f"{time.strftime(STAMP)} {line}\n")


def once(rung: set, now: float = 0) -> list:
    """One pass: each standstill and each hang not yet rung is typed into
    the seats above it, and buzzed. Returns what it rang, as
    (kind, session, seat it waits on, since). A line iTerm never took
    leaves it unrung, and the next pass tries again."""
    import page
    import panes
    import push
    now = now or time.time()
    seen = picture()
    found = [("standstill", nn, up, since) for nn, up, since in stills(seen, now)] + [
        ("hang", nn, (seen[nn]["ups"] or [""])[0], since) for nn, since in hangs(seen, now)]
    # A drive idle whose standstill or hang rang already is told once, by that.
    told = {nn for _, nn, _, _ in found} | {up for _, _, up, _ in found}
    seats_of = {}
    for top, seats, since in idles(seen, now):
        if not told & {top, *seats}:
            found.append(("idle", top, "", since))
            seats_of[top] = seats
    rang = []
    for kind, nn, up, since in found:
        key = (kind, nn, int(since))
        if key in rung:
            continue
        typed = []
        for seat, line in lines(kind, nn, up, since, seats_of[nn] if kind == "idle" else seen[nn]["ups"]):
            refused, _, pane = page.typable(seat, ("idle", "shell", "busy"))
            if refused or not panes.say(pane, line):
                log(f"{kind} of {nn}: session {seat} not told: {refused or 'iTerm did not take the line'}")
                continue
            typed.append(seat)
        if not typed:
            continue
        rung.add(key)
        said = (f"Session {nn} waits on session {up} since {hour(since)}." if kind == "standstill"
                else f"Session {nn}'s whole drive sits idle since {hour(since)}." if kind == "idle"
                else f"Session {nn} is silent since {hour(since)}, in the middle of a turn.")
        push.send("A drive stands still", said, "/")
        log(f"{kind} of {nn} since {hour(since)}: told {', '.join(typed)}, and my phone")
        rang.append((kind, nn, up, since))
    return rang


def late_once(rung: set, now: float = 0) -> list:
    """One pass: each late run not yet rung is typed into its own session,
    once. Returns what it rang, as (session, what the run is, its start)."""
    import page
    import panes
    tab = page.tool("tests-page")
    rang = []
    for nn, what, since, usual in tab.late_runs(now or time.time()):
        key = ("late", nn, what, int(since))
        if key in rung:
            continue
        refused, _, pane = page.typable(nn, ("idle", "shell", "busy"))
        if refused or not panes.say(pane, late_line(what, since, tab.human(usual) if usual else "")):
            log(f"late {what} of {nn}: not told: {refused or 'iTerm did not take the line'}")
            continue
        rung.add(key)
        log(f"late {what} of {nn}, started {hour(since)}: told {nn}")
        rang.append((nn, what, since))
    return rang


def watch(every: int = 60) -> None:
    """1100's standstill timer, for good: one pass each `every` seconds,
    its standstills, then its late runs. One failing never silences the other."""
    rung: set = set()
    while True:
        for a_pass in (once, late_once):
            try:
                a_pass(rung)
            except Exception:
                traceback.print_exc()
        time.sleep(every)
