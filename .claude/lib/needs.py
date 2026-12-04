#!/usr/bin/env python3
"""needs.py — a plan's needs: each mission's letter, what refuses it, and when it is ready.

Every plan runs by need. A mission carries `needs`, a list. Each entry
names one mission of the same plan, `on`, and exactly one of three keys
beside it: `file`, the path both rewrite; `result`, what of that mission's
work this one uses; or `word`, an order of mine naming no need, held until
I lift it in chat and the lead runs lift().

    {"id": "C1", "needs": [{"on": "B1", "result": "the needs engine"},
                           {"on": "C2", "word": "after the look"}]}

A letter is a count of waits, never a choice: a mission naming none is A,
any other one letter past the latest it names. A letter whose missions all
stopped takes no new mission, so one joining mid-drive takes the first
letter not stopped at or past it. A stage never holds more than nine
missions, CAP, stopped ones counted: a mission its letter has no room for
takes the next letter with room, in the plan's order. A launched mission,
queued, with its session, or launching again, keeps the letter it holds,
and is never refused or moved.

A plan holding numbers reads another way. Each of its missions keeps a
number of its own for life, `no`, 1 upward and never handed out twice:
lib/plans.py's tag() names it by it, mission 05. Its id never changes, so
no file is renamed and no need rewritten when it moves: on 2 December a
move renamed 90 missions, because seven sat one stage late by the cap.
Its letter is its count of waits alone, from the plan's start: no cap,
and a stopped stage still takes the mission whose waits give it, so a
letter moves only when a wait changes. A 27th stage reads AA. Its names
read whole: five words at most, never ending on a joining word, and no
two naming their sessions alike. A plan holding no number keeps every
rule above, cap and ids.

Checks that wait alike fold by threes, folds(): missions with check in
their name, naming the same missions and waited on by the same ones, run
as one session, three at most. A builder never folds, nor does work whose
needs differ: the later would hold the earlier. Two small missions in line
merge the same way, lines(): the second waits on the first alone, nothing
else waits on the first, and both run on medium effort.

A plan holding seams, its top key `seams`, reads a `file` need another
way: it carries `both`, the function both missions rewrite, and one
naming a file alone is refused. Two missions writing their own lines of
one file wait on nothing: a seam holds their split, `file`, `missions`
and `split`. A mission's `migration` is its number alone. A plan with no
`seams` key keeps the rules it was written under.

A plan is judged by its longest chain, in minutes, chain(): the missions
left that run one after another, each counted by its effort, MINUTES.

So a letter groups missions, and never orders them. A mission is ready
once it has no session, each mission it names stopped and was checked by
its lead, it holds no word, and every pause point of an earlier stage was
passed: a pause after a stage holds every later letter.

A mission whose session is gone, unchecked, launches again on its lead's
word: again(). Its session leaves it, and it carries `again`, the seat
it held and the account its lead names. It is then a mission with no
session, so its row comes back, it waits on its needs as before, and a
mission needing it waits until it stops again, checked.

Session 20's design/shape.md is the design, and each refusal's words are
its own. Every plan is read as a dict. Nothing here touches the disk but
through plans.change().

Imported, never run.
"""

import re

import plans

KEYS = ("file", "result", "word")
PLACE = "python3 .claude/tools/needs.py place {nn} {k}"
# A stage never holds more missions than a team has seats, 11 to 19.
CAP = 9
# A name's most words, and the words it never ends on, in a plan holding numbers.
WORDS = 5
JOINING = ("a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with")
# Checks folded into one session, at most.
FOLD = 3
# A mission's forecast, in minutes, by its effort: team 40's averages, 3 December.
MINUTES = {"high": 25, "medium": 15}


def of(m: dict) -> list:
    """Mission m's entries, as a list. No key, or an empty list, is none."""
    got = m.get("needs") or []
    return [e for e in got if isinstance(e, dict)] if isinstance(got, list) else []


def _stages(p: dict) -> list:
    return [s.get("missions") or [] for s in p.get("stages") or []]


def _where(p: dict) -> dict:
    """Each mission's id: (its stage's place, the mission)."""
    return {m.get("id"): (i, m) for i, ms in enumerate(_stages(p)) for m in ms}


def _launched(m: dict) -> bool:
    return bool(m.get("session") or m.get("queued") or m.get("again"))


def letter(i: int) -> str:
    """Stage I's letter, from 0: A to Z, then AA."""
    return (letter(i // 26 - 1) if i > 25 else "") + chr(ord("A") + i % 26)


_letter = letter


def numbered(p: dict) -> bool:
    """Whether plan P holds numbers: one mission of it carries `no`."""
    return any("no" in m for ms in _stages(p) for m in ms)


def _on(m: dict, where: dict) -> list:
    """The missions m names that the plan holds, itself aside, in order, once each."""
    out = []
    for e in of(m):
        on = e.get("on")
        if on in where and on != m.get("id") and on not in out:
            out.append(on)
    return out


def _places(p: dict, stopped) -> dict:
    """Each mission's letter as a stage's place, or None inside or behind a
    loop. Launched missions hold their places first, then the rest take
    theirs in the plan's order, each stage filling to CAP. A plan holding
    numbers has no cap, and skips no stopped stage."""
    where, stages, stopped = _where(p), _stages(p), set(stopped)
    capped = not numbered(p)
    done = [capped and bool(ms) and all(m.get("id") in stopped for m in ms) for ms in stages]
    got: dict = {}
    count: dict = {}
    for k, (i, m) in where.items():
        if _launched(m):
            got[k] = i
            count[i] = count.get(i, 0) + 1

    def go(k, path):
        if k in got:
            return got[k]
        if k in path:
            return None
        m = where[k][1]
        if any(e.get("on") == k for e in of(m)):
            got[k] = None
            return None
        at = 0
        for on in _on(m, where):
            j = go(on, path | {k})
            if j is None:
                got[k] = None
                return None
            at = max(at, j + 1)
        while (at < len(done) and done[at]) or (capped and count.get(at, 0) >= CAP):
            at += 1
        got[k] = at
        count[at] = count.get(at, 0) + 1
        return at

    for k in where:
        go(k, frozenset())
    return got


def letters(p: dict, stopped=frozenset()) -> dict:
    """Each mission's letter worked out, by id. `stopped` is the set of ids
    stopped, for a mission joining mid-drive. None inside or behind a loop."""
    return {k: None if i is None else _letter(i) for k, i in _places(p, stopped).items()}


def _loops(p: dict) -> list:
    """Each loop of needs, as the ids walked from its first in the plan's
    order back to it, and every mission it holds."""
    where = _where(p)
    order = list(where)
    edges = {k: _on(where[k][1], where) for k in order}
    index, low, stack, on_stack, out, n = {}, {}, [], set(), [], [0]

    def strong(v):
        index[v] = low[v] = n[0]
        n[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in edges[v]:
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            part = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                part.append(w)
                if w == v:
                    break
            if len(part) > 1:
                out.append(sorted(part, key=order.index))

    for v in order:
        if v not in index:
            strong(v)
    walks = []
    for part in sorted(out, key=lambda q: order.index(q[0])):
        inside, start = set(part), part[0]
        walk, seen = [start], {start}
        while True:
            nxt = next((w for w in edges[walk[-1]] if w in inside and (w == start or w not in seen)), None)
            if nxt is None or nxt == start:
                walk.append(start)
                break
            walk.append(nxt)
            seen.add(nxt)
        walks.append((walk, part))
    return walks


def _listed(ids: list) -> str:
    return " and ".join(ids) if len(ids) < 3 else ", ".join(ids[:-1]) + f" and {ids[-1]}"


def _named(p: dict) -> list:
    """What refuses a plan holding numbers, in its order: a number held
    twice or missing, then each name not launched that reads cut, runs
    long, or names its session as another's does."""
    out, held, titles = [], {}, {}
    ms = [m for stage in _stages(p) for m in stage]
    # A number a fold took stays its fold's: it is never handed out again.
    for m in ms:
        held.update({no: m.get("id") for no in _folded(m)})
    free = max([m["no"] for m in ms if isinstance(m.get("no"), int)] + list(held), default=0) + 1
    for m in ms:
        no = m.get("no")
        if not isinstance(no, int) or isinstance(no, bool) or no < 1:
            out.append(f"{m.get('id')} holds no number. Each mission of a plan holding numbers keeps one, "
                       f"for life: the next free is {free:02d}.")
        elif no in held:
            out.append(f"{m.get('id')} and {held[no]} both hold mission {no:02d}. A number names one mission, for life.")
        else:
            held[no] = m.get("id")
    for m in ms:
        name = str(m.get("name", ""))
        words, title = name.split(), plans.registry.kebab(name)
        if not _launched(m):
            if len(words) > WORDS:
                out.append(f"{plans.tag(m)}'s name, “{name}”, runs past five words.")
            elif words and words[-1].lower() in JOINING:
                out.append(f"{plans.tag(m)}'s name, “{name}”, ends on “{words[-1]}”. A name reads whole.")
            if title in titles:
                out.append(f"{plans.tag(m)} and {titles[title]} would both name their session {title}. "
                           f"Their names differ within their first three words.")
        titles.setdefault(title, plans.tag(m))
    return out


def _folded(m: dict) -> list:
    """The numbers of the missions mission m folded into itself, `folded`: [] when it folded none."""
    got = m.get("folded")
    return [no for no in got if isinstance(no, int) and not isinstance(no, bool)] if isinstance(got, list) else []


def _check(m: dict) -> bool:
    """Whether mission m is a check, by its name."""
    return "check" in str(m.get("name", "")).lower().split()


def minutes(m: dict) -> int:
    """Mission m's forecast, by its effort. An effort MINUTES does not hold counts as medium."""
    return MINUTES.get(m.get("effort"), MINUTES["medium"])


def chain(p: dict, stopped=frozenset()) -> tuple:
    """Plan P's longest chain among the missions not stopped: its minutes,
    then its ids, first to last. (0, []) for a plan holding a loop."""
    where = _where(p)
    if _loops(p):
        return 0, []
    best: dict = {}

    def go(k):
        if k not in best:
            ons = [on for on in _on(where[k][1], where) if on not in stopped]
            was = max((go(on) for on in ons), key=lambda b: b[0], default=(0, []))
            best[k] = (was[0] + minutes(where[k][1]), was[1] + [k])
        return best[k]

    return max((go(k) for k in where if k not in stopped), key=lambda b: b[0], default=(0, []))


def lines(p: dict) -> list:
    """Each pair of plan P that merges in line, first then second: the
    second waits on the first alone, nothing else waits on the first, and
    both run on medium effort. A mission launched, one holding a fold, a
    builder with its own check, or one already in a pair, is in none."""
    where = _where(p)
    waited = {k: [] for k in where}
    for k, (_, m) in where.items():
        for on in _on(m, where):
            waited[on].append(k)
    out, used = [], set()
    for k, (_, m) in where.items():
        ons = _on(m, where)
        if len(ons) != 1 or any("word" in e for e in of(m)):
            continue
        a = ons[0]
        first = where[a][1]
        if waited[a] != [k] or a in used or k in used:
            continue
        if any(_launched(x) or _folded(x) or x.get("effort") != "medium" for x in (first, m)):
            continue
        if _check(m) and not _check(first):
            continue
        out.append([a, k])
        used.update((a, k))
    return out


def _seamed(p: dict, where: dict) -> list:
    """What refuses plan P's seams and migration numbers, in its order."""
    out = []
    for n, s in enumerate(p.get("seams") or [], 1):
        s = s if isinstance(s, dict) else {}
        ids = s.get("missions") if isinstance(s.get("missions"), list) else []
        if not str(s.get("file") or "").strip() or not str(s.get("split") or "").strip():
            out.append(f"Seam {n} names no file, or no split. A seam says the file, and whose lines are whose.")
        if len(ids) < 2:
            out.append(f"Seam {n} names fewer than two missions.")
        out += [f"Seam {n} names {k}, and the plan holds no {k}." for k in ids if k not in where]
    held: dict = {}
    for k, (_, m) in where.items():
        if "migration" in m:
            if m["migration"] in held:
                out.append(f"{k} and {held[m['migration']]} both hold migration {m['migration']}. "
                           f"A migration number names one mission.")
            held.setdefault(m["migration"], k)
    return out


def folds(p: dict) -> list:
    """Each fold of plan P, as its missions' ids, in the plan's order:
    checks naming the same missions and waited on by the same ones, FOLD
    to a session. A mission launched, one already holding a fold, or one
    left alone, is in none: a fold never grows past FOLD unseen."""
    where = _where(p)
    waited = {k: [] for k in where}
    for k, (_, m) in where.items():
        for on in _on(m, where):
            waited[on].append(k)
    alike: dict = {}
    for k, (_, m) in where.items():
        if _check(m) and not _launched(m) and not _folded(m):
            alike.setdefault((frozenset(_on(m, where)), frozenset(waited[k])), []).append(k)
    out = [ks[at:at + FOLD] for ks in alike.values() for at in range(0, len(ks), FOLD)]
    return sorted((ks for ks in out if len(ks) > 1), key=lambda ks: list(where).index(ks[0]))


def faults(p: dict, nn: str, stopped=frozenset()) -> list:
    """Every refusal of plan P, team lead NN's, in the plan's order, in
    shape.md's own words. Empty when the plan is sound. Only a mission not
    yet launched is refused: a launched one is past."""
    out = []
    if "kind" in p:
        out.append(f"Session {nn}'s plan names a kind, {p['kind']}. Every plan runs by need. Remove the key.")
    if numbered(p):
        out += _named(p)
    where, places = _where(p), _places(p, stopped)
    out += _seamed(p, where)
    loops = {walk[0]: (walk, part) for walk, part in _loops(p)
             if any(not _launched(where[k][1]) for k in part)}
    for k, (i, m) in where.items():
        if _launched(m):
            continue
        aside = False
        for e in of(m):
            on = e.get("on")
            if on == k:
                out.append(f"{k} needs itself.")
                aside = True
            elif on not in where:
                out.append(f"{k} needs {on}, and the plan holds no {on}.")
                aside = True
            named = [key for key in KEYS if key in e]
            if not named:
                out.append(f"{k}'s need on {on} names no file, result or word.")
            elif len(named) > 1:
                out.append(f"{k}'s need on {on} names more than one of file, result and word.")
            elif "seams" in p and "file" in e and not str(e.get("both") or "").strip():
                out.append(f"{k}'s need on {on} names a file alone. Say the function both rewrite, as `both`, "
                           f"or name the result {k} uses. Each writing its own lines waits on nothing: a seam.")
        if k in loops:
            walk, part = loops[k]
            out.append(f"{_listed(part)} need each other: {' → '.join(walk)}. "
                       f"{'Neither' if len(part) == 2 else 'None'} could ever start.")
        at = places.get(k)
        if aside or at is None or at == i:
            continue
        ons = _on(m, where)
        if not ons and at > i:
            out.append(f"{k} sits in stage {_letter(i)} and names no need, and its first stage with room is "
                       f"{_letter(at)}. Place it: {PLACE.format(nn=nn, k=k)}")
            continue
        if not ons:
            out.append(f"{k} sits in stage {_letter(i)} and names no need. Name the mission it waits on, with the "
                       f"result used or the function both rewrite. Or move it up: {PLACE.format(nn=nn, k=k)}")
            continue
        last = max(ons, key=lambda on: places[on])
        if at < i:
            out.append(f"{k} sits in stage {_letter(i)}, and its needs end in stage {_letter(places[last])}. "
                       f"It belongs in stage {_letter(at)}. Move it up: {PLACE.format(nn=nn, k=k)}")
        else:
            out.append(f"{k} sits in stage {_letter(i)} and needs {last}, of stage {_letter(places[last])}. "
                       f"It belongs in stage {_letter(at)}. Place it: {PLACE.format(nn=nn, k=k)}")
    return out


def holds(p: dict) -> list:
    """Each `word` entry, with its mission. Each holds until lifted."""
    return [{"id": k, "on": e.get("on"), "word": e["word"]}
            for k, (_, m) in _where(p).items() for e in of(m) if "word" in e]


def waits(p: dict, k: str, stopped, checked, passed) -> list:
    """Why mission k is not ready, one line per cause. Empty when it is.
    `stopped` and `checked` are sets of ids, `passed` the drive's pause
    points passed."""
    where = _where(p)
    if k not in where:
        return [f"the plan holds no {k}"]
    i, m = where[k]
    if m.get("session"):
        return [f"it already has session {m['session']}"]
    out, seen = [], set()
    for on in [e.get("on") for e in of(m)]:
        if on in seen:
            continue
        seen.add(on)
        if on == k:
            out.append(f"{k} needs itself")
        elif on not in where:
            out.append(f"{on} is not in the plan")
        elif on not in stopped:
            out.append(f"{on} still runs" if where[on][1].get("session") else f"{on} has not started")
        elif on not in checked:
            out.append(f"{on} stopped, unchecked")
    for e in of(m):
        if "word" in e:
            out.append(f"held by your word alone, behind {e.get('on')}")
    for j, s in enumerate((p.get("stages") or [])[:i]):
        if s.get("pause") and _letter(j) not in passed:
            out.append(f"stage {_letter(j)}'s pause point is not passed")
    return out


def ready(p: dict, stopped, checked, passed) -> list:
    """The ids ready now, in the plan's order."""
    return [k for k in _where(p) if not waits(p, k, stopped, checked, passed)]


def _entry(m: dict, on: str) -> dict:
    return next((e for e in of(m) if e.get("on") == on and "word" in e), {})


def _moved(p: dict, k: str, stopped) -> dict:
    """Mission k moved to its letter in plan P, in place: its new id, the
    missions left behind closing the gap, every entry and file following.
    Returns each id changed, old to new. In a plan holding numbers, k
    moves alone and keeps its id: it returns k to k."""
    where = _where(p)
    if k not in where:
        raise ValueError(f"The plan holds no {k}.")
    i, m = where[k]
    if _launched(m):
        raise ValueError(f"{k} is already queued or launched, and never moves.")
    at = _places(p, stopped)[k]
    if at is None:
        raise ValueError(f"{k} sits inside a loop of needs, or behind one, so it has no letter. Break the loop first.")
    if at == i:
        return {}
    stages = p["stages"]
    old = stages[i]["missions"]
    old.remove(m)
    while len(stages) <= at:
        stages.append({"name": f"Stage {_letter(len(stages))}", "missions": []})
    target = stages[at]["missions"]
    if numbered(p):
        # Its id is for life: it moves, and nothing is renamed. A stage left
        # empty between two others stays, so no letter shifts; the last ones go.
        target.append(m)
        while stages and not stages[-1].get("missions"):
            stages.pop()
        return {k: k}
    here = re.compile(rf"^{_letter(at)}(\d+)$")
    used = {int(g.group(1)) for x in target if (g := here.match(str(x.get("id", ""))))}
    # A capped stage numbers 1 to 9, each number a seat: it takes the lowest free.
    new = min(set(range(1, len(used) + 2)) - used)
    names = {k: f"{_letter(at)}{new}"}
    target.append(m)
    gap = re.fullmatch(rf"{_letter(i)}(\d+)", k)
    if gap:
        free, mine = int(gap.group(1)), re.compile(rf"^{_letter(i)}(\d+)$")
        for x in sorted((x for x in old if mine.match(str(x.get("id", ""))) and
                         int(mine.match(x["id"]).group(1)) > free), key=lambda x: int(x["id"][1:])):
            if _launched(x):
                break
            names[x["id"]] = f"{_letter(i)}{free}"
            free = int(x["id"][1:])
    for s in stages:
        for x in s.get("missions") or []:
            was = x.get("id")
            if was in names:
                x["id"] = names[was]
                if isinstance(x.get("file"), str):
                    head, _, base = x["file"].rpartition("/")
                    if base.startswith(f"{was}-"):
                        x["file"] = (f"{head}/" if head else "") + names[was] + base[len(was):]
            for e in of(x):
                if e.get("on") in names:
                    e["on"] = names[e["on"]]
    for seam in p.get("seams") or []:
        if isinstance(seam, dict) and isinstance(seam.get("missions"), list):
            seam["missions"] = [names.get(x, x) for x in seam["missions"]]
    while stages and not stages[-1].get("missions"):
        stages.pop()
    return names


def place(nn: str, k: str, stopped=frozenset()) -> dict:
    """Mission k of team lead NN's plan, moved to its letter and renumbered.
    `stopped`, the ids stopped, places a mission joining mid-drive. Returns
    each id it changed, old to new: empty when k already sits at its
    letter. Raises ValueError, writing nothing, for a mission launched or
    with no letter."""
    got: dict = {}

    def edit(p: dict):
        got.update(_moved(p, k, stopped))
        return bool(got) and got

    plans.change(nn, edit)
    return got


def restage(nn: str, stopped=frozenset()) -> list:
    """Every mission of team lead NN's plan not launched, moved to its
    letter, ids kept. Returns the ids moved. Raises ValueError, writing
    nothing, for a plan holding no number: a move there renames."""
    got: list = []

    def edit(p: dict):
        if not numbered(p):
            raise ValueError(f"Session {nn}'s plan holds no number, so a move renames its missions. "
                             f"Name the one to place: {PLACE.format(nn=nn, k='<id>')}")
        for k, at in _places(p, stopped).items():
            if at is not None and not _launched(_where(p)[k][1]) and _where(p)[k][0] != at:
                _moved(p, k, stopped)
                got.append(k)
        return bool(got)

    plans.change(nn, edit)
    return got


def lift(nn: str, k: str, on: str, stopped=frozenset()) -> dict:
    """Mission k's word behind `on` deleted, then k placed, as place().
    Returns each id changed, old to new. Raises ValueError, writing
    nothing, when k holds no such word."""
    got: dict = {}

    def edit(p: dict):
        m = _where(p).get(k, (0, {}))[1]
        e = _entry(m, on)
        if not e:
            raise ValueError(f"{k} holds no word behind {on}.")
        m["needs"] = [x for x in m["needs"] if x is not e]
        if not m["needs"]:
            del m["needs"]
        if not _launched(m):
            got.update(_moved(p, k, stopped))
        return True

    plans.change(nn, edit)
    return got


def again(nn: str, k: str, account: str, stopped, checked) -> str:
    """Mission k of team lead NN's plan, made ready to launch again on
    ACCOUNT: its session's number kept as `again`'s seat, its session,
    title and queue stamp taken off. `stopped` and `checked` are sets of
    ids. Returns the seat it held. Raises ValueError, writing nothing, for
    a mission never launched, checked, or whose session still holds its
    seat."""
    got: list = []

    def edit(p: dict):
        if k not in _where(p):
            raise ValueError(f"The plan holds no {k}.")
        m = _where(p)[k][1]
        n = m.get("session")
        if not n:
            raise ValueError(f"{k} has no session to replace. Queue it as any mission.")
        if k in checked:
            raise ValueError(f"{k} stopped and was checked. It never launches again.")
        if k not in stopped:
            raise ValueError(f"{k}'s session {n} still holds its seat. Keep its work, "
                             f"python3 .claude/tools/drive.py keep {nn} {k}, then end it, /reaper {n}.")
        m["again"] = {"n": n, "account": account}
        for key in ("session", "title", "queued"):
            m.pop(key, None)
        got.append(n)
        return True

    plans.change(nn, edit)
    return got[0]
