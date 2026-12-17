#!/usr/bin/env python3
"""agenda-page.py — my agenda, drawn on 1100/agenda; imported by the dashboard's server, never run."""

# The page holds no button that acts, and launches nothing: I read it, and tell my advisor what to start.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import agenda  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402

FOLDER = agenda.FOLDER  # a test points it at a copy

STYLE = "<style>\n" + page.shared("agenda.css") + "</style>\n"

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
    """What the folder holds, as the page draws it: topics, phases, then each item with its Mine line."""
    try:
        d = agenda.world(FOLDER)
    except Exception:  # an unreadable folder draws as the empty start, so 1100 always draws
        d = {"items": [], "broken": []}
    for it in d["items"]:
        it["mine"] = mine(it["note"])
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
    """The folder, and each item in it: a write into any moves the page."""
    try:
        names = sorted(n for n in os.listdir(FOLDER) if n.endswith(".md"))
    except OSError:
        names = []
    return [FOLDER, *(os.path.join(FOLDER, n) for n in names)]


# The page's contract, lib/live.py's: its address, its draw and its files.
# It takes no press.
LIVE = live.Page(r"/agenda", drawn, files=files)
