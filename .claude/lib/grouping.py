"""grouping.py — which sessions stand together in one group, for my rail and my Groups page alike."""
# Four things put sessions in one group: a team, an advisor and the team whose lead it lists, a session with the
# launcher that drives it or still waits for its finish, and a prototype's holder with its drawers. My move beats the
# last three, and a group changes no session's work.

import collections
import contextlib
import copy
import itertools
import json
import os
import time
import uuid

import advising
import ais
import drive
import follow
import plans
import prototypes
import registry
import successor
import ties
import transcripts

# My moves of one session, in its own folder, so no session holds a group and a handover keeps its place:
#   {"group": "<the id each session I put together shares, or "">", "out": {"03": <whom I took it from, by identity>}}
FILE = "grouped.json"

# One group as it is drawn: its head, the rest of its own sessions, the advisors drawn atop its team, every further
# team's head, every session in it, and why it stands, read at each draw so nobody keeps it up.
Band = collections.namedtuple("Band", "head members advisors teams everyone why")


def path(nn: str) -> str:
    return os.path.join(registry.folder(nn), FILE)


def kept(nn: str) -> dict:
    """My moves of session NN."""
    return copy.deepcopy(registry.kept(path(nn), registry.loaded) or {})


def mine(held: dict) -> dict:
    """Each group my moves made that still holds two sessions, by its id."""
    out = {}
    for n in sorted(held):
        if g := kept(n).get("group"):
            out.setdefault(g, []).append(n)
    return {g: ns for g, ns in out.items() if len(ns) > 1}


def launched(by: str, held: dict) -> list:
    """Each running session BY launched, and still waits for or drives."""
    return sorted(n for n, r in {**successor.taken(by), **follow.launches(by), **follow.following(by, held)}.items()
                  if n != by and follow.same(r, held.get(n), n) and ties.launcher(n, held) == by)


def signers(holder: str, held: dict) -> list:
    """Each session the newest round of session HOLDER's prototype names as its drawer."""
    subject = prototypes.subject_of(holder)
    if not subject:
        return []
    drawn, at = [], ""
    if rounds := prototypes.generations(os.path.join(prototypes.APP, subject)):
        newest = rounds[-1][1]
        drawn = [(str(v.get("session") or ""), v.get("by")) for v in (registry.loaded(newest) or {}).get("variations") or []]
        with contextlib.suppress(OSError):
            at = time.strftime(transcripts.STAMP, time.localtime(os.path.getmtime(newest)))
    # A round names its drawers by number alone: one claimed since, or of another AI, only reuses the number.
    signed = lambda n: (n, ais.COMPANIES[ais.company(held[n])]) in drawn and held[n].get("claimed", "") <= at
    return [n for n in sorted(held) if n != holder and signed(n)]


def drawers(holder: str, held: dict) -> list:
    """Each session drawing the prototype session HOLDER holds, whatever its AI."""
    # One the holder launched to draw, or of another AI, is drawing already, before its round names it.
    sent = [n for n in held if n != holder and (ais.company(held[n]) != "claude" or ties.draws(n, held))
            and ties.launcher(n, held) == holder]
    return sorted({*sent, *signers(holder, held)})


def drawing(held: dict) -> dict:
    """The session each drawer draws for, by the drawer's number. It says no drive."""
    out = {}
    for n in held:
        # A tie that does not say was made before ties said it: another AI's launch is then read as a drawer's.
        said = ties.draws(n, held)
        if (ais.company(held[n]) != "claude" if said is None else said) and (by := ties.launcher(n, held)) and by != n:
            out[n] = by
    # Its launcher wins: a drawer holds the subject too once it checks its round, and another may have drawn in it.
    for by in sorted(held):
        for n in signers(by, held):
            if out.get(by) != n:
                out.setdefault(n, by)
    return out


def advised(held: dict) -> list:
    """Each team's lead with the advisor listing it, as (lead, advisor)."""
    return [(t, a) for a, listed in advising.lists(held) for t, r in listed.items()
            if t != a and t in held and follow.same(r, held[t], t) and plans.plan(t).get("stages")]


def clusters(teams: list, held: dict) -> list:
    """Every group as (the heads of the TEAMS in it, why it stands), a session alone its own head."""
    # workstation.teams_of() gives TEAMS.
    head = {n: h for h, members in teams for n in (h, *members)}
    whole = {h: (h, *members) for h, members in teams}
    made, over = mine(held), {h: h for h in whole}
    of = {n: g for g, ns in made.items() for n in ns}
    outs = {n: {m for m, r in (kept(n).get("out") or {}).items() if follow.same(r, held.get(m), m)} for n in held}

    def top(h: str) -> str:
        while over[h] != h:
            h = over[h]
        return h

    def apart(a: str, b: str) -> bool:
        """Whether I took one of these two out from beside the other."""
        return any(y in outs[x] or x in outs[y] for x, y in itertools.product(whole[a], whole[b]))

    def join(a: str, b: str) -> None:
        low, high = sorted((top(a), top(b)), key=int)
        over[high] = low

    # Each reason with a session of the group it holds.
    why, advises, sent = [], {}, {}
    for ns in made.values():
        for n in ns[1:]:
            join(head[ns[0]], head[n])
        if len({head[n] for n in ns}) > 1:
            why.append((ns[0], "Grouped by you"))
    by_itself = [(t, a, advises) for t, a in advised(held)]
    for by in sorted(held):
        by_itself += [(n, by, sent) for n in launched(by, held)]
        by_itself += [(n, by, f"Draws the {prototypes.subject_of(by)} prototype" if prototypes.subject_of(by) else f"Draws for {by}") for n in drawers(by, held)]
    for n, by, said in by_itself:
        a, b = head[n], head[by]
        # A session I put in a group stays in that one.
        elsewhere = n in of and not any(of.get(m) == of[n] for m in whole[b])
        if a != b and not elsewhere and not apart(a, b):
            join(a, b)
            if isinstance(said, str):
                why.append((by, said))
            else:
                said.setdefault(by, []).append(n)
    why += [(by, f"{by} launched {' and '.join(', '.join(ns).rsplit(', ', 1))}") for by, ns in sent.items()]
    why += [(a, f"Advises team{'s' if len(ts) > 1 else ''} {' and '.join(sorted(ts))}") for a, ts in sorted(advises.items())]
    out = {}
    for h in whole:
        out.setdefault(top(h), []).append(h)
    return [(heads, " · ".join(dict.fromkeys(said for n, said in why if top(head[n]) == t))) for t, heads in out.items()]


def roles(held: dict) -> dict:
    """What each session is to the others, by number, the weightier first: "advisor", then "driver"."""
    drives = set(successor.driven_all(held).values())
    return {n: [role for role, on in (("advisor", advising.seated(str(r.get("title", "")))),
                                      ("driver", n in drives or bool(drive.record(n).get("thinker")))) if on]
            for n, r in held.items()}


def bands(teams: list, held: dict) -> list:
    """Every group as it is drawn, in number order, each at the number of the session drawn at its top."""
    members, are = dict(teams), roles(held)
    place = lambda n: (0 if "advisor" in are[n] else 1 if "driver" in are[n] else 2, int(n))
    out = []
    for heads, why in clusters(teams, held):
        led = sorted((h for h in heads if members[h] or plans.plan(h).get("stages")), key=int)
        alone = sorted((h for h in heads if h not in led), key=place)
        advisors = [n for n in alone if advising.first(n, held)]
        everyone = sorted((n for h in heads for n in (h, *members[h])), key=int)
        if len(led) == 1:
            out.append(Band(led[0], sorted([*members[led[0]], *(n for n in alone if n not in advisors)], key=place),
                            advisors, [], everyone, why))
        elif alone:
            out.append(Band(alone[0], alone[1:], [], led, everyone, why))
        else:
            out.append(Band(led[0], list(members[led[0]]), [], led[1:], everyone, why))
    return sorted(out, key=lambda b: int((b.advisors or [b.head])[0]))


def move(who: list, to: str, teams: list, held: dict) -> None:
    """Sessions WHO leave their group, then join session TO's, or none when it is ""."""
    now = [b.everyone for b in bands(teams, held)]
    beside = lambda n: next(ns for ns in now if n in ns)
    target = [n for n in beside(to) if n not in who] if to else []
    left = {n: [m for m in beside(n) if m not in who and m not in target] for n in who}
    group = uuid.uuid4().hex if to else ""

    def keep(n: str, group: str, out: dict) -> None:
        registry.write_whole(path(n), json.dumps({"group": group, "out": out}, indent=1) + "\n")
    for n in who:
        out = {m: r for m, r in (kept(n).get("out") or {}).items() if m in held and m not in target}
        keep(n, group, {**out, **{m: follow.identity(m) for m in left[n]}})
    for n in target:
        keep(n, group, {m: r for m, r in (kept(n).get("out") or {}).items() if m not in who})
