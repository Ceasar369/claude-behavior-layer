#!/usr/bin/env python3
"""morning-watch.py — each morning at 07:00, says in five lines what broke overnight, and which count of yesterday jumped."""

import datetime
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import clock_watch  # noqa: E402
import healthchecks  # noqa: E402
import launch  # noqa: E402
import page  # noqa: E402
import registry  # noqa: E402
import roads  # noqa: E402
import stall_alarm  # noqa: E402

# The night runs from 20:00 the evening before to 07:00.
EVENING, MORNING = 20, 7
STATE = os.path.join(registry.ROOT, ".claude", "state")
PUSHES = os.path.join(STATE, "push-watch", "log")
GUARD = os.path.expanduser("~/Library/Logs/memory-guard.log")
RINGS = os.path.join(stall_alarm.STATE, stall_alarm.LOG)
STAMP = "%Y-%m-%d %H:%M:%S"
# One push's verdict, as push-watch.py logs it.
VERDICT = re.compile(r"^(\S+ \S+) · (\S+) · session (\S+) · .*GitHub's checks (failed|successfully)")
# A program the memory guard stopped, as it logs it.
STOPPED = re.compile(r"^(\S+ \S+) finding (?:stop|fence)-\S+: \d\d:\d\d · (.+)$")
# Sessions frozen mid-turn, or a run overdue, as the stall alarm logs each ring. A silent one, its driver moves.
STALL = re.compile(r"^(\S+) (?:hang|late) of (\d\d(?:, \d\d)*)")
# My behaviour lead's seat, and the days a count is compared to.
LEAD, DAYS = "02", 7
# A count jumps at twice its usual, the middle one of its last DAYS, and FEWEST above it: 1 then 3 is no jump.
FEWEST = 5

USAGE = """\
It reads: GitHub's checks and night run, the last deploy, band 00's failed servers, Healthchecks.io's last
answer, the almanac's and behaviour's publishing, sessions whose Claude went away without `/9-stop`, programs
the memory guard stopped, and the stall alarm's rings. What was mended before 07:00 is left out.

It also counts how my sessions behaved the day before, as morning-count.py does, and keeps each day's numbers in
.claude/state/clock-watch/counts.json. A number jumps when it is at least twice its usual, the middle one of its last
seven days, and at least five above it. A jump is typed to session 02 when that is my behaviour lead. Otherwise it
shows with the rest. No jump says nothing.

Past five, the fifth line counts the rest. It asks no network. Its finding shows on 1100/system, beside the
memory guard's, until I dismiss it or the next morning. State: .claude/state/clock-watch/morning.json."""


def night() -> tuple:
    """Last night's start and end, as each log writes its times."""
    today = datetime.date.today()
    at = lambda day, hour: datetime.datetime.combine(day, datetime.time(hour)).strftime(STAMP)
    return at(today - datetime.timedelta(days=1), EVENING), at(today, MORNING)


def logged(path: str, shape: re.Pattern, start: str, end: str) -> list:
    """Each line of a log the night holds, matched by SHAPE, its time first; none when it was never written."""
    try:
        with open(path, errors="replace") as f:
            return [m for line in f if (m := shape.match(line)) and start <= m[1].replace("T", " ") < end]
    except FileNotFoundError:
        return []


def checks(start: str, end: str) -> list:
    """GitHub's last verdict, when it is red, and the night run's."""
    seen, out = logged(PUSHES, VERDICT, start, end), []
    if seen and seen[-1][4] == "failed":
        out.append(f"GitHub's checks failed at {seen[-1][1][11:16]}, on session {seen[-1][3]}'s push {seen[-1][2]}.")
    word = roads.night()
    return out + ([roads.night_line(word)] if word.get("state") == "red" else [])


def deploys(start: str, end: str) -> list:
    """The last deploy, when it began overnight and never ended."""
    try:
        last = max(n for n in os.listdir(roads.DEPLOYS) if re.fullmatch(r"\d{4}-\d\d-\d\d-\d{4}", n))
    except (OSError, ValueError):
        return []
    began = f"{last[:10]} {last[11:13]}:{last[13:]}"
    if not start <= began < end or os.path.exists(os.path.join(roads.DEPLOYS, last, "after.json")):
        return []
    return [f"The deploy of {began[11:]} never finished."]


def servers(start: str, end: str) -> list:
    """Each band-00 server down now."""
    try:
        with open(page.tool("band-start").failed(registry.ROOT)) as f:
            fell = json.load(f)
    except FileNotFoundError:
        return []
    return [f"Band 00's {where.removeprefix('code/')} is down: {e.get('line', '')}" for where, e in fell.items()]


def pings(start: str, end: str) -> list:
    """Each Healthchecks.io check late or down now."""
    down = [c["name"] for c in healthchecks.kept().get("checks") or [] if c["state"] in ("late", "down")]
    return [f"Healthchecks.io hears nothing from {', '.join(down)}."] if down else []


def published(start: str, end: str) -> list:
    """The almanac or the behaviour, its last publishing refused overnight."""
    out = []
    for road in ("almanac", "behaviour"):
        got = roads.last(road)
        if got.get("red") and start <= got.get("at", "") < end:
            why = got.get("said", "").partition(": ")[2].split(". ")[0].rstrip(".")
            out.append(f"The {road} reads red since {got['at'][11:16]}: {why}.")
    return out


def gone(start: str, end: str) -> list:
    """Each session whose Claude went away overnight without its stop."""
    live, out = launch.live(), []
    for nn, r in sorted(registry.entries().items()):
        talk = r.get("transcript") or ""
        if nn not in live and os.path.isfile(talk) and start <= datetime.datetime.fromtimestamp(
                os.path.getmtime(talk)).strftime(STAMP) < end:
            out.append(r.get("title", nn))
    return [f"{page.count(len(out), 'session')} went away without `/9-stop`: {', '.join(out)}."] if out else []


def stopped(start: str, end: str) -> list:
    """What the memory guard stopped."""
    seen = logged(GUARD, STOPPED, start, end)
    return [f"The memory guard stepped in {page.count(len(seen), 'time')}, last at {seen[-1][1][11:16]}: {seen[-1][2]}"] if seen else []


def stalls(start: str, end: str) -> list:
    """The stall alarm's rings."""
    seen = logged(RINGS, STALL, start, end)
    return [f"Work stalled {page.count(len(seen), 'time')}, last at {seen[-1][1][11:16]}, session {seen[-1][2]}."] if seen else []


def jumps(day: str, kept: dict) -> list:
    """Each of DAY's numbers that jumped, beside its usual."""
    out = []
    for name, (n, _) in kept[day]["numbers"].items():
        before = [kept[d]["numbers"][name][0] for d in sorted(kept) if d < day and name in kept[d]["numbers"]][-DAYS:]
        usual = statistics.median(before) if before else n
        if n >= max(2 * usual, usual + FEWEST):
            out.append(f"{n} {name}, usually {usual:g}")
    return out


def counted(start: str, end: str) -> list:
    """Yesterday's numbers, kept; those that jumped, unless my behaviour lead was told."""
    day, path = start[:10], os.path.join(clock_watch.STATE, "counts.json")
    keep = lambda: registry.write_whole(path, json.dumps(kept, indent=1) + "\n")
    try:
        kept = {}
        if os.path.exists(path):
            with open(path) as f:
                kept = json.load(f)
        # The first morning, or after some with the Mac off, the days before are counted too: a usual needs its week.
        for back in range(DAYS, -1, -1):
            one = (datetime.date.fromisoformat(day) - datetime.timedelta(days=back)).isoformat()
            if one not in kept:
                kept[one] = {"numbers": page.tool("morning-count").count(one), "told": False}
                keep()
    except Exception as e:  # what broke overnight still shows
        return [f"The morning count failed: {type(e).__name__}: {e}"]
    jumped = jumps(day, kept)
    if not jumped or kept[day]["told"]:
        return []
    line = (f"Morning count of {day}: {'; '.join(jumped)}. Read that day's sessions for why, then bring me the fix to rule.")
    if advising.lead(str(registry.entries().get(LEAD, {}).get("title", ""))) and stall_alarm.tell("morning count", LEAD, line):
        kept[day]["told"] = True
        keep()
        return []
    return [f"On {day}: {'; '.join(jumped)}."]


def seek() -> dict | None:
    """What broke last night or jumped yesterday, as one finding, or None."""
    broke = [line for read in (counted, checks, deploys, servers, pings, published, gone, stopped, stalls)
             for line in read(*night())]
    if not broke:
        return None
    lines = broke if len(broke) <= 5 else [*broke[:4], f"And {len(broke) - 4} more, in `.claude/state/clock-watch/morning.json`."]
    said = f"{page.count(len(broke), 'thing')} broke or jumped"
    return clock_watch.finding(
        "morning", "warn", said, f"{said}.", broke, lines,
        "`.claude/state/clock-watch/morning.json` lists under `things` what broke overnight, or jumped yesterday. Find the cause of each, and "
        "fix none before my yes. Done when: each cause is named, its proof shown, with the fix you propose · 20 minutes.")


if __name__ == "__main__":
    clock_watch.main("morning", seek, {"StartCalendarInterval": {"Hour": MORNING, "Minute": 0}}, __doc__, USAGE)
