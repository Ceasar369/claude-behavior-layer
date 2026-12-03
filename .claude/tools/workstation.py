#!/usr/bin/env python3
"""workstation.py — 1100's home: what waits on me, and the team it belongs to.

1100 is the only page server. Home opens on the Skills page. Its address
keeps where I am, so a reload lands back there. A team lead's Plan page
always shows while its session holds a plan, and waits on me while one of
its missions needs my hand: plan-page.py's due. A jury
tab shows from its plan landing, for its session's newest run, and waits
on me only while that plan waits for Launch: jury-page.py's tab(). A
Walk tab shows while a session holds walk-list.md, and a Screenshots tab
once its own walk holds a screenshot:
walk-list-page.py's and walk-shots-page.py's tab(). A Teams tab shows
while a session holds teams.json: teams-page.py's tab(). None of them
waits on me. A Tests tab shows while a session holds a test of its own,
tests-page.py's tab(), and waits on me while its line reads a count of
failures: a red run left standing, which no later green covered, from its
session's turn ending. While
a run of its own goes, running or waiting its turn, or GitHub checks its
push, it wears the Tests page's mark for that instead, which brings
nothing: no dot on its square, no hub opening. Every other page shows only while it waits on me: a clarify wave not sent, a
launch with rows, a prototype a running session holds, not locked in, or
a handover once a session's context passes System's threshold. A launch a
drive scheduled shows too, and so does a handover once pressed, until its
page clears, but none waits on me, so none wears a dot. Nor does any
page while its session works or is gone, its number green or grey: a page
waits on me from its session's turn ending. The team tab alone waits while
its team lead works: what its missions need of me waits on me, not on it. A
page of a session another fully drives waits on its driver, not on me,
until the driver's turn ends after its session's own: a page still
standing then was left to me, and waits on me as any other. A partial
drive answers only its topic, and its pages wait as any other's. Bar the
team tab, a page waits on me only while its session's move asks me: a
ruling, an action or an answer, lib/wake.py's ASKS. A Wait asks nothing:
on 29 November session 20's red push lit its dot while it waited on
GitHub, and its watcher typed the red in itself. A session standing still
waits on me whatever its move, driven or not: in a ring of Waits naming
each other, or rung by lib/standstill.py's bell since its turn ended.
One that asks or stands still with no page waiting waits on its transcript.
While home shows Skills, a
new wait opens its hub by itself, on its own tab; of several, a handover
first, then the rail's order. Anywhere else, only the rail moves.

A Plan page's Launch page opens that team lead's launch page under
its own tab, on the right. While my team lead drives, whatever it drives,
a session, a stage or the whole plan, the launch page it scheduled for
its missions to come has no tab until I press that Launch page. It hides again
once I pick any other tab, hub or page.

A team is a team lead and its sessions, read from disk, never guessed. A
team lead on a zero seat with a plan leads its ten: 10 leads 11 to 19. A
session running a plan's mission sits under that plan. Who launched a
session makes no team.

An advisor's group is an advisor with a list, advisor-page.py's, and the
listed sessions no team holds. It opens as one hub as a team does, and it
has no team tab: the advisor heads its band, whatever its number. A session
on two lists joins the lowest advisor's. Every other session stands alone.

Every team opens as one hub, and so does every session standing alone. A
team's Team icon opens its hub on its team tab: its team lead's Plan page, at
its first stage with a mission not stopped. Each press
of the icon or the Team tab brings it back there. The whole plan, a stage and a mission all show inside it. Nothing
else is ever a team tab, so a session standing alone has none. The code
calls the team tab the hub's overview. A hub's tabs follow, session by
session, its head first, then each member, lowest number first, as the
rail runs, on my Mac and my phone alike. Each session's run by kind:
those that can wait on me first, then those I read: its clarify, jury,
handover, launch and prototype, then its transcript, transcript-page.py's,
its decisions, decisions-page.py's, its explanation documents, its whole test run, tests-page.py's, its
walk, its screenshots, and an advisor's
plan of teams last: page.TAB_KINDS.
A number on the rail opens its
hub on its own session's first tab waiting on me, of any kind. Otherwise its Clarify, while it holds a wave
not sent, its session working or driven. Otherwise a number opens its own session's last tab
on show, while it stands, never another session's, though a team's
sessions share one hub. With none, it opens its transcript. A head's
number opens its own tabs as a member's does, never the team tab: only
the Team icon opens that. On a wide screen, the
team tab keeps the left, and the tab opens on the right. A tab whose page goes, as a wave once sent, hands its
place to its own session's next tab, never another session's. A session
joining a team takes me along into the team's hub. While I stay, a
handover beginning to wait on me opens itself, on every screen.

Every chip leading a session's tabs names it: its tag, then its name, as
02 log-in-fix, once per strip, and its tabs wear no number of their
own. A number I point at on the rail names its session at once, on a
bubble beside it, with what waits on me there. The Team icon names its
team the same way. Every other button on the rail and the strip names
itself at once on the same bubble, a tab's under it, never the browser's
own late one.

A hub holding two sessions or more groups its tabs by session, as Chrome
groups its own: the session's chip once, then its tabs, each its icon
alone, its word on its hover line. A chip of a session another drives wears the wheel after its tag,
lib/successor.py's driver named on a hover, with a partial drive's topic. A tap on the chip folds them into it, and the chip then wears their
icons, and a red dot while one waits on me. Every group starts unfolded,
and a tab opening unfolds its group. Each device keeps what I folded. The
group holding the tab on show wears the white line under its chip too,
folded or not, so I always see whose tab I am on.

The rail is one column. Skills, white, is pinned on top, and opens the
Skills page. Under it, one button closes and opens the utilities, and stays
as I left it, on each device. Closed, it wears an outline while a utility's
page is on show. Open, under it sit System, Agenda, Launch, which opens my
own launch page, Prototypes, which opens 1100's library, Files, Library,
then zoom in and zoom out. Then the hubs, team by team, a thin line
before each. A session standing alone is its own number. A team is one grey band, edge
to edge: its Team icon, the team tab's icon on a dark square, then its
head's number, then each member's, lowest first, its number over its
mission. A hub with a team tab is a team, before any member joins. An
advisor's group wears the same band, with no Team icon. Each
number's square wears its session's colour, at one size, page rule 41's.
Its number sits on the left; what it wears stacks in a black column on
its right, inside the square: first a white dot while a page of its own
waits on me, driven or not; then the wheel and its driver's number while
another session drives it; then its role's icon, the lead's Walk, the walker's Screenshots, the
advisor's Advise or the driver's Plan. The Team icon wears the
dot on its corner while the team tab waits on me, and its head's number
never does for it. The outline sits on the session
on show: the one whose tab shows on the right, or the Team icon while its
team tab shows alone. A number opens its hub, a session standing alone as a
team's right side does.
What runs out of room scrolls under Skills, with a fade and an arrow at
each edge more numbers sit past, the arrow wearing a red dot while one
hidden that way waits on me. My Mac and my phone draw it alike, the
phone's at a fingertip's size.

On my phone's home screen, a bell sits pinned at the rail's foot, under a
thin line, until I allow the buzz. One tap asks, and once allowed it hides: lib/push.py tells my
phone each time a session is done. A tap on a buzz opens that session's
transcript, in its hub.

1100 zooms whole, by Cmd+ and Cmd-. Inside it, two zooms move apart, one
step a press, each kept on each device. The rail's two zoom buttons zoom
the page: the strip and every page home frames, on my Mac and my phone
alike. The rail has its own, set by Rail size on System, so it grows
while the page stays as it is. A press leaves the cursor where it was,
and each page holds what I was reading. A pinch zooms nothing, bar a
chart's own window. A page under a tab drops its head's family and
session, since the tab names both.

Below 1100 pixels, and on my phone held upright, a hub shows one pane at a
time, its team tab the first. My phone held sideways is wide.

My phone, and never a Mac however narrow its pane, draws the home on the
whole glass, every control 44 by 44. There, a tab half under the strip's
arrow opens at my tap, and a swipe scrolls the strip.

Wide, on my Mac or my phone held sideways, a small glyph at the tabs'
right end turns a hub with a team tab to one side, one pane at a time,
and back. Each device keeps my pick, for every hub.

Nothing is stored here. /model reads the registry, Claude Code's records,
and each session's files, the way 1100's views read them. Home asks it
again each time a file it hears moves, and reloads itself once its own
code moved and I pause. Of the pages it keeps, only those on show are
watched; one hidden is told what moved once it shows again.

The dashboard's server serves it. Imported, never run.
"""

import json
import os
import re
import sys
import traceback
import urllib.parse

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import context  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import launch  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import project  # noqa: E402
import push  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import show  # noqa: E402
import standstill  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import wake  # noqa: E402

views = page.tool("dashboard-views")
clarify, plan_page, launcher, jury = views.clarify, views.plan_page, views.launcher, views.jury
decisions = page.tool("decisions-page")


# ---- the model ---------------------------------------------------------------

def teams_of(held: dict, owned: dict) -> list:
    """Every team, as (head, members), lowest head first.

    A team lead leading a ten always heads it. Any other session sits in
    its team lead's ten first, then under the plan whose mission it is. A
    head sitting under another joins that one's team. Its launcher counts
    for nothing.
    """
    tens = launch.teams(held)
    over = {nn: f"{nn[0]}0" for nn in held if nn[1] != "0" and nn[0] in tens and f"{nn[0]}0" in held}
    lead_ten = lambda nn: nn[1] == "0" and nn[0] in tens
    for nn, (lead, _) in owned.items():
        if nn not in over and not lead_ten(nn) and lead in held:
            over[nn] = lead

    def root(nn: str) -> str:
        seen = [nn]
        while nn in over and over[nn] not in seen:
            nn = over[nn]
            seen.append(nn)
        # Sessions each under another make a ring, and its lowest heads it,
        # so none of them leaves the rail.
        if nn in over:
            return min(seen[seen.index(over[nn]):], key=int)
        return nn

    heads = sorted((nn for nn in held if root(nn) == nn), key=int)
    return [(h, sorted(n for n in held if n != h and root(n) == h)) for h in heads]


def advisor_groups(teams: list, held: dict, sessions: dict) -> list:
    """`teams`, with each listing advisor heading the listed sessions no team
    holds. A session holding a list of its own, or already taken by a lower
    advisor, stays out."""
    has_team = lambda h, members: bool(members or plans.plan(h).get("stages"))
    alone = sorted((h for h, members in teams if not has_team(h, members)), key=int)
    lists = {a: views.advisor.listed(a, held) for a in alone if sessions[a].get("role") == "advisor"}
    under = {}
    for a, numbers in lists.items():
        for n in numbers:
            if n in alone and n != a and not lists.get(n) and n not in under:
                under[n] = a
    return [(h, members or sorted(n for n, a in under.items() if a == h)) for h, members in teams if h not in under]


def born(path: str) -> int:
    try:
        return int(os.stat(path).st_birthtime)
    except OSError:
        return 0


def since_prototype(nn: str, subject: str) -> int:
    """When a prototype began waiting: its newest generation's birth, else
    the hold's."""
    gens = views.prototypes.generations(os.path.join(views.APP, subject))
    return born(gens[-1][1]) if gens else born(views.prototypes.subject_file(nn))


# A Tests tab's line while a run of its session's or its push's checks go,
# or a result is unknown, tests-page.py's tab(), to the mark its tab wears: the Tests
# page's own for that test. Unknown never looks like a pass.
GOING = {"running": "running", "waits": "waiting", "result not kept": "unknown",
         "GitHub does not answer": "unknown"}

# Each failure already in 1100's log, so one failing on every draw is
# logged once.
FAILED: set = set()


def failed(what: str) -> None:
    """The error being handled, into 1100's log, once per what and its kind."""
    if (what, sys.exc_info()[0]) not in FAILED:
        FAILED.add((what, sys.exc_info()[0]))
        print(f"{serve.stamp()} home: {what} failed to read", file=sys.stderr)
        traceback.print_exc()


def left_to_me(held: dict, nn: str, by: str) -> bool:
    """Whether driven session NN's driver, seat `by`, left its pages to me:
    the driver's last turn ended after NN's last turn did, so it read NN's
    finish and handled it. A wave still unsent then reached me, as
    session-control's Step 2 has it. Either still working, nothing is left."""
    mine, its = (transcripts.closed_at((held.get(n) or {}).get("transcript", "")) for n in (nn, by))
    return bool(mine and its and its > mine)


# A ring the standstill bell typed, as its log writes it: lib/standstill.py's
# once(). A late run tells only its own session, and buzzes nothing.
RANG = re.compile(r"^(\S+) (?:standstill|hang|idle) of (\d{2}) since [\d:]+: told ([\d, ]+)(?:, and my phone)?$")


def rung() -> dict:
    """Each session the bell rang on, or told of a ring, to its latest
    ring's time, a bookmark as transcripts' stamp() writes one."""
    out = {}
    try:
        with open(os.path.join(standstill.STATE, standstill.LOG)) as f:
            for line in f:
                if m := RANG.match(line.strip()):
                    for nn in {m[2], *re.findall(r"\d{2}", m[3])}:
                        out[nn] = max(out.get(nn, ""), m[1])
    except OSError:
        pass
    return out


def ring(named: dict) -> set:
    """Each session whose Wait, followed seat by seat through the seats each
    names, comes back to itself: none of them moves until I do."""
    def back(start: str, nn: str, seen: set) -> bool:
        return any(n == start or n not in seen and back(start, n, seen | {n}) for n in named.get(nn, ()))
    return {nn for nn in named if back(nn, nn, {nn})}


# An Action I take in its own session's pane: a command it hands me to
# type there. Any other Action lands elsewhere, on a page, in Chrome or in
# another session, and its session never learns I took it: on 29
# November session 05's "send my verdicts on session 20's wave 1" stayed
# lit after I sent them. The page it names wears that dot instead.
ACTION = re.compile(r"^action\b", re.I)
HERE = re.compile(r"\btype `[^`\n]+`(?!\s+in session)", re.I)


def lights(held: dict, sessions: dict) -> tuple:
    """(asks, stuck), of the sessions whose turn ended. Asks: its move asks
    me, a ruling, an answer, or an action I take in its own pane. Stuck: it
    stands still, in a ring of Waits naming each other, or rung by the bell
    since its turn ended. A plain Wait asks me nothing, and lights no dot."""
    red = [nn for nn, s in sessions.items() if s["colour"] == "red"]
    path = lambda nn: (held.get(nn) or {}).get("transcript", "")
    moves = {nn: transcripts.last_said(path(nn))[2] for nn in red}
    asks = {nn for nn, m in moves.items()
            if wake.ASKS.match(m) and (not ACTION.match(m) or HERE.search(m))}
    stuck = ring({nn: [n for n in red if n != nn and follow.names(n, m)]
                  for nn, m in moves.items() if finish.WAIT.match(m)})
    for nn, at in rung().items():
        ended = nn in moves and transcripts.closed_at(path(nn))
        if ended and ended <= at:
            stuck.add(nn)
    return asks, stuck


def model() -> dict:
    """Everything home draws, as one answer. Every team and every session
    standing alone gets its hub, every session its transcript, one that
    sent a wave its decisions, and every
    team lead its Plan page; every other page exists only while it waits on me.
    It carries no clock of its own, so it only changes when something did."""
    held, live, open_ids = registry.entries(), registry.claude_records(), panes.ids(panes.FRESH)
    owned = plans.owners(held)
    drivers, topics = successor.driven_all(held), successor.topics(held)
    limit = context.threshold()
    sessions, pages, own = {}, {}, {}
    for nn, mine in sorted(held.items()):
        name = mine.get("title", nn)
        try:
            name, _, colour, look, moved = page.shown(nn, mine, live.get(mine.get("session_id")), open_ids)
            sessions[nn] = {"name": name, "colour": colour, "dashed": bool(look), "tag": plans.label(nn, owned),
                            "by": drivers.get(nn, ""), "topic": topics.get(nn, ""), "moved": moved}
            own[nn] = []

            def add(kind: str, label: str, since: int, path: str, waits: bool = True) -> None:
                key = f"{kind}:{nn}"
                own[nn].append(key)
                pages[key] = {"kind": kind, "nn": nn, "label": label, "waits": waits, "since": since, "path": path}

            # Its role, the badge its square wears: the advisor; a driver, whose
            # autonomous drive names its thinker; a walk's lead, which holds
            # the walk's list; or a walker, which holds walk.json.
            if views.advisor.seated((live.get(mine.get("session_id")) or {}).get("name") or mine.get("title", "")):
                sessions[nn]["role"] = "advisor"
            elif drive.autonomous(nn).get("thinker"):
                sessions[nn]["role"] = "driver"
            wave, path, head, items = clarify.newest(nn)
            if wave and not head.get("sent"):
                add("clarify", f"Wave {wave} · {sum(1 for it in items if clarify.answered(it))} of {len(items)}",
                    born(path), serve.address("clarify", nn))
            if got := jury.tab(nn):
                label, began, waits = got
                add("jury", label, born(began), serve.address("jury", nn), waits=waits)
            if got := views.walk_list.tab(nn):
                sessions[nn].setdefault("role", "lead")
                add("walk", got[0], born(got[1]), serve.address("walk", nn), waits=False)
            elif os.path.isfile(os.path.join(registry.folder(nn), "walk.json")):
                sessions[nn].setdefault("role", "walker")
            if got := views.shots.tab(nn):
                add("shots", got[0], born(got[1]), serve.address("shots", nn), waits=False)
            if rows := launcher.read(nn):
                # It waits on me only while my press would launch a row: one
                # naming no mission, or a mission ready now. On 29 November
                # team 10's page lit after my press, its eight rows all
                # waiting on A1.
                add("launch", views.launch_line(nn), born(launcher.path(nn)), serve.address("launch", nn),
                    waits=not launcher.scheduled(nn) and (any(not r.get("mission") for r in rows)
                                                         or bool(launcher.ready(nn, rows)[0])))
            if subject := views.prototypes.on_hub(nn, live.get(mine.get("session_id"))):
                at = views.prototypes.BASE + "?" + urllib.parse.urlencode({"subject": subject, "session": nn})
                add("prototype", views.proto_line(subject), since_prototype(nn, subject), at)
            if got := views.handover.waiting(nn, mine, live, limit):
                label, since = got
                add("handover", label, since, serve.address("handover", nn),
                    waits=label not in views.handover.PRESSED.values())
            if got := views.explanation.tab(nn):
                add("explanation", got[0], born(got[1]), serve.address("explanation", nn), waits=False)
            if got := views.tests.tab(nn):
                # A count of failures on its line is a red run left standing:
                # it waits on me since its session's status last moved, its
                # turn's end. A run going only marks its tab: GOING.
                red = got[0].endswith(" failed")
                add("tests", got[0], moved if red else born(got[1]), serve.address("tests", nn), waits=red)
                pages[f"tests:{nn}"]["going"] = GOING.get(got[0], "")
            if got := views.teams.tab(nn):
                add("teams", got[0], born(got[1]), serve.address("teams", nn), waits=False)
        except Exception:
            # A session whose files fail to read draws grey, with its
            # transcript alone, and every other session draws on: one bad
            # file never freezes home. Each failure is logged once.
            failed(f"session {nn}")
            for k in [k for k, p in pages.items() if p["nn"] == nn]:
                del pages[k]
            sessions[nn] = {"name": name, "colour": "grey", "dashed": True, "tag": nn, "by": "", "topic": ""}
            own[nn] = []
        pages[f"transcript:{nn}"] = {"kind": "transcript", "nn": nn, "label": name, "waits": False,
                                     "since": 0, "path": serve.address("transcript", nn)}
        # Its Decisions tab shows once it has sent a wave.
        if decisions.answered_waves(nn):
            pages[f"decisions:{nn}"] = {"kind": "decisions", "nn": nn, "label": name, "waits": False,
                                        "since": 0, "path": serve.address("decisions", nn)}

    def first(keys: list) -> list:
        return sorted(keys, key=lambda k: pages[k]["since"])

    order = list(page.TAB_KINDS)

    def ranked(keys: list) -> list:
        """One session's tabs, in page.TAB_KINDS' order. A kind it lacks goes last."""
        kind = lambda k: pages[k]["kind"]
        return sorted(keys, key=lambda k: order.index(kind(k)) if kind(k) in order else len(order))

    hubs = {}
    for h, members in advisor_groups(teams_of(held, owned), held, sessions):
        # The head first, then each member, lowest number first, as the rail.
        team = [h] + members
        waiting = [k for nn in team for k in first(own[nn])]
        leading = bool(plans.plan(h).get("stages"))
        if leading:
            # A plan that fails to read still opens its team tab: the page
            # draws the error, and every other hub draws on.
            overview, owed, line = f"plan:{h}", [], "Plan"
            try:
                at = views.stage_at(h, held, live)
                owed, line = plan_page.due(h, held, live, open_ids), views.plan_line(h, at)
            except Exception:
                failed(f"plan {h}")
            pages[overview] = {"kind": "plan", "nn": h, "label": line, "waits": bool(owed),
                               "since": min((t for _, _, t in owed), default=0),
                               "path": serve.address("plan", h), "hub": h}
            # A scheduled launch page has no tab, until I press its Launch
            # page. It is the one page home hides this way. Whatever
            # the drive holds, a session, a stage or the whole plan.
            mine, k = drive.read(h), f"launch:{h}"
            if k in pages and drive.driving(mine) and launcher.scheduled(h):
                pages[k]["hidden"] = True
        else:
            # Only a team's plan is an overview. A session standing alone
            # keeps each of its pages under its own tab.
            overview = ""
        # A hub is its head's number, so a first member joining keeps it.
        # Its tabs go session by session, each one's by kind, and home draws
        # them in this order.
        hub = h
        tabs = [k for nn in team
                for k in ranked(own[nn] + [k for k in (f"transcript:{nn}", f"decisions:{nn}") if k in pages])
                if k != overview]
        hubs[hub] = {"overview": overview, "tabs": tabs, "nn": h, "members": [n for n in team if n != h]}
        for k in waiting:
            pages[k]["hub"] = hub
    # Nothing waits on me while its session works, or once it is gone, bar
    # the team tab: words waiting for my send wait on me while the
    # team lead works. Nor while another session fully drives it, until its
    # driver's turn ends after the session's own, the page still standing:
    # the driver left it to me. A partial drive answers only its topic.
    # A red Tests tab waits on me only while its move asks me: a Wait asks
    # nothing. Every other page waiting is itself an ask, an unsent wave or
    # a press, whatever the move: on 29 November session 20's wave 1 waited
    # on me under "Wait: session 08 closes this session.", and lit nothing.
    # A session standing still waits on me whatever its move, driven or not,
    # and so does one whose move asks me with no page waiting: on its
    # transcript.
    asks, stuck = lights(held, sessions)
    driven = lambda nn: sessions[nn]["by"] and not sessions[nn]["topic"] and not left_to_me(
        held, nn, sessions[nn]["by"])
    for p in pages.values():
        nn, s = p["nn"], sessions[p["nn"]]
        if s["colour"] == "grey" or s["colour"] == "green" and p["kind"] != "plan":
            p["waits"] = False
        elif nn not in stuck and (driven(nn) or p["kind"] == "tests" and nn not in asks):
            p["waits"] = False
    for nn in sorted(stuck | {nn for nn in asks if not driven(nn)}):
        if not any(p["waits"] for p in pages.values() if p["nn"] == nn):
            k = f"transcript:{nn}"
            pages[k].update(waits=True, since=sessions[nn].get("moved") or 0,
                            hub=next((h for h, hub in hubs.items() if nn == h or nn in hub["members"]), nn))
    left = {hub["overview"] for hub in hubs.values()}
    for k in pages:
        pages[k]["side"] = "l" if k in left else "r"
    waits = first([k for k in pages if pages[k]["waits"]])
    # The rail's numbers, team by team. Home's own code says when home
    # must reload: CODE.
    return {"sessions": sessions, "pages": pages, "hubs": hubs, "waits": waits, "rail": list(hubs),
            "code": CODE[0]}


def pictured() -> tuple:
    """The model as data. 1100's table keeps it, and draws it again only
    once a file or a look it names moved: lib/live.py."""
    return json.dumps(model()).encode(), "application/json"


def files() -> list:
    """Every file and folder whose write can move the model: what 1100
    hears for its sessions, the handover threshold, and, session by
    session, what its state is read from. Its transcript says whether it
    works, how full its context is, and what its missions need. Then its
    handover and the copies it left, its advisor's list, its team's
    auto-send, its walk's screenshots, and its subject's generations."""
    out = views.heard() + [context.FILE]
    for nn, mine in registry.entries().items():
        own = registry.folder(nn)
        out += [mine.get("transcript", ""), views.handover.handover.path(nn),
                os.path.join(own, views.handover.handover.HANDOVERS), os.path.join(own, views.advisor.LIST),
                os.path.join(own, plan_page.AUTO)]
        if os.path.exists(os.path.join(own, "walk.json")) or os.path.isdir(os.path.join(own, "walk")):
            out += views.shots.files(nn)
        if subject := views.prototypes.subject_of(nn):
            home = os.path.join(views.APP, subject)
            out += [os.path.join(home, f) for f in registry.listing(home)]
    return [f for f in dict.fromkeys(out) if f]


# The model's contract: its address, its draw, its files, and what no file
# carries: a pane opening or closing, a session's program starting or
# ending, a handover press's program ending, and a push's tests ending. Its
# dots are what I act on. Every transcript moves it, so it rests between two
# draws: a dot comes half a second after its write, at most.
LIVE = live.Page("/model", pictured, files=files, acts=True, rest=0.5,
                 looks=(plan_page.panes_open, plan_page.programs, views.handover.alive, wake.pushing))


# ---- home ---------------------------------------------------------------------

# Home's icons: every tab kind's, by page.TAB_KINDS, then the team tab's,
# the advisor's badge and the rail's own.
ICONS = [*page.TAB_KINDS, "plan", "advisor", "agenda", "system", "skills", "files", "library", "utilities",
         "zoom-in", "zoom-out", "left", "right", "up"]

FOOT = ('<div class="foot"><div class="cut"></div>'
        '<button class="b0 rb" id="bell" onclick="nav.bell()" aria-label="Buzz me when a session is done" '
        'data-hint="Buzz me when a session is done" hidden>' + page.icon("bell", 15) + '</button></div>')

# My phone draws the home on the whole glass, under the notch and the home
# bar. Opened from its home screen, the home runs alone, with no Safari
# around it, under a status bar it shows through, and is named for the
# project there, as an app of its own, which a buzz needs. A tap into a field,
# in home or any page it frames, never zooms the glass, whatever the
# field's text size or my zoom. A Mac ignores all six, and its tab keeps
# the page's title. Apple's tag names are split, so a search for our web
# app's folder never finds them.
WIDTH = '<meta name="viewport" content="width=device-width, initial-scale=1">'
GLASS = ('<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, '
         'viewport-fit=cover">\n'
         '<meta name="apple-mobile-web' '-app-capable" content="yes">\n'
         '<meta name="mobile-web' '-app-capable" content="yes">\n'
         '<meta name="apple-mobile-web' '-app-status-bar-style" content="black-translucent">\n'
         f'<meta name="apple-mobile-web' f'-app-title" content="{page.esc(project.NAME)}">\n'
         '<link rel="manifest" href="/manifest.webmanifest">')

# A page of 1100's own that a page opens in the home-screen app lies over
# 1100, with Done: pages/scripts/sheet.js, which frame.js asks.
SHEET = "<script>\n" + page.shared("sheet.js") + "</script>\n"


def home(drawn: str = "") -> str:
    """The workstation. It draws itself from /model, and reloads only when
    its own code moved. Its watch starts from the key of the model drawn
    in, so a change landing while it loads is told at once. `drawn` is that
    model when the caller holds it, as 1100 does its table's picture: home
    never opens on one newer than /model then answers. So does its show
    order's, read first: the newest stamp of any view's, since home is
    drawn the same for each. An order older than the load is never acted on."""
    shown = str(show.last())
    drawn = drawn or json.dumps(model())
    return around(drawn, serve.hashed(drawn), shown)


# The mark of home's own code, code()'s, set as 1100 starts. Home reloads
# only when it moves, never on a restart alone.
CODE = [""]


def code() -> str:
    """A mark of home's own code: home, drawn around no model at all."""
    return serve.hashed(around("{}", "", ""))


def around(drawn: str, seen: str, shown: str) -> str:
    """Home, around one model: its JSON, its key, and the show order's key."""
    shell = (HOME.replace("%MODEL%", drawn.replace("</", "<\\/"))
             .replace("%SEEN%", seen)
             .replace("%SHOWN%", shown)
             .replace("%PUSH%", json.dumps(push.public()))
             .replace("%PROTOTYPES%", views.prototypes.BASE)
             .replace("%ZOOMS%", json.dumps(page.ZOOMS))
             .replace("%WORDS%", json.dumps({**{k: w for k, (w, _) in page.TAB_KINDS.items()}, "plan": "Team"}))
             .replace("%ORDER%", json.dumps(list(page.TAB_KINDS)))
             .replace("%ICONS%", json.dumps({**{k: page.icon(k, 15) for k in ICONS},
                                             "two": page.icon("two", 14), "one": page.icon("one", 14),
                                             "wheel": page.icon("wheel", 11)})))
    edge = lambda d, glyph: (f'<button class="b0 rarr" id="r{d}" onclick="nav.rail({-1 if d == "up" else 1})" '
                             f'aria-label="More sessions" data-hint="More sessions">{page.icon(glyph, 13)}</button>')
    rail = (f'<aside class="rail"><div class="pin" id="pin"></div>{edge("up", "left")}<div class="list" id="tools"></div>'
            f'{edge("dn", "right")}{FOOT}</aside>')
    body = ('<div class="region" id="region"><div class="strip" id="strip"><div class="tabs" id="tabs" '
            'role="tablist"></div><button class="arr al" id="al" aria-label="Scroll the tabs left" '
            f'data-hint="More tabs">{page.icon("left", 15)}</button><button class="arr ar" id="ar" '
            f'aria-label="Scroll the tabs right" data-hint="More tabs">{page.icon("right", 15)}</button>'
            '<button class="b0 sides" id="sides" onclick="nav.sides()" hidden></button></div>'
            '<div class="pane l" id="L"></div><div class="pane r" id="R"></div><div class="tool" id="T"></div>'
            '<div class="empty" id="none"><p>Nothing waits on you.</p></div></div>' + page.ANYWHERE + SHEET + shell)
    return page.render("00-home", [("", body)], rail, refresh=0, frame=False).replace(WIDTH, GLASS, 1)


HOME = r"""<style>
  body:has(> aside.rail) > main { padding:0; overflow:hidden; display:flex; flex-direction:column; }
  button { font:inherit; color:inherit; }
  .b0 { background:none; border:0; margin:0; padding:0; border-radius:4px; cursor:pointer; text-align:left; }
  .b0:focus-visible { outline:2px solid var(--blue); outline-offset:1px; }
  .count { display:inline-block; min-width:17px; height:17px; padding:0 4px; border-radius:9px;
    background:var(--red); color:var(--bg); font:700 10px/17px ui-monospace,Menlo,monospace; text-align:center; }
  .count.g { background:var(--grey); color:var(--text); }
  .dot { display:inline-block; width:7px; height:7px; border-radius:50%; background:var(--c, var(--grey)); }
  /* A run going, on its Tests tab, as the Tests page marks that test. */
  .dot.go { animation:beat 1.4s ease-in-out infinite; }
  .dot.ring { box-sizing:border-box; background:none; border:1.5px solid var(--c); }
  @keyframes beat { 50% { opacity:.25; } }
  .nm { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

  /* The rail: one column, 44px, overriding the shell's 280. Skills stays
     pinned on top. The utilities' button, the utilities while open, and
     every hub's number scroll under it once they run out of room. */
  aside.rail { width:44px; padding:6px 0; display:flex; flex-direction:column; align-items:center; overflow:hidden; }
  .pin { flex:none; display:flex; justify-content:center; width:100%; padding-bottom:6px; }
  .list { flex:1; min-height:0; width:100%; overflow-y:auto; display:flex; flex-direction:column; align-items:center;
    gap:6px; padding:2px 0 8px; }
  /* A thin line before each team. */
  .cut { flex:none; width:20px; height:1px; margin:2px 0; background:var(--line); }
  /* Numbers past the rail's edge: a fade and an arrow there, as the strip
     wears them, the arrow a red dot while a session hidden that way waits
     on me. */
  .list.ft { -webkit-mask-image:linear-gradient(to bottom, transparent 0, #000 24px);
    mask-image:linear-gradient(to bottom, transparent 0, #000 24px); }
  .list.fb { -webkit-mask-image:linear-gradient(to top, transparent 0, #000 24px);
    mask-image:linear-gradient(to top, transparent 0, #000 24px); }
  .list.ft.fb { -webkit-mask-image:linear-gradient(to bottom, transparent 0, #000 24px, #000 calc(100% - 24px), transparent 100%);
    mask-image:linear-gradient(to bottom, transparent 0, #000 24px, #000 calc(100% - 24px), transparent 100%); }
  .rarr { flex:none; position:relative; display:none; align-items:center; justify-content:center; width:32px; height:18px;
    color:var(--dim); }
  .rarr.on { display:inline-flex; }
  .rarr:hover { color:var(--text); background:var(--hover); }
  .rarr svg { transform:rotate(90deg); }
  .rarr.waits::after { content:""; position:absolute; top:1px; right:3px; width:8px; height:8px; border-radius:50%;
    background:var(--red); }
  /* The foot: the bell, pinned under a thin line, both gone once it hides. */
  .foot { flex:none; display:flex; flex-direction:column; align-items:center; gap:6px; width:100%; }
  .foot:has(> #bell[hidden]) > .cut { display:none; }
  .rb:disabled { opacity:.4; cursor:default; }
  .rb[hidden] { display:none; }
  /* Zoomed: the rail by its own zoom; the strip and the lines home writes
     by the page's. Each framed page zooms itself, so nothing zooms twice. */
  aside.rail { zoom:var(--rail, 1); }
  .strip, .empty { zoom:var(--zoom, 1); }
  .rb { flex:none; position:relative; display:inline-flex; align-items:center; justify-content:center; width:32px;
    height:32px; color:var(--dim); border:1px solid transparent; text-align:center; }
  .rb:hover { color:var(--text); background:var(--hover); }
  .rb.on { color:var(--text); background:var(--raised); border-color:var(--grey); }
  /* Skills, pinned on top: white. */
  .rb.go, .rb.go:hover { color:#000; background:#fff; border-color:#fff; }
  .rb.go.on { outline:2px solid var(--blue); outline-offset:2px; }
  /* A hub: its number, in its session's colour, on the left, a member's
     mission under it. What it wears stacks in a black column on its right,
     inside the square: the white dot while a page waits on me, the wheel
     and its driver's number while another session drives it, then its role.
     The square never grows, and its colour never changes. Gone is outlined. */
  .rb.num, .rb.num:hover { overflow:hidden; color:var(--bg); background:var(--c); border:0; line-height:1; }
  .rb.num:hover { filter:brightness(1.12); }
  .rb.num.gone { color:var(--dim); background:none; border:1px solid var(--grey); }
  .rb.num.on { outline:2px solid var(--text); outline-offset:2px; }
  .rb.num .nm { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center;
    justify-content:center; gap:2px; font-size:13px; font-weight:800; letter-spacing:-.6px; }
  .rb.num.has .nm { right:12px; }
  .rb.num .m { font-size:9px; font-weight:700; letter-spacing:-.3px; }
  .rb.num .bs { position:absolute; top:0; right:0; bottom:0; width:12px; display:flex; flex-direction:column;
    align-items:center; justify-content:center; gap:2px; background:var(--bg); color:#fff; }
  .rb.num .bs i { display:inline-flex; align-items:center; justify-content:center; font-style:normal; }
  .rb.num .bs svg { width:9px; height:9px; stroke-width:2.6; }
  .rb.num .wt::before { content:""; width:7px; height:7px; border-radius:50%; background:#fff; }
  .rb.num .dv { margin-bottom:-1px; }
  .rb.num .dd { font-size:8px; font-weight:800; letter-spacing:-.6px; }
  /* A team: one grey band, edge to edge, behind its Team icon, its head's
     number and each member's. */
  .team { flex:none; width:100%; display:flex; flex-direction:column; align-items:center; gap:6px; padding:4px 0;
    background:var(--grey); }
  /* The Team icon: the team tab's icon on a dark square. */
  .rb.tm, .rb.tm:hover { color:var(--text); background:var(--bg); border-color:var(--bg); }
  .rb.tm:hover { background:var(--panel); }
  .rb.tm.on { outline:2px solid var(--text); outline-offset:2px; }
  /* The team tab waits on me: a white dot on the Team icon's corner, ringed
     in the band's grey. */
  .rb.tm .wt { position:absolute; top:-4px; right:-4px; width:10px; height:10px; border-radius:50%; background:#fff;
    box-shadow:0 0 0 2px var(--grey); }
  /* On the band, gone keeps the rail's dark inside its outline. */
  .team .rb.num.gone { background:var(--panel); }

  /* Main: the strip over the right pane, the overview left. */
  .region { position:relative; flex:1; min-width:0; min-height:0; display:grid;
    grid-template-columns:minmax(0,1fr) minmax(0,1fr); grid-template-rows:auto minmax(0,1fr);
    grid-template-areas:"l tabs" "l r"; }
  /* A hub with no overview: its strip over its one pane. */
  .region[data-mode="one"] { grid-template-columns:minmax(0,1fr); grid-template-areas:"tabs" "r"; }
  .region[data-mode="one"] > .l { display:none; }
  .region[data-mode="tool"], .region[data-mode="none"] { grid-template-columns:minmax(0,1fr);
    grid-template-rows:minmax(0,1fr); grid-template-areas:"t"; }
  .region[data-mode="tool"] > :not(.tool), .region[data-mode="none"] > :not(.empty) { display:none; }
  .region:not([data-mode="tool"]) .tool, .region:not([data-mode="none"]) .empty { display:none; }
  .strip { grid-area:tabs; position:relative; min-width:0; background:var(--panel); border-bottom:1px solid var(--line); }
  .l { grid-area:l; border-right:1px solid var(--line); }
  .r { grid-area:r; }
  .tool, .empty { grid-area:t; }
  .pane, .tool { min-width:0; min-height:0; display:flex; flex-direction:column; }
  .pane > *, .tool > * { flex:1; min-width:0; min-height:0; border:0; width:100%; display:none; }
  .pane > .on, .tool > .on { display:block; }
  /* A frame paints dark before its page arrives: never a white flash. */
  .pane > iframe, .tool > iframe { background:var(--bg); }
  /* The strip: one row that scrolls sideways, an arrow and a fade at each end that hides more. */
  .tabs { position:relative; display:flex; flex-wrap:nowrap; min-width:0; min-height:40px; overflow-x:auto;
    overflow-y:hidden; overscroll-behavior-x:contain; }
  .tabs.fl { -webkit-mask-image:linear-gradient(to right, transparent 0, transparent 20px, #000 52px);
    mask-image:linear-gradient(to right, transparent 0, transparent 20px, #000 52px); }
  .tabs.fr { -webkit-mask-image:linear-gradient(to left, transparent 0, transparent 20px, #000 52px);
    mask-image:linear-gradient(to left, transparent 0, transparent 20px, #000 52px); }
  .tabs.fl.fr { -webkit-mask-image:linear-gradient(to right, transparent 0, transparent 20px, #000 52px, #000 calc(100% - 52px), transparent calc(100% - 20px), transparent 100%);
    mask-image:linear-gradient(to right, transparent 0, transparent 20px, #000 52px, #000 calc(100% - 52px), transparent calc(100% - 20px), transparent 100%); }
  .arr { position:absolute; top:0; bottom:0; z-index:2; width:24px; display:none; align-items:center;
    justify-content:center; color:var(--dim); background:none; border:0; cursor:pointer; }
  .arr:hover { color:var(--text); background:var(--hover); }
  .arr.on { display:inline-flex; }
  .al { left:0; }
  .ar { right:0; }
  .wtab { flex:none; display:inline-flex; align-items:center; justify-content:center; gap:6px; min-height:39px; padding:0 12px;
    border-radius:0; color:var(--dim); border-right:1px solid var(--line); box-shadow:inset 0 -2px 0 transparent;
    white-space:nowrap; }
  .wtab:hover { color:var(--text); background:var(--hover); }
  .wtab.on { color:var(--text); box-shadow:inset 0 -2px 0 var(--text); }
  .wtab.ov { display:none; }
  /* A team's group: its session's chip, then its tabs, a line under them in
     the chip's colour. Folded, the chip wears its tabs' icons. */
  .grp { flex:none; display:flex; }
  .ghead { flex:none; display:inline-flex; align-items:center; justify-content:center; gap:5px; min-height:39px;
    padding:0 8px; border-radius:0; border-right:1px solid var(--line); }
  .ghead:hover { background:var(--hover); }
  /* One session's strip: its chip, with its name, leads its tabs once. */
  .ghead.lead { cursor:default; }
  .ghead.lead:hover { background:none; }
  /* A button pointed at: its name, on a bubble beside it on the rail and
     under it on the strip, its arrow at the button, inside the screen. A
     number's names its session, then what waits on me. */
  .nb { position:fixed; z-index:30; display:flex; flex-direction:column; gap:2px; max-width:360px; padding:5px 9px;
    color:var(--text); font-size:12px; background:var(--raised); border:1px solid var(--grey); border-radius:6px;
    box-shadow:0 4px 14px rgba(0,0,0,.45); pointer-events:none; }
  .nb::before { content:""; position:absolute; left:-6px; top:var(--a, 50%); transform:translateY(-50%);
    border:6px solid transparent; border-left:0; border-right-color:var(--grey); }
  .nb.under::before { left:var(--a, 50%); top:-6px; transform:translateX(-50%);
    border:6px solid transparent; border-top:0; border-bottom-color:var(--grey); }
  .nb[hidden] { display:none; }
  .nb .w { color:var(--dim); font-size:11px; }
  .ghead .chip { display:inline-flex; align-items:center; gap:4px; padding:1px 6px; }
  .ghead .chip svg { width:11px; height:11px; }
  /* A driven session's chip: the wheel after its tag. */
  .chip.dr { display:inline-flex; align-items:center; justify-content:center; gap:4px; }
  .chip.dr svg { width:11px; height:11px; stroke-width:2.6; }
  .grp.open .wtab { box-shadow:inset 0 -2px 0 var(--c); }
  .grp.open .wtab.on { box-shadow:inset 0 -2px 0 var(--text); }
  .grp.here .ghead { box-shadow:inset 0 -2px 0 var(--text); }
  .empty p { font-size:clamp(20px, 4vw, 34px); }
  /* Wide, one side or two: a small glyph at the tabs' right end. */
  .strip { display:flex; }
  .strip > .tabs { flex:1; }
  .sides { flex:none; display:inline-flex; align-items:center; justify-content:center; width:40px;
    border-radius:0; color:var(--dim); border-left:1px solid var(--line); }
  .sides:hover { color:var(--text); background:var(--hover); }
  .sides[hidden] { display:none; }
  .strip:has(> .sides:not([hidden])) .ar { right:40px; }
  /* One side: one pane at a time, as half a screen shows it. */
  .region[data-sides="1"], .region[data-sides="1"][data-mode="one"] { grid-template-columns:minmax(0,1fr);
    grid-template-areas:"tabs" "p"; }
  .region[data-sides="1"] > .l, .region[data-sides="1"] > .r { grid-area:p; border-right:0; }
  .region[data-sides="1"][data-pane="overview"] > .r, .region[data-sides="1"][data-pane="right"] > .l {
    display:none; }
  .region[data-sides="1"] .wtab.ov { display:inline-flex; }

  /* Half a screen, or my phone held upright: the same rail, one pane at a
     time. My phone held sideways is wide, whatever its width. */
  @media (max-width: 1100px) and (hover: hover), (hover: none) and (pointer: coarse) and (orientation: portrait) {
    .region, .region[data-mode="one"] { grid-template-columns:minmax(0,1fr); grid-template-areas:"tabs" "p"; }
    .region > .l, .region > .r { grid-area:p; border-right:0; }
    .region[data-pane="overview"] > .r, .region[data-pane="right"] > .l { display:none; }
    .wtab.ov { display:inline-flex; }
  }

  /* My phone, and never a Mac, however narrow its pane. The home fills the
     glass: the rail's panel runs under the notch, and only the notch's side
     is kept clear. Held sideways, iOS insets both sides alike, so the side
     comes from how the phone is turned; unknown, both stay clear. Upright,
     the status bar's band stays clear. Every control takes a fingertip: 44
     by 44 points, Apple's minimum. */
  @media (hover:none) and (pointer:coarse) {
    html { overflow:hidden; overscroll-behavior:none; -webkit-text-size-adjust:100%; text-size-adjust:100%;
      -webkit-tap-highlight-color:transparent;
      --il:env(safe-area-inset-left, 0px); --ir:env(safe-area-inset-right, 0px); }
    html.nl { --ir:0px; }
    html.nr { --il:0px; }
    body { padding-top:env(safe-area-inset-top, 0px); }
    .b0 { touch-action:manipulation; }
    /* The rail and the strip zoom, but the glass's insets never do. */
    aside.rail { width:calc(56px + var(--il) / var(--rail, 1)); padding:8px 0 0 calc(var(--il) / var(--rail, 1)); }
    .pin { padding-bottom:4px; }
    .list { gap:4px; padding-bottom:8px; }
    .foot { gap:4px; padding-bottom:calc(8px + env(safe-area-inset-bottom, 0px) / var(--rail, 1)); }
    .cut { width:30px; margin:4px 0; background:var(--grey); }
    .rb { width:44px; height:44px; border-radius:6px; }
    .rb svg.i { width:20px; height:20px; }
    .team { gap:4px; }
    /* The phone's 44px square: look 1's every size, times 44 over 32. */
    .rb.num .nm { gap:3px; font-size:18px; }
    .rb.num.has .nm { right:16px; }
    .rb.num .m { font-size:12px; }
    .rb.num .bs { width:16px; gap:3px; }
    .rb.num .bs svg { width:12px; height:12px; }
    .rb.num .wt::before { width:10px; height:10px; }
    .rb.num .dd { font-size:11px; }
    .rb.tm .wt { width:12px; height:12px; }
    body:has(> aside.rail) > main { padding-right:var(--ir); }
    /* The strip's panel runs under the notch too. */
    .strip { margin-right:calc(-1 * var(--ir) / var(--zoom, 1)); padding-right:calc(var(--ir) / var(--zoom, 1)); }
    .ar { right:calc(var(--ir) / var(--zoom, 1)); }
    .tabs { min-height:44px; }
    .wtab { min-height:44px; min-width:44px; padding:0 14px; }
    .ghead { min-height:44px; min-width:44px; }
    /* The strip's arrows only show that more sits there: a tap reaches the
       tab under one, and a swipe scrolls. */
    .arr { width:44px; pointer-events:none; }
    .sides { width:44px; }
    .strip:has(> .sides:not([hidden])) .ar { right:calc(44px + var(--ir) / var(--zoom, 1)); }
  }
  /* iOS blurs below its status bar in a home-screen app. Keep controls
     below that edge while upright, regardless of the page's zoom. */
  @media (hover:none) and (pointer:coarse) and (orientation:portrait) {
    html.ios-app body { padding-top:calc(env(safe-area-inset-top, 0px) + 24px); }
  }
</style>
<script id="model" type="application/json">%MODEL%</script>
<script>
const ICONS = %ICONS%;
let M = JSON.parse(document.getElementById('model').textContent);
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
// Each tab's word, and the order a session's tabs run in: page.TAB_KINDS.
const WORD = %WORDS%, ORDER = %ORDER%;
// Half a screen, or my phone held upright: one pane at a time.
const NARROW = '(max-width: 1100px) and (hover: hover), (hover: none) and (pointer: coarse) and (orientation: portrait)';
// Wide, my Mac or my phone held sideways shows one side or two: my pick,
// kept on each device, for every hub.
const wide = () => !matchMedia(NARROW).matches;
let sides = localStorage.getItem('home-sides') === '1' ? 1 : 2;
const oneAtATime = () => !wide() || sides === 1;
const ago = t => { const d = Math.max(0, Math.floor(Date.now() / 1000 - t));
  return d < 60 ? d + 's' : d < 3600 ? Math.floor(d / 60) + 'm' : Math.floor(d / 3600) + 'h'; };
// The rail's pages, each in main. Launch opens my own launch page,
// Prototypes the library, at the prototypes' own prefix.
const TOOLS = ['skills', 'system', 'agenda', 'launch', 'prototypes', 'files', 'library'], LAUNCH = '/p/launch/00';
const PROTOTYPES = '%PROTOTYPES%';
let view = {kind: 'skills'}, back = {kind: 'skills'};
// lastOf is each session's own last tab on show, so its number brings it
// back: never another session's, though a team's sessions share one hub.
const picks = {}, frames = {}, lastRight = {}, lastOf = {};
// The groups I folded, kept on each device: a hub, then a session's tag, as
// 10:11-B1. A tag names its mission, so the next mission's starts unfolded.
const folded = new Set(JSON.parse(localStorage.getItem('home-folded') || '[]'));
// The rail's utilities, open or closed, kept on each device.
let utilitiesOpen = localStorage.getItem('home-utilities') === 'open';
function fold(key, shut) {
  if (shut) folded.add(key); else folded.delete(key);
  const live = new Set(Object.entries(M.hubs).flatMap(([id, h]) => h.tabs.map(k => id + ':' + M.sessions[M.pages[k].nn].tag)));
  for (const k of folded) if (!live.has(k)) folded.delete(k);
  localStorage.setItem('home-folded', JSON.stringify([...folded]));
}

// ---- what is on show --------------------------------------------------------

const hubOn = () => view.kind === 'hub' ? view.id : '';
// A hub's tabs, in the model's order: its head's, then each member's, each
// session's by kind, on my Mac and my phone alike.
const tabsOf = hub => hub.tabs;
// A hidden page has no tab while I am elsewhere: it shows only as my pick,
// and any other pick, hub or page drops it.
const hidden = k => !!(M.pages[k] || {}).hidden;
const drop = id => { if (M.hubs[id] && hidden(pickOf(id).right)) keep(id, {...pickOf(id), right: firstTab(M.hubs[id])}); };
// A hub's right side opens on its leftmost tab.
const firstTab = hub => tabsOf(hub).find(k => !hidden(k)) || '';
// One session's own tabs in a hub, hidden ones aside.
const ownTabs = (hub, nn) => tabsOf(hub).filter(k => M.pages[k].nn === nn && !hidden(k));
// A session's first tab waiting on me, of any kind.
const waiting = (hub, nn) => ownTabs(hub, nn).find(k => M.pages[k].waits) || '';
// A session's Clarify: it shows only while it holds a wave not sent.
const unsent = (hub, nn) => ownTabs(hub, nn).find(k => M.pages[k].kind === 'clarify') || '';
// A click on a session opens its first tab waiting on me; else its
// Clarify, working or driven; else its own last tab on show, while it
// stands; else its transcript.
const entry = (hub, nn) => {
  const last = lastOf[nn] && lastOf[nn].right;
  return waiting(hub, nn) || unsent(hub, nn)
    || (ownTabs(hub, nn).includes(last) && last) || 'transcript:' + nn;
};
// The tab on show on a hub's right: my pick while its page stands. Once the
// page is gone, as a wave once sent, its own session's next tab takes its
// place, never another session's.
function rightOf(id) {
  const hub = M.hubs[id], p = pickOf(id);
  if (hub.tabs.includes(p.right)) return p.right;
  const [kind, nn] = String(p.right || '').split(':'), mine = nn ? ownTabs(hub, nn) : [];
  return mine.find(k => ORDER.indexOf(M.pages[k].kind) > ORDER.indexOf(kind)) || mine[mine.length - 1] || firstTab(hub);
}
// The handovers waiting on me in a hub.
const handovers = id => M.hubs[id]
  ? tabsOf(M.hubs[id]).filter(k => M.pages[k].waits && M.pages[k].kind === 'handover') : [];
// My pick in a hub holds, unless a handover began waiting since I made it:
// it then shows on the right, on every screen.
const pickOf = id => {
  const p = picks[id], fresh = p && handovers(id).find(k => !p.seen.includes(k));
  return fresh ? {...p, right: fresh, pane: 'right'} : p || {right: firstTab(M.hubs[id]), pane: 'overview'};
};
// A pick keeps the handovers it saw, and is its session's last tab on show.
// The team tab is no session's: only the Team icon opens it.
const keep = (id, p) => {
  picks[id] = {...p, seen: handovers(id)};
  const nn = p.right && M.pages[p.right] && M.pages[p.right].nn;
  if (nn && !(p.pane === 'overview' && M.hubs[id] && M.hubs[id].overview)) lastOf[nn] = {right: p.right, pane: 'right'};
};

// Where I am rides in the address, so a reload lands back there: #agenda,
// #skills, #system, #files, #library, #launch, #prototypes, or a hub's number, then the tab I picked, as
// #90/clarify:95. A hub with no team tab never reads overview.
function mark() {
  const id = hubOn(), hub = id && M.hubs[id], p = hub && picks[id] && pickOf(id);
  const tab = p && (p.pane === 'overview' && hub.overview ? 'overview' : rightOf(id));
  const at = id ? id + (tab ? '/' + tab : '') : view.kind;
  if (location.hash !== '#' + at) history.replaceState(null, '', '#' + at);
}
function landed() {
  const [at, k] = decodeURIComponent(location.hash.slice(1)).split('/');
  if (TOOLS.includes(at)) return {kind: at};
  if (!at) return {kind: 'skills'};
  if (k) keep(at, k === 'overview' ? {right: '', pane: 'overview'} : {right: k, pane: 'right'});
  return {kind: 'hub', id: at};
}

// ---- small parts ----------------------------------------------------------------

// A session another drives wears the wheel after its tag.
// A chip leading a session's tabs wears its name too, once per strip.
function chip(nn, more = '', named = false) {
  const s = M.sessions[nn];
  return `<span class="chip${s.colour === 'grey' ? ' g' : ''}${s.dashed ? ' dashed' : ''}${s.by ? ' dr' : ''}" style="--c:var(--${s.colour})">${esc(s.tag)}${named ? ' ' + esc(s.name) : ''}${s.by ? ICONS.wheel : ''}${more}</span>`;
}
const onTopic = s => s.topic ? `, on ${s.topic}` : '';
const drivenBy = nn => M.sessions[nn].by ? ` · driven by ${M.sessions[nn].by}${onTopic(M.sessions[nn])}` : '';

// ---- the rail -------------------------------------------------------------------

// The session on show in a hub: the one whose tab shows on the right, or
// its head while its team tab shows alone.
function hereOf(id) {
  if (view.kind !== 'hub' || view.id !== id || !M.hubs[id]) return '';
  const hub = M.hubs[id], p = pickOf(id), right = rightOf(id);
  return (hub.overview && p.pane === 'overview' && oneAtATime()) || !right ? hub.nn : M.pages[right].nn;
}
// The team tab shows alone in a hub on show: the Team icon wears the
// outline, never its head.
const teamOn = id => view.kind === 'hub' && view.id === id && !!(M.hubs[id] || {}).overview
  && pickOf(id).pane === 'overview' && oneAtATime();

// What waits on me under one page, for a square's bubble.
const told = k => `\n${WORD[M.pages[k].kind]} · ${M.pages[k].label}, waiting ${ago(M.pages[k].since)}`;

// One hub on the rail. A session standing alone is its own number, in its
// colour. A team is one grey band: its Team icon, which opens the team
// tab, then its head's number, then each member's, its number over its
// mission, each in its own colour. A hub with a team tab is a team before
// any member joins. An advisor's group wears the band with no Team icon. Every number opens its own session's tab, by entry().
// What a square wears stacks in its black column, the white dot first,
// driven or not, while a page of its own waits on me, and its bubble names
// each one; then the wheel and its driver's number while another session
// drives it; then its role's icon: the lead's Walk, the walker's
// Screenshots, the advisor's Advise, the driver's Plan.
// The outline sits on the session on
// show, or on the Team icon while the team tab shows alone.
const ROLE = {lead: 'walk', walker: 'shots', advisor: 'advisor', driver: 'plan'};
function number(id) {
  const hub = M.hubs[id], members = hub.members || [], here = hereOf(id), team = teamOn(id);
  const one = (nn, member) => {
    const s = M.sessions[nn], keys = hub.tabs.filter(k => M.pages[k].waits && M.pages[k].nn === nn);
    const what = (s.by ? `\nDriven by ${s.by}${onTopic(s)}` : '') + keys.map(told).join('');
    const mission = member && s.tag.startsWith(nn + '-') ? s.tag.slice(nn.length + 1) : '';
    const mark = (keys.length ? '<i class="wt"></i>' : '')
      + (s.by ? `<i class="dv">${ICONS.wheel}</i><i class="dd">${esc(s.by)}</i>` : '')
      + (s.role ? `<i class="rl">${ICONS[ROLE[s.role]]}</i>` : '');
    return `<button class="b0 rb num${s.colour === 'grey' ? ' gone' : ''}${mark ? ' has' : ''}${here === nn && !team ? ' on' : ''}" style="--c:var(--${s.colour})" onclick="nav.session('${nn}')" aria-label="${esc(s.tag)} ${esc(s.name)}${esc(what)}" data-nn="${esc(nn)}" data-what="${esc(what)}"><span class="nm"><span>${esc(nn)}</span>${mission ? `<span class="m">${esc(mission)}</span>` : ''}</span>${mark ? `<span class="bs">${mark}</span>` : ''}</button>`;
  };
  if (!hub.overview && !members.length) return one(id, false);
  const ov = hub.overview && M.pages[hub.overview], what = ov && ov.waits ? told(hub.overview) : '';
  const icon = ov ? `<button class="b0 rb tm${team ? ' on' : ''}" onclick="nav.team('${id}')" aria-label="Team · ${esc(M.sessions[id].tag)} ${esc(M.sessions[id].name)}${esc(what)}" data-nn="${esc(id)}" data-team="1" data-what="${esc(what)}">${ICONS.plan}${what ? '<i class="wt"></i>' : ''}</button>` : '';
  return `<div class="team">${icon}${[id, ...members].map((nn, i) => one(nn, i > 0)).join('')}</div>`;
}

// A button I point at, on the rail or the strip, names itself at once, on
// one bubble over the page: beside it on the rail, under it on the strip,
// never over it, and inside the screen. A number names its session, its tag
// and name, then what waits on me; the Team icon its team. Every other
// button says its data-hint, never a title, whose bubble the browser holds
// back near a second; its aria-label names it for a screen reader. A
// pointer alone shows it: my phone has none. It goes as the pointer leaves,
// presses, or the rail or strip scrolls or redraws.
const nb = Object.assign(document.createElement('div'), {className: 'nb', hidden: true});
document.body.appendChild(nb);
const SQUARE = '.rb.num, .rb.tm', HINTED = SQUARE + ', [data-hint]', EDGE = 6;
const within = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
function pointAt(b) {
  const s = M.sessions[b.dataset.nn], under = !!b.closest('.strip');
  if (!matchMedia('(hover: hover)').matches || !(s || b.dataset.hint)) return;
  nb.innerHTML = b.dataset.hint ? `<span>${esc(b.dataset.hint)}</span>`
    : `<span>${b.dataset.team ? '<b>Team</b> · ' : ''}<b>${esc(s.tag)}</b> ${esc(s.name)}</span>`
      + b.dataset.what.split('\n').filter(Boolean).map(w => `<span class="w">${esc(w)}</span>`).join('');
  nb.classList.toggle('under', under);
  // Measured at the screen's corner, where nothing wraps it.
  Object.assign(nb.style, {left: '0', top: '0'});
  nb.hidden = false;
  const r = b.getBoundingClientRect(), w = nb.offsetWidth, h = nb.offsetHeight;
  const mid = under ? (r.left + r.right) / 2 : (r.top + r.bottom) / 2;
  const at = within(mid - (under ? w : h) / 2, EDGE, (under ? innerWidth - w : innerHeight - h) - EDGE);
  nb.style.left = (under ? at : r.right + 8) + 'px';
  nb.style.top = (under ? r.bottom + 8 : at) + 'px';
  nb.style.setProperty('--a', within(mid - at, 10, (under ? w : h) - 10) + 'px');
}
const hint = e => { const b = e.target.closest(HINTED); return b && b.closest('aside.rail, .strip') ? b : null; };
const unhint = () => { nb.hidden = true; };
document.addEventListener('mouseover', e => { const b = hint(e); if (b) pointAt(b); });
document.addEventListener('mouseout', e => { const b = hint(e); if (b && !b.contains(e.relatedTarget)) unhint(); });
document.addEventListener('pointerdown', unhint, true);
addEventListener('blur', unhint);
$('tools').addEventListener('scroll', unhint, {passive: true});
$('tabs').addEventListener('scroll', unhint, {passive: true});

// The page's zoom, one way, wearing the zoom it shows at.
function zoomTool(step) {
  const way = step > 0 ? 'in' : 'out', end = zoom === (step > 0 ? ZOOMS[ZOOMS.length - 1] : ZOOMS[0]);
  return `<button class="b0 rb" onclick="nav.zoom(${step})" onmousedown="event.preventDefault()" aria-label="Zoom the page ${way}" `
    + `data-hint="Zoom the page ${way} · ${Math.round(zoom * 100)}% now"${end ? ' disabled' : ''}>${ICONS['zoom-' + way]}</button>`;
}

// The button that closes and opens the utilities. Closed, its outline says a
// utility's page is on show.
function utilitiesButton() {
  const showing = !utilitiesOpen && view.kind !== 'skills' && TOOLS.includes(view.kind);
  const word = utilitiesOpen ? 'Close the utilities' : 'Open the utilities';
  return `<button data-tool="utilities" class="b0 rb${showing ? ' on' : ''}" data-hint="${word}" aria-label="${word}" aria-expanded="${utilitiesOpen}" onclick="nav.utilities()">${utilitiesOpen ? ICONS.up : ICONS.utilities}</button>`;
}

// System, Agenda, Launch, Prototypes, Files and Library, then zoom in and out.
function utilities() {
  const on = k => view.kind === k ? ' on' : '';
  const one = (kind, icon, word) => `<button data-tool="${kind}" class="b0 rb${on(kind)}" data-hint="${word}" aria-label="${word}" onclick="nav.tool('${kind}')">${ICONS[icon]}</button>`;
  return one('system', 'system', 'System: the account order, band 00 and every other port')
    + one('agenda', 'agenda', 'Agenda: what I want worked on, and what waits on what')
    + one('launch', 'launch', 'Launch: a new session')
    + one('prototypes', 'prototype', 'Prototypes: every one locked in, and every one saved')
    + one('files', 'files', "Files: every session's folder, lowest number first")
    + one('library', 'library', 'Library: what the words of our work mean')
    + zoomTool(1) + zoomTool(-1);
}

// The utilities' button, the utilities while open, then every hub, team by team.
function tools() {
  return utilitiesButton() + (utilitiesOpen ? utilities() : '')
    + M.rail.map(id => '<div class="cut"></div>' + number(id)).join('');
}

// Skills stays pinned. The rest keeps where it was scrolled to.
function drawRail() {
  const list = $('tools'), focused = document.activeElement;
  const inList = list.contains(focused), inPin = $('pin').contains(focused);
  const before = [...list.querySelectorAll('button')], at = before.indexOf(focused);
  const nn = inList && focused.dataset.nn, team = inList && focused.dataset.team;
  const tool = inList && focused.dataset.tool;
  $('pin').innerHTML = `<button class="b0 rb go${view.kind === 'skills' ? ' on' : ''}" data-hint="Skills: every skill, by family" aria-label="Skills: every skill, by family" onclick="nav.tool('skills')">${ICONS.skills}</button>`;
  const top = list.scrollTop;
  nb.hidden = true;
  list.innerHTML = tools();
  if (inPin) $('pin').querySelector('button')?.focus({preventScroll:true});
  if (inList) {
    const buttons = [...list.querySelectorAll('button')];
    const same = buttons.find(b => nn ? b.dataset.nn === nn && b.dataset.team === team : tool && b.dataset.tool === tool);
    (same || buttons[Math.min(at, buttons.length - 1)])?.focus({preventScroll:true});
  }
  list.scrollTop = top;
  edges();
}

// Numbers past the rail's edge, either way: its fade and its arrow show,
// and the arrow's red dot while a session hidden that way waits on me.
function edges() {
  const l = $('tools'), r = l.getBoundingClientRect();
  const up = l.scrollTop > 1, down = l.scrollTop + l.clientHeight < l.scrollHeight - 1;
  let waitsUp = false, waitsDown = false;
  l.querySelectorAll(SQUARE).forEach(b => {
    if (!b.querySelector('.wt')) return;
    const at = b.getBoundingClientRect();
    if (at.bottom <= r.top + 2) waitsUp = true;
    if (at.top >= r.bottom - 2) waitsDown = true;
  });
  l.classList.toggle('ft', up);
  l.classList.toggle('fb', down);
  $('rup').classList.toggle('on', up);
  $('rdn').classList.toggle('on', down);
  $('rup').classList.toggle('waits', waitsUp);
  $('rdn').classList.toggle('waits', waitsDown);
}
$('tools').addEventListener('scroll', edges, {passive: true});
addEventListener('resize', edges);

// ---- main -------------------------------------------------------------------------

// Every page shows from 1100's own origin, and 1100 draws each one. The
// Claude app's browser panel refuses a frame from any other local port.
const src = k => M.pages[k].path;

// Each page is drawn once, in its side's pane, and kept, so what I typed
// in it survives a tab, a team, or a trip home.
function frame(k) {
  const p = M.pages[k], box = p.side === 'l' ? $('L') : $('R');
  let f = frames[k];
  if (!f) {
    f = document.createElement('iframe');
    f.dataset.k = k;
    f.src = src(k);
    f.title = `${WORD[p.kind]} · ${M.sessions[p.nn].tag}`;
    f.addEventListener('load', () => loaded(f));
    frames[k] = f;
  }
  if (f.parentNode !== box) box.appendChild(f);
  return f;
}

function tell(f, slim) {
  if (f.contentWindow) f.contentWindow.postMessage({ws: 1, slim}, '*');
}

// A team opened, by its number or its Team tab, brings its page back to its
// first stage with a mission not stopped. A page just
// made opens there anyway.
function home(id) {
  const f = M.hubs[id] && frames[M.hubs[id].overview];
  if (f && f.contentWindow) f.contentWindow.postMessage({ws: 1, go: 'home'}, '*');
}

const RED = '<span class="dot" style="--c:var(--red)"></span>';
// A Tests tab while a run of its session's or its push's checks go: the
// Tests page's own mark, a blue dot beating while it runs, a dim ring while it
// waits its turn, a gold ring while its result is unknown: not kept, or
// GitHub not answering. It marks the tab alone, and brings nothing.
const GOING = {running: '<span class="dot go" style="--c:var(--blue)"></span>',
  waiting: '<span class="dot ring" style="--c:var(--dim)"></span>',
  unknown: '<span class="dot ring" style="--c:var(--gold)"></span>'};
// A tab wears its icon alone. Its word leads its hover line, which is
// its name for a screen reader too. A tab inside a group drops its chip,
// since the group's names its session.
function tab(k, cls, on, grouped = false) {
  const p = M.pages[k];
  const line = `${WORD[p.kind]} · ${esc(M.sessions[p.nn].tag)} · ${esc(p.label)}${p.waits ? ' · waits on you' : ''}${esc(drivenBy(p.nn))}`;
  return `<button class="b0 wtab${cls}${on ? ' on' : ''}" role="tab" aria-selected="${on}" data-k="${k}" onclick="nav.pick('${k}')" data-hint="${line}" aria-label="${line}">${p.waits ? RED : GOING[p.going] || ''}${ICONS[p.kind]}${grouped ? '' : chip(p.nn)}</button>`;
}

// A hub holding two sessions or more groups its tabs by session, as Chrome
// groups its own: the session's chip once, then its tabs. A tap on the chip
// folds them into it; folded, it wears their icons, and a red dot while one
// waits on me. Every group starts unfolded. The group holding the tab on
// show wears the white line under its chip too.
function group(id, nn, ks, on) {
  const key = id + ':' + M.sessions[nn].tag, shut = folded.has(key), here = ks.some(on);
  const word = `${shut ? 'Unfold' : 'Fold'} ${esc(M.sessions[nn].tag)}'s tabs${esc(drivenBy(nn))}`;
  const head = `<button class="b0 ghead" onclick="nav.fold('${esc(key)}')" data-hint="${word}" aria-description="${word}">`
    + `${shut && ks.some(k => M.pages[k].waits) ? RED : ''}${chip(nn, shut ? ks.map(k => ICONS[M.pages[k].kind]).join('') : '', true)}</button>`;
  return `<div class="grp${shut ? '' : ' open'}${here ? ' here' : ''}" style="--c:var(--${M.sessions[nn].colour})">${head}`
    + `${shut ? '' : ks.map(k => tab(k, '', on(k), true)).join('')}</div>`;
}

function drawMain() {
  mark();
  unhint();
  const region = $('region');
  document.querySelectorAll('.pane > *, .tool > *').forEach(f => f.classList.remove('on'));
  if (TOOLS.includes(view.kind)) {
    region.dataset.mode = 'tool';
    delete region.dataset.sides;
    const want = view.kind === 'launch' ? LAUNCH : view.kind === 'prototypes' ? PROTOTYPES : '/' + view.kind;
    let f = frames['tool:' + view.kind];
    if (!f) {
      f = frames['tool:' + view.kind] = document.createElement('iframe');
      f.addEventListener('load', () => loaded(f));
      $('T').appendChild(f);
    }
    if (f.dataset.src !== want) f.src = f.dataset.src = want;
    f.classList.add('on');
    tell(f, false);
    return onShow();
  }
  const id = hubOn();
  if (!id || !M.hubs[id]) { region.dataset.mode = 'none'; return onShow(); }
  // A hub opens on its overview. With none, its tabs show alone.
  const hub = M.hubs[id], ov = hub.overview, p = pickOf(id);
  const pane = ov ? p.pane : 'right', right = rightOf(id);
  // A pick whose page is gone moves to the tab that took its place, so the
  // page coming back later never pulls me away from where I went.
  if (p.right && right !== p.right && !hub.tabs.includes(p.right)) keep(id, {...p, right});
  region.dataset.mode = ov ? 'hub' : 'one';
  // Half a screen hides the overview under a right pick.
  region.dataset.pane = pane;
  // Wide, a hub with an overview shows one side or two.
  const glyph = $('sides');
  region.dataset.sides = sides;
  glyph.hidden = !(wide() && ov);
  glyph.innerHTML = sides === 1 ? ICONS.one : ICONS.two;
  glyph.dataset.hint = sides === 1 ? 'Show both sides' : 'Show one side';
  glyph.setAttribute('aria-label', glyph.dataset.hint);
  // A tab newly opened unfolds its group, so what opened always shows.
  if (right && right !== lastRight[id]) fold(id + ':' + M.sessions[M.pages[right].nn].tag, false);
  lastRight[id] = right;
  const ts = tabsOf(hub).filter(k => !hidden(k) || k === right), nns = [...new Set(ts.map(k => M.pages[k].nn))];
  const lit = k => k === right && !(oneAtATime() && pane === 'overview');
  $('tabs').innerHTML = (ov ? tab(ov, ' ov', pane === 'overview' && oneAtATime()) : '')
    + (nns.length > 1 ? nns.map(nn => group(id, nn, ts.filter(k => M.pages[k].nn === nn), lit))
      : [nns.length ? `<span class="ghead lead">${chip(nns[0], '', true)}</span>` : '',
         ...ts.map(k => tab(k, '', lit(k), true))]).join('');
  if (ov) {
    const f = frame(ov);
    f.classList.add('on');
    tell(f, oneAtATime());
  }
  const r = frame(right);
  r.classList.add('on');
  tell(r, true);
  strip();
  const on = document.querySelector('.wtab.on');
  if (on) on.scrollIntoView({block: 'nearest', inline: 'nearest'});
  warm(id);
  onShow();
}

// The hub on show opens its other tabs ahead, hidden, one at a time: each
// once the one before has loaded and home has sat still a moment. A first
// click on one is then instant. Leaving the hub stops it.
let warming = '';
function warm(id) {
  if (warming === id) return;
  warming = id;
  const next = () => {
    const hub = M.hubs[id];
    if (warming !== id || hubOn() !== id || !hub) { if (warming === id) warming = ''; return; }
    const k = tabsOf(hub).find(k => !hidden(k) && !frames[k]);
    if (!k) { warming = ''; return; }
    frame(k).addEventListener('load', () => setTimeout(next, 300), {once: true});
  };
  setTimeout(next, 800);
}

// The strip shows an arrow and a fade at each end that hides more. A
// vertical wheel over it scrolls it sideways.
function strip() {
  const t = $('tabs'), l = t.scrollLeft > 1, r = t.scrollLeft + t.clientWidth < t.scrollWidth - 1;
  t.classList.toggle('fl', l);
  t.classList.toggle('fr', r);
  $('al').classList.toggle('on', l);
  $('ar').classList.toggle('on', r);
}
$('tabs').addEventListener('scroll', strip, {passive: true});
$('tabs').addEventListener('wheel', e => {
  const t = $('tabs');
  if (e.ctrlKey || e.metaKey || t.scrollWidth <= t.clientWidth || Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
  e.preventDefault();
  t.scrollLeft += e.deltaY;
}, {passive: false});
$('al').onclick = () => $('tabs').scrollBy({left: -Math.max(120, $('tabs').clientWidth * 0.7), behavior: 'smooth'});
$('ar').onclick = () => $('tabs').scrollBy({left: Math.max(120, $('tabs').clientWidth * 0.7), behavior: 'smooth'});
new ResizeObserver(strip).observe($('tabs'));

function draw() {
  drawRail();
  drawMain();
}

// ---- zoom --------------------------------------------------------------------------

// One step a press, as a browser zooms. Two zooms move apart, each kept on
// each device. The page's, by the rail's buttons under Files: the strip and every
// page home frames, each by its own root, so nothing zooms twice. A page whose
// root cannot be reached is told by a message. A press
// never takes the cursor from the page I type in. The rail's own, by Rail
// size on System, which keeps it as rail-zoom: home hears it change.
const ZOOMS = %ZOOMS%;
const kept = key => ZOOMS.includes(+localStorage.getItem(key)) ? +localStorage.getItem(key) : 1;
let zoom = kept('home-zoom');
function zoomed(f) {
  try { f.contentDocument.documentElement.style.zoom = zoom === 1 ? '' : String(zoom); }
  catch (e) { if (f.contentWindow) f.contentWindow.postMessage({ws: 1, zoom}, '*'); }
}
function zoomAll() {
  document.documentElement.style.setProperty('--zoom', zoom);
  Object.values(frames).forEach(zoomed);
  requestAnimationFrame(edges);
}
function zoomRail() {
  document.documentElement.style.setProperty('--rail', kept('rail-zoom'));
  requestAnimationFrame(edges);
}
zoomRail();
addEventListener('storage', e => { if (e.key === 'rail-zoom') zoomRail(); });

// ---- where a click goes ----------------------------------------------------------

function go(v) {
  // The system page asks lsof while it is open, so it closes once I leave it.
  if (v.kind !== 'system' && frames['tool:system']) { frames['tool:system'].remove(); delete frames['tool:system']; }
  // Leaving a hub drops its hidden tab, so coming back finds it gone.
  if (view.kind === 'hub' && !(v.kind === 'hub' && v.id === view.id)) drop(view.id);
  // A hub gone meanwhile has nothing left to show.
  view = v.kind === 'hub' && !M.hubs[v.id] ? {kind: 'skills'} : v;
  draw();
}
function open(id, k) {
  if (k) keep(id, M.hubs[id].tabs.includes(k) ? {right: k, pane: 'right'} : {...pickOf(id), pane: 'overview'});
  go({kind: 'hub', id});
}
const nav = {
  pick: k => {
    const id = hubOn();
    if (k === M.hubs[id].overview) {
      keep(id, {...pickOf(id), pane: 'overview'});
      drop(id);
    } else keep(id, {right: k, pane: 'right'});
    draw();
    if (k === M.hubs[id].overview) home(id);
  },
  // The Team icon opens its hub on the team tab, back at its first stage with a mission not stopped,
  // as a press of the Team tab does.
  team: id => {
    if (!M.hubs[id]) return;
    keep(id, {...pickOf(id), pane: 'overview'});
    drop(id);
    go({kind: 'hub', id});
    home(id);
  },
  // A number, on the rail or on System, opens its hub, its right side on
  // its own session's tab, by entry(): a head's as a member's.
  session: nn => {
    const id = Object.keys(M.hubs).find(h => M.hubs[h].tabs.includes('transcript:' + nn));
    if (id) open(id, entry(M.hubs[id], nn));
  },
  // A rail arrow scrolls the numbers most of the rail's height that way.
  rail: way => { const l = $('tools'); l.scrollBy({top: way * l.clientHeight * 0.8, behavior: 'smooth'}); },
  utilities: () => {
    utilitiesOpen = !utilitiesOpen;
    localStorage.setItem('home-utilities', utilitiesOpen ? 'open' : 'closed');
    drawRail();
  },
  fold: key => {
    fold(key, !folded.has(key));
    drawMain();
  },
  zoom: step => {
    zoom = ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, ZOOMS.indexOf(zoom) + step))];
    localStorage.setItem('home-zoom', zoom);
    zoomAll();
    drawRail();
  },
  // One side or two. One side shows what the right side showed.
  sides: () => {
    sides = sides === 1 ? 2 : 1;
    localStorage.setItem('home-sides', sides);
    const id = hubOn();
    if (sides === 1 && id) keep(id, {...pickOf(id), pane: 'right'});
    draw();
  },
  // Skills, System, Agenda, Launch, Prototypes, Files and Library open their page in main;
  // picked again, they return.
  tool: kind => {
    if (view.kind === kind) return go(back);
    if (view.kind === 'hub') back = view;
    go({kind});
  },
};
// An order lib/show.py wrote, as "agenda", "05" or "05:clarify". A tool
// opens, never toggles back. A number opens its session, by nav.session; a
// tab its session lacks opens its session instead. A place, as "#api-key",
// "?run=…" or "/name", is added to the page's own address once it shows:
// one item inside it. A draft fills a transcript tab's box, unsent: its
// frame keeps it until the page says it took it, through a reload too.
// A mark borders the spot the app chat just changed, for a moment: the
// frame keeps it, like a draft, until the page says it drew it. An order
// that stays moves nothing: a save or a draft lands in its page where it
// stands, or waits for that page's first hello.
const draft = f => {
  if (!f || !f.contentWindow) return;
  if (f.dataset.draft) f.contentWindow.postMessage({ws: 1, draft: f.dataset.draft}, '*');
  if (f.dataset.mark) f.contentWindow.postMessage({ws: 1, mark: f.dataset.mark}, '*');
};
const unopened = {};
nav.show = (to, place, words, mark, stay) => {
  if (!stay) nav.place(to, place);
  const k = TOOLS.includes(to) ? 'tool:' + to : to.split(':').reverse().join(':'), f = frames[k];
  const put = {...(words && to.endsWith(':transcript') ? {draft: words} : {}), ...(mark ? {mark} : {})};
  if (!f) { if (stay) unopened[k] = put; return; }
  Object.assign(f.dataset, put);
  if (words || mark) draft(f);
};
nav.place = (to, place) => {
  let f, base;
  if (TOOLS.includes(to)) {
    if (view.kind !== to) nav.tool(to);
    f = frames['tool:' + to];
    base = f && f.dataset.src;
  } else {
    const [nn, kind] = to.split(':');
    if (kind === 'plan' && (M.hubs[nn] || {}).overview) return nav.team(nn);
    const k = kind + ':' + nn, id = kind && Object.keys(M.hubs).find(h => M.hubs[h].tabs.includes(k));
    if (id) open(id, k); else return nav.session(nn);
    f = frames[k];
    base = f && M.pages[k] && src(k);
  }
  if (!place || !f || !base) return;
  // A page may write its own place into its address, as Clarify does. The
  // place it already stands at changes no address, so the page is told too.
  let now = '';
  try { now = f.contentWindow.location.href; } catch (e) {}
  f.src = base + place;
  if (now === new URL(base + place, location.href).href) f.contentWindow.postMessage({ws: 1, place}, '*');
};

// A page inside main says hello, and home tells it whether to drop its
// head's names. A Plan page's Launch page asks for that team lead's
// launch page, which opens under its own tab, on the right. A session of
// its whose wave waits on me asks for its Clarify tab. A session's number
// on System opens it as the rail does: its hub, on its own tab, by
// entry().
addEventListener('message', e => {
  const d = e.data || {};
  const f = Object.values(frames).find(x => x.contentWindow === e.source);
  if (!f || !d.ws) return;
  if (d.hello) {
    zoomed(f);
    const left = f.parentNode === $('L');
    tell(f, left ? oneAtATime() && !!(M.hubs[hubOn()] || {tabs: []}).tabs.length : f.parentNode === $('R'));
    const k = Object.keys(frames).find(x => frames[x] === f);
    if (k && unopened[k]) { Object.assign(f.dataset, unopened[k]); delete unopened[k]; }
    draft(f);
  }
  if (d.drafted) delete f.dataset.draft;
  if (d.marked) delete f.dataset.mark;
  if (d.open === 'launch') {
    const id = Object.keys(M.hubs).find(h => M.hubs[h].overview === f.dataset.k);
    const k = id && 'launch:' + M.hubs[id].nn;
    if (k && M.hubs[id].tabs.includes(k)) open(id, k);
  }
  if (d.open === 'clarify') {
    const k = 'clarify:' + d.nn, id = M.pages[k] && M.pages[k].hub;
    if (id && M.hubs[id]) open(id, k);
  }
  if (d.open === 'session') nav.session(d.nn);
});

// ---- typing on home ---------------------------------------------------------------

// On my Mac, a letter or a paste landing on home itself, never in a field,
// goes to the page on show that takes typing, through its typeIn: the
// right side's first, then the team tab's, then a rail page's. A Tab goes
// the same way, through its tabIn, so a transcript fills its suggestion. A
// key shortcut stays a shortcut, and space still scrolls.
function hand(name, ...args) {
  for (const f of ['R', 'L', 'T'].flatMap(id => [...$(id).querySelectorAll(':scope > .on')])) {
    try { if (f.getClientRects().length && f.contentWindow[name] && f.contentWindow[name](...args)) return true; }
    catch (e) {}
  }
  return false;
}
anywhere(text => hand('typeIn', text), () => hand('tabIn'));
// A click on home itself, never into a field, hands the cursor back to the
// page on show that holds it, through its holdCursor: a transcript's box.
// So does a page newly on show, in onShow.
addEventListener('click', e => {
  if (!e.target.closest('input, textarea, select, [contenteditable]')) setTimeout(() => hand('holdCursor'));
});

// ---- told when something moves ------------------------------------------------------

// Home's own code changed: it reloads once nothing was typed for three
// seconds, here or in a page it frames, and once in fifteen at most.
let renewing = false;
async function renew() {
  if (renewing) return;
  renewing = true;
  const nap = ms => new Promise(f => setTimeout(f, ms));
  const typing = w => { try { return Date.now() - (w.typedAt || 0) < 3000; } catch (e) { return false; } };
  while ([window, ...watched].some(typing)) await nap(500);
  let at = [];
  try { at = JSON.parse(sessionStorage.getItem('reloads:/') || '[]').filter(t => Date.now() - t < 60000); } catch (e) {}
  const due = at.length ? at[at.length - 1] + Math.min(15000, 1000 * 2 ** (at.length - 1)) : 0;
  if (due > Date.now()) await nap(due - Date.now());
  try { sessionStorage.setItem('reloads:/', JSON.stringify([...at, Date.now()])); } catch (e) {}
  location.reload();
}
// 1100 silent for five seconds: one line along the top says so, until it answers.
let silentSince = 0;
function silent(is) {
  let p = $('away');
  silentSince = is ? silentSince || Date.now() : 0;
  if (!silentSince || Date.now() - silentSince < 5000) { if (p) p.hidden = true; return; }
  if (!p) {
    p = document.createElement('p');
    p.id = 'away';
    p.className = 'refusal';
    p.style.cssText = 'top:12px;bottom:auto;z-index:9999';
    p.setAttribute('role', 'status');
    document.body.appendChild(p);
  }
  p.textContent = (location.port || '1100') + ' is not answering. What shows here may be old.';
  p.hidden = false;
}

// Home asks /model again, and redraws around the pages it keeps. The model
// carries the mark of home's own code, and home reloads once that mark
// moves and I pause.
function apply(next) {
  if (next.code !== M.code) return renew();
  const had = new Set(M.waits);
  // The session on show and its tab: a hub that goes, as when its session
  // joins a team, takes me along into the hub holding that session now.
  const was = view.kind === 'hub' ? hereOf(view.id) : '', tab = was && rightOf(view.id);
  M = next;
  for (const k of Object.keys(frames)) {
    if (!k.startsWith('tool:') && !M.pages[k]) { frames[k].remove(); delete frames[k]; }
  }
  if (view.kind === 'hub' && !M.hubs[view.id]) {
    const to = was && Object.keys(M.hubs).find(h => h === was || M.hubs[h].members.includes(was));
    if (to) keep(to, {right: M.hubs[to].tabs.includes(tab) ? tab : entry(M.hubs[to], was), pane: 'right'});
    view = to ? {kind: 'hub', id: to} : {kind: 'skills'};
  }
  // On Skills, a new wait opens its hub by itself, on its own tab. Of
  // several, the ruled order picks: a handover first, then the rail's
  // order, then the hub's tabs'. Anywhere else, only the rail moves.
  const fresh = M.waits.filter(k => !had.has(k) && M.hubs[M.pages[k].hub]);
  if (view.kind === 'skills' && fresh.length) {
    const kind = k => M.pages[k].kind, at = k => M.rail.indexOf(M.pages[k].hub);
    const hub = M.pages[fresh.find(k => kind(k) === 'handover') || fresh.sort((a, b) => at(a) - at(b))[0]].hub;
    const tabs = tabsOf(M.hubs[hub]).filter(k => fresh.includes(k));
    const k = tabs.find(k => kind(k) === 'handover') || tabs[0];
    keep(hub, k ? {right: k, pane: 'right'} : {...pickOf(hub), pane: 'overview'});
    view = {kind: 'hub', id: hub};
  }
  draw();
}

// A browser holds six requests to one host at once, and each held watch is
// one. So home holds one, for itself and for every page of 1100's own it
// frames: each hands its watch up, through watchFor.
const watched = new Set();
let asking = null, soon = 0, showing = '';
const rewatch = () => { clearTimeout(soon); soon = setTimeout(() => asking && asking.abort(), 50); };
window.watchFor = w => {
  watched.add(w);
  rewatch();
};
// Only a page on show is asked about. A hidden one moves nothing I see, and
// each page asked about is drawn again once a file it names is written. Shown
// again, it is asked with the key it last wore, so one that moved while
// hidden is told at once.
const shown = w => w.frameElement.classList.contains('on');
function loaded(f) {
  zoomed(f);
  rewatch();
}
function onShow() {
  const now = Object.keys(frames).filter(k => frames[k].classList.contains('on')).join();
  if (now !== showing) { showing = now; rewatch(); setTimeout(() => hand('holdCursor')); }
}
// A framed page's watch as it stands: its address, its key, and whether it
// is busy putting a new picture in place. Nothing once its frame is gone,
// or its page took its watch away. A removed frame's window still reads its
// last page, so the frame itself is asked first. A page that moved is told,
// and puts what moved in place itself: lib/live.py's live.js.
function watchOf(w) {
  try {
    if (w.closed || !w.frameElement || !w.frameElement.isConnected) return null;
    const e = w.document.getElementById('watch');
    return e ? {w, path: w.location.pathname + w.location.search, key: e.dataset.key,
                busy: 'busy' in e.dataset} : null;
  } catch (e) { return null; }
}
// The app home alone, opened as /?app inside my Claude app. Keys a wake
// types while my cursor sits on this page land here, so it tells 1100 when
// it holds my cursor; a focus change writes no file, so it rechecks.
// lib/appwake.py then waits, and its line shows here until I click my
// chat box, or Copy it to paste myself.
const APP_HOME = new URLSearchParams(location.search).has('app');
// Each app chat has its own view: /?app is view 1, /?app=2 is view 2. A
// home follows only its own view's orders, lib/show.py's.
// It names itself, anew at each load, so 1100 counts the panels open on a view.
const VIEW = /^[1-9][0-9]?$/.test(new URLSearchParams(location.search).get('app') || '') ? new URLSearchParams(location.search).get('app') : '1';
const SHOW = '/show?view=' + VIEW + (APP_HOME ? '&home=' + Math.random().toString(36).slice(2, 10) : '');
let holds = null;
function holding() {
  const h = document.hasFocus();
  if (h === holds) return;
  holds = h;
  fetch('/app', {method: 'POST', body: new URLSearchParams({held: h ? '1' : '0'})}).catch(() => {});
}
if (APP_HOME) {
  setInterval(holding, 500);
  addEventListener('pagehide', () => navigator.sendBeacon('/app', new URLSearchParams({held: '0'})));
  holding();
}
function copied(text) {
  const t = document.createElement('textarea');
  t.value = text;
  document.body.appendChild(t);
  t.select();
  document.execCommand('copy');
  t.remove();
}
function waked(line) {
  let b = document.getElementById('wake-line');
  if (!line) { if (b) b.remove(); return; }
  if (!b) {
    b = document.createElement('div');
    b.id = 'wake-line';
    b.style.cssText = 'position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:9999;display:flex;'
      + 'gap:10px;align-items:center;max-width:92vw;padding:10px 14px;border-radius:10px;background:#f26b1f;'
      + 'color:#fff;font:600 14px system-ui;box-shadow:0 4px 18px rgba(0,0,0,.35)';
    b.innerHTML = '<span></span><button type="button" style="font:inherit;padding:4px 12px;border:0;'
      + 'border-radius:6px;cursor:pointer">Copy</button>';
    b.querySelector('button').onclick = () => {
      copied(b.dataset.line);
      fetch('/app', {method: 'POST', body: new URLSearchParams({taken: '1'})}).catch(() => {});
      b.remove();
    };
    document.body.appendChild(b);
  }
  b.dataset.line = line;
  b.querySelector('span').textContent = 'The app chat has news. Click your chat box, and it wakes. Or Copy, and paste it there.';
}
(async () => {
  const nap = ms => new Promise(f => setTimeout(f, ms));
  let seen = '%SEEN%';
  // The show order's key as last asked, and the newest order acted on. Both
  // start at the order standing when home was drawn, so none older acts.
  let order = '%SHOWN%', acted = +order;
  // The wake line's key as last asked: none yet, so the first answer shows it.
  let line = '';
  for (;;) {
    const marks = [];
    // A page fetching its new picture is asked about once it is done: it hands its watch up again.
    for (const w of watched) { const m = watchOf(w); if (!m) watched.delete(w); else if (shown(w) && !m.busy) marks.push(m); }
    const q = [['/model', seen], [SHOW, order], ['/app', line], ...marks.map(m => [m.path, m.key])]
      .map(([p, k]) => 'path=' + encodeURIComponent(p) + '&key=' + encodeURIComponent(k)).join('&');
    const ask = asking = new AbortController();
    try {
      const r = await fetch('/heard?' + q, {signal: ask.signal});
      if (r.headers.get('X-Heard')) {
        silent(false);
        const got = (await r.text()).split('\n');
        // A page on show is told first: it never waits on what home asks next.
        let moved = false;
        marks.forEach((m, i) => {
          const now = got[i + 3], still = watchOf(m.w);
          if (now !== undefined && now !== m.key && still && !still.busy && still.key === m.key
              && typeof m.w.told === 'function') { m.w.told(now); moved = true; }
        });
        if (got[0] !== seen) { moved = true; seen = got[0]; apply(await (await fetch('/model')).json()); }
        if (got[1] !== undefined && got[1] !== order) {
          order = got[1];
          const o = await (await fetch(SHOW)).json();
          // Only a 1100 opened as /?app, an app chat's own, follows its view's orders.
          if (+o.at > acted && o.target && APP_HOME) { acted = +o.at; nav.show(o.target, o.place, o.draft, o.mark, o.stay); moved = true; }
        }
        if (got[2] !== undefined && got[2] !== line) {
          line = got[2];
          if (APP_HOME) { waked((await (await fetch('/app')).json()).line); moved = true; }
        }
        // An answer that moved nothing here waits a second before the next
        // ask, so nothing is ever asked about without pause.
        if (!moved) await nap(1000);
        continue;
      }
    } catch (e) { if (ask.signal.aborted) continue; }
    // An unanswered ask waits one second, a quick ask then says whether 1100
    // is back, and five seconds of silence show the line.
    silent(true);
    await nap(1000);
    try { await fetch('/health'); silent(false); } catch (e) {}
  }
})();
// Home asks at once when it shows again, or is back on the network.
for (const [target, event] of [[document, 'visibilitychange'], [window, 'pageshow'], [window, 'online']]) {
  target.addEventListener(event, () => { if (!document.hidden) rewatch(); });
}

// ---- my phone ------------------------------------------------------------------------

// Held sideways, iOS insets both sides alike, though only one holds the
// notch: how the phone is turned says which. Opened from the home screen
// and held upright, iOS lays the page out short by its status bar, 47 on
// an iPhone 13, though it draws the whole glass: the rest showed as a band.
// There the home takes the screen's own size, and sits in the page instead
// of filling the window.
function fit() {
  const o = window.orientation, root = document.documentElement.classList;
  root.toggle('nl', o === 90);
  root.toggle('nr', o === -90);
  root.toggle('ios-app', navigator.standalone === true);
  if (navigator.standalone !== true) return;
  const long = Math.max(screen.width, screen.height), short = Math.min(screen.width, screen.height);
  const wide = innerWidth >= innerHeight;
  Object.assign(document.body.style, {position: 'absolute', top: '0', left: '0',
    width: (wide ? long : short) + 'px', height: (wide ? short : long) + 'px'});
}
addEventListener('resize', fit);
addEventListener('orientationchange', fit);
fit();

// ---- the buzz ---------------------------------------------------------------------------

// Only my phone's home screen can be buzzed. Its bell asks, from my tap, as
// iOS requires; once allowed, it hides, and each load hands the phone's
// subscription to 1100 again. A tap on a buzz opens what it names.
const PUSH = %PUSH%;
const buzzable = navigator.standalone === true && 'serviceWorker' in navigator && 'PushManager' in window
  && 'Notification' in window;
let worker = null;
const raw = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - s.length % 4) % 4)),
  c => c.charCodeAt(0));
const handed = sub => fetch('/push', {method: 'POST', redirect: 'manual',
  body: new URLSearchParams({sub: JSON.stringify(sub), origin: location.origin})});
nav.bell = async () => {
  if (!worker) return;
  const said = await Notification.requestPermission();
  if (said !== 'granted') { $('bell').hidden = said === 'denied'; return; }
  const ready = await navigator.serviceWorker.ready;
  await handed(await ready.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: raw(PUSH)}));
  $('bell').hidden = true;
};
(async () => {
  if (!buzzable) return;
  navigator.serviceWorker.addEventListener('message', e => {
    const to = e.data && e.data.open;
    if (!to) return;
    history.replaceState(null, '', new URL(to, location.href).hash || '#');
    go(landed());
  });
  await navigator.serviceWorker.register('/sw.js');
  worker = await navigator.serviceWorker.ready;
  const sub = await worker.pushManager.getSubscription();
  if (sub && Notification.permission === 'granted') return handed(sub);
  $('bell').hidden = Notification.permission === 'denied';
})().catch(() => {});

matchMedia(NARROW).addEventListener('change', draw);
setInterval(drawRail, 30000);
zoomAll();
go(landed());
</script>
"""
