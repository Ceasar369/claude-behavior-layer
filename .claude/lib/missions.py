#!/usr/bin/env python3
"""missions.py — which mission a session works, its objectives file, and whether my lock-in is marked there."""
# A team's mission sits in its lead's folder, missions/<id>-objectives.md, as lib/plans.py's owners() finds it.
# Extra work has no plan: its session was launched on the line naming its mission's file, and its objectives
# sit beside it, <id>-objectives.md, <id> the file name's first word.
# file() names the mission file itself: hooks read its push grant there.

import json
import os
import re

import plans
import registry
import transcripts

# The checklist of a session on no mission file, in its own folder, shaped as a mission's objectives file.
OBJECTIVES = "objectives.md"

# The line that launched a session on extra work, naming its mission's file.
LAUNCHED = re.compile(r"Read your mission, `?\.claude/state/sessions/(\d{2}/[^\s`,]+?\.md)")
# Its words, as a transcript's line holds them: a line without them is never parsed.
LAUNCHED_WORDS = b"Read your mission, "
# Each transcript launched() read: how far, and the mission file it named, "" for none yet.
SCANNED: dict = {}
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


def mission_file(lead: str, k: str) -> str:
    """Mission K's file in team lead LEAD's plan, from the project's root, or ""."""
    file = plans.mission(lead, k).get("file") or ""
    if file:
        return file
    folder = os.path.join(registry.folder(lead), "missions")
    try:
        names = sorted(n for n in os.listdir(folder) if n.startswith(f"{k}-") and n.endswith(".md")
                       and not n.endswith(("-objectives.md", "-proofs.md")))
    except OSError:
        names = []
    return os.path.relpath(os.path.join(folder, names[0]), registry.ROOT) if names else ""


def file(nn: str, held: dict = None) -> str:
    """The mission file session NN works, a plan's or extra work's, or "" for none."""
    held = held if held is not None else registry.entries()
    owned = plans.owners(held).get(nn)
    return mission_file(*owned) if owned else launched(nn, held)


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


def _held_by(nn: str, held: dict = None) -> list:
    """Each transcript of seat NN, its first session's to its last's: a successor works what its first was launched on."""
    path = ((held if held is not None else registry.entries()).get(nn) or {}).get("transcript", "")
    return [*(p for p in transcripts.handed(nn) if p != path), *([path] if os.path.isfile(path) else [])]


def first_ask(nn: str, held: dict = None) -> str:
    """The first message I typed into session NN's pane, whole, or ""; the mission of a session on no mission file."""
    for path in _held_by(nn, held):
        for d in transcripts.records(path):
            said = d.get("type") == "user" and transcripts.mine(d).strip()
            if said:
                return said
    return ""


def launched(nn: str, held: dict = None) -> str:
    """The mission file session NN was launched on as extra work, or ""."""
    return next((hit for path in _held_by(nn, held) if (hit := _launched_in(path))), "")


def _launched_in(path: str) -> str:
    """The mission file the transcript at PATH names as its session's, or ""."""
    # Each read takes only the lines written since the last: 1100's Teams tab asks on every look,
    # and a transcript runs to tens of megabytes.
    size = os.path.getsize(path)
    at, hit = SCANNED.get(path, (0, ""))
    if hit or size == at:
        return hit
    at = 0 if size < at else at
    with open(path, "rb") as f:
        f.seek(at)
        chunk = f.read(size - at)
    whole = chunk[:chunk.rfind(b"\n") + 1]
    for line in whole.split(b"\n"):
        if LAUNCHED_WORDS not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        found_ = d.get("type") == "user" and LAUNCHED.search(transcripts.mine(d))
        if found_:
            hit = os.path.join(registry.WORK, found_.group(1))
            break
    SCANNED[path] = (at + len(whole), hit)
    return hit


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
