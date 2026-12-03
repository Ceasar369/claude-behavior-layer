#!/usr/bin/env python3
"""decisions-page.py — a session's Decisions tab: its own answered clarify items, read in place.

1100 draws it at /p/decisions/NN, a tab of every session, after its
Transcript. It is the locked prototype items-ledger g2/v1: one reading
column, every wave the session sent, oldest first. Each wave folds to its
head, its session, its number and its file's last change. Every wave is
folded each time the tab shows; a click on a head opens that wave alone:
.claude/pages/scripts/decisions.js. Each item shows
its question, what the session proposed, its title then its decision, each
session's opinion, and my answer: Agreed, my feedback whole, or
Unanswered when I gave none.

It reads the session's own waves/ in place, through lib/waves.py. Nothing
is copied, and nothing writes for it: a stopped session's decisions go
with its folder. A wave not yet sent is the Clarify tab's alone, and shows
here once sent. A session with none sent says so, in one line.

It only reads: nothing on it takes a press, and a fold opened changes no
file. On the contract, lib/live.py's, 1100 imports this file for drawn(),
files() and LIVE. Imported, never run.
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import live  # noqa: E402
import page  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import waves  # noqa: E402

# An item's opinions, read as the Clarify tab reads them.
clarify = page.tool("clarify-page")

CSS = "<style>\n" + page.shared("decisions.css") + "</style>\n"
NONE = "No answered wave yet"


def answered_waves(nn: str) -> list:
    """Session NN's sent waves, oldest first, as (number, path, head, items)."""
    out = []
    for k, path in waves.waves(nn):
        try:
            with open(path) as f:
                head, items = waves.parse(f.read())
        except OSError:
            continue
        if head.get("sent"):
            out.append((k, path, head, items))
    return out


def reason(head: dict) -> str:
    """Why a wave closed from chat closed, atop its items, or ""."""
    why = head.get("reason", "")
    return f'<p class="why">Closed from chat: {page.esc(why)}</p>' if why else ""


def when(path: str) -> str:
    """A wave's file's last change, on this Mac's clock: 21 Nov 18:07."""
    try:
        return time.strftime("%d %b %H:%M", time.localtime(os.path.getmtime(path))).lstrip("0")
    except OSError:
        return ""


def answer(it: dict) -> str:
    """My answer to one item: Agreed, my feedback whole, or Unanswered."""
    words = (it.get("feedback") or "").strip()
    if words:
        mark = "Agreed · Feedback" if it.get("agree") == "yes" else "Feedback"
        return f'<span class="fb">{mark}</span><p class="words">{page.esc(words)}</p>'
    if waves.answered(it):
        return '<span class="ag">Agreed</span>'
    return '<span class="un">Unanswered</span>'


def item(it: dict) -> str:
    e = page.esc
    lines = [x.strip() for x in str(it.get("decision") or "").split("\n") if x.strip()]
    who = lambda by: f"Session {e(by)}" if by else "A session"
    ops = "".join(f'<p class="op">{who(o["by"])}\'s opinion: {e(o["v"])}</p>' for o in clarify.opinions(it))
    ask = it.get("question") or it.get("title", "")
    return (f'<div class="it"><p class="q"><span class="chip">{e(it["n"])}</span>{e(ask)}</p>'
            f'<div class="row"><span class="k">Proposed</span><div class="v">'
            f'<p class="t">{e(it.get("title", ""))}</p>' + "".join(f'<p class="d">{e(x)}</p>' for x in lines)
            + ops + '</div></div>'
            f'<div class="row"><span class="k">My answer</span><div class="v">{answer(it)}</div></div></div>')


def column(nn: str, found: list) -> str:
    """The reading column: each wave folded to its head, its items inside.
    Every wave starts folded; a click on its head opens it."""
    return '<div class="frame">' + "".join(
        f'<details class="wave" id="w-{k}"><summary class="whead"><b>Session {page.esc(nn)} · Wave {k}</b>'
        f'<span>{page.esc(when(path))}</span></summary>'
        + reason(head) + "".join(item(it) for it in items) + "</details>"
        for k, path, head, items in found) + "</div>"


def drawn(nn: str) -> str:
    """Session NN's Decisions tab, whole."""
    found = answered_waves(nn)
    mine = (registry.entries().get(nn) or {}).get("session_id", "")
    body = (live.watch(mine) + CSS
            + (f'<div class="led">{live.part("The decisions", column, nn, found)}</div>' if found
               else page.blank(NONE))
            + f'<script src="{live.src("decisions.js")}"></script>\n')
    return page.render(f"{nn}-decisions", [("", body)], refresh=0)


def files(nn: str) -> list:
    """Every file whose write can move session NN's tab: its folder, its
    waves/ and each wave in it."""
    return list(dict.fromkeys(registry.watched([nn]) + [path for _, path in waves.waves(nn)]))


# The tab's contract, lib/live.py's: its address, its draw, its files.
LIVE = live.Page(serve.address("decisions", r"(\d{2})"), drawn, files=files)
