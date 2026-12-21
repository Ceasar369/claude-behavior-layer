#!/usr/bin/env python3
"""unused-watch.py — every 3 hours, lists the local sites, build copies and test databases no running session uses."""

import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import clock_watch  # noqa: E402
import launch  # noqa: E402
import page  # noqa: E402
import ports  # noqa: E402
import registry  # noqa: E402

EVERY = 3 * 3600
# The tests' own databases: a gate's, a test copy's, two copies' on one database, a test run's corners.
TESTS = re.compile(r"(?:gate|test_copy|tp|ect)_")
# A session's own database: its number, then the part it copies.
SEATED = re.compile(r"s(\d\d)_")
# Each database: its name, when it was made, and how many programs hold it open.
DATABASES = ("select datname, extract(epoch from (pg_stat_file('base/' || oid || '/PG_VERSION')).modification)::bigint, "
             "(select count(*) from pg_stat_activity a where a.datname = d.datname) from pg_database d order by 1")

USAGE = """\
Unused means: its number's session no longer runs, and a copy or a database is 3 hours old. A test database
is unused only while no program holds it open. Band 00's sites and databases belong to everyone, and are never listed.

It removes nothing. Its finding shows on 1100/system, beside the memory guard's, and goes once nothing
is left unused. State: .claude/state/clock-watch/unused.json, its log beside it."""


def sites(live: set) -> list:
    """Each port of a session's own that still listens, its session gone."""
    return [str(p) for p in sorted(ports.listeners())
            if ports.in_scheme(p) and (nn := f"{ports.plain(p) % 100:02d}") != "00" and nn not in live]


def copies(live: set) -> list:
    """Each build or fix copy beside the project, its session gone."""
    beside, name = os.path.split(registry.ROOT)
    own = re.compile(re.escape(name) + r"-(?:build|fix)-(\d\d)")
    return [e for e in sorted(os.listdir(beside)) if (m := own.fullmatch(e)) and m[1] not in live
            and time.time() - os.stat(os.path.join(beside, e)).st_birthtime > EVERY]


def databases(live: set) -> list:
    """Each test database nothing uses."""
    if not ports.PG_ISREADY:
        return []
    r = subprocess.run([os.path.join(os.path.dirname(ports.PG_ISREADY), "psql"), "-d", "postgres", "-p", str(ports.POSTGRES),
                        "-AtF", "\t", "-c", DATABASES], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(f"the databases cannot be read: {r.stderr.strip()}")
    out = []
    for name, made, held in (line.split("\t") for line in r.stdout.splitlines()):
        seat = SEATED.match(name)
        idle = held == "0" and time.time() - int(made) > EVERY
        if idle and (seat[1] not in live if seat else TESTS.match(name)):
            out.append(name)
    return out


def seek() -> dict | None:
    """What nothing uses now, as one finding, or None."""
    live = launch.live()
    found = [("local site", sites(live)), ("build copy", copies(live)), ("test database", databases(live))]
    counted = [(page.count(len(got), word) if word != "build copy" else f"{len(got)} build cop{'y' if len(got) == 1 else 'ies'}", got)
               for word, got in found if got]
    if not counted:
        return None
    said = " · ".join(n for n, _ in counted)
    lines = [f"{n}: {', '.join(got)}" for n, got in counted]
    return clock_watch.finding(
        "unused", "unused", f"Unused: {said}", f"Unused: {said}.", [g for _, got in counted for g in got], lines,
        "Nothing on this Mac seems to use what `.claude/state/clock-watch/unused.json` lists under `things`. Check each "
        "one yourself: a copy may hold work never brought into my code. Then tell me which should go, and remove none before my yes. "
        "Done when: each one is marked safe to remove or still used, its proof shown · 15 minutes.")


if __name__ == "__main__":
    clock_watch.main("unused", seek, {"StartInterval": EVERY}, __doc__, USAGE)
