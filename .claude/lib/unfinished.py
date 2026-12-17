"""unfinished.py — how long each mission has worked, whole, and since it last marked an objective."""
# lib/stall_alarm.py counts it once a minute, and rings its lead each EACH seconds.
# Working time alone counts: a mission waiting on me or on another session stands still here.

import json
import os

import follow
import missions
import registry

# Working seconds with no objective marked before each ring.
EACH = 15 * 60
# Working seconds of one session on one mission, marks or none, before its lead hears its time, and each as many more.
HOUR = 60 * 60
# The most one pass adds, so time 1100 was down never counts as work.
MOST = 120
STATE = os.path.join(registry.ROOT, ".claude", "state", "unfinished")
FILE = "missions.json"


def read() -> dict:
    """Each mission counted, by its session's number: its session, mission, marks, worked seconds, rings and next ring."""
    try:
        with open(os.path.join(STATE, FILE)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def write(kept: dict) -> None:
    registry.write_whole(os.path.join(STATE, FILE), json.dumps(kept, indent=1) + "\n")


def marks(nn: str) -> tuple:
    """Session NN's mission, its objectives marked, and those open that a command of its own proves."""
    # A Yours line waits on me, so it never counts as open.
    k, path = missions.found(nn)
    found = missions.objectives(missions.objectives_text(path).splitlines()) if path else []
    return (k, sum(mark == "x" for _, mark, _ in found),
            sum(mark != "x" and any(r.strip().startswith("Run:") for r in under) for _, mark, under in found))


def works(s: dict) -> bool:
    """Whether a session, as stall_alarm's picture() holds it, works now: mid-turn, or waiting on its own run alone."""
    import finish  # finish's own imports reach this module's caller, so it is named at the first ask
    runs, move = bool(s.get("busy") or s.get("behind")), s.get("move") or ""
    if not runs or s.get("failed"):
        return False
    return not s.get("closed") or bool(finish.WAIT.search(move)) and not follow.sessions(move)


def count(seen: dict, kept: dict, now: float) -> dict:
    """KEPT one pass on: each mission of SEEN with an objective open, its working seconds added, or begun again."""
    out = {}
    for nn, s in seen.items():
        if not s.get("ups") or s.get("partial"):
            continue
        k, marked, left = marks(nn)
        if not left:
            continue
        sid, old = follow.identity(nn)["session"], kept.get(nn) or {}
        # Another mission or a fresh session on the seat begins both counts again; a new mark, the first alone.
        same = (old.get("session"), old.get("mission")) == (sid, k)
        more = min(max(now - old["at"], 0), MOST) if same and works(s) else 0
        # An entry kept before the hour was counted starts from the time it holds.
        whole = {"total": old.get("total", old["worked"]) + more, "hour": old.get("hour", HOUR)} if same else \
            {"total": 0, "hour": HOUR}
        if not same or marked > old.get("marked", 0):
            out[nn] = {"session": sid, "mission": k, "marked": marked, "worked": 0, "rings": 0, "next": EACH, "at": now,
                       **whole}
            continue
        out[nn] = {**old, "marked": marked, "worked": old["worked"] + more, "at": now, **whole}
    return out


def rang(entry: dict) -> dict:
    """A mission's entry once its lead was told: one ring more, the next EACH working seconds on."""
    return {**entry, "rings": entry["rings"] + 1, "next": entry["worked"] + EACH}


def an_hour_in(entry: dict) -> dict:
    """A mission's entry once its lead was told its time: the next hour on, and no second ring beside it."""
    return {**rang(entry), "hour": entry["total"] + HOUR}
