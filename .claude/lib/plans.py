#!/usr/bin/env python3
"""plans.py — a team lead's plan, and the session each queued mission became.

A team lead's plan is one file in its own folder, stages.json. Queue
stamps a mission `queued` just before its launch. The session launched
under the mission's name then claims a number, and that number and its
title are written into the mission as `session` and `title`.

The claim hook writes them, the moment the session claims. The team lead's
page finds the same session the same way, for a mission not written yet.
Both match here, so a mission is never matched two ways. A session
renaming itself under its own number takes its mission's title along.

A mission is looked up by its id here too, so every caller finds the same one.

Every plan runs by need. A mission names the missions it needs, as
`needs`, and launches once each has stopped, checked by its lead. Its
stages keep the order the plan was written in. lib/needs.py reads the
needs. knowledge/0010-playbook/0011-teams/the-stages.md rules them.

A mission takes its own seat, B9 in team 10 as 19, and its session is
named by its id too, 19-b9-close-out: found() matches both names. In a
plan holding numbers, a mission carrying `no`, its session takes the
name alone, 45-search-asks, and tag() names the mission by its number.

A plan also holds its finish list, `finish`: what is true once the team is
done. tools/drive.py keeps it.

Imported, never run.
"""

import fcntl
import json
import os
import re

import registry

PLAN = "stages.json"

def plan(nn: str) -> dict:
    """One team lead's plan, or an empty one."""
    try:
        with open(os.path.join(registry.folder(nn), PLAN)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"stages": []}


def save(nn: str, p: dict) -> None:
    """Plan P, written whole and put in place at once, so a reader never
    meets it half written. A change to a plan on disk goes through change()."""
    registry.write_whole(os.path.join(registry.folder(nn), PLAN), json.dumps(p, indent=1) + "\n")


def change(nn: str, edit):
    """edit(plan) on team lead NN's plan, read and saved under its folder's
    lock, so two writers at once never lose either's change. Returns what
    edit returns. A plan edit() leaves unchanged, it returns False, is not
    saved."""
    fd = os.open(registry.folder(nn), os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        p = plan(nn)
        got = edit(p)
        if got is not False:
            save(nn, p)
        return got
    finally:
        os.close(fd)


def mission(nn: str, k: str) -> dict:
    """Mission K of team lead NN's plan, or nothing."""
    for s in plan(nn).get("stages", []):
        for m in s.get("missions", []):
            if m.get("id") == k:
                return m
    return {}


def found(m: dict, held: dict, nn: str) -> dict:
    """The session a queued mission of plan NN became: its number and title, or nothing.

    It carries the mission's name, its id first or not, and claimed at or
    after its queue stamp.
    A team lead on a zero seat launches its missions into its own ten, so
    its session sits there: plans 30 and 40 both queuing a thinker never
    take each other's. None, or two, finds nothing. A guess would colour the
    wrong card.
    """
    if m.get("session") or not m.get("queued"):
        return {}
    words = (registry.kebab(m["name"]), registry.kebab(f"{m.get('id', '')} {m['name']}"))
    hits = [(n, r["title"]) for n, r in held.items()
            if r.get("title", "")[3:] in words and r.get("claimed", "") >= m["queued"]
            and (nn[1] != "0" or n[0] == nn[0])]
    return {"session": hits[0][0], "title": hits[0][1]} if len(hits) == 1 else {}


def owners(held: dict) -> dict:
    """Each live session a plan's mission became, by number: (the plan's
    session, the mission's id).

    A number is handed out again once its session stops, so a mission is a
    session's own only while that session still holds the mission's title.
    """
    out = {}
    for nn in held:
        for s in plan(nn).get("stages", []):
            for m in s.get("missions", []):
                m = {**m, **found(m, held, nn)}
                n = m.get("session")
                if n in held and n != nn and m.get("title") == held[n].get("title"):
                    out[n] = (nn, m["id"])
    return out


def tag(m: dict) -> str:
    """A plan's mission, as every turn, report and plan page names it: its
    number for life, mission 05, two digits at least, in a plan holding
    numbers; its id alone in any other. Mission B1 on seat 21 reads B1.
    A mission's number is never its session's: the word mission marks it."""
    no = m.get("no")
    return f"mission {no:02d}" if isinstance(no, int) and not isinstance(no, bool) else m["id"]


def named(nn: str, k: str) -> str:
    """Mission K of team lead NN's plan, as tag() names it. K itself when the plan holds none."""
    m = mission(nn, k)
    return tag(m) if m else k


def called(number: str, nn: str, owned: dict) -> str:
    """Session NUMBER as plan NN's page names it: its mission, as tag()
    names it, while it runs one of NN's, another team's as "team 30's B1",
    else its number. OWNED is owners()'s."""
    lead, k = owned.get(number, ("", ""))
    return number if not k else named(lead, k) if lead == nn else f"team {lead}'s {named(lead, k)}"


def label(number: str, owned: dict | None = None) -> str:
    """A session's seat on 1100's session pages, as the sessions dashboard
    shows it: its number, then its mission's id while it runs one. Session
    23 on mission A3 reads 23-A3. In a plan holding numbers the two stand
    apart, each with its mark: 31 · mission 43."""
    owned = owners(registry.entries()) if owned is None else owned
    if number not in owned:
        return number
    lead, k = owned[number]
    return f"{number}-{k}" if named(lead, k) == k else f"{number} · {named(lead, k)}"


def claim(number: str) -> str:
    """Write a claim into the one queued mission it became, in the plan that queued it.

    Every plan on disk is read, and each queued mission matched by found().
    The one found to be this number's is written. None, or two, writes
    nothing. Returns the plan's number and the mission's id, as "10 A1".
    """
    held = registry.entries()
    hits = []
    for nn in sorted(n for n in registry.listing(registry.WORK) if re.fullmatch(r"\d{2}", n)):
        p = plan(nn)
        for s in p.get("stages", []):
            for m in s.get("missions", []):
                got = found(m, held, nn)
                if got.get("session") == number:
                    hits.append((nn, p, m, got))
    if len(hits) != 1:
        return ""
    nn, _, m, got = hits[0]
    change(nn, lambda p: [x.update(got) for s in p.get("stages", []) for x in s.get("missions", [])
                          if x.get("id") == m["id"]])
    return f"{nn} {m['id']}"


def renamed(number: str, old: str, new: str) -> None:
    """Carry a rename into the mission it runs, in the plan that queued it.

    A session renaming itself under its own number stays on its mission.
    owners() matches by title, so each mission written as this number under
    its old title takes the new one.
    """
    def edit(p: dict) -> bool:
        ms = [m for s in p.get("stages", []) for m in s.get("missions", [])
              if m.get("session") == number and m.get("title") == old]
        for m in ms:
            m["title"] = new
        return bool(ms)

    for nn in sorted(n for n in registry.listing(registry.WORK) if re.fullmatch(r"\d{2}", n)):
        if os.path.isfile(os.path.join(registry.folder(nn), PLAN)):
            change(nn, edit)
