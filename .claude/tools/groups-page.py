#!/usr/bin/env python3
"""groups-page.py — every advisor's group on 1100/groups, and the moves between them; imported by the dashboard's server, never run."""

# A move never happens at once: each Add waits on the page, with one message per advisor it touches. Send moves
# every waiting session between the advisors' lists, then types each message into its advisor's pane.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import checks  # noqa: E402
import follow  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import successor  # noqa: E402

advisor = page.tool("advisor-page")
station = page.tool("workstation")

STYLE = "<style>\n" + page.shared("groups.css") + "</style>\n"
BODY = '<div class="gp" id="gp"></div>'
NN = re.compile(r"\d{2}")


def tending(a: str, held: dict) -> dict:
    """What advisor A does now for each session it follows, drives or checks: a session leaving tells A only of these."""
    try:
        checked = {name[:2] for name in os.listdir(checks.folder(a)) if NN.match(name)}
    except OSError:
        checked = set()
    out = {n: "check" for n in checked}
    out.update({n: "follow" for n in follow.following(a, held)})
    out.update({n: "drive" for n in follow.records(os.path.join(registry.folder(a), successor.FILE))})
    return {n: how for n, how in sorted(out.items()) if n in held}


def world() -> dict:
    """What the page draws: each running session, each running advisor's list, each team, and what each advisor tends."""
    held, shown = registry.entries(), page.colours()
    running = {n for n, (colour, _, _) in shown.items() if colour != "grey" and n in held}
    advisors = [a for a in advisor.advisors() if a in running]
    owned = plans.owners(held)
    teams = {h: [n for n in (h, *members) if n in running]
             for h, members in station.teams_of(held, owned)
             if h in running and h not in advisors and (members or plans.plan(h).get("stages"))}
    return {"sessions": {n: {"name": shown[n][2], "colour": shown[n][0]} for n in sorted(running)},
            "advisors": advisors,
            "lists": {a: [n for n in advisor.listed(a, held) if n in running and n != a] for a in advisors},
            "teams": {h: m for h, m in teams.items() if len(m) > 1 or plans.plan(h).get("stages")},
            "tends": {a: tending(a, held) for a in advisors}}


def moved(lists: dict, moves: list) -> dict:
    """The lists once every move lands: each move's sessions leave every list, then join their advisor's."""
    out = {a: list(ns) for a, ns in lists.items()}
    for m in moves:
        for a in out:
            out[a] = [n for n in out[a] if n not in m["who"]]
        out[m["to"]] = sorted({*out[m["to"]], *m["who"]})
    return out


def refused(w: dict, moves: list, messages: dict) -> str:
    """Why these moves and messages cannot be sent, in one sentence, or "" when they can."""
    if not moves:
        return "No move waits. Nothing was sent."
    team_of = {n: h for h, ms in w["teams"].items() for n in ms}
    seen = set()
    for m in moves:
        who, to = m.get("who"), m.get("to")
        if not isinstance(who, list) or not who or to not in w["advisors"]:
            return f"{to or 'A blank'} is no running advisor. Nothing was sent."
        if gone := [n for n in who if n not in w["sessions"]]:
            return f"Session {gone[0]} no longer runs. Nothing was sent."
        if to in who:
            return f"Advisor {to} cannot join its own group. Nothing was sent."
        for n in who:
            if (t := team_of.get(n)) and set(w["teams"][t]) != set(who):
                return f"Team {t} moves whole, its lead and every session. Nothing was sent."
        if seen & set(who):
            return f"Session {sorted(seen & set(who))[0]} moves twice. Nothing was sent."
        seen |= set(who)
    if bad := [a for a in messages if a not in w["advisors"] or not str(messages[a]).strip()]:
        return f"The message to {bad[0]} is empty, or no running advisor reads it. Nothing was sent."
    return ""


def take(form: dict):
    """Send: every waiting move lands on the lists, then each advisor's message is typed into its pane."""
    get = lambda k: (form.get(k) or [""])[0]
    if get("act") != "send":
        return f"This page has no {get('act') or 'unnamed'} button. Nothing was sent."
    try:
        moves, messages = json.loads(get("moves") or "[]"), json.loads(get("messages") or "{}")
    except ValueError:
        return "The moves did not read. Nothing was sent."
    w = world()
    if why := refused(w, moves, messages):
        return why
    to_type = []
    for a in sorted(messages):
        why, _, pane = page.typable(a, ("idle", "shell", "busy"))
        if why:
            return why.replace("Nothing was typed.", "Nothing was sent.")
        to_type.append((a, pane))
    after, held = moved(w["lists"], moves), registry.entries()
    for a in w["advisors"]:
        if after[a] != w["lists"][a]:
            keep(a, w["lists"][a], after[a], held)
    return serve.Typing(lambda: typed(to_type, messages))


def keep(a: str, was: list, now: list, held: dict) -> None:
    """Advisor A's list moved from `was` to `now`: only those sessions change; every other entry stays as kept."""
    gone, came = set(was) - set(now), set(now) - set(was)

    def change(d: dict) -> None:
        for n in gone:
            d.pop(n, None)
        for n in came:
            if not follow.same(d.get(n, {}), held.get(n), n):
                d[n] = follow.identity(n)
    follow.update(a, os.path.join(registry.folder(a), advising.LIST), change)


def typed(to_type: list, messages: dict) -> str:
    """Each message typed and sent into its advisor's pane; "" once all landed, else who missed it."""
    missed = [a for a, pane in to_type if not panes.say(pane, messages[a])]
    return f"The lists moved, but {' and '.join(missed)} never got its message." if missed else ""


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws the frame and hands the groups over as data. The page's own
# script, .claude/pages/scripts/groups.js, draws the boxes, keeps the waiting
# moves and their messages, and sends them: lib/live.py.

def drawn() -> str:
    """The Groups page: its frame, and every advisor's group as data."""
    data = json.dumps(world(), ensure_ascii=False).replace("</", "<\\/")
    icons = json.dumps({k: page.icon(k, 16) for k in ("advisor", "plan", "check")}).replace("</", "<\\/")
    body = (live.watch() + STYLE + BODY + f'<script type="application/json" id="data">{data}</script>'
            + f'<script type="application/json" id="icons">{icons}</script>'
            + f'<script src="{live.src("groups.js")}"></script>\n')
    return page.render("00-groups", [("", body)], page.head("groups"), refresh=0)


def files() -> list:
    """Every file whose write can move the page: each session's record, each list, follow and drive."""
    held = registry.entries()
    return (registry.watched(list(held))
            + [os.path.join(registry.folder(n), f) for n in held for f in (advising.LIST, successor.FILE)]
            + [follow.path(n) for n in held] + [checks.folder(n) for n in held])


# The page's contract, lib/live.py's: its address, its draw, its files, its take.
LIVE = live.Page(r"/groups", drawn, files=files, take=take)
