#!/usr/bin/env python3
"""advisor-page.py — the advisor's session panel, atop its Transcript tab; imported, or run."""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import follow  # noqa: E402
import page  # noqa: E402
# Who the advisor is, by name, and its list's file: clarify-page.py and
# workstation.py read seated() and second() through this page.
from advising import LIST, second, seated  # noqa: E402,F401
import advising  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402

esc = page.esc

USAGE = """  advisor-page.py list NN 02 04 05   advisor NN's list, replaced whole
  advisor-page.py list NN            advisor NN's list emptied: it sees no session

An advisor's list names the sessions it advises on, LIST in its folder, so
a handover of its seat keeps it. With no list, the advisor sees no
session. A listed session stopped, or another on its number, drops out.

During a drive, tools/drive.py puts its thinker, its driver and each
team's lead on the list of the advisor that readied its driver's row. No
other running advisor's list changes. Each entry it adds names the driver,
so its end takes back only those. A session I named myself stays."""

# The line Type and Send type, and each session a line names, read back
# from the transcript: one line can name several.
LINE = "Advise me on session {}."
ASKED = re.compile(r"Advise me on session (\d{2})\.")

# Each line Follow and Drive type, by its press, with no Return. Each ends
# on a bullet, for my details. Drive's holds no other number:
# tools/successor.py's asks() would take it as a session to drive too.
LINES = {
    "drive": "Drive session {}: run the skill `team-drive`, with no say-back. Here are the details:\n\n-",
    "undrive": "Stop driving session {}.",
    "follow": "Follow session {}: run the skill `team-drive`, watching, by its Watching section, "
              "with no say-back. Here are the details:\n\n-",
    "unfollow": "Stop following session {}.",
}


def seat(nn: str) -> bool:
    """Whether session NN is the advisor now, by the name 1100's rail reads."""
    mine = registry.entries().get(nn)
    if not mine:
        return False
    rec = registry.claude_records().get(mine.get("session_id")) or {}
    return seated(rec.get("name") or mine.get("title", ""))


def listing(nn: str) -> dict:
    """Advisor NN's list as kept, by number. Empty → it sees no session."""
    return follow.records(os.path.join(registry.folder(nn), LIST))


def listed(nn: str, held: dict) -> list:
    """The sessions on advisor NN's list still holding their numbers, lowest first."""
    kept = listing(nn)
    return [n for n in sorted(kept) if n in held and follow.same(kept[n], held[n], n)]


def keep_list(nn: str, numbers: list) -> None:
    """Advisor NN's list, replaced whole."""
    kept = {n: follow.identity(n) for n in numbers}  # by identity, so a reused number never passes for it
    follow.update(nn, os.path.join(registry.folder(nn), LIST), lambda d: (d.clear(), d.update(kept)))


def advisors() -> list:
    """Every running advisor, by number, lowest first."""
    return [n for n, (colour, _, _) in sorted(page.colours().items()) if colour != "grey" and seat(n)]


def join(numbers: list, by: str) -> list:
    """Sessions `numbers` join the list of the running advisor that launched driver BY; returns it, or none."""
    held = registry.entries()
    a = ties.launcher(by, held)
    if a not in advisors():
        return []

    def add(d: dict) -> None:
        for n in numbers:
            if n != a and n in held and not (n in d and follow.same(d[n], held[n], n)):
                d[n] = {**follow.identity(n), "drive": by}

    follow.update(a, os.path.join(registry.folder(a), LIST), add)
    return [a]


def leave(by: str) -> None:
    """Every entry driver BY's drive added leaves each advisor's list, running or not."""
    for a in registry.entries():
        p = os.path.join(registry.folder(a), LIST)
        if os.path.isfile(p):
            follow.update(a, p, lambda d: [d.pop(n) for n in [n for n, r in d.items() if r.get("drive") == by]])


def seen(nn: str) -> list:
    """The running sessions on advisor NN's list, as [number, name, colour], lowest first."""
    held, live, open_ids = registry.entries(), registry.claude_records(), panes.ids(panes.FRESH)
    rows = []
    for n in listed(nn, held):
        mine = held[n]
        shown, _, colour, _, _ = page.shown(n, mine, live.get(mine.get("session_id")), open_ids)
        if n != nn and colour != "grey":
            rows.append([n, shown, colour])
    return rows


def held(nn: str) -> dict:
    """The sessions advisor NN follows and drives now, by number, under each pill's own act."""
    now = registry.entries()
    return {"follow": set(follow.following(nn, now)),
            "drive": {n for n, r in successor.taken(nn).items() if follow.same(r, now.get(n), n)}}


def asked(turns: list) -> list:
    """The sessions my lines among `turns` asked advice on, in order."""
    return [n for t in turns if t["who"] == "you" for n in ASKED.findall(t["text"])]


def marks(nn: str) -> tuple:
    """The sessions advisor NN reads in the turn still running, and those still in line."""
    transcript = page.tool("transcript-page")
    path = transcript.located(nn, look=True)
    th = transcripts.thread(path) if path else None
    if not th:
        return set(), set()
    turns = [t for _, t, _ in th.numbered(transcript.status(nn) == "idle")]
    reading = set()
    if transcript.state(nn) in ("working", "queued"):
        # A turn starts at a line of mine read at rest; one read mid-turn joins the turn running.
        opens = [i for i, t in enumerate(turns) if t["who"] == "you" and t["counted"] and not t.get("mid")]
        reading = set(asked(turns[opens[-1]:])) if opens else set()
    return reading, {n for s in th.waiting() for n in ASKED.findall(s)}


def pill(n: str, act: str, going: str, on: dict) -> str:
    """Session N's Follow or Drive, or while it is on, the pill that ends it."""
    word = act.capitalize()
    return (f'<button type="button" class="btn {act} on" data-act="un{act}" title="Stop {going.lower()} session {esc(n)}">'
            f'{going}</button>' if n in on[act]
            else f'<button type="button" class="btn {act}" data-act="{act}" title="{word} session {esc(n)}">{word}</button>')


def row(n: str, name: str, colour: str, mark: str, on: dict) -> str:
    """One session's row: number in its colour, name, Type and Send or its line's mark, then Follow and Drive."""
    # Its colour is a longhand: live.js redraws a style property by property,
    # and a shorthand holding var() reads back empty, losing the colour.
    ask = (f'<button type="button" class="btn mark" disabled>{mark}</button>' if mark
           else '<button type="button" class="btn" data-act="type">Type</button>'
                f'<button type="button" class="btn ask" data-act="send">{page.icon("send", 11)}Send</button>')
    return (f'<div class="row" data-nn="{esc(n)}"><span class="sq" style="background-color:var(--{colour})">{esc(n)}</span>'
            f'<span class="nm">{esc(name)}</span><span class="acts">{ask}'
            f'{pill(n, "follow", "Following", on)}{pill(n, "drive", "Driving", on)}</span></div>')


def rows(nn: str) -> str:
    """The panel's rows."""
    reading, waiting = marks(nn)
    on = held(nn)
    drawn = "".join(row(n, s, c, "Advising" if n in reading else "In line" if n in waiting else "", on)
                    for n, s, c in seen(nn))
    empty = "No session on this advisor's list runs."
    return f'<div class="rows" id="advrows">{drawn or f"<p class=note>{empty}</p>"}</div>'


def take(nn: str, form: dict) -> str:
    """A press on session SS's row, typed into advisor NN's pane, or refused in one sentence."""
    get = lambda k: (form.get(k) or [""])[0]
    how, ss = get("how"), get("nn")
    if how not in ("type", "send", *LINES):
        return f"This page has no {how or 'unnamed'} button. Nothing was typed."
    if not re.fullmatch(r"\d{2}", ss):
        return f"{ss or 'A blank'} is not a session number. Nothing was typed."
    if ss == nn:
        return f"Session {nn} cannot advise on itself. Nothing was typed."
    if ss not in registry.entries():
        return f"There is no session {ss}. Nothing was typed."
    why, _, pane = page.typable(nn, ("idle", "shell", "busy"))
    if why:
        return why
    enter = how == "send"
    # Send right after its own Type presses Return alone: the line already sits there.
    text ="" if enter and get("only") == "return" else LINES.get(how, LINE).format(ss) + ("" if enter else " ")
    return serve.Typing(lambda: "" if panes.say(pane, text, enter=enter) else page.gone(nn))


# The tab hangs from the transcript's top left. Open, the panel is pinned
# over the turns, only as wide as its rows, each row stacked and never
# squeezed: past the panel's height, the rows scroll, their bar drawn in
# the panel's right margin, as a chart's own window draws its. A narrow
# transcript, as my phone held upright, gives it the whole width. Its
# four pills share one size. Follow is blue and Drive purple, each outlined
# in its colour while on.
STYLE = "<style>\n" + page.shared("advisor.css") + "</style>\n"


# ---- the panel on the contract --------------------------------------------------
#
# The panel has no address of its own: it draws inside the advisor's
# Transcript tab, transcript-page.py's drawn(), which names files() among
# its own. 1100 draws its rows; .claude/pages/scripts/advisor.js opens and closes
# it and sends each press.

def drawn(nn: str) -> str:
    """The Advise tab and the rows it opens, with their look, no script."""
    return (STYLE + '<div class="adv" id="adv"><button type="button" class="b0 atab" id="atab" aria-expanded="false"'
            f' aria-label="Sessions to advise on" title="Advise">{page.icon("advisor", 16)}</button>'
            + rows(nn) + '<div class="sb" id="advsb" aria-hidden="true"><i></i></div></div>')


def files(nn: str) -> list:
    """Every file whose write can move advisor NN's panel: its list, records, follows and drives."""
    held = registry.entries()
    return (registry.watched(list(held)) + [os.path.join(registry.folder(nn), LIST), successor.path(nn)]
            + [follow.path(n) for n in held])


# Its contract is the Transcript tab's: no Page of its own.
LIVE: list = []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=["list"])
    ap.add_argument("number")
    ap.add_argument("sessions", nargs="*")
    args = ap.parse_args()
    nn = f"{int(args.number):02d}"
    them = [f"{int(s):02d}" for s in args.sessions]
    held = registry.entries()
    if bad := [s for s in them if s == nn or s not in held]:
        sys.exit(f"Refused {', '.join(bad)}: this advisor itself, or no session holds it. Nothing changed.")
    # Two advisors on one session give it two voices.
    # An entry an ended holder of the number left gives no voice: the number was handed out again.
    other = {s: a for a, recs in advising.lists(held) if a != nn for s in recs
             if s in held and follow.same(recs[s], held[s], s)}
    if taken := [f"{s}, on advisor {other[s]}'s list" for s in them if s in other]:
        sys.exit(f"Refused {'; '.join(taken)}: a session hears from one advisor alone. List that advisor instead. "
                 "Nothing changed.")
    keep_list(nn, them)
    print(f"Advisor {nn} advises on: {', '.join(held[s].get('title', s) for s in them)}." if them
          else f"Advisor {nn} has no list. It sees no session.")


if __name__ == "__main__":
    main()
