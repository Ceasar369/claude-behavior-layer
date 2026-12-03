"""revision.py — a plan's open revision, and the missions it holds back from launch.

tools/autonomous-drive.py revise opens a revision, in its plan's
autonomous-drive/revision.json. Its plan's writer keeps a row per mission
there, each with its verdict. While it is open, a driver may take the plan
and drive it. A mission then launches only when its row reads unchanged, and
so does every mission it needs, all the way down. Every other one waits for
revised. A new ruling turning a row from unchanged holds that mission again,
if it has not launched yet.

The record stays in the seat that opened it, even once a driver takes the
plan. A team's plan finds it through the drive that launched the team: that
drive's thinker, or the drive's own seat when it has none. Its rows are
named with the team's seat, as 30-A1. A seat's own plan, run where it was
written, finds it in its own folder, its rows named A1.
"""

import json
import os

import drive
import needs
import registry

FILE = "revision.json"


def record(nn: str) -> dict:
    """Seat NN's revision record, {} with none. One that will not parse reads as open."""
    p = os.path.join(registry.folder(nn), drive.AUTONOMOUS, FILE)
    if not os.path.isfile(p):
        return {}
    try:
        with open(p) as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = None
    if not isinstance(got, dict) or not got:
        return {"state": "open", "opened": "a time its record no longer tells"}
    return got


def whose(seat: str) -> tuple:
    """Where the revision of SEAT's own plan sits, as (its seat, its rows' prefix)."""
    by = str(drive.autonomous(seat).get("by", ""))
    if not by:
        return seat, ""
    return str(drive.autonomous(by).get("thinker", "")) or by, f"{seat}-"


def holds(seat: str, p: dict) -> dict:
    """held(), for the plan P seat SEAT runs as its own."""
    return held(p, *whose(seat))


def held(p: dict, at: str, prefix: str) -> dict:
    """Each mission of plan P, not launched yet, that seat AT's open revision
    holds back, with why: its own verdict, or one of a mission it needs.
    PREFIX names P's rows there."""
    r = record(at)
    if r.get("state") != "open":
        return {}
    rows = r.get("missions") if isinstance(r.get("missions"), dict) else {}
    where = {m["id"]: m for s in p.get("stages", []) for m in s.get("missions", [])}

    def verdict(k: str) -> str:
        row = rows.get(prefix + k)
        return str(row.get("verdict") or "no verdict yet") if isinstance(row, dict) else "no verdict yet"

    why = {}

    def cause(k: str, seen: tuple) -> str:
        if k not in why:
            v = verdict(k)
            why[k] = "" if v == "unchanged" else f"{k} reads {v} in session {at}'s open revision"
            for on in (e.get("on") for e in needs.of(where[k])):
                if not why[k] and on in where and on not in seen:
                    why[k] = cause(on, seen + (k,))
        return why[k]

    return {k: cause(k, ()) for k, m in where.items() if not m.get("session") and cause(k, ())}
