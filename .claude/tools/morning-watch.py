#!/usr/bin/env python3
"""morning-watch.py — each morning at 07:00, says in five lines what broke overnight, from what the disk already holds."""

import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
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

USAGE = """\
It reads: GitHub's checks and night run, the last deploy, band 00's failed servers, Healthchecks.io's last
answer, the almanac's and behaviour's publishing, sessions whose Claude went away without `/9-stop`, programs
the memory guard stopped, and the stall alarm's rings. What was mended before 07:00 is left out.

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


def seek() -> dict | None:
    """What broke last night, as one finding, or None."""
    broke = [line for read in (checks, deploys, servers, pings, published, gone, stopped, stalls) for line in read(*night())]
    if not broke:
        return None
    lines = broke if len(broke) <= 5 else [*broke[:4], f"And {len(broke) - 4} more, in `.claude/state/clock-watch/morning.json`."]
    said = f"{page.count(len(broke), 'thing')} broke overnight"
    return clock_watch.finding(
        "morning", "warn", said, f"{said}.", broke, lines,
        "`.claude/state/clock-watch/morning.json` lists under `things` what broke overnight. Find the cause of each, and "
        "fix none before my yes. Done when: each cause is named, its proof shown, with the fix you propose · 20 minutes.")


if __name__ == "__main__":
    clock_watch.main("morning", seek, {"StartCalendarInterval": {"Hour": MORNING, "Minute": 0}}, __doc__, USAGE)
