#!/usr/bin/env python3
"""agenda-page.py — my agenda, drawn on 1100/agenda.

Its folder, .claude/state/agenda/, holds one file per item, each naming
its topics. This page draws them as one chart, read from left
to right: the topics' rectangles down the first column, in their
order, then the items waiting on nothing, each linked to the rectangle of
every topic it sits under, then what waits on them, each one column past
the furthest item it waits on. An item under two topics is one item, a line in
from each rectangle. An item waiting on other items has no line from a
rectangle.
An agenda split into phases draws one such chart per phase, each with its
own rectangles, under its heading, as "Phase 1: Launch", the next
phase's below it.

Phase 1 opens on the Flows list, under its heading, before its chart,
from lib/agenda.py's progress(), never computed again here. On top, one
red line per question holding a group. Then five boxes, as prototype
agenda-plain-top g5/v1 draws them: Can start, its Think and Build side by
side; then Thinking, Ruled and Building; then Done. Each names its groups
by code alone, one a line, every word white. Then one line per group, in
topics.json's order: its place, code, name, its tag in plain words, a
held group's wait on my answer, in red, and its counts, as "8 of 8 ruled
· 0 built"; a finished group's tag reads Done · built. As prototype
agenda-tag-colours g2/v1 draws them, each box wears its own colour, and
each tag and its line's edge their box's: Can start gold, Thinking blue,
Ruled purple, Building orange, Done green. A status no box holds reads as
grey words. A gold star marks what to do now: the group to start
thinking, the ruled group to build, and Can start's head. The groups thought,
those that can start and the next open by themselves; a click opens or
closes any group. A flow's line holds its number, as on its card, its
name, its state, and a red dot while a question asks me now, naming no
step. A click opens its card at the right, naming what it waits on. No line joins two flows, and the list holds no button. A
flow under no group draws on its phase's chart instead. The list shows
only while topics.json names a group.
It opens left to right at every width, a phone's too. Flipped, it reads
from top to bottom, the rectangles side by side, and each device keeps the
way I last flipped it to.

The page wears the top rail every page does, on top whichever way the
chart flows. Its middle counts every item, then Mine, its number red, each
a button opening its list at the right, where a note opens. Then the
orders, how many columns of items there are, and a chip for each, and All.
A chip shows that order's items alone, their names and marks with them;
every line stays, and the chart never moves. Its tools sit together at
its right: a search, the zoom tools every chart wears, and the flip. The
search finds titles and notes as I type, and its hits fill the same list,
a title's before a note's. A list opens straight on its rows, with no
head. A row's click opens its item's note, as a click on the chart does.
Each row, and each item a note lists, wears its item's colour. Narrower than
1060, the counts lead the first line, and the search and the zoom tools end
it while they fit; what does not fit takes the next line. The orders take a
row of their own.

The chart is placed by the page itself, in the browser: each column's
order crosses as few lines as it can find, and each item sits between the
items it hangs on. The rectangles keep
their order, and a line from one to an item weighs a thousand crossings in
the search, so the items out of a rectangle stay beside it. The rectangles
stand the same distance apart, whatever their items. Lines bend only between
columns, so none crosses a name. The browser keeps the order it found
with the agenda's shape, so the same shape opens at once. Each topic wears
its own colour, lib/agenda.py's. An item waiting on nothing takes the
even mix of its topics' colours; any other the mix of what it waits on,
darker a column further out.

A click on an item opens its note, at the right, or over the chart on a
phone. An item whose note carries a Mine line wears a small red mark at its top right.
The page holds no button that acts, and launches nothing: I read it, and
tell my advisor what to start. It takes no press.

A flow's state reads under its name, and under its note's title: not
ruled yet, ruled or built, built in green. An open blocking question adds
"blocked", in red, and a small red mark at the flow's top left. Its
card, as prototype flow-rules-look g6/v1 draws it, shows the essential
alone, never in the faded grey: Waits on you, with the list's red dot,
one line per open question naming no step, the blocking ones first; Waits
on a step, one line per open question waiting on a named step, beside
that step; Agreed, one line per
rule, its first sentence; then one closed line each for Later, Reopened,
Waits on, Waiting on it, and Card, which holds its note and its card as
written. A click opens a line's rest beneath it: a rule's other
sentences, the question it answers, where it was agreed, each time it was
unagreed, and once built its test and passing line. A line opened stays
open while the card is drawn again. A group named with no colour wears
the page's grey.

A write into the folder is heard, and the page draws itself again in
place: its counts move, and its way, its size, its spot, its chip and an
open note or list stay. 1100 serves it at /agenda. FOLDER is the folder
it draws: a test points it at a copy.

The dashboard's server serves it. Imported, never run.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import agenda  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402

FOLDER = agenda.FOLDER

STYLE = "<style>\n" + page.shared("agenda.css") + "</style>\n"
# A group named with no colour wears the grey of an item under no topic.
GREY = "#8b91a3"

# The order chips wear the launch page's pills. The page's own sizes come
# after.
PILLS = page.rules(page.tool("launch-page").CSS, ".pills")

BODY = ('<div class="ag" id="ag"><div class="sc" id="sc"></div>'
        '<aside class="note" id="note" hidden></aside><p class="bad" id="bad" hidden></p></div>')

# Lucide's arrow-up-down and arrow-left-right: what a press of the flip
# button turns the chart to.
FLIP_V = ('<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" '
          'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21 16-4 4-4-4"/>'
          '<path d="M17 20V4"/><path d="m3 8 4-4 4 4"/><path d="M7 4v16"/></svg>')
FLIP_H = ('<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" '
          'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3 4 7l4 4"/>'
          '<path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/></svg>')

# The top rail's tools, together at its right: the search, then the zoom
# tools every chart wears and the flip, which never part. Its middle holds
# the counts, drawn by the page.
TOOLS = (f'<label class="find">{page.icon("search", 14)}<input id="q" spellcheck="false" autocomplete="off" '
         'aria-label="Find an item by its title or its note" placeholder="Find: a title, a note"></label>'
         '<span class="tl">' + page.ZOOM_TOOLS
         + '<button type="button" class="flip" id="flip" aria-label="Flip"></button></span>')


def mine(note: str) -> str:
    """The note's Mine line, its words alone, or "" when it carries none."""
    return next((text for name, text in agenda.note_lines(note) if name == "Mine"), "")


def world() -> dict:
    """What the folder holds, as the page draws it: the topics, the groups
    and the phases, then each item with its Mine line. It never raises: a
    folder that cannot be read draws as the empty start, so 1100 always
    draws."""
    try:
        d = agenda.world(FOLDER)
    except Exception:
        d = {"items": [], "groups": [], "broken": []}
    for it in d["items"]:
        it["mine"] = mine(it["note"])
    d["groups"] = [{**g, "colour": g["colour"] or GREY} for g in d["groups"]]
    return {"topics": [{"name": name, "colour": colour} for name, colour in agenda.TOPICS],
            "phases": list(agenda.PHASES), "headings": agenda.HEADINGS, **d, "live": True}


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws the frame and hands the agenda over as data. The page's own
# script, .claude/pages/scripts/agenda.js, draws the chart from it, and draws it
# again in place each time 1100 puts new data in place: lib/live.py.

# The flip's two pictures and the close button's, as the page's script reads them.
ICONS = json.dumps({"flipV": FLIP_V, "flipH": FLIP_H, "close": page.icon("close", 15)}).replace("</", "<\\/")
# The search keeps no words past a reload.
FIND = TOOLS.replace('<input id="q"', '<input id="q" data-draft="no"', 1)


def drawn() -> str:
    """The agenda page: its frame, and what the folder holds as data."""
    data = json.dumps(world(), ensure_ascii=False).replace("</", "<\\/")
    body = (live.watch() + PILLS + STYLE + BODY + f'<script type="application/json" id="data">{data}</script>'
            + f'<script type="application/json" id="icons">{ICONS}</script>'
            + page.ZOOM + f'<script src="{live.src("agenda.js")}"></script>\n')
    return page.render("00-agenda", [("", body)], page.head("agenda", "", "", FIND), refresh=0)


def files() -> list:
    """The folder, and each item in it: a write into any moves the page. An
    item added later is heard by the folder."""
    try:
        names = sorted(n for n in os.listdir(FOLDER) if n.endswith(".md"))
    except OSError:
        names = []
    return [FOLDER, *(os.path.join(FOLDER, n) for n in names)]


# The page's contract, lib/live.py's: its address, its draw and its files.
# It takes no press.
LIVE = live.Page(r"/agenda", drawn, files=files)
