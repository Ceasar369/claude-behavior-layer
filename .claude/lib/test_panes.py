#!/usr/bin/env python3
"""test_panes.py — how many test panes one fix opens: four, then what its launcher grants."""
# A session builds one fix, so its folder keeps the count: its successor and its new number carry it.
# A pane counts as it opens, empty or not, and closing it gives nothing back.

import json
import os

import follow
import registry
import ties

FILE = "test-panes.json"
MOST = 4


def read(nn: str) -> dict:
    """Session NN's count: the test panes it opened, and those its launcher granted past MOST."""
    try:
        with open(os.path.join(registry.folder(nn), FILE)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = {}
    return {"opened": int(got.get("opened", 0)), "granted": int(got.get("granted", 0))}


def add(nn: str, key: str, n: int) -> dict:
    """N added to one of session NN's counts, its lock already held; the counts as written."""
    now = read(nn)
    now[key] += n
    registry.write_whole(os.path.join(registry.folder(nn), FILE), json.dumps(now) + "\n")
    return now


def take(nn: str) -> str:
    """Count one test pane session NN is about to open; why it may not, or ""."""
    # Counted before it opens, under one lock: two launches at once never both take the fourth.
    with follow.editing(nn):
        now = read(nn)
        if now["opened"] < MOST + now["granted"]:
            add(nn, "opened", 1)
            return ""
    by = ties.launcher(nn, registry.entries())
    more = (f"or ask session {by}, your launcher, for more: it runs `python3 .claude/tools/panes.py grant --to {nn} --more 1`."
            if by else "since no launcher of yours runs to grant more.")
    return f"Refused: session {nn} opened {now['opened']} test panes, all its fix may. Test on made-up data, {more}"


def unopened(nn: str) -> None:
    """A pane counted that iTerm never opened is counted no more."""
    with follow.editing(nn):
        add(nn, "opened", -1)


def grant(by: str, nn: str, more: int) -> tuple:
    """Session BY grants session NN MORE test panes: (what it says, whether it was granted)."""
    held = registry.entries()
    if nn not in held or not by or ties.launcher(nn, held) != by:
        return f"Refused: only the session that launched session {nn} grants it more test panes. Nothing was granted.", False
    if more < 1:
        return "Refused: --more takes 1 or more. Nothing was granted.", False
    with follow.editing(nn):
        now = add(nn, "granted", more)
    return f"Session {nn} may open {MOST + now['granted']} test panes in all. It opened {now['opened']}.", True
