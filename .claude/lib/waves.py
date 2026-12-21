#!/usr/bin/env python3
"""waves.py — a clarify wave's file, read and written."""
# A wave is .claude/state/sessions/NN/waves/wave-K.md: a head, then each item, one field a line.
# Two hooks read it on every message and at every stop, and what every session loads stays small,
# so the file's reading sits here, apart from the page.

import os
import re

import registry

WAVE = re.compile(r"wave-(\d+)\.md")
NUMBERED = re.compile(r"^## (\d+) ·", re.M)

# The lines a wave carries above its first item. note is my one side note
# on the whole wave, which Send types after then's line. proposed holds the
# notes sessions propose for it, as an item's proposed holds its opinions.
# skipped names each session whose proposed note I skipped. next is what
# comes after this wave, its line then its picture: the side note's
# section opens on it, and it is never an item. reason is why a wave closed
# from chat closed, and answered says I answered it there, so it replaces
# nothing. replaces opens the next wave: the wave it replaces, and why. row
# holds each launch row a session addresses to my advisor, one JSON line
# each, never my side note. whole is a taken proposal that changes what the
# items rest on: it answers the wave whole, so no item holds Send.
HEAD = ("sent", "then", "closed", "reason", "answered", "replaces", "row",
        "whole", "note", "proposed", "skipped", "next")

# What a session writes on an item. out is what agree leaves out. kind is
# "explaining" on an explaining item, which shows me what exists and rules
# nothing; a ruling item carries none. phase1 is what a person sees change
# in the first release, on a ruling item of a group of my flows.
GIVEN = ("kind", "question", "phase1", "decision", "why", "wrong", "from", "after", "show",
         "out", "today", "instead", "sources")

# Every line an item may carry, in the order a wave file writes them. A
# team lead's proposal follows what the session wrote. The row after it is a
# wave written by hand, kept so a round still open reads, and loses nothing.
FIELDS = GIVEN + ("proposed",) + (
    "status", "split", "answer", "changed", "led", "context", "what", "for",
    "against", "recommendation") + ("agree", "feedback")

SKILLS = os.path.join(registry.ROOT, ".claude", "skills")


def folder(nn: str) -> str:
    return os.path.join(registry.folder(nn), registry.WAVES)


def waves(nn: str) -> list:
    """Every wave in a session's waves/, as (number, path), oldest first."""
    at = folder(nn)
    return sorted((int(m.group(1)), os.path.join(at, n)) for n in registry.listing(at) if (m := WAVE.fullmatch(n)))


def parse(text: str) -> tuple:
    """A wave as (head, items)."""
    # A line that names no field continues the one above it. A wave indents those lines,
    # so a line of mine starting "why:" stays mine.
    # A line keeps indentation past the wave's own two spaces, so a tree or chart keeps its shape.
    # A blank line inside a field stays, so my words read back as I typed them.
    head, items, last, blanks = {"sent": "", "then": "", "closed": ""}, [], None, 0
    for line in text.splitlines():
        if line.startswith("## "):
            n, _, title = line[3:].partition("·")
            items.append({"n": n.strip(), "title": title.strip() or n.strip()})
            last, blanks = None, 0
            continue
        if not line.strip():
            blanks += 1
            continue
        gap, blanks = "\n" * blanks, 0
        target = items[-1] if items else head
        key, sep, value = line.partition(":")
        key = key.strip().lower()
        if not line.startswith((" ", "\t")) and sep and key in (FIELDS if items else HEAD):
            target[key] = value.strip()
            last = key
        elif last:
            kept = line[2:] if line.startswith("  ") else line.strip()
            target[last] = (target[last] + "\n" + gap + kept.rstrip()).strip("\n")
    return head, items


def dump(wave: int, head: dict, items: list) -> str:
    def field(k, v):
        first, *rest = (v or "").split("\n")
        return [f"{k}: {first}".rstrip()] + [f"  {r}".rstrip() for r in rest]
    out = [f"# Wave {wave}", f"sent: {head.get('sent', '')}".rstrip()]
    out += [f"{k}: {head[k]}" for k in ("then", "closed", "reason", "answered", "replaces") if head.get(k)]
    for k in ("row", "whole", "note", "proposed", "skipped", "next"):
        out += field(k, head[k]) if head.get(k) else []
    out.append("")
    for it in items:
        out.append(f"## {it['n']} · {it['title']}")
        for k in FIELDS:
            if k in it or k in ("agree", "feedback"):
                out += field(k, it.get(k, ""))
        out.append("")
    return "\n".join(out)


def newest(nn: str) -> tuple:
    """The newest wave as (number, path, head, items), or number 0."""
    found = waves(nn)
    if not found:
        return 0, "", {}, []
    wave, path = found[-1]
    return (wave, path, *read(path))


def read(path: str) -> tuple:
    """One wave's file as (head, items), the caller's to change, parsed again only once it moved."""
    got = registry.kept(path, parsed)
    if got is None:
        raise FileNotFoundError(path)
    return dict(got[0]), [dict(it) for it in got[1]]


def parsed(path: str) -> tuple:
    """read(), straight from the file."""
    with open(path) as f:
        return parse(f.read())


def answered(it: dict) -> bool:
    """Agreed, now or in a wave written by hand, or carrying feedback."""
    return bool(it.get("feedback")) or it.get("agree") == "yes" \
        or it.get("status") == "agreed"


def open_wave(nn: str) -> tuple:
    """The newest wave not closed, as (number, head, unanswered items "N · title"); number 0 when none."""
    wave, _, head, items = newest(nn)
    if not wave or head.get("closed"):
        return 0, {}, []
    return wave, head, [f"{it['n']} · {it['title']}" for it in items if not answered(it)]


def unvoiced(nn: str, by: str) -> list:
    """Each item of NN's wave waiting on me that holds no answer, nor a verdict session BY proposed."""
    wave, _, head, items = newest(nn)
    if not wave or head.get("closed") or head.get("sent"):
        return []
    mine = re.compile(rf"^\s*by:\s*{re.escape(by)}\s*$", re.M)
    return [it["n"] for it in items if not answered(it) and not mine.search(it.get("proposed") or "")]


def then(head: dict) -> str:
    """The command Send types: the wave's own slash command while that skill exists, else /clarify-items-fold."""
    # The session that wrote the wave holds clarify-items already: the fold's few lines point to it.
    line = " ".join(head.get("then", "").split())
    name = line[1:].split(" ", 1)[0] if line.startswith("/") else ""
    return line if name and os.path.isfile(os.path.join(SKILLS, name, "SKILL.md")) else "/clarify-items-fold"


def typed(head: dict) -> str:
    """What Send types, on one line: then's line, my whole answer if any, and my side note after it."""
    note, whole = (" ".join(head.get(k, "").split()) for k in ("note", "whole"))
    line = f"{then(head)} I answer your whole wave. This is where we stand: {whole}" if whole else then(head)
    return f"{line} Side note: {note}" if note else line
