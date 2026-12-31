#!/usr/bin/env python3
"""plans.py — a team lead's plan, and the session each queued mission became."""

import fcntl
import json
import os
import re

import registry

# A team lead's plan is one file in its own folder. Queue stamps a mission `queued` before its launch;
# the session then claims a number, written into the mission as `session` and `title`.
PLAN = "stages.json"
# The protocol of a mission I think through myself: its lead writes and launches it, and never drives it.
THINKING = "protocol-a-thinking-mission"

def plan(nn: str) -> dict:
    """One team lead's plan, or an empty one."""
    try:
        return json.loads(registry.kept(os.path.join(registry.folder(nn), PLAN), registry.words) or "")
    except (OSError, ValueError):
        return {"stages": []}


def save(nn: str, p: dict) -> None:
    """Plan P, written whole and put in place at once, so a reader never meets it half written."""
    registry.write_whole(os.path.join(registry.folder(nn), PLAN), json.dumps(p, indent=1) + "\n")


def change(nn: str, edit):
    """edit(plan) on team lead NN's plan, read and saved under its folder's lock; returns what edit returns."""
    # The lock means two writers at once never lose either's change. An edit returning False is not saved.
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


def with_me(m: dict) -> bool:
    """Whether mission M is one I think through with its session myself."""
    return m.get("protocol") == THINKING


def found(m: dict, held: dict, nn: str) -> dict:
    """The session a queued mission of plan NN became: its number and title, or nothing."""
    # A team lead on a zero seat launches into its own ten, so two plans never take each other's session.
    # None, or two, finds nothing: a guess would colour the wrong card.
    if m.get("session") or not m.get("queued"):
        return {}
    words = (registry.kebab(m["name"]), registry.kebab(f"{m.get('id', '')} {m['name']}"))
    hits = [(n, r["title"]) for n, r in held.items()
            if r.get("title", "")[3:] in words and r.get("claimed", "") >= m["queued"]
            and (nn[1] != "0" or n[0] == nn[0])]
    return {"session": hits[0][0], "title": hits[0][1]} if len(hits) == 1 else {}


def owners(held: dict) -> dict:
    """Each live session a plan's mission became, by number: (the plan's session, the mission's id)."""
    # A number is handed out again once its session stops, so a mission is a session's only while it holds the title.
    out = {}
    for nn in held:
        for s in plan(nn).get("stages", []):
            for m in s.get("missions", []):
                m = {**m, **found(m, held, nn)}
                n = m.get("session")
                if n in held and n != nn and m.get("title") == held[n].get("title"):
                    out[n] = (nn, m["id"])
    return out


# How a team's one mission writer is named, as 1-team Step 7 launches it.
WRITER = "mission-writer"


def team(nn: str) -> str:
    """The lead whose plan session NN works for: itself, a mission's lead, or its writer's; "" for none."""
    if not nn or plan(nn).get("stages"):
        return nn
    held = registry.entries()
    if nn in (owned := owners(held)):
        return owned[nn][0]
    import ties  # its own imports reach this module's, so it is named at the first ask
    by = ties.launcher(nn, held)
    return by if by and (held.get(nn) or {}).get("title", "").endswith(WRITER) and plan(by).get("stages") else ""


def unfinished(lead: str, but=()) -> bool:
    """Whether a mission of team lead LEAD's plan has not launched, or runs in a session outside BUT."""
    held = registry.entries()
    for s in plan(lead).get("stages", []):
        for m in s.get("missions", []):
            m = {**m, **found(m, held, lead)}
            n = m.get("session")
            if not n or n not in but and n in held and held[n].get("title") == m.get("title"):
                return True
    return False


def letter(i: int) -> str:
    """Stage I's letter, from 0, in a plan written before pairs: A to Z, then AA."""
    return (letter(i // 26 - 1) if i > 25 else "") + chr(ord("A") + i % 26)


def written_before_pairs(p: dict) -> bool:
    """Whether plan P was written before pairs named missions; a plan with no mission is new."""
    return any("no" in m or not re.fullmatch(r"[A-Z]{2}", str(m.get("id", "")))
               for s in p.get("stages") or [] for m in s.get("missions") or [])


def stage(p: dict, i: int) -> str:
    """Stage I's name in plan P, from 0: 1, 2, 3, or A, B, C in a plan written before pairs."""
    return letter(i) if written_before_pairs(p) else str(i + 1)


def tag(m: dict) -> str:
    """A plan's mission as every page names it: mission AC, or mission 05 in a plan written before pairs."""
    # The word mission marks it, so it never reads as its session's number.
    no = m.get("no")
    return f"mission {no:02d}" if isinstance(no, int) and not isinstance(no, bool) else f"mission {m['id']}"


def named(nn: str, k: str) -> str:
    """Mission K of team lead NN's plan, as tag() names it. K itself when the plan holds no such mission."""
    m = mission(nn, k)
    return tag(m) if m else k


def called(number: str, nn: str, owned: dict) -> str:
    """Session NUMBER as plan NN's page names it: its mission, another team's as "team 30's B1", else its number."""
    lead, k = owned.get(number, ("", ""))
    return number if not k else named(lead, k) if lead == nn else f"team {lead}'s {named(lead, k)}"


def label(number: str, owned: dict | None = None) -> str:
    """A session's seat on 1100's session pages: its number, then its mission's id, as 23-A3."""
    # In a plan holding numbers the two stand apart, each with its mark: 31 · mission 43.
    owned = owners(registry.entries()) if owned is None else owned
    if number not in owned:
        return number
    lead, k = owned[number]
    return f"{number}-{k}" if named(lead, k) == k else f"{number} · {named(lead, k)}"


def claim(number: str) -> str:
    """Write a claim into the one queued mission it became; returns the plan's number and mission id, "10 A1"."""
    # None, or two, writes nothing.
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
    """Carry a rename into the mission it runs, in the plan that queued it."""
    # owners() matches by title, so each mission written as this number under its old title takes the new one.
    def edit(p: dict) -> bool:
        ms = [m for s in p.get("stages", []) for m in s.get("missions", [])
              if m.get("session") == number and m.get("title") == old]
        for m in ms:
            m["title"] = new
        return bool(ms)

    for nn in sorted(n for n in registry.listing(registry.WORK) if re.fullmatch(r"\d{2}", n)):
        if os.path.isfile(os.path.join(registry.folder(nn), PLAN)):
            change(nn, edit)
