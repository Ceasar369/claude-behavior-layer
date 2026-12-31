#!/usr/bin/env python3
"""stall_alarm.py — the stall alarm: one line typed once per stall, to the seat that can move it."""

# Plain code deciding nothing. It never reads what lib/told.py tells a wait, so one failing never silences the other.
# A silent session is timed, never judged by its words: they only tell a question I already saw, which stays quiet.

import json
import os
import re
import time
import traceback

# Seconds a session sits silent before its driver hears, and a slow run stands before its owner does.
STILL = 3 * 60
# Seconds a session mid-turn may stay silent, no command of its own
# running. Measured over 86 turns of one drive, the longest such silence
# was 3 minutes 12, a session waiting on Claude's advisor.
HUNG = 10 * 60
# Seconds a mission's one test run may take before the alarm tells it.
SLOW = 5 * 60
# Seconds after my last line in a drive before anything slow or frozen rings about it.
MINE = 15 * 60
# A move asking me something.
ASK = re.compile(r"^(ruling|action|answer)\b", re.I)

# What opens every line the alarm types. tools/successor.py's close reads it
# as the alarm's, never mine, and a turn it opens is no work.
ALARM = "Stall alarm: "
# The opening the alarm typed before its name: transcripts already written hold it.
OLD = "My timer: "
CASES = {"silent": "Session silent", "hang": "Frozen mid-turn", "late": "Run overdue", "slow": "Test run too slow",
         "unfinished": "No objective finished", "hour": "An hour in", "server": "Server too busy"}

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(HERE, "state", "stall-alarm")
LOG = "rings.log"
# Each stall told, as [its key, what its pass keeps of it]. Kept, so a restart of 1100 tells none twice.
TOLD = "told.json"
# Whom the log names when a question is mine: nothing is typed.
ME = "me"
# Each session the alarm is off for, by number, as tools/stall-alarm.py
# writes it: {"11": {"title", "session"}}. EVERY turns it off whole.
OFF = "off.json"
EVERY = "every"
# What coming() found at 1100's last pass: a session's Info panel reads it.
NEXT: list = []
STAMP = "%Y-%m-%dT%H:%M:%S"


def epoch(stamp: str) -> float:
    """A bookmark, this Mac's clock to the second, in epoch seconds. 0 for none."""
    return time.mktime(time.strptime(stamp, STAMP)) if stamp else 0.0


def hour(at: float) -> str:
    return time.strftime("%H:%M", time.localtime(at))


def say(kind: str, words: str) -> str:
    """One line of the alarm: its opening, its case's name, then its words."""
    return f"{ALARM}{CASES[kind]}. {words}"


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


def runs(nn: str, seen: dict, now: float, above: frozenset = frozenset()) -> bool:
    """Whether session NN's turn is open, or anything it started runs: a command, an agent, a session."""
    s = seen.get(nn)
    if not s or s.get("gone") or nn in above:
        return False
    # A capped session goes on by itself at its reset.
    if not s.get("closed") or s.get("capped", 0) > now or any(
            s.get(k) for k in ("busy", "pending", "behind", "started")):
        return True
    return any(runs(k, seen, now, above | {nn}) for k, d in seen.items() if (d.get("ups") or [""])[0] == nn)


def silent(seen: dict, now: float, still: float = STILL) -> list:
    """Every driven session silent STILL seconds, nothing it started running, as (session, its driver, since)."""
    out = []
    for nn, s in sorted(seen.items()):
        ups = s.get("ups")
        if not ups or s.get("gone") or runs(nn, seen, now):
            continue
        # A builder its stage's tester holds is idle by its lead's own plan, until that tester is ready to launch.
        if s.get("tester") and s["tester"] not in (seen.get(ups[0]) or {}).get("ready", ()):
            continue
        since = max(s["closed"], s.get("capped", 0))
        if now - since >= still:
            out.append((nn, ups[0], since))
    return out


def silent_line(nn: str, since: float) -> str:
    """The alarm's words for a silent session's driver."""
    return say("silent", f"Session {nn} sits silent since {hour(since)}, and nothing it started runs. "
                         "Send it its answer, its next work, or its stop.")


def hangs(sessions: dict, now: float) -> list:
    """Every session mid-turn, nothing running and no API error, silent HUNG seconds, as (session, since)."""
    return [(nn, s["grew"]) for nn, s in sorted(sessions.items())
            if s.get("busy") and not s.get("closed") and not s.get("pending") and not s.get("failed")
            and s.get("grew") and now - s["grew"] >= HUNG]


def hang_line(nn: str, since: float) -> str:
    """The alarm's words for each seat above a session frozen mid-turn."""
    return say("hang", f"Session {nn} is silent since {hour(since)}, in the middle of a turn.")


def slow(sessions: dict, held: list) -> list:
    """Each slow run a team lead's mission holds, as (session, its lead, the run, its start, its limit)."""
    import launch
    out = []
    for nn, what, since, limit in held:
        s = sessions.get(nn) or {}
        ups = s.get("ups") or []
        if ups and not s.get("partial") and launch.teams([ups[0]]):
            out.append((nn, ups[0], what, since, limit))
    return out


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


# What opens a turn's account of work, where a session's name brings me nothing, and what ends it.
ACCOUNT = re.compile(r"^\s*\*\*(?:Done|Running)[.:]?\*\*", re.I)
LABEL = re.compile(r"^\s*\*\*[^*]+\*\*\s*$")
TO_ME = re.compile(r"\byou(?:rs?)?\b", re.I)


def brings(words: str, nn: str) -> bool:
    """Whether a driver's closing WORDS bring me session NN's question: a sentence to me names it."""
    import follow
    account = False
    for line in words.splitlines():
        account = bool(ACCOUNT.match(line)) or account and not LABEL.match(line)
        if not account and any(follow.names(nn, said) and (TO_ME.search(said) or ASK.match(said))
                               for said in re.split(r"(?<=[.!?])\s+", line)):
            return True
    return False


def brought(up: str, nn: str, since: str) -> bool:
    """Whether driver UP told me of session NN's question in a turn it closed since the stamp SINCE."""
    import registry
    import transcripts
    # A driver handed over since told me in the conversation before this one.
    return any(brings(words, nn) for path in [*transcripts.handed(up), transcripts.of(registry.entries().get(up))]
               if path and os.path.isfile(path) for _, words in transcripts.closings(path, since))


def picture() -> dict:
    """Every session of a running, unpaused drive, as runs(), silent() and hangs() read it."""
    import wake
    with wake.once():
        return drawn()


def drawn() -> dict:
    """picture(), from one reading of this Mac's processes."""
    import drive
    import finish
    import follow
    import registry
    import successor
    import ties
    import transcripts
    import wake
    held, live = registry.entries(), registry.claude_records()
    over, topics = successor.driven_all(held), successor.topics(held)
    testers, pushing = held_by_testers(held), wake.pushing()

    def ups(nn: str) -> list:
        found = []
        while (nn := over.get(nn, "")) and nn not in found:
            found.append(nn)
        return found

    def ended(rec: dict, claude: dict):
        """When the session's last turn closed, in epoch seconds, or 0 while one runs."""
        if rec.get("ai"):  # another company's AI closes no turn in a transcript: its program says when it fell idle
            return 0.0 if claude.get("status") == "busy" else (claude.get("statusUpdatedAt") or 0) / 1000
        path = rec.get("transcript", "")
        return epoch(transcripts.closed_at(path) or "") if os.path.isfile(path) else 0.0

    # Each session holding one it launched, driven or not, that still works.
    started = {ties.launcher(nn, held) for nn, rec in held.items() if (claude := live.get(rec.get("session_id")))
               and (claude.get("status") == "busy" or not ended(rec, claude)
                    or wake.working(int(claude.get("pid") or 0)))}
    out = {}
    for nn in sorted(set(over) | set(over.values())):
        rec, chain = held.get(nn) or {}, ups(nn)
        if any(drive.state(u) == "paused" for u in [nn, *chain]):
            continue
        path = rec.get("transcript", "")
        claude = live.get(rec.get("session_id")) or {}
        closed, pid, tail = ended(rec, claude), int(claude.get("pid") or 0), registry.tail(path)
        said, at, move = transcripts.last_said(path) if closed else ("", {}, "")
        kept = successor.taken(chain[0]).get(nn) if chain else None
        # A move asking its own stop is its driver's to close, never a question of mine.
        asks = bool(closed and ASK.search(move) and not finish.DONE.search(move))
        cap = finish.cap(tail)
        reset = finish.reset_of(cap, rec.get("account", "")) if cap else 0
        out[nn] = {"ups": chain, "partial": nn in topics, "gone": not claude, "closed": closed, "move": move,
                   "mine": bool(kept and asks and follow.mine_to_answer(chain[0], nn, kept)),
                   "shown": bool(chain and asks and brought(chain[0], nn, transcripts.stamp(at))),
                   "busy": claude.get("status") == "busy", "dialog": claude.get("status") == "waiting",
                   "behind": wake.working(pid), "started": nn in started or bool(closed) and (
                       wake.testing(claude) or not pushing.isdisjoint({nn, pid})),
                   "grew": os.path.getmtime(path) if os.path.isfile(path) else 0.0,
                   "pending": pending(tail), "failed": bool(finish.failed(tail)),
                   "capped": reset + finish.AFTER if reset else 0,
                   "worked": closed if rec.get("ai") else worked(tail),
                   "ready": ready(nn), "tester": testers.get(nn, "")}
    return out


def held_by_testers(held: dict) -> dict:
    """Each session whose mission is marked whole and waits on its stage's tester, by number: that tester's id."""
    import needs
    import page
    import plans
    out, stopped = {}, {}
    for nn, (lead, k) in plans.owners(held).items():
        p = plans.plan(lead)
        t = needs.tester(p, k)
        if not t or not needs.marked(plans.mission(lead, k)):
            continue
        if lead not in stopped:
            stopped[lead] = page.tool("needs").seen(lead, p)[0]
        if t not in stopped[lead]:
            out[nn] = t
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


def silenced(rung: dict, seen: dict) -> None:
    """Each stall told is forgotten once one of its sessions starts working."""
    for key in [k for k, kept in rung.items()
                if any((seen.get(nn) or {}).get("worked", 0.0) > kept["told"] for nn in kept["seats"])]:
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
    import transcripts
    import typist
    path = transcripts.of(registry.entries().get(nn))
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
    """Whether nothing slow or frozen rings about these sessions now: turned off, or I typed into their drive lately."""
    return off(*numbers) or bool(with_them(seen, now, *numbers))


def talked(nn: str, now: float) -> float:
    """When I last typed a sentence into session NN, in the last MINE seconds, or 0."""
    import typist
    # My line into its driver, my Send or my button leaves its silence to that driver: only sentences there hold it.
    said = typist.sentences(nn, time.strftime(STAMP, time.localtime(now - MINE)))
    return epoch(said[-1]) if said else 0.0


def coming(seen: dict, now: float, rung: dict) -> list:
    """Each line the alarm types next if nothing moves, soonest first, as {"at", "about", "to"}."""
    # A frozen session or a late run shows only STILL seconds from its ring, so work going well shows none.
    import drive as drives
    import page
    tab = page.tool("tests-page")
    # A question that is mine, or that I saw, is typed nowhere, so no line of it comes.
    found = [(("silent", nn), [nn], [up], since + STILL) for nn, up, since in silent(seen, now, 0)
             if not seen[nn].get("mine") and not seen[nn].get("shown") and not drives.held(seen[nn]["ups"][-1])]
    found += [(("hang", nn), [nn], seen[nn]["ups"], since + HUNG) for nn, since in hangs(seen, now + HUNG - STILL)]
    for nn, up, what, since, limit in slow(seen, tab.slow_runs(now + STILL, SLOW)):
        key, to, at = ("slow", nn, what, int(since)), [nn, up], since + limit
        top, kept = seen[nn]["ups"][-1], rung.get(key)
        if drives.held(top):
            continue
        # Told already, its owner is told STILL seconds on, once.
        if kept and "owner" not in kept and top not in to:
            key, to, at = (*key, "owner"), [top], kept["told"] + STILL
        found.append((key, [nn], to, at))
    found += [(("late", nn, what, int(since)), [nn], [nn], tab.late_at(since, usual))
              for nn, what, since, usual in tab.late_runs(now + STILL)]
    import unfinished
    clocks = unfinished.read()
    for nn, team in (timed(seen) if clocks else {}).items():
        e, never = clocks.get(nn) or {}, float("inf")
        if not e.get("at") or drives.held(seen[nn]["ups"][-1]):
            continue
        whole = never if e["still"] else e["hour"] - e["total"]
        stuck = e["next"] - e["worked"] if team and unfinished.works(seen[nn]) else never
        if min(whole, stuck) <= STILL:
            to = hour_seats(seen[nn]["ups"], e) if whole <= stuck else seen[nn]["ups"][:1]
            found.append((("unfinished", nn), [nn], to, now + max(min(whole, stuck), 0)))
    out = []
    for key, about, to, at in found:
        if key in rung or not any(to) or off(*about):
            continue
        mine = talked(about[0], now) if key[0] == "silent" else with_them(seen, now, *about)
        out.append({"at": max(at, mine + MINE if mine else 0), "about": about, "to": to})
    return sorted(out, key=lambda r: r["at"])


def next_for(nn: str) -> dict:
    """The next line typed about session NN or into it, as coming() gives it, or {}."""
    return next((r for r in NEXT if nn in r["about"] or nn in r["to"]), {})


def silent_once(rung: dict, now: float = 0) -> list:
    """One pass: each silent session told once, to its driver; a question I saw, or mine to answer, to nobody."""
    import drive
    now = now or time.time()
    seen = picture()
    silenced(rung, seen)
    rang = []
    for nn, up, since in silent(seen, now, 0):
        key, s = ("silent", nn), seen[nn]
        told = {"told": now, "seats": [nn]}
        if key in rung:
            continue
        if s.get("shown"):
            # Kept at once: its driver's conversation may be gone by the next look.
            rung[key] = told
            log(f"asked of {nn} since {hour(since)}: its driver {up} brought it to me")
            continue
        if now - since < STILL or drive.held(s["ups"][-1]) or off(nn) or talked(nn, now):
            continue
        if s.get("mine"):
            if now - since >= MINE:
                rung[key] = told
                log(f"asked of {nn} since {hour(since)}: told {ME}")
                rang.append((nn, ME))
            continue
        what = f"silent of {nn} since {hour(since)}"
        if tell(what, up, silent_line(nn, since)):
            rung[key] = told
            log(f"{what}: told {up}")
            rang.append((nn, up))
    return rang


def hang_once(rung: dict, now: float = 0) -> list:
    """One pass: each session frozen mid-turn told once, to each seat above it; returns what rang."""
    now = now or time.time()
    seen = picture()
    silenced(rung, seen)
    rang = []
    for nn, since in hangs(seen, now):
        if ("hang", nn) in rung or quiet(seen, now, nn):
            continue
        what = f"hang of {nn} since {hour(since)}"
        typed = [up for up in seen[nn]["ups"] if tell(what, up, hang_line(nn, since))]
        if typed:
            rung["hang", nn] = {"told": now, "seats": [nn]}
            log(f"{what}: told {', '.join(typed)}")
            rang.append((nn, since))
    return rang


def slow_once(rung: dict, now: float = 0) -> list:
    """One pass: each slow run told once, to its session and lead, then its owner; returns what rang."""
    import drive
    import page
    now = now or time.time()
    seen = picture()
    silenced(rung, seen)
    found = {("slow", nn, what, int(since)): (nn, up, what, since, limit)
             for nn, up, what, since, limit in slow(seen, page.tool("tests-page").slow_runs(now, SLOW))}
    for key in [k for k in rung if k not in found]:
        del rung[key]
    rang = []
    for key, (nn, up, what, since, limit) in found.items():
        top, at = seen[nn]["ups"][-1], hour(since)
        if drive.held(top) or quiet(seen, now, nn):
            continue
        named = f"slow of {nn} since {at}"
        if key not in rung:
            advice = (f"Let it go on unless it is stuck, or ask session {up}." if what.startswith("Walk") else
                      f"Cut it to the files you changed and your objectives name, or ask session {up} to let it go on.")
            first = [(nn, f'Your run "{what}" runs since {at}, past {limit // 60} minutes. {advice}'),
                     (up, f'Session {nn}\'s run "{what}" runs since {at}. Say go on, or cut it.')]
            told = [seat for seat, words in first if tell(named, seat, say("slow", words))]
            if told:
                rung[key] = {"told": now, "seats": [nn, *seen[nn]["ups"]]}
                log(f"{named}: told {', '.join(told)}")
                rang.append((nn, told))
            continue
        kept = rung[key]
        if top in (nn, up) or "owner" in kept or now - kept["told"] < STILL:
            continue
        if tell(named, top, say("slow", f'Session {nn}\'s run "{what}" runs since {at}, under session {up}.')):
            kept["owner"] = now
            log(f"{named}: told the owner {top}")
            rang.append((nn, [top]))
    return rang


def lead_for(nn: str) -> str:
    """The running team's lead a busy server is told to: session NN's own, else the one whose drive began last, or ""."""
    import drive
    import plans
    import registry
    leads = [n for n in registry.entries() if drive.state(n) == "running" and not drive.held(n)]
    own = plans.team(nn) if nn else ""
    return own if own in leads else max(leads, key=lambda n: drive.read(n)["taken"], default="")


def server_once(rung: dict, now: float = 0) -> list:
    """One pass: each server tools/memory-guard.py found too busy told once, to the running team's lead; returns what rang."""
    import page
    found = page.tool("system-page").findings()
    if found is None:
        return []
    rows = {("server", f["id"]): f for f in found if f.get("kind") == "server"}
    for key in [k for k in rung if k not in rows]:
        del rung[key]
    rang = []
    for key, f in rows.items():
        lead = "" if key in rung else lead_for(f.get("session") or "")
        # With no team running, its row on 1100's System page is all that says it.
        if not lead or off(lead):
            continue
        what = f"server {f['short']} since {f['clock']}"
        if tell(what, lead, say("server", f"{f['said']} Nothing was stopped.")):
            rung[key] = {"told": now or time.time(), "seats": [lead]}
            log(f"{what}: told {lead}")
            rang.append((f["id"], lead))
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


def hour_seats(ups: list, entry: dict) -> list:
    """Whom a mission's hour ring tells: its lead, then from the second ring on the seat driving that lead too."""
    import unfinished
    return ups[:2] if entry["hour"] > unfinished.HOUR else ups[:1]


# What the hour ring asks. Its line carries each act, so a lead already running needs no page.
ACTS = ("Name what holds it, then do the act beside it now. It waits for a test turn: cut the run to the files changed. "
        "It waits on another session: move that session first. It reads its mends again: one last reading, then it ends. "
        "It simply builds: it goes on, and its work is never shared out. In every case, get one finish time from it, for "
        "everything.")
ENDS = ("pick one end now. It goes on with a new finish time, or it ends on what is proven and the rest becomes a later "
        "mission.")
OLDER = ("A fault older than the mission never holds its finish, unless it makes the new work itself fail: the session "
         "writes it down and ends, and its lead launches that fault's own mission at once.")


def hour_line(nn: str, entry: dict, ups: list) -> str:
    """The alarm's words on a mission's whole time: its minutes, seats used and work left, then what the seats above do."""
    import unfinished
    seats, left = entry["seats"], entry["of"] - entry["marked"]
    on = f" on mission {entry['mission']}" if entry["mission"] else ""
    work = f"has {left} of {entry['of']} objectives left" if entry["of"] else "lists no objectives"
    if entry["hour"] == unfinished.HOUR:
        then = ACTS
    elif len(ups) > 1:
        then = f"Session {ups[1]}, which drives session {ups[0]}: {ENDS}"
    else:
        then = f"Nobody drives you: {ENDS} Tell me which in one line."
    return say("hour", f"Session {nn} has taken {int(entry['total'] // 60)} minutes{on}, its waits on me aside. It used "
                       f"{seats} seat{'s' if seats > 1 else ''}, and {work}. {then} {OLDER}")


def timed(seen: dict) -> dict:
    """Each session whose time is told: True for a team's mission, rung for no new mark too, False for any but a lead my advisor drives."""
    import advising
    import launch
    import registry
    held, out = registry.entries(), {}
    for nn, s in seen.items():
        if not s.get("ups") or s.get("partial"):
            continue
        up = s["ups"][0]
        if launch.teams([up]):
            out[nn] = True
        elif not launch.teams([nn]) and advising.first(up, held) and not advising.lead(str(held[up].get("title", ""))):
            out[nn] = False
    return out


def unfinished_once(now: float = 0) -> list:
    """One pass: each mission an hour in, or a team's working with no new mark, rings the seats above; returns what rang."""
    import drive
    import unfinished
    now = now or time.time()
    seen = picture()
    clocks, before = timed(seen), unfinished.read()
    kept, rang = unfinished.count(seen, clocks, before, now), []
    for nn, team in clocks.items():
        entry, ups = kept.get(nn) or {}, seen[nn]["ups"]
        if not entry.get("at"):
            continue
        hour, stuck = entry["total"] >= entry["hour"], team and entry["worked"] >= entry["next"]
        # A seat whose pane took no line at the last ring is told as soon as it takes one.
        seats = hour_seats(ups, entry) if hour else [up for up in entry["owed"] if up in ups]
        if not (seats or stuck) or drive.held(ups[-1]) or quiet(seen, now, nn):
            continue
        what = f"hour of {nn}, {int(entry['total'] // 60)} minutes"
        typed = [up for up in seats if tell(what, up, hour_line(nn, entry, ups))]
        if typed:
            kept[nn] = {**(unfinished.hour_rang(entry) if hour else entry), "owed": [up for up in seats if up not in typed]}
        elif stuck and not hour:
            what = f"unfinished of {nn}, {int(entry['worked'] // 60)} minutes"
            typed = [up for up in ups[:1] if tell(what, up, unfinished_line(nn, entry))]
            if typed:
                kept[nn] = unfinished.rang(entry)
        if typed:
            log(f"{what}: told {', '.join(typed)}")
            rang.append((nn, typed, kept[nn]["rings"]))
    if kept != before:
        unfinished.write(kept)
    return rang


def told_before() -> dict:
    """Each stall TOLD keeps, by its key, or {} when it holds none."""
    try:
        with open(os.path.join(STATE, TOLD)) as f:
            return {tuple(key): kept for key, kept in json.load(f)}
    except (OSError, ValueError, TypeError):
        return {}


def keep_told(told: dict) -> None:
    """Every stall told, kept for 1100's next start, written only when one changed."""
    import registry
    if told != told_before():
        registry.write_whole(os.path.join(STATE, TOLD), json.dumps([[k, v] for k, v in told.items()], indent=1) + "\n")


def watch(every: int = 60) -> None:
    """1100's stall alarm, for good: every pass each `every` seconds, one failing never silencing another."""
    # Time passing writes no file, so this is a timer, on a thread 1100 alone starts.
    # My pause in a full session is time passing too: its handover starts here.
    import page
    before = told_before()

    def of(kind: str) -> dict:
        return {key: kept for key, kept in before.items() if key[0] == kind}
    silences, frozen, slows, busy = of("silent"), of("hang"), of("slow"), of("server")
    # Nothing clears a late run's key while 1100 runs, so a start drops those a day old.
    late = {key for key in of("late") if time.time() - key[3] < 86400}
    while True:
        for a_pass in (lambda: silent_once(silences), lambda: hang_once(frozen), lambda: late_once(late),
                       lambda: slow_once(slows), lambda: server_once(busy), unfinished_once,
                       lambda: page.tool("handover-page").unpressed()):
            try:
                a_pass()
            except Exception:
                traceback.print_exc()
        told = {**silences, **frozen, **slows, **busy, **dict.fromkeys(late, {})}
        try:
            keep_told(told)
        except Exception:
            traceback.print_exc()
        try:
            NEXT[:] = coming(picture(), time.time(), told)
        except Exception:
            NEXT.clear()
            traceback.print_exc()
        time.sleep(every)
