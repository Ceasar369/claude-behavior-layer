#!/usr/bin/env python3
"""advising.py — who my advisor is, by its name, and the running advisors' lists."""
# An advisor's seat name ends -advisor, or -behaviour-lead, my behaviour lead advising me too;
# a second advisor's ends -second-advisor and never holds a list.
# An advisor's list, LIST in its folder, names the sessions it advises on; tools read who holds whom here,
# so they never disagree.

import os

import follow
import registry

LIST = "advising.json"


def seated(name: str) -> bool:
    """Whether a session, by its whole name, as 01-advisor or 20-behaviour-lead, is an advisor."""
    return name.endswith("-advisor") or lead(name)


def lead(name: str) -> bool:
    """Whether a session, by its whole name, as 20-behaviour-lead, is my behaviour lead."""
    return name.endswith("-behaviour-lead")


def second(name: str) -> bool:
    """Whether a session, by its whole name, as 14-s8-second-advisor, is a second advisor."""
    return name.endswith("-second-advisor")


def lists(held: dict) -> list:
    """Each running advisor holding a list, as (its number, its records by number), lowest first."""
    live = registry.claude_records()
    out = []
    for a, rec in sorted(held.items()):
        title, path = str(rec.get("title", "")), os.path.join(registry.folder(a), LIST)
        if seated(title) and not second(title) and live.get(rec.get("session_id")) is not None \
                and os.path.isfile(path):
            out.append((a, follow.records(path)))
    return out


def first(nn: str, held: dict) -> bool:
    """Whether seat NN is an advisor, and no second one."""
    title = str((held.get(nn) or {}).get("title", ""))
    return seated(title) and not second(title)


def keeps_list(nn: str, held: dict) -> bool:
    """Whether seat NN is an advisor holding a list. A second advisor never is."""
    return first(nn, held) and os.path.isfile(os.path.join(registry.folder(nn), LIST))


def give(a: str, numbers: list, held: dict) -> None:
    """Sessions NUMBERS go on advisor A's list, and leave every other: a session hears from one advisor alone."""
    for other in held:
        path = os.path.join(registry.folder(other), LIST)
        if other != a and set(numbers) & set(follow.records(path)):
            follow.update(other, path, lambda d: [d.pop(n, None) for n in numbers])
    # Whole again: an entry a drive added would leave as that drive ends.
    follow.update(a, os.path.join(registry.folder(a), LIST),
                  lambda d: d.update({n: follow.identity(n) for n in numbers if n != a}))


def adopt(launcher: str, nn: str) -> bool:
    """Session NN, just launched, joins the list LAUNCHER sits in; whether it joined."""
    # The list is LAUNCHER's own when it is an advisor (made when it holds none), else the lowest advisor's listing it.
    # Kept by identity: an entry an older session left on NN's number is replaced.
    held = registry.entries()
    advisor = launcher if first(launcher, held) else next(
        (a for a in sorted(held) if a != launcher and keeps_list(a, held)
         and follow.same(follow.records(os.path.join(registry.folder(a), LIST)).get(launcher, {}),
                         held.get(launcher), launcher)), "")
    if not advisor or nn == advisor:
        return False
    def join(d: dict) -> None:
        if not follow.same(d.get(nn, {}), held.get(nn), nn):
            d[nn] = follow.identity(nn)
    follow.update(advisor, os.path.join(registry.folder(advisor), LIST), join)
    return True
