#!/usr/bin/env python3
"""missions.py — which mission a session works, its objectives file, and whether my lock-in is marked there.

A team's mission sits in its lead's folder, missions/<id>-objectives.md,
as lib/plans.py's owners() finds it. Extra work has no plan: its session
was launched on the line naming its mission's file, "Read your mission,
.claude/state/sessions/10/extra/missions/E6-close-hook-and-chain.md, …",
and its objectives sit beside it, <id>-objectives.md, <id> the file
name's first word. tools/objectives.py marks my lock-in through it, and
tools/successor.py's close lets a prototype's session go once it is
marked. tools/autonomous-drive.py and tools/teams-page.py find and read
an objectives file through objectives_path() and objectives_text().

Imported, never run.
"""

import os
import re

import plans
import registry
import transcripts

# The line that launched a session on extra work, naming its mission's file.
LAUNCHED = re.compile(r"Read your mission, `?\.claude/state/sessions/(\d{2}/[^\s`,]+?\.md)")
# A Yours line waiting on my lock-in: lock-in, locks in, locked in.
WAITS = re.compile(r"\block(?:ed|s)?[- ]in\b", re.I)


def objectives_path(file: str, k: str) -> str:
    """Mission K's objectives file, <K>-objectives.md, beside its mission file."""
    return os.path.join(os.path.dirname(file), f"{k}-objectives.md")


def objectives_text(path: str) -> str:
    """An objectives file's text, its path whole or from the project's root; "" when unread."""
    try:
        with open(os.path.join(registry.ROOT, path)) as f:
            return f.read()
    except OSError:
        return ""


def found(nn: str) -> tuple:
    """Session NN's mission, as (its id, its objectives file), or ("", "")."""
    held = registry.entries()
    owned = plans.owners(held).get(nn)
    if owned:
        lead, k = owned
        return k, objectives_path(os.path.join(registry.folder(lead), "missions", k), k)
    file = launched(nn, held)
    if not file:
        return "", ""
    k = os.path.basename(file).split("-")[0]
    return k, objectives_path(file, k)


def first_ask(nn: str, held: dict = None) -> str:
    """The first message I typed into session NN's pane, whole, or "":
    the mission of a session launched on no mission file."""
    path = ((held if held is not None else registry.entries()).get(nn) or {}).get("transcript", "")
    if not os.path.isfile(path):
        return ""
    for d in transcripts.records(path):
        said = d.get("type") == "user" and transcripts.mine(d).strip()
        if said:
            return said
    return ""


def launched(nn: str, held: dict = None) -> str:
    """The mission file session NN was launched on as extra work, or ""."""
    path = ((held if held is not None else registry.entries()).get(nn) or {}).get("transcript", "")
    if not os.path.isfile(path):
        return ""
    for d in transcripts.records(path):
        hit = d.get("type") == "user" and LAUNCHED.search(transcripts.mine(d))
        if hit:
            return os.path.join(registry.WORK, hit.group(1))
    return ""


def objectives(rows: list) -> list:
    """Each objective in an objectives file's rows: (its index, its mark, the rows under it)."""
    out = []
    for i, row in enumerate(rows):
        if not re.match(r"- \[[ x]\] ", row):
            continue
        j = i + 1
        while j < len(rows) and rows[j].startswith("  "):
            j += 1
        out.append((i, row[3], rows[i + 1:j]))
    return out


def waits(under: list) -> bool:
    """Whether an objective's rows hold a Yours line waiting on my lock-in."""
    return any(r.strip().startswith("Yours:") and WAITS.search(r) for r in under)


def locked_in(nn: str) -> bool:
    """Whether session NN's mission holds an objective waiting on my lock-in, marked."""
    _, path = found(nn)
    rows = objectives_text(path).split("\n") if path else []
    return any(mark == "x" and waits(under) for _, mark, under in objectives(rows))
