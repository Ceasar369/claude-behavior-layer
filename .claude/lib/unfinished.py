"""unfinished.py — how long each mission has taken, whole, and how long it worked since it last marked an objective."""
# lib/stall_alarm.py counts both once a minute, and rings by them.
# The whole time runs until the mission ends, through each handover and each wait on another session: it stands
# still only while the session waits on me. The time since a mark is work alone, and a fresh session begins it again.

import json
import os

import follow
import missions
import registry

# Working seconds with no objective marked before each ring.
EACH = 15 * 60
# Seconds a mission takes, marks or none, before its lead hears its time, then between each ring after.
HOUR = 60 * 60
AGAIN = 30 * 60
# The most one pass adds, so time 1100 was down never counts as work.
MOST = 120
STATE = os.path.join(registry.ROOT, ".claude", "state", "unfinished")
FILE = "missions.json"


def read() -> dict:
    """Each mission counted, by its session's number, as count() keeps it."""
    try:
        with open(os.path.join(STATE, FILE)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def write(kept: dict) -> None:
    registry.write_whole(os.path.join(STATE, FILE), json.dumps(kept, indent=1) + "\n")


def marks(nn: str) -> tuple:
    """Session NN's mission, "" for none, then how many objectives it has, marked, open with a proof to run, and open for me."""
    # A session on no mission lists its own objectives in its folder.
    k, path = missions.found(nn)
    path = path or os.path.join(registry.folder(nn), missions.OBJECTIVES)
    found = missions.objectives(missions.objectives_text(path).splitlines())
    still = lambda word: sum(mark != "x" and any(r.strip().startswith(word) for r in under) for _, mark, under in found)
    return k, len(found), sum(mark == "x" for _, mark, _ in found), still("Run:"), still("Yours:")


def works(s: dict) -> bool:
    """Whether a session, as stall_alarm's picture() holds it, works now: mid-turn, or waiting on its own run alone."""
    import finish  # finish's own imports reach this module's caller, so it is named at the first ask
    runs, move = bool(s.get("busy") or s.get("behind")), s.get("move") or ""
    if not runs or s.get("failed"):
        return False
    return not s.get("closed") or bool(finish.WAIT.search(move)) and not follow.sessions(move)


def on_me(s: dict) -> bool:
    """Whether a session, as stall_alarm's picture() holds it, waits on me: its question is mine, or a dialog holds its pane."""
    return bool(s.get("mine") or s.get("shown") or s.get("dialog"))


def count(seen: dict, timed: dict, kept: dict, now: float) -> dict:
    """KEPT one pass on: each session TIMED names, its seconds added, or begun again."""
    # One out of the picture, its drive paused by me or its session stopped, stands still until its own mission is back.
    import finish  # both reach this module's caller, so each is named at the first ask
    import handover
    out = {nn: {**old, "at": 0, "worked": 0, "rings": 0, "next": EACH} for nn, old in kept.items()}
    held = registry.entries()
    for nn, team in timed.items():
        s, old = seen[nn], kept.get(nn) or {}
        k, of, done, left, mine = marks(nn)
        if team and not k:
            continue
        sid = follow.identity(nn)["session"]
        # A handover keeps the mission's time. Another mission, or another session on the number, begins it again.
        same = old.get("mission") == k and follow.same(old, held.get(nn), nn)
        step = min(max(now - old["at"], 0), MOST) if same and old["at"] else 0
        # Nothing left but lines of mine: its turn over, it waits on me too, unless its Wait names another.
        move = s.get("move") or ""
        away = finish.WAIT.search(move) and not follow.ON_YOU.match(move)
        still = on_me(s) or bool(s.get("closed") and mine and not left and not away)
        # A mission first counted here takes its number's handovers; one following another mission starts at one seat.
        seats = (old["seats"] + (old["session"] != sid) if same and "seats" in old
                 else 1 if old.get("mission", k) != k else len(handover.copies(nn)) + 1)
        entry = {"session": sid, "mission": k, "marked": done, "at": now, "of": of, "still": still, "seats": seats,
                 "owed": old.get("owed", []) if same else [],
                 "total": old["total"] + (0 if still else step) if same else 0, "hour": old["hour"] if same else HOUR}
        # A fresh session, a new mark, or nothing left to mark begins the 15 minutes again.
        if not same or old["session"] != sid or done > old["marked"] or not left:
            out[nn] = {**entry, "worked": 0, "rings": 0, "next": EACH}
        else:
            out[nn] = {**entry, "worked": old["worked"] + (step if works(s) else 0), "rings": old["rings"],
                       "next": old["next"]}
    return out


def rang(entry: dict) -> dict:
    """A mission's entry once its lead was told: one ring more, the next EACH working seconds on."""
    return {**entry, "rings": entry["rings"] + 1, "next": entry["worked"] + EACH}


def hour_rang(entry: dict) -> dict:
    """A mission's entry once its time was told: the next AGAIN seconds on, and no second ring beside it."""
    return {**(rang(entry) if entry["worked"] >= entry["next"] else entry), "hour": entry["total"] + AGAIN}
