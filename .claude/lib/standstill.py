#!/usr/bin/env python3
"""standstill.py — the bell for a drive standing still: one line typed into the session above, its owner told, my phone buzzed last.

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
that top seat is told. On 27 November sessions 99, 01 and 08
sat so from 21:04 to 21:08: 08's "Wait: your last step comes next."
named no seat, so no standstill rang.

A drive idle whose top seat, my driver or a team's lead, asks me a
Ruling, an Action or an Answer rings my advisor alone, three minutes in, then each 30 minutes while the
same ask stands: one line naming the drive, since when, and the ask, word
for word, no buzz. A drive I put on hold rings nobody: lib/drive.py's
held(), or its ask to resume it. Any other ask still rings. On 3 December team 30 stood still from 02:44 to 09:14,
its driver asking "Ruling: I run `/reaper 33`.", and nobody heard. A
drive taken on one topic alone is a session I drive in chat: it never
rings, nor does a thinker driving its helpers. ASKS keeps each ask, so a restart of 1100 rings none twice.

A late run is the fourth, and any session's, driven or not: a proof, a
whole test run or a deploy it runs or waits on, past twice its usual
time, or ten minutes in with none kept, as tools/tests-page.py's
late_runs() reads it. Its own session is told, once, and reads the
run's log. On 28 November session 18's deploy waited at its door from
13:13 on a commit never pushed: that command counted as its work, so no
drive idle rang, and two sessions waited behind it.

An ask unanswered is the fifth: a driven session's turn closed on a
Ruling, an Action or an Answer three minutes ago, and its turn has not
opened since. A seat that woke on it and works, or that carried it up as
its own ask, is left to it. On 3 December session 45's "Ruling: grant
line 7" stood unread from 16:49: its lead's wait never woke.

A slow run is the sixth: a mission of a team's lead running one test run
past SLOW, as tools/tests-page.py's slow_runs() reads it.

The bell is plain code that decides nothing. It types one line into the
seat above, and tells every seat above that one up to the drive's owner,
the seat at its top, which owns the drive's speed. A drive idle tells
its owner alone. An ask or a slow run tells its seat first, and its owner
STILL seconds on. My phone buzzes only once the owner was told PHONE
seconds ago and the stand goes on. Each standstill rings once.

It reads a closed turn's last line, the seat above's wakes.log and its
own clock. It never reads what lib/told.py tells a wait, so one failing
never silences the other. A session waiting on its own running work, on
a session it drives, or, but for an ask, on me, is left alone.

Time passing writes no file, so this is a timer: one pass a minute, on a
thread 1100 alone starts, tools/sessions-dashboard.py's.

Imported, never run.
"""

import json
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

# Seconds a mission's one test run may take before its bell rings.
SLOW = 5 * 60
# Seconds after the owner is told before my phone buzzes.
PHONE = 10 * 60
# Seconds before the same ask rings my advisor again.
AGAIN = 30 * 60
# Seconds a drive may go unseen idle and its ask still count as one stand:
# longer than a wake turn that says the same ask again, shorter than work.
LAPSE = 10 * 60
# A move asking me something.
ASK = re.compile(r"^(ruling|action|answer)\b", re.I)

# My hold, as a paused drive asks me to lift it.
HOLD = re.compile(r"\bresume the drive\b", re.I)

# What opens every line the bell types. tools/successor.py's close reads it
# as my timer's, never mine.
TIMER = "My timer: "

STATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "standstill")
LOG = "rung.log"
# Each ask standing, by its top seat: {"03": {"move", "since", "seen", "rang"}}.
ASKS = "asks.json"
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


def still_drives(sessions: dict, now: float) -> list:
    """Every drive whose sessions all sit idle, as (its top seat, its
    sessions, since when): each `closed`, none `busy`, `pending` or
    `behind`, STILL seconds on. Since is the latest of their turns' ends."""
    out = []
    for top, s in sorted(sessions.items()):
        if s.get("ups"):
            continue
        drive = [top] + [nn for nn, d in sorted(sessions.items()) if d.get("ups") and d["ups"][-1] == top]
        if len(drive) < 2:
            continue
        if any(not sessions[nn].get("closed") or sessions[nn].get(k) for nn in drive
               for k in ("busy", "pending", "behind")):
            continue
        since = max(sessions[nn]["closed"] for nn in drive)
        if now - since >= STILL:
            out.append((top, drive, since))
    return out


def idles(sessions: dict, now: float) -> list:
    """Every still drive whose top seat's `move` is a Wait, as (its top
    seat, the seats driving another, since when)."""
    import finish
    return [(top, sorted({sessions[nn]["ups"][0] for nn in drive if sessions[nn].get("ups")}), since)
            for top, drive, since in still_drives(sessions, now)
            if finish.WAIT.search(sessions[top].get("move") or "")]


def heads(nn: str) -> bool:
    """Whether session NN is my driver, or a team's lead: a zero seat holding its plan."""
    import launch
    return launch.driver(nn) or bool(launch.teams([nn]))


def asks(sessions: dict, now: float) -> list:
    """Every still drive whose top seat heads() and whose `move` asks me, as
    still_drives() gives it. One driving only on a topic, each of its driven
    sessions `partial`, is none."""
    return [(top, drive, since) for top, drive, since in still_drives(sessions, now)
            if ASK.search(sessions[top].get("move") or "")
            and not all(sessions[nn].get("partial") for nn in drive[1:]) and heads(top)]


def advisor(drive: set) -> str:
    """The running advisor an idle drive's ask rings, or "": a seat holding
    its list, the one listing a session of this drive first, else the
    lowest number. A second advisor never counts, nor a seat of the drive."""
    import follow
    import page
    import registry
    held, live, seat = registry.entries(), registry.claude_records(), page.tool("advisor-page")
    found = []
    for nn, rec in sorted(held.items()):
        path = os.path.join(registry.folder(nn), seat.LIST)
        if (nn in drive or seat.second(str(rec.get("title", ""))) or not os.path.isfile(path)
                or live.get(rec.get("session_id")) is None):
            continue
        listed = any(n in drive and follow.same(r, held.get(n), n) for n, r in follow.records(path).items())
        found.append((not listed, nn))
    return min(found)[1] if found else ""


def ask_line(top: str, title: str, since: float, move: str) -> str:
    """The bell's words for my advisor: the drive, since when, and its top seat's move."""
    return (f"{TIMER}the drive of session {top}, {title}, sits idle since {hour(since)}, "
            f'and its top seat asks me: "{move}"')


def hangs(sessions: dict, now: float) -> list:
    """Every hang in the picture, as (session, since when): `busy`, Claude
    Code reads it mid-turn; no turn end told; `pending`, no command of its
    own running; `failed`, no API error holding it; and its conversation,
    `grew`, silent HUNG seconds."""
    return [(nn, s["grew"]) for nn, s in sorted(sessions.items())
            if s.get("busy") and not s.get("closed") and not s.get("pending") and not s.get("failed")
            and s.get("grew") and now - s["grew"] >= HUNG]


def unanswered(sessions: dict, now: float) -> list:
    """Every driven session's ask its seat has not answered, as (session,
    the seat above it, since): closed on an ask STILL seconds ago. Never a
    finished session's stop, my hold, nor one driven on a topic alone."""
    import finish
    out = []
    for nn, s in sorted(sessions.items()):
        ups, move = s.get("ups") or [], s.get("move") or ""
        above = sessions.get(ups[0]) if ups else None
        if (not above or s.get("partial") or not s.get("closed") or not ASK.search(move)
                or HOLD.search(move) or finish.DONE.search(move)):
            continue
        # The seat works on it, or carried it up: its own ask rings its own seat.
        if not above.get("closed") and above.get("woke", {}).get(nn, 0.0) >= s["said"]:
            continue
        if above.get("closed", 0.0) >= s["closed"] and ASK.search(above.get("move") or ""):
            continue
        if now - s["closed"] >= STILL:
            out.append((nn, ups[0], s["closed"]))
    return out


def slow(sessions: dict, runs: list) -> list:
    """Each of `runs`, as tests-page's slow_runs() gives them, that a
    mission of a team's lead holds, as (session, its lead, the run, its start)."""
    import launch
    out = []
    for nn, what, since in runs:
        s = sessions.get(nn) or {}
        ups = s.get("ups") or []
        if ups and not s.get("partial") and launch.teams([ups[0]]):
            out.append((nn, ups[0], what, since))
    return out


def lines(kind: str, nn: str, up: str, since: float, ups: list) -> list:
    """Whom the bell tells, and its words, as [(seat, line)]: the seat
    above first, then every seat above that one, up to the drive's owner."""
    at = hour(since)
    if kind == "idle":
        return [(u, f"{TIMER}your whole drive sits idle since {at}.") for u in ups]
    if kind == "hang":
        return [(u, f"{TIMER}session {nn} is silent since {at}, in the middle of a turn.") for u in ups]
    rest = ups[ups.index(up) + 1:] if up in ups else []
    return [(up, f"{TIMER}session {nn} waits on you since {at}.")] + [
        (u, f"{TIMER}session {nn} waits on session {up} since {at}.") for u in rest]


def late_line(what: str, since: float, usually: str) -> str:
    """The bell's words for a session whose own run is late: which run,
    its start, and its usual time as the Tests tab says it, "" for none kept."""
    usual = f"usually takes {usually}" if usually else "no usual time is kept for it"
    return (f'{TIMER}your run "{what}" is late: it started at {hour(since)}, and {usual}. '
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
    over, topics = successor.driven_all(held), successor.topics(held)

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
        out[nn] = {"ups": chain, "title": rec.get("title", ""), "partial": nn in topics,"closed": epoch(closed or ""), "said": epoch(transcripts.stamp(at)) if said else 0.0,
                   "move": move, "woke": woke(log), "busy": claude.get("status") == "busy",
                   "behind": wake.working(int(claude.get("pid") or 0)),
                   "grew": os.path.getmtime(path) if os.path.isfile(path) else 0.0,
                   "pending": pending(tail), "failed": bool(finish.failed(tail))}
    return out


def log(line: str) -> None:
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, LOG), "a") as f:
        f.write(f"{time.strftime(STAMP)} {line}\n")


def tell(what: str, seat: str, line: str) -> bool:
    """One line typed into a seat's pane, or why not, logged."""
    import page
    import panes
    refused, _, pane = page.typable(seat, ("idle", "shell", "busy"))
    if refused or not panes.say(pane, line):
        log(f"{what}: session {seat} not told: {refused or 'iTerm did not take the line'}")
        return False
    return True


def buzz(what: str, kept: dict, now: float, said: str) -> bool:
    """My phone buzzed, once, PHONE seconds after the owner was told."""
    import push
    if "phone" in kept or now - kept.get("owner", kept["told"]) < PHONE:
        return False
    kept["phone"] = now
    push.send("A drive stands still", said, "/")
    log(f"{what}: my phone")
    return True


def stall_once(rung: dict, now: float = 0) -> list:
    """One pass: each ask unanswered and each slow run told to its seat
    first, its owner STILL seconds on, then my phone. Returns what it rang,
    as (kind, session, who was told). RUNG keeps each one's times while it
    stands; one that ended is forgotten. A line iTerm never took leaves it
    untold, and the next pass tries again."""
    import drive
    import page
    now = now or time.time()
    seen = picture()
    found = {}
    for nn, up, since in unanswered(seen, now):
        move = seen[nn]["move"]
        found[("asked", nn, int(since))] = (
            [(up, f'{TIMER}session {nn} asks you since {hour(since)}, unanswered: "{move}"')],
            f"{TIMER}session {nn} asks session {up} since {hour(since)}, unanswered: \"{move}\"",
            f"Session {nn} asks session {up} since {hour(since)}, unanswered.")
    for nn, up, what, since in slow(seen, page.tool("tests-page").slow_runs(now, SLOW)):
        found[("slow", nn, what, int(since))] = (
            [(nn, f'{TIMER}your run "{what}" runs since {hour(since)}, past five minutes. '
                  f"Cut it to the files you changed and your objectives name, or ask session {up} to let it go on."),
             (up, f'{TIMER}session {nn}\'s run "{what}" runs since {hour(since)}. Say go on, or cut it.')],
            f'{TIMER}session {nn}\'s run "{what}" runs since {hour(since)}, under session {up}.',
            f'Session {nn}\'s run "{what}" runs since {hour(since)}.')
    for key in [k for k in rung if k not in found]:
        del rung[key]
    rang = []
    for key, (first, owner_line, said) in found.items():
        kind, nn = key[0], key[1]
        owner = seen[nn]["ups"][-1]
        what = f"{kind} of {nn} since {hour(key[-1])}"
        if drive.held(owner):
            continue
        if key not in rung:
            told = [seat for seat, line in first if tell(what, seat, line)]
            if told:
                rung[key] = {"told": now}
                log(f"{what}: told {', '.join(told)}")
                rang.append((kind, nn, told))
            continue
        kept, seats = rung[key], [seat for seat, _ in first]
        if owner in seats:
            buzz(what, kept, now, said)
        elif "owner" in kept:
            buzz(what, kept, now, said)
        elif now - kept["told"] >= STILL and tell(what, owner, owner_line):
            kept["owner"] = now
            log(f"{what}: told the owner {owner}")
            rang.append((kind, nn, [owner]))
    return rang


def once(rung: dict, now: float = 0) -> list:
    """One pass: each standstill and each hang not yet rung is typed into
    the seats above it, up to its owner, and buzzed PHONE seconds on while it
    stands. Returns what it rang, as (kind, session, seat it waits on,
    since). A line iTerm never took leaves it unrung, and the next pass
    tries again."""
    now = now or time.time()
    seen = picture()
    found = [("standstill", nn, up, since) for nn, up, since in stills(seen, now)] + [
        ("hang", nn, (seen[nn]["ups"] or [""])[0], since) for nn, since in hangs(seen, now)]
    # A drive idle whose standstill or hang rang already is told once, by that.
    told = {nn for _, nn, _, _ in found} | {up for _, _, up, _ in found}
    import drive
    for top, seats, since in idles(seen, now):
        if not drive.held(top) and not told & {top, *seats}:
            found.append(("idle", top, "", since))
    rang = []
    for kind, nn, up, since in found:
        key, what = (kind, nn, int(since)), f"{kind} of {nn} since {hour(since)}"
        said = (f"Session {nn} waits on session {up} since {hour(since)}." if kind == "standstill"
                else f"Session {nn}'s whole drive sits idle since {hour(since)}." if kind == "idle"
                else f"Session {nn} is silent since {hour(since)}, in the middle of a turn.")
        if key in rung:
            buzz(what, rung[key], now, said)
            continue
        typed = [seat for seat, line in lines(kind, nn, up, since, [nn] if kind == "idle" else seen[nn]["ups"])
                 if tell(f"{kind} of {nn}", seat, line)]
        if not typed:
            continue
        rung[key] = {"told": now}
        log(f"{what}: told {', '.join(typed)}")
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


def standing() -> dict:
    """Each ask ASKS keeps, or {} when it holds none."""
    try:
        with open(os.path.join(STATE, ASKS)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def ask_once(now: float = 0) -> list:
    """One pass: each idle drive's ask due is typed into my advisor's pane.
    Returns what it rang, as (top seat, advisor, since). A line iTerm never
    took leaves it unrung, and the next pass tries again."""
    import page
    import panes
    import registry
    now = now or time.time()
    import drive as drives
    seen, before = picture(), standing()
    # A top seat mid-turn may say the same ask again. Any other move ends it.
    kept = {top: dict(a) for top, a in before.items()
            if top in seen and (not seen[top].get("closed") or seen[top].get("move") == a["move"])}
    rang = []
    for top, drive, since in asks(seen, now):
        move, a = seen[top]["move"], kept.get(top)
        if drives.held(top) or HOLD.search(move):
            continue
        if not a or now - a["seen"] > LAPSE:
            a = kept[top] = {"move": move, "since": since, "rang": a["rang"] if a else 0}
        a["seen"] = now
        if now - a["rang"] < AGAIN or not (to := advisor(set(drive))):
            continue
        refused, _, pane = page.typable(to, ("idle", "shell", "busy"))
        if refused or not panes.say(pane, ask_line(top, seen[top].get("title", ""), a["since"], move)):
            log(f"ask of {top}: advisor {to} not told: {refused or 'iTerm did not take the line'}")
            continue
        a["rang"] = now
        log(f"ask of {top} since {hour(a['since'])}: told my advisor {to}")
        rang.append((top, to, a["since"]))
    if kept != before:
        registry.write_whole(os.path.join(STATE, ASKS), json.dumps(kept, indent=1) + "\n")
    return rang


def watch(every: int = 60) -> None:
    """1100's standstill timer, for good: one pass each `every` seconds, its
    standstills, its late runs, its idle drives' asks, then its unanswered
    asks and slow runs. One failing never silences another."""
    rung: dict = {}
    late: set = set()
    stalls: dict = {}
    while True:
        for a_pass in (lambda: once(rung), lambda: late_once(late), ask_once, lambda: stall_once(stalls)):
            try:
                a_pass()
            except Exception:
                traceback.print_exc()
        time.sleep(every)
