#!/usr/bin/env python3
"""chart.py — the models chart: each kind of work's model, effort and backup."""
# A backup runs instead when the row's model is banned on the account the launch would take;
# it takes its own model's account. A backup is never above its row: the model counts first, then the effort.
# Lowering a row below its backup lowers the backup with it.
# A row I changed sits in .claude/state/accounts/chart.json; a row never saved there is SEED's.
# An effort of "" is the model's own default.

from __future__ import annotations

import fcntl
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILE = os.path.join(ROOT, ".claude", "state", "accounts", "chart.json")

# Lowest first. A family this list lacks ranks above none of these.
FAMILIES = ("haiku", "sonnet", "opus", "fable")
EFFORTS = ("low", "medium", "high", "xhigh", "max")

# Each group as System shows it, each row: its work, what work it is, its
# model and effort, its backup's model and effort.
SEED = (
    ("With me", (
        ("Thinking with me", "A thinker or a plan, thought with me.", "fable", "medium", "opus", "xhigh"),
        ("Advising me", "My advisor, on the sessions I name or any matter.", "opus", "high", "opus", "medium"),
        ("A second opinion", "Through its four views, unless I name others.", "opus", "high", "opus", "medium"),
        ("A prototype session", "Prototyping with me.", "opus", "high", "opus", "medium"),
        ("Walking my app", "Walking one part of my app, for me.", "opus", "high", "sonnet", "high"),
        ("Clicking in my Chrome", "Clicking in my Chrome, for a thinker.", "opus", "low", "sonnet", "low"),
    )),
    ("Teams", (
        ("Writing missions", "Drafting every mission of a plan, from its rulings file.", "opus", "high", "opus", "medium"),
        ("Leading a team", "Its checks, answers and launches.", "opus", "high", "opus", "medium"),
        ("Driving teams", "An agreed plan carried to its team leads, word for word.", "opus", "medium", "sonnet", "medium"),
    )),
    ("Code and docs", (
        ("A hard knot", "A bug two tries missed.", "fable", "medium", "opus", "high"),
        ("Code: security, logins, two backends", "A code mission on security, logins, or two backends.", "opus", "high", "opus", "medium"),
        ("Code: edits spelled out", "A code mission whose edits its mission spells out.", "opus", "medium", "sonnet", "medium"),
        ("Checking screens", "Walking each new screen at every size, and mending how it fits.", "sonnet", "medium", "sonnet", "medium"),
        ("Docs: sentences ruled", "A docs mission whose sentences are ruled.", "opus", "medium", "sonnet", "medium"),
        ("Almanac flows", "Redrawing or rechecking almanac flows from code.", "opus", "medium", "sonnet", "medium"),
    )),
    ("Helpers", (
        ("A lookup", "An agent's lookup across several files.", "sonnet", "", "haiku", ""),
        ("A swarmed helper", "One piece of known parallel work.", "haiku", "high", "haiku", "medium"),
    )),
)


def rank(family: str, effort: str) -> tuple:
    """Where a model and effort stand: the model first, then the effort; a default effort ranks as medium."""
    f = FAMILIES.index(family) if family in FAMILIES else -1
    return (f, EFFORTS.index(effort or "medium") if (effort or "medium") in EFFORTS else -1)


def saved() -> dict:
    """The rows I changed on System, by their work. Nothing readable is none."""
    try:
        with open(FILE) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def fit(model: str, effort: str, backup: dict) -> dict:
    """A row, its backup lowered to it when it stood above."""
    b = {"model": str(backup.get("model") or model), "effort": str(backup.get("effort", effort))}
    if rank(b["model"], b["effort"]) > rank(model, effort):
        b = {"model": model, "effort": effort}
    return {"model": model, "effort": effort, "backup": b}


def rows() -> dict:
    """Every row, in System's order, by its work: {"Leading a team": {"group", "about", "model", "effort", "backup"}}."""
    mine = saved()
    out = {}
    for group, lines in SEED:
        for work, about, model, effort, b_model, b_effort in lines:
            got = mine.get(work) if isinstance(mine.get(work), dict) else {}
            m = got.get("model") if got.get("model") in FAMILIES else model
            e = got.get("effort") if got.get("effort") in ("", *EFFORTS) else effort
            b = got.get("backup") if isinstance(got.get("backup"), dict) else {"model": b_model, "effort": b_effort}
            out[work] = {"group": group, "about": about, **fit(m, e, b)}
    return out


def save(work: str, part: str, family: str, effort: str) -> str:
    """Set WORK's model and effort, PART "runs", or its backup's, "backup"; says why nothing saved, or ""."""
    now = rows().get(work)
    if not now:
        return f"No row of the chart reads '{work}'."
    if part not in ("runs", "backup") or family not in FAMILIES or effort not in ("", *EFFORTS):
        return "That model or effort is refused."
    if part == "backup":
        if rank(family, effort) > rank(now["model"], now["effort"]):
            return "A backup is never above its row. Nothing was saved."
        row = fit(now["model"], now["effort"], {"model": family, "effort": effort})
    else:
        row = fit(family, effort, now["backup"])
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            got = json.load(f)
        except ValueError:
            got = {}
        got = got if isinstance(got, dict) else {}
        got[work] = row
        f.seek(0)
        f.truncate()
        json.dump(got, f)
    return ""
