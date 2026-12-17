#!/usr/bin/env python3
"""stall_alarm.py — the stall alarm: one line typed once per stall, to the seat above, then its owner."""

# Plain code deciding nothing. It never reads what lib/told.py tells a wait, so one failing never silences the other.

import json
import os
import re
import time
import traceback

# Seconds a stall stands before the alarm tells it, and before its owner hears.
STILL = 3 * 60
# Seconds a session mid-turn may stay silent, no command of its own
# running. Measured over 86 turns of one drive, the longest such silence
# was 3 minutes 12, a session waiting on Claude's advisor.
HUNG = 10 * 60
# Seconds a mission's one test run may take before the alarm tells it.
SLOW = 5 * 60
# Seconds after my last line in a drive before anything rings about it.
MINE = 15 * 60
# A move asking me something.
ASK = re.compile(r"^(ruling|action|answer)\b", re.I)
# My hold, as a paused drive asks me to lift it.
HOLD = re.compile(r"\bresume the drive\b", re.I)

# What opens every line the alarm types. tools/successor.py's close reads it
# as the alarm's, never mine, and a turn it opens is no work.
ALARM = "Stall alarm: "
# The opening the alarm typed before its name: transcripts already written hold it.
OLD = "My timer: "
CASES = {"standstill": "Waiting on each other", "hang": "Frozen mid-turn", "idle": "Whole drive idle",
         "ask": "Drive waits on you", "late": "Run overdue", "asked": "Question unread",
         "slow": "Test run too slow", "forgotten": "Session forgotten", "seat": "Seat idle",
         "unfinished": "No objective finished", "hour": "An hour in"}

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(HERE, "state", "stall-alarm")
LOG = "rings.log"
# Each ask told, by its top seat: {"03": {"move", "since", "rang"}}. Kept, so a restart of 1100 tells none twice.
ASKS = "asks.json"
# Each session the alarm is off for, by number, as tools/stall-alarm.py
# writes it: {"11": {"title", "session"}}. EVERY turns it off whole.
OFF = "off.json"
EVERY = "every"
# What coming() found at 1100's last pass: a session's Info panel reads it.
NEXT: list = []
STAMP = "%Y-%m-%dT%H:%M:%S"

# One wake in a seat's wakes.log, as tools/transcript.py writes it:
# "2026-11-23T15:28:53 woke on 22 · 22 done".
WOKE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d) woke on ([\d, ]+)")


def epoch(stamp: str) -> float:
    """A bookmark, this Mac's clock to the second, in epoch seconds. 0 for none."""
    return time.mktime(time.strptime(stamp, STAMP)) if stamp else 0.0


def hour(at: float) -> str:
    return time.strftime("%H:%M", time.localtime(at))


def say(kind: str, words: str) -> str:
    """One line of the alarm: its opening, its case's name, then its words."""
    return f"{ALARM}{CASES[kind]}. {words}"


def woke(lines: list) -> dict:
    """When a seat's wait last woke on each session, from its wakes.log lines: {"22": epoch}."""
    out = {}
    for line in lines:
        if got := WOKE.match(line):
            for n in re.findall(r"\d{2}", got.group(2)):
                out[n] = max(out.get(n, 0.0), epoch(got.group(1)))
    return out


def worked(tail: list) -> float:
    """When a session last started working: its last turn opened by anything but the alarm's own line."""
    import transcripts
    for d in reversed(tail):
        if transcripts.opener(d):
            text = transcripts.texts(d.get("message") or {}).lstrip()
            # The alarm's line opens a turn too: counted, one stall would look new at each turn's end.
            if text.startswith(ALARM) or text.startswith(OLD):
                continue
            return epoch(transcripts.stamp(d))
    return epoch(transcripts.stamp(tail[0])) if tail else 0.0


def waits_on(nn: str, move: str, ups: list) -> str:
    """The seat above session NN, among `ups`, nearest first, its closed turn's last line waits on, or ""."""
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
    """Every pair waiting on each other, as (session, the seat it waits on, since when), from picture()."""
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


def forgotten(sessions: dict, now: float) -> list:
    """Every driven session its driver woke on, then left idle STILL seconds, as (session, its driver, since)."""
    def asks_me(nn: str) -> bool:
        s = sessions.get(nn) or {}
        return bool(s.get("closed")) and bool(ASK.search(s.get("move") or ""))
    out = []
    for nn, s in sorted(sessions.items()):
        ups, move = s.get("ups") or [], s.get("move") or ""
        if (not ups or s.get("partial") or not s.get("closed") or ASK.search(move)
                or any(s.get(k) for k in ("busy", "pending", "behind"))):
            continue
        if waits_on(nn, move, ups) != ups[0] or asks_me(ups[0]) or asks_me(ups[-1]):
            continue  # a drive whose top seat asks me waits on me
        if (sessions.get(ups[0]) or {}).get("woke", {}).get(nn, 0.0) < s["said"]:
            continue
        if now - s["closed"] >= STILL:
            out.append((nn, ups[0], s["closed"]))
    return out


def still_drives(sessions: dict, now: float) -> list:
    """Every drive whose sessions all sit idle STILL seconds, as (its top seat, its sessions, since when)."""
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
    """Every still drive whose top seat's `move` is a Wait, as (its top seat, the seats driving another, since)."""
    import finish
    return [(top, sorted({sessions[nn]["ups"][0] for nn in drive if sessions[nn].get("ups")}), since)
            for top, drive, since in still_drives(sessions, now)
            if finish.WAIT.search(sessions[top].get("move") or "")]


def seat_idles(sessions: dict, now: float) -> list:
    """Every drive holding a seat idle beside ready work, as (top seat, idle seats, since, lead, ready ids)."""
    whole = {top for top, _, _ in still_drives(sessions, now)}  # a whole drive idle is that case's alone
    out = []
    for top, s in sorted(sessions.items()):
        if s.get("ups") or top in whole:
            continue
        drive = [top] + [nn for nn, d in sorted(sessions.items()) if (d.get("ups") or [""])[-1] == top]
        lead = next((nn for nn in drive if sessions[nn].get("ready")), "")
        idle = [nn for nn in drive[1:] if sessions[nn].get("closed") and not sessions[nn].get("partial")
                and not any(sessions[nn].get(k) for k in ("busy", "pending", "behind"))
                and not ASK.search(sessions[nn].get("move") or "") and now - sessions[nn]["closed"] >= STILL]
        if lead and idle:
            out.append((top, idle, min(sessions[nn]["closed"] for nn in idle), lead, sessions[lead]["ready"]))
    return out


def seat_line(idle: list, since: float, lead: str, ready: list) -> str:
    """The alarm's words for a drive's owner: the seats idle, since when, and the ready missions."""
    def listed(ids: list) -> str:
        return " and ".join(", ".join(ids).rsplit(", ", 1))
    one = len(idle) == 1
    return say("seat", f"Session{'' if one else 's'} {listed(idle)} {'sits' if one else 'sit'} idle since "
                       f"{hour(since)}, while session {lead}'s plan holds {listed(ready)} ready. "
                       f"Launch {'it' if len(ready) == 1 else 'them'}.")


def owner(top: str, drive: set) -> str:
    """Whom a drive's speed belongs to, by the-drives.md's table."""
    import drive as drives
    return advisor(drive) if drives.record(top).get("chain") else top


def heads(nn: str) -> bool:
    """Whether session NN is my driver, or a team's lead: a zero seat holding its plan."""
    import launch
    return launch.driver(nn) or bool(launch.teams([nn]))


def asks(sessions: dict, now: float) -> list:
    """Every still drive whose top seat heads() and asks me, but one driven on topics alone."""
    return [(top, drive, since) for top, drive, since in still_drives(sessions, now)
            if ASK.search(sessions[top].get("move") or "")
            and not all(sessions[nn].get("partial") for nn in drive[1:]) and heads(top)]


def advisor(drive: set) -> str:
    """The running advisor an idle drive's ask tells, one listing its sessions first, or ""."""
    import advising
    import follow
    import registry
    held = registry.entries()
    found = [(not any(n in drive and follow.same(r, held.get(n), n) for n, r in listed.items()), nn)
             for nn, listed in advising.lists(held) if nn not in drive]
    return min(found)[1] if found else ""


def ask_line(top: str, title: str, since: float, move: str) -> str:
    """The alarm's words for my advisor: the drive, since when, and its top seat's move."""
    return say("ask", f"The drive of session {top}, {title}, sits idle since {hour(since)}, "
                      f'and its top seat asks me: "{move}"')


def hangs(sessions: dict, now: float) -> list:
    """Every session mid-turn, nothing running and no API error, silent HUNG seconds, as (session, since)."""
    return [(nn, s["grew"]) for nn, s in sorted(sessions.items())
            if s.get("busy") and not s.get("closed") and not s.get("pending") and not s.get("failed")
            and s.get("grew") and now - s["grew"] >= HUNG]


def unanswered(sessions: dict, now: float) -> list:
    """Every driven session's ask its seat left unanswered STILL seconds, as (session, seat above, since)."""
    import finish
    out = []
    for nn, s in sorted(sessions.items()):
        ups, move = s.get("ups") or [], s.get("move") or ""
        above = sessions.get(ups[0]) if ups else None
        if (not above or s.get("partial") or not s.get("closed") or not ASK.search(move)
                or HOLD.search(move) or finish.DONE.search(move)):
            continue
        # The seat works on it, or carried it up: its own ask is its own seat's.
        if not above.get("closed") and above.get("woke", {}).get(nn, 0.0) >= s["said"]:
            continue
        if above.get("closed", 0.0) >= s["closed"] and ASK.search(above.get("move") or ""):
            continue
        if now - s["closed"] >= STILL:
            out.append((nn, ups[0], s["closed"]))
    return out


def slow(sessions: dict, runs: list) -> list:
    """Each slow run a team lead's mission holds, as (session, its lead, the run, its start, its limit)."""
    import launch
    out = []
    for nn, what, since, limit in runs:
        s = sessions.get(nn) or {}
        ups = s.get("ups") or []
        if ups and not s.get("partial") and launch.teams([ups[0]]):
            out.append((nn, ups[0], what, since, limit))
    return out


def lines(kind: str, nn: str, up: str, since: float, ups: list) -> list:
    """Whom the alarm tells, nearest seat first up to the owner, and its words, as [(seat, line)]."""
    at = hour(since)
    if kind == "idle":
        return [(u, say(kind, f"Your whole drive sits idle since {at}.")) for u in ups]
    if kind == "hang":
        return [(u, say(kind, f"Session {nn} is silent since {at}, in the middle of a turn.")) for u in ups]
    if kind == "forgotten":
        return [(up, say(kind, f"Session {nn} sits idle since {at}, and you sent it nothing."))]
    rest = ups[ups.index(up) + 1:] if up in ups else []
    return [(up, say(kind, f"Session {nn} waits on you since {at}."))] + [
        (u, say(kind, f"Session {nn} waits on session {up} since {at}.")) for u in rest]


def late_line(what: str, since: float, usually: str) -> str:
    """The alarm's words for a session whose own run is late: which run, its start, and its usual time."""
    usual = f"usually takes {usually}" if usually else "no usual time is kept for it"
    return say("late", f'Your run "{what}" is late: it started at {hour(since)}, and {usual}. '
                       "Read its log now, and tell me what holds it.")


def pending(tail: list) -> bool:
    """Whether a transcript's last records hold a call of the session's own still unanswered."""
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
    """Every session of a running, unpaused drive, as stills() and hangs() read it."""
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
        out[nn] = {"ups": chain, "title": rec.get("title", ""), "partial": nn in topics,
                   "closed": epoch(closed or ""), "said": epoch(transcripts.stamp(at)) if said else 0.0,
                   "move": move, "woke": woke(log), "busy": claude.get("status") == "busy",
                   "behind": wake.working(int(claude.get("pid") or 0)),
                   "grew": os.path.getmtime(path) if os.path.isfile(path) else 0.0,
                   "pending": pending(tail), "failed": bool(finish.failed(tail)), "worked": worked(tail),
                   "ready": ready(nn)}
    return out


def ready(nn: str) -> list:
    """The missions of team lead NN's plan ready to launch and not yet queued, as needs.py ready reads them."""
    import drive
    import needs
    import page
    import plans
    p = plans.plan(nn) if nn.endswith("0") else {}
    if not p.get("stages"):
        return []
    stopped, checked = page.tool("needs").seen(nn, p)
    if needs.faults(p, nn, stopped):
        return []
    queued = {m.get("id") for s in p["stages"] for m in s.get("missions") or [] if m.get("queued")}
    return [k for k in needs.ready(p, stopped, checked, drive.read(nn).get("passed", [])) if k not in queued]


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


def worked_since(seen: dict, seats, told: float) -> bool:
    """Whether a session among `seats` started working after `told`."""
    return any((seen.get(nn) or {}).get("worked", 0.0) > told for nn in seats)


def silenced(rung: dict, seen: dict) -> None:
    """Each stall told is forgotten once one of its sessions starts working."""
    for key in [k for k, kept in rung.items() if worked_since(seen, kept["seats"], kept["told"])]:
        del rung[key]


def turned_off() -> dict:
    """Each session I turned the alarm off for, as OFF keeps it."""
    try:
        with open(os.path.join(STATE, OFF)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def turn_off(numbers: list) -> None:
    """The alarm off for each session named, or for every one when none is."""
    import follow
    import registry
    kept = turned_off() | ({nn: follow.identity(nn) for nn in numbers} if numbers else {EVERY: {}})
    registry.write_whole(os.path.join(STATE, OFF), json.dumps(kept, indent=1) + "\n")


def turn_on(numbers: list) -> None:
    """The alarm on again for each session named, or for every one when none is."""
    import registry
    kept = {nn: r for nn, r in turned_off().items() if numbers and nn not in numbers}
    registry.write_whole(os.path.join(STATE, OFF), json.dumps(kept, indent=1) + "\n")


def off(*numbers: str) -> bool:
    """Whether I turned the alarm off for one of these sessions, not another since on its number."""
    import follow
    import registry
    kept = turned_off()
    if not kept or EVERY in kept:
        return bool(kept)
    held = registry.entries()
    return any(nn in kept and follow.same(kept[nn], held.get(nn), nn) for nn in numbers)


def my_last(nn: str, since: float) -> float:
    """When my newest line reached session NN at or after `since`, to its minute's end, or 0."""
    import registry
    import typist
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    said = typist.mine_since(nn, path, time.strftime(STAMP, time.localtime(since))) if os.path.isfile(path) else []
    if not said:
        return 0.0
    at = epoch(time.strftime("%Y-%m-%dT", time.localtime(since)) + said[-1][0] + ":59")
    return at if at >= since else at + 86400


def with_them(seen: dict, now: float, *numbers: str) -> float:
    """My newest line, in the last MINE seconds, into any session of these sessions' drives, or 0."""
    def top(nn: str) -> str:
        return ((seen.get(nn) or {}).get("ups") or [nn])[-1]
    tops = {top(nn) for nn in numbers}
    return max(my_last(nn, now - MINE) for nn in {*numbers, *(nn for nn in seen if top(nn) in tops)})


def quiet(seen: dict, now: float, *numbers: str) -> bool:
    """Whether nothing rings about these sessions now: turned off, or I typed into their drive lately."""
    return off(*numbers) or bool(with_them(seen, now, *numbers))


def coming(seen: dict, now: float, rung: dict) -> list:
    """Each line the alarm types next if nothing moves, soonest first, as {"at", "about", "to"}."""
    # A frozen session or a late run shows only STILL seconds from its ring, so work going well shows none.
    import drive as drives
    import page
    tab, far = page.tool("tests-page"), now + 86400

    def whole(top: str) -> list:
        return [top, *(nn for nn, s in seen.items() if (s.get("ups") or [""])[-1] == top)]
    found = [(("standstill", nn), [nn], seen[nn]["ups"], since + STILL) for nn, _, since in stills(seen, far)]
    found += [(("hang", nn), [nn], seen[nn]["ups"], since + HUNG) for nn, since in hangs(seen, now + HUNG - STILL)]
    first = {nn for _, about, to, _ in found for nn in (*about, *to[:1])}
    found += [(("forgotten", nn), [nn], [up], since + STILL) for nn, up, since in forgotten(seen, far)
              if not first & {nn, up}]
    first = {nn for _, about, to, _ in found for nn in (*about, *to[:1])}
    found += [(("idle", top), whole(top), [top], since + STILL) for top, seats, since in idles(seen, far)
              if not drives.held(top) and not first & {top, *seats}]
    found += [(("ask", top), drive, [advisor(set(drive))], since + STILL) for top, drive, since in asks(seen, far)
              if not drives.held(top) and not HOLD.search(seen[top]["move"])]
    found += [(("seat", top), [nn for nn in idle if not off(nn)], [owner(top, set(whole(top)))], since + STILL)
              for top, idle, since, _, _ in seat_idles(seen, far) if not drives.held(top)]
    told = [(("asked", nn), [nn], [up], since + STILL) for nn, up, since in unanswered(seen, far)]
    told += [(("slow", nn, what, int(since)), [nn], [nn, up], since + limit)
             for nn, up, what, since, limit in slow(seen, tab.slow_runs(now + STILL, SLOW))]
    for key, about, to, at in told:
        top, kept = seen[key[1]]["ups"][-1], rung.get(key)
        if drives.held(top):
            continue
        # Told already, its owner is told STILL seconds on, once.
        if kept and "owner" not in kept and top not in to:
            key, to, at = (*key, "owner"), [top], kept["told"] + STILL
        found.append((key, about, to, at))
    found += [(("late", nn, what, int(since)), [nn], [nn], tab.late_at(since, usual))
              for nn, what, since, usual in tab.late_runs(now + STILL)]
    import unfinished
    left = lambda e: min(e["next"] - e["worked"], e.get("hour", unfinished.HOUR) - e.get("total", 0))
    found += [(("unfinished", nn), [nn], seen[nn]["ups"][:1], now + max(left(e), 0))
              for nn, e in unfinished.read().items()
              if (seen.get(nn) or {}).get("ups") and unfinished.works(seen[nn]) and left(e) <= STILL
              and not drives.held(seen[nn]["ups"][-1])]
    out = []
    for key, about, to, at in found:
        if key in rung or not about or not any(to) or off(*about):
            continue
        mine = with_them(seen, now, *about)
        out.append({"at": max(at, mine + MINE if mine else 0), "about": about, "to": to})
    return sorted(out, key=lambda r: r["at"])


def next_for(nn: str) -> dict:
    """The next line typed about session NN or into it, as coming() gives it, or {}."""
    return next((r for r in NEXT if nn in r["about"] or nn in r["to"]), {})


def stall_once(rung: dict, now: float = 0) -> list:
    """One pass: each question unread and slow run told once, to its seat, then its owner; returns what rang."""
    import drive
    import page
    now = now or time.time()
    seen = picture()
    silenced(rung, seen)
    found = {}
    for nn, up, since in unanswered(seen, now):
        move = seen[nn]["move"]
        found[("asked", nn)] = (
            [(up, say("asked", f'Session {nn} asks you since {hour(since)}, unanswered: "{move}"'))],
            say("asked", f'Session {nn} asks session {up} since {hour(since)}, unanswered: "{move}"'), since)
    for nn, up, what, since, limit in slow(seen, page.tool("tests-page").slow_runs(now, SLOW)):
        advice = (f"Let it go on unless it is stuck, or ask session {up}." if what.startswith("Walk") else
                  f"Cut it to the files you changed and your objectives name, or ask session {up} to let it go on.")
        found[("slow", nn, what, int(since))] = (
            [(nn, say("slow", f'Your run "{what}" runs since {hour(since)}, past {limit // 60} minutes. {advice}')),
             (up, say("slow", f'Session {nn}\'s run "{what}" runs since {hour(since)}. Say go on, or cut it.'))],
            say("slow", f'Session {nn}\'s run "{what}" runs since {hour(since)}, under session {up}.'), since)
    for key in [k for k in rung if k[0] == "slow" and k not in found]:
        del rung[key]
    rang = []
    for key, (first, owner_line, since) in found.items():
        kind, nn = key[0], key[1]
        owner = seen[nn]["ups"][-1]
        what = f"{kind} of {nn} since {hour(since)}"
        if drive.held(owner) or quiet(seen, now, nn):
            continue
        if key not in rung:
            told = [seat for seat, line in first if tell(what, seat, line)]
            if told:
                rung[key] = {"told": now, "seats": [nn, *seen[nn]["ups"]]}
                log(f"{what}: told {', '.join(told)}")
                rang.append((kind, nn, told))
            continue
        kept, seats = rung[key], [seat for seat, _ in first]
        if owner in seats or "owner" in kept or now - kept["told"] < STILL:
            continue
        if tell(what, owner, owner_line):
            kept["owner"] = now
            log(f"{what}: told the owner {owner}")
            rang.append((kind, nn, [owner]))
    return rang


def once(rung: dict, now: float = 0) -> list:
    """One pass: each standstill, hang, forgotten session and idle drive told once; returns what rang."""
    import drive
    now = now or time.time()
    seen = picture()
    silenced(rung, seen)
    found = [("standstill", nn, up, since, [nn, *seen[nn]["ups"]]) for nn, up, since in stills(seen, now)
             if not quiet(seen, now, nn)] + [
        ("hang", nn, (seen[nn]["ups"] or [""])[0], since, [nn]) for nn, since in hangs(seen, now)
        if not quiet(seen, now, nn)]
    # A drive idle whose sessions rang already is told once, by that.
    told = {nn for _, nn, _, _, _ in found} | {up for _, _, up, _, _ in found}
    for nn, up, since in forgotten(seen, now):
        if not told & {nn, up} and not quiet(seen, now, nn):
            found.append(("forgotten", nn, up, since, [nn, up]))
    told |= {nn for _, nn, _, _, _ in found} | {up for _, _, up, _, _ in found}
    for top, seats, since in idles(seen, now):
        whole = [top, *(nn for nn, s in seen.items() if (s.get("ups") or [""])[-1] == top)]
        if not drive.held(top) and not told & {top, *seats} and not quiet(seen, now, *whole):
            found.append(("idle", top, "", since, whole))
    rang = []
    for kind, nn, up, since, seats in found:
        key, what = (kind, nn), f"{kind} of {nn} since {hour(since)}"
        if key in rung:
            continue
        ups = [nn] if kind == "idle" else seen[nn]["ups"]
        typed = [seat for seat, line in lines(kind, nn, up, since, ups) if tell(what, seat, line)]
        if not typed:
            continue
        rung[key] = {"told": now, "seats": seats}
        log(f"{what}: told {', '.join(typed)}")
        rang.append((kind, nn, up, since))
    return rang


def seat_once(rung: dict, now: float = 0) -> list:
    """One pass: each seat idle beside ready work told once to its drive's owner; returns what rang."""
    import drive as drives
    now = now or time.time()
    seen = picture()
    silenced(rung, seen)
    rang = []
    for top, idle, since, lead, ids in seat_idles(seen, now):
        key = ("seat", top)
        drive = {top, *(nn for nn, s in seen.items() if (s.get("ups") or [""])[-1] == top)}
        idle = [nn for nn in idle if not quiet(seen, now, nn)]
        if not idle or key in rung or drives.held(top) or not (to := owner(top, drive)):
            continue
        what = f"seat idle in {top}'s drive since {hour(since)}"
        if not tell(what, to, seat_line(idle, since, lead, ids)):
            continue
        rung[key] = {"told": now, "seats": [*idle, lead]}
        log(f"{what}: told {to}")
        rang.append((top, to, since))
    return rang


def late_once(rung: set, now: float = 0) -> list:
    """One pass: each run overdue told once to its own session; returns what rang."""
    import page
    tab = page.tool("tests-page")
    rang = []
    now = now or time.time()
    for nn, what, since, usual in tab.late_runs(now):
        key = ("late", nn, what, int(since))
        if key in rung or quiet(picture(), now, nn):
            continue
        if not tell(f"late {what} of {nn}", nn, late_line(what, since, tab.human(usual) if usual else "")):
            continue
        rung.add(key)
        log(f"late {what} of {nn}, started {hour(since)}: told {nn}")
        rang.append((nn, what, since))
    return rang


def unfinished_line(nn: str, entry: dict) -> str:
    """The alarm's words for a lead: its mission worked this long, and marked no objective."""
    told = (f"Session {nn} worked {int(entry['worked'] // 60)} minutes on mission {entry['mission']}, "
            "and marked no objective.")
    if not entry["rings"]:
        return say("unfinished", f"{told} Read its last turns, then type it what blocks, and the way around.")
    return say("unfinished", f"{told} Ring {entry['rings'] + 1} in a row. The block you named last still holds: hand "
                             "its seat over, stuck. It is gone: name the new one.")


def hour_line(nn: str, entry: dict) -> str:
    """The alarm's words for a lead: its mission's minutes, and how full its session is."""
    import context
    import registry
    pct = context.percent(registry.entries().get(nn) or {}, registry.claude_records())
    return say("hour", f"Session {nn} worked {int(entry['total'] // 60)} minutes on mission {entry['mission']}, and is "
                       f"{'of unread fullness' if pct is None else f'{pct}% full'}. Split its work, or hand it to a "
                       "fresh session.")


def unfinished_once(now: float = 0) -> list:
    """One pass: each team's mission an hour in, or working with no new mark, rings its lead; returns what rang."""
    import drive
    import launch
    import unfinished
    now = now or time.time()
    seen = picture()
    team = {nn: s for nn, s in seen.items() if s.get("ups") and launch.teams([s["ups"][0]])}
    before = unfinished.read()
    kept, rang = unfinished.count(team, before, now), []
    for nn, entry in kept.items():
        up, owner = team[nn]["ups"][0], team[nn]["ups"][-1]
        hour = entry["total"] >= entry["hour"]
        if not hour and entry["worked"] < entry["next"] or drive.held(owner) or quiet(seen, now, nn):
            continue
        what = (f"hour of {nn}, {int(entry['total'] // 60)} minutes" if hour
                else f"unfinished of {nn}, {int(entry['worked'] // 60)} minutes")
        if tell(what, up, hour_line(nn, entry) if hour else unfinished_line(nn, entry)):
            kept[nn] = unfinished.an_hour_in(entry) if hour else unfinished.rang(entry)
            log(f"{what}: told {up}")
            rang.append((nn, up, kept[nn]["rings"]))
    if kept != before:
        unfinished.write(kept)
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
    """One pass: each idle drive's ask told once to my advisor; returns what rang."""
    import drive as drives
    import registry
    now = now or time.time()
    seen, before = picture(), standing()
    kept = {top: dict(a) for top, a in before.items()
            if top in seen and not worked_since(seen, [top, *(nn for nn, s in seen.items()
                                                             if (s.get("ups") or [""])[-1] == top)],
                                                a.get("rang", 0.0))}
    rang = []
    for top, drive, since in asks(seen, now):
        move = seen[top]["move"]
        if top in kept or quiet(seen, now, *drive) or drives.held(top) or HOLD.search(move) or not (to := advisor(set(drive))):
            continue
        if not tell(f"ask of {top}", to, ask_line(top, seen[top].get("title", ""), since, move)):
            continue
        kept[top] = {"move": move, "since": since, "rang": now}
        log(f"ask of {top} since {hour(since)}: told my advisor {to}")
        rang.append((top, to, since))
    if kept != before:
        registry.write_whole(os.path.join(STATE, ASKS), json.dumps(kept, indent=1) + "\n")
    return rang


def watch(every: int = 60) -> None:
    """1100's stall alarm, for good: every pass each `every` seconds, one failing never silencing another."""
    # Time passing writes no file, so this is a timer, on a thread 1100 alone starts.
    rung: dict = {}
    late: set = set()
    stalls: dict = {}
    seats: dict = {}
    while True:
        for a_pass in (lambda: once(rung), lambda: late_once(late), ask_once, lambda: stall_once(stalls),
                       lambda: seat_once(seats), unfinished_once):
            try:
                a_pass()
            except Exception:
                traceback.print_exc()
        try:
            NEXT[:] = coming(picture(), time.time(), {
                **rung, **stalls, **seats, **dict.fromkeys(late, {}), **{("ask", top): {} for top in standing()}})
        except Exception:
            NEXT.clear()
            traceback.print_exc()
        time.sleep(every)
