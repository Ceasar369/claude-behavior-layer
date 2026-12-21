#!/usr/bin/env python3
"""groups-page.py — every group of my rail on 1100/groups, and the moves between them; imported by the dashboard's server, never run."""

# The page and the rail draw the one answer lib/grouping.py gives, so neither shows a group the other lacks.
# A move never happens at once: each Add or Take out waits on the page until Move lands them all. It ends no
# drive. Joining an advisor's group puts the session on that advisor's list, so the drawing is true; a Take out
# changes the drawing alone. A move's `to` is any session of the group joined, or "" for none. Its `tell` is its
# switch: Silent, the default, types nothing; Tell types one line into each session the move touches, the ones
# moved and the ones in the group they join or leave.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import grouping  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402

advisor = page.tool("advisor-page")
station = page.tool("workstation")

STYLE = "<style>\n" + page.shared("groups.css") + "</style>\n"
BODY = '<div class="gp" id="gp"></div>'


def world() -> dict:
    """What the page draws: each session on the rail, a stopped one greyed there too, each advisor, group and team."""
    held, shown = registry.entries(), page.colours()
    numbers = [n for n in sorted(held) if n in shown]
    advisors = [n for n in numbers if advisor.seat(n)]
    teams = station.teams_of(held, plans.owners(held))
    drawn = {h: [h, *members] for h, members in teams if members or plans.plan(h).get("stages")}
    # An advisor alone keeps its card, so a session can join it.
    bands = [b for b in grouping.bands(teams, held)
             if len(b.everyone) > 1 or b.head in advisors or b.head in drawn]
    return {"sessions": {n: {"name": shown[n][2], "colour": shown[n][0]} for n in numbers},
            "advisors": advisors, "roles": grouping.roles(held), "groups": {b.head: b.everyone for b in bands}, "teams": drawn,
            "why": {b.head: b.why or "No session in it yet" for b in bands}}


def refused(w: dict, moves: list) -> str:
    """Why these moves cannot land, in one sentence, or "" when they can."""
    if not moves:
        return "No move waits. Nothing changed."
    team_of = {n: h for h, ms in w["teams"].items() for n in ms}
    seen = set()
    for m in moves:
        who, to = m.get("who"), m.get("to")
        if not isinstance(who, list) or not who:
            return "A move names no session. Nothing changed."
        if gone := [n for n in (*who, *([to] if to else [])) if n not in w["sessions"]]:
            return f"Session {gone[0]} left the rail. Nothing changed."
        for n in who:
            if (t := team_of.get(n)) and set(w["teams"][t]) != set(who):
                return f"Team {t} moves whole, its lead and every session. Nothing changed."
        if not to and not any(set(who) < set(ns) for ns in w["groups"].values()):
            return f"Session {who[0]} sits in no group. Nothing changed."
        if seen & set(who):
            return f"Session {sorted(seen & set(who))[0]} moves twice. Nothing changed."
        seen |= set(who)
    if both := sorted(seen & {m["to"] for m in moves}):
        return f"Session {both[0]} moves too, so none can join it. Nothing changed."
    return ""


def sessions(ns: list) -> str:
    """Sessions NS, as a line names them."""
    ns = sorted(ns)
    return f"session {ns[0]}" if len(ns) == 1 else f"sessions {', '.join(ns[:-1])} and {ns[-1]}"


def lines(moves: list, bands: list) -> dict:
    """What each session a Tell move touches is told, by its number, the BANDS read before any move lands."""
    beside = lambda n: next((b.everyone for b in bands if n in b.everyone), [n])
    movers = {n for m in moves for n in m["who"]}
    said = {}
    for m in (m for m in moves if m.get("tell") is True):
        who, left = m["who"], [n for n in beside(m["who"][0]) if n not in m["who"]]
        joined = beside(m["to"]) if m["to"] else []
        came = [n for o in moves if o["to"] and o["to"] in joined for n in o["who"]]
        group = [n for n in joined if n not in movers] + came
        for n in who:
            said.setdefault(n, []).append(
                f"I moved you into a group with {sessions([o for o in group if o != n])}." if joined
                else f"I moved you out of your group with {sessions(left)}.")
        # Another session moving is told of its own move, by its own switch.
        for n in set(left + joined) - movers:
            said.setdefault(n, []).append(f"I moved {sessions(who)} {'into' if n in joined else 'out of'} your group.")
    return {n: " ".join([*said[n], "Nothing to do. Carry on as you were."]) for n in sorted(said)}


def told(into: dict, said: dict) -> str:
    """Each line of SAID typed into its session's pane, as INTO names it: "" once all landed, else who was not told."""
    missed = [n for n, pane in into.items() if not panes.say(pane, said[n])]
    return serve.Said(f"{sessions(missed).capitalize()} {'was' if len(missed) == 1 else 'were'} not told.") if missed else ""


def take(form: dict):
    """Move: every waiting move lands on my groups, and each Tell one types its lines."""
    get = lambda k: (form.get(k) or [""])[0]
    if get("act") != "send":
        return f"This page has no {get('act') or 'unnamed'} button. Nothing changed."
    try:
        moves = json.loads(get("moves") or "[]")
    except ValueError:
        return "The moves did not read. Nothing changed."
    if why := refused(world(), moves):
        return why
    held = registry.entries()
    teams = station.teams_of(held, plans.owners(held))
    said, into = lines(moves, grouping.bands(teams, held)), {}
    # Every pane is checked before any move lands. A stopped session has nobody to tell.
    for n in said:
        if page.absent(n):
            continue
        why, _, into[n] = page.typable(n, ("idle", "shell", "busy"))
        if why:
            return why.replace("Nothing was typed.", "Nothing changed.")
    for m in moves:
        joined = next((b.everyone for b in grouping.bands(teams, held) if m["to"] in b.everyone), [])
        grouping.move(m["who"], m["to"], teams, held)
        advise(m["who"], joined, held)
    return serve.Typing(lambda: told(into, said)) if into else ""


def advise(who: list, joined: list, held: dict) -> None:
    """Sessions WHO joined the group of sessions JOINED: its advisor sees them, or the advisor among WHO sees it."""
    first = lambda ns: next((n for n in ns if advising.first(n, held)), "")
    if a := first(joined):
        advising.give(a, who, held)
    elif joined and (a := first(who)):
        advising.give(a, joined, held)


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws the frame and hands the groups over as data. The page's own
# script, .claude/pages/scripts/groups.js, draws the boxes, keeps the waiting
# moves, and lands them: lib/live.py.

def drawn() -> str:
    """The Groups page: its frame, and every group as data."""
    data = json.dumps(world(), ensure_ascii=False).replace("</", "<\\/")
    icons = json.dumps({k: page.icon(k, 16) for k in ("advisor", "plan", "check")}).replace("</", "<\\/")
    body = (live.watch() + STYLE + BODY + f'<script type="application/json" id="data">{data}</script>'
            + f'<script type="application/json" id="icons">{icons}</script>'
            + f'<script src="{live.src("groups.js")}"></script>\n')
    return page.render("00-groups", [("", body)], page.head("groups"), refresh=0)


def files() -> list:
    """Every file whose write can move the page: what moves home, and each session's moves and advisor's list."""
    held = registry.entries()
    return station.views.heard() + [f for n in held
                                    for f in (grouping.path(n), os.path.join(registry.folder(n), advising.LIST))]


# The page's contract, lib/live.py's: its address, its draw, its files, its take.
LIVE = live.Page(r"/groups", drawn, files=files, take=take)
