#!/usr/bin/env python3
"""needs.py — a plan's needs: each mission's stage, what refuses it, and when it is ready."""

import os
import re

import missions
import plans

# Where each mission protocol sits, and the one a stage's tester takes. A plan naming none runs the old way.
PROTOCOLS = "knowledge/0010-playbook/0011-teams/teams-protocols/mission-protocols"
TESTER = "protocol-a-final-check"
# The protocols a mission builds by: each takes one whole area, so its plan marks it `checklist`.
BUILDS = ("protocol-a-server-mission", "protocol-a-screens-mission", "protocol-a-docs-mission",
          "protocol-an-almanac-redraw")
KEYS = ("file", "result", "word", "ruling")
PLACE = "python3 .claude/tools/needs.py place {nn} {k}"
# A team's seats, 11 to 19: a stage holding fewer missions is narrow. One written before pairs never holds more.
CAP = 9
# A mission's id in a plan written since pairs: AA, AB, … ZZ.
PAIR = re.compile(r"[A-Z]{2}")
# A name's most words, and the words it never ends on, in a plan holding numbers.
WORDS = 5
JOINING = ("a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with")
# Checks folded into one session, at most.
FOLD = 3
# A mission's forecast, in minutes, by its effort.
MINUTES = {"high": 25, "medium": 15}
# The files a mission that only reads, searches or tests writes, at most: past it, its session fills before its work ends.
FILES = 40
# A name in backticks, as `both` names its function.
TICKED = re.compile(r"`([^`\s]+)`")
# A `result` that is a path alone: one token holding a slash or an extension.
PATH = re.compile(r"[`'\"]?[\w./-]*(/[\w.-]+|\.[a-z]{1,5})[`'\"]?")
SEAM = "Way through: one mission when both build, a seam when neither does, or no need."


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


# lib/plans.py names a plan's stages; read here as its own.
letter, stage, written_before_pairs = plans.letter, plans.stage, plans.written_before_pairs


def _taken(p: dict) -> set:
    """Every pair plan P handed out: its missions' ids, and each one a fold took."""
    ms = [m for stage in _stages(p) for m in stage]
    return {str(k) for m in ms for k in [m.get("id")] + _folded(m)}


def _last(p: dict) -> dict:
    """Each first letter plan P handed out: the last second letter under it."""
    out: dict = {}
    for k in _taken(p):
        if PAIR.fullmatch(k):
            out[k[0]] = max(out.get(k[0], ""), k[1])
    return out


# A team has nine seats; a letter past I shows a mission was never planned.
PLANNED = "I"


def _out(last: dict, i: int, upto: str = "Z") -> bool:
    """Whether stage I, from 0, has no name left up to UPTO, by _last(), or sits past Z."""
    return i > 25 or last.get(chr(65 + i), "@") >= upto


def _upto(k: str) -> str:
    """The last letter mission k's stage could hand it: I for a planned name, Z for an added one."""
    return PLANNED if str(k)[1:2] <= PLANNED else "Z"


def whole(m: dict) -> bool:
    """Whether mission m builds one whole area by a checklist, so nothing cuts it."""
    return m.get("checklist") is True


def tests(m: dict) -> bool:
    """Whether mission m is its stage's tester."""
    return m.get("protocol") == TESTER


def pair(p: dict, ons=(), tester: bool = False) -> str:
    """The pair plan P hands a new mission needing `ons`, or the TESTER of their stage; empty past stage 26."""
    places, last = _places(p, frozenset()), _last(p)
    added = any(_launched(m) for ms in _stages(p) for m in ms)
    at = max((places[on] + (not tester) for on in ons if places.get(on) is not None), default=0)
    while at < 26 and _out(last, at, "Z" if added else PLANNED):
        at += 1
    if at > 25:
        return ""
    got = last.get(chr(65 + at), "@")
    return chr(65 + at) + chr(ord(max(got, PLANNED) if added else got) + 1)


def _on(m: dict, where: dict) -> list:
    """The missions m names that the plan holds, itself aside, in order, once each."""
    out = []
    for e in of(m):
        on = e.get("on")
        if on in where and on != m.get("id") and on not in out:
            out.append(on)
    return out


def _places(p: dict, stopped) -> dict:
    """Each mission's stage, as its place, or None inside or behind a loop."""
    # Launched missions hold their places first, then the rest take theirs in the plan's order.
    where = _where(p)
    old, last = written_before_pairs(p), _last(p)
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
            at = max(at, j + (not tests(m)))
        while count.get(at, 0) >= CAP if old else _out(last, at, _upto(k)) and ord(k[0]) - 65 > at:
            at += 1
        got[k] = at
        count[at] = count.get(at, 0) + 1
        return at

    for k in where:
        go(k, frozenset())
    return got


def letters(p: dict, stopped=frozenset()) -> dict:
    """Each mission's stage worked out, by id; None inside or behind a loop."""
    return {k: None if i is None else stage(p, i) for k, i in _places(p, stopped).items()}


def _loops(p: dict) -> list:
    """Each loop of needs, as the ids walked around it, and every mission it holds."""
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


def _paired(ms: list, p: dict) -> list:
    """What refuses the ids of a plan written since pairs: a pair held twice, or one a fold took."""
    out, seen, where = [], {k for m in ms for k in _folded(m)}, _where(p)
    for m in ms:
        k = str(m.get("id"))
        if k in seen:
            out.append(f"Two missions hold {k}. A pair names one mission, for life: "
                       f"the next free is {pair(p, _on(m, where))}.")
        seen.add(k)
    return out


def _named(p: dict) -> list:
    """What refuses a plan's names: an id or number held twice or missing, a name cut, long, or alike."""
    out, held, titles = [], {}, {}
    ms = [m for stage in _stages(p) for m in stage]
    # A plan written before pairs is checked by its numbers, when it holds them; any other by its pairs.
    ms_numbered = ms if any("no" in m for m in ms) else []
    out += [] if written_before_pairs(p) else _paired(ms, p)
    # A number a fold took stays its fold's: it is never handed out again.
    for m in ms_numbered:
        held.update({no: m.get("id") for no in _folded(m)})
    free = max([m["no"] for m in ms_numbered if isinstance(m.get("no"), int)] + list(held), default=0) + 1
    for m in ms_numbered:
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
    """The missions mission m folded into itself, `folded`, by number or pair: [] when it folded none."""
    got = m.get("folded")
    return [no for no in got if isinstance(no, int) and not isinstance(no, bool)
            or isinstance(no, str) and PAIR.fullmatch(no)] if isinstance(got, list) else []


def _check(m: dict) -> bool:
    """Whether mission m is a check, by its name."""
    return "check" in str(m.get("name", "")).lower().split()


def _redrawn(p: dict, where: dict, stopped) -> list:
    """Each redraw not yet launched that runs before a mission it does not wait on."""
    # The almanac redraws once, after code stops moving: 152 of 176 flows cite one rebuilt file.
    out = []
    for k, (_, m) in where.items():
        if _launched(m) or "redraw" not in str(m.get("name", "")).lower().split():
            continue
        seen, todo = set(), _on(m, where)
        while todo:
            on = todo.pop()
            if on not in seen:
                seen.add(on)
                todo += _on(where[on][1], where)
        left = [j for j, (_, n) in where.items() if j != k and j not in seen and j not in stopped
                and not {"redraw", "recheck", "almanac"} & set(str(n.get("name", "")).lower().split())]
        if left:
            out.append(f"{k} redraws the almanac before {_listed(left)}. The almanac redraws once, after code "
                       f"stops moving: name each as a need of {k}.")
    return out


def _sized(where: dict) -> list:
    """Each mission not launched past FILES files, or counting none while others do, before the plan's first launch."""
    # A plan already running was checked under the rules it was written by: a missing count never stops it.
    fresh = not any(_launched(m) for _, m in where.values()) and any("files" in m for _, m in where.values())
    out = []
    for k, (_, m) in where.items():
        if _launched(m):
            continue
        n = m.get("files")
        if not isinstance(n, int):
            if fresh:
                out.append(f"{k} names no count of the files it writes, as `files`.")
        elif n > FILES and not whole(m):
            out.append(f"{k} writes {n} files, past {FILES}. Cut it: pieces sharing no file run side by side.")
    return out


def _narrow(p: dict, where: dict) -> list:
    """What refuses plan P's first stage, short of CAP before its first launch, with no word on what holds the rest."""
    # A plan counting no files was written before this rule, or runs already: it keeps going as checked.
    # A plan that builds opens on as many sessions as it has areas.
    # Nor is a session I think with ever cut to widen a stage.
    if any(_launched(m) or whole(m) or plans.with_me(m) for _, m in where.values()) or not any("files" in m for _, m in where.values()):
        return []
    first = [k for k, (i, _) in where.items() if i == 0]
    behind = [k for k, (_, m) in where.items() if k not in first and set(_on(m, where)) & set(first)]
    if len(first) >= CAP or not behind or str(p.get("narrow") or "").strip():
        return []
    ons = [k for k in first if any(k in _on(where[b][1], where) for b in behind)]
    return [f"Stage 1 holds {len(first)} mission{'' if len(first) == 1 else 's'}, and {_listed(behind)} "
            f"wait{'s' if len(behind) == 1 else ''} on {_listed(ons)}. Settle the piece they share in the plan, "
            f"as a seam, and drop their needs. Or say what truly holds them, as the plan's `narrow`."]


def minutes(m: dict) -> int:
    """Mission m's forecast, by its effort, medium when MINUTES lacks it; none for one I think through myself."""
    return 0 if plans.with_me(m) else MINUTES.get(m.get("effort"), MINUTES["medium"])


def chain(p: dict, stopped=frozenset()) -> tuple:
    """Plan P's longest chain among the missions not stopped: its minutes, then its ids."""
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


def widths(p: dict) -> list:
    """Each stage of plan P holding missions: its place, its count, and what holds the next stage's missions behind it."""
    held = [(i, ms) for i, ms in enumerate(_stages(p)) if ms]
    out = []
    for (i, ms), (_, after) in zip(held, held[1:] + [(0, [])]):
        here, by = {m.get("id") for m in ms}, {}
        for m in after:
            for e in of(m):
                if e.get("on") in here:
                    by.setdefault(tuple(str(e.get(key, "")) for key in ("on",) + KEYS), (e, []))[1].append(m)
        out.append((i, len(ms), list(by.values())))
    return out


def uneven(ms: list) -> tuple:
    """A stage's missions MS, its tester aside: the fewest and most files one writes, then each over twice the fewest."""
    counts = {m.get("id"): m["files"] for m in ms if not tests(m) and not whole(m) and isinstance(m.get("files"), int)}
    if len(counts) < 2:
        return 0, 0, [], ""
    least = min(counts, key=counts.get)
    return counts[least], max(counts.values()), [k for k, n in counts.items() if n > 2 * counts[least]], least


def lines(p: dict) -> list:
    """Each pair of plan P that merges in line, first then second."""
    # The second waits on the first alone, nothing else waits on the first, both run on medium effort.
    where = _where(p)
    waited = {k: [] for k in where}
    for k, (_, m) in where.items():
        for on in _on(m, where):
            waited[on].append(k)
    out, used = [], set()
    for k, (_, m) in where.items():
        ons = _on(m, where)
        if len(ons) != 1 or plans.with_me(m) or any("word" in e for e in of(m)):
            continue
        a = ons[0]
        first = where[a][1]
        if waited[a] != [k] or a in used or k in used:
            continue
        if any(_launched(x) or _folded(x) or x.get("effort") != "medium" for x in (first, m)):
            continue
        # A later part's mission is written after its part's turn, so it never merges into an earlier one.
        # Nor does one of another protocol: a session follows one, and a tester reads its builders' work fresh.
        if first.get("part") != m.get("part") or first.get("protocol") != m.get("protocol"):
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
        # A session outside the plan writing the file too is named by its number, under `sessions`.
        if len(ids) < (1 if s.get("sessions") else 2):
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


def _shared(k: str, e: dict) -> str:
    """What refuses mission k's need E in a plan holding seams; empty when it holds."""
    on = e.get("on")
    if "result" in e and PATH.fullmatch(str(e["result"]).strip()):
        return (f"{k}'s need on {on} names a path alone as its result, {e['result']}. "
                f"Name what of {on}'s work {k} uses. {SEAM}")
    if "file" not in e or not str(e.get("both") or "").strip():
        return ""
    path, names = str(e["file"]), TICKED.findall(str(e["both"]))
    try:
        with open(os.path.join(plans.registry.ROOT, path)) as f:
            text = f.read()
    except OSError:
        return f"{k}'s need on {on} names {path}, and no such file stands. {SEAM}"
    if not names:
        return f"{k}'s need on {on} names no function in backticks as `both`. {SEAM}"
    gone = [n for n in names if not re.search(rf"(?<![\w$]){re.escape(n)}(?![\w$])", text)]
    if gone:
        return f"{k}'s need on {on} names {_listed(gone)}, and {path} never holds it. {SEAM}"
    return ""


def folds(p: dict) -> list:
    """Each fold of plan P: checks naming and waited on by the same missions, FOLD to a session."""
    where = _where(p)
    waited = {k: [] for k in where}
    for k, (_, m) in where.items():
        for on in _on(m, where):
            waited[on].append(k)
    alike: dict = {}
    for k, (_, m) in where.items():
        if _check(m) and not m.get("protocol") and not _launched(m) and not _folded(m):
            alike.setdefault((m.get("part"), frozenset(_on(m, where)), frozenset(waited[k])), []).append(k)
    out = [ks[at:at + FOLD] for ks in alike.values() for at in range(0, len(ks), FOLD)]
    return sorted((ks for ks in out if len(ks) > 1), key=lambda ks: list(where).index(ks[0]))


def protocols() -> list:
    """Each mission protocol's name, as its folder holds them."""
    folder = os.path.join(plans.registry.ROOT, PROTOCOLS)
    return sorted(f[:-3] for f in os.listdir(folder) if f.startswith("protocol-")) if os.path.isdir(folder) else []


def _followed(where: dict) -> list:
    """What refuses the protocols missions name: one nobody wrote, a tester testing nothing, or a builder unmarked."""
    out, known = [], protocols()
    for k, (_, m) in where.items():
        if _launched(m) or not m.get("protocol"):
            continue
        if m["protocol"] not in known:
            out.append(f"{k} names {m['protocol']}, and no mission protocol wears that name. "
                       f"They are {_listed(known) or 'none yet'}.")
        elif tests(m) and not _on(m, where):
            out.append(f"{k} tests a stage, and names no mission it tests.")
        elif m["protocol"] in BUILDS and not whole(m):
            out.append(f"{k} builds, and its plan lacks the mark. One session builds each whole area: `checklist`, true.")
    return out


def faults(p: dict, nn: str, stopped=frozenset()) -> list:
    """Every refusal of plan P, team lead NN's; empty when the plan is sound."""
    # Only a mission not yet launched is refused.
    out = []
    if "kind" in p:
        out.append(f"Session {nn}'s plan names a kind, {p['kind']}. Every plan runs by need. Remove the key.")
    out += _named(p)
    where, places = _where(p), _places(p, stopped)
    named = lambda i: stage(p, i)
    out += _parted(p, where)
    out += _seamed(p, where)
    out += _redrawn(p, where, stopped)
    out += _sized(where)
    out += _narrow(p, where)
    out += _followed(where)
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
            kinds = [key for key in KEYS if key in e]
            if not kinds:
                out.append(f"{k}'s need on {on} names no file, result, word or ruling.")
            elif len(kinds) > 1:
                out.append(f"{k}'s need on {on} names more than one of file, result, word and ruling.")
            elif "seams" in p and "file" in e and not str(e.get("both") or "").strip():
                out.append(f"{k}'s need on {on} names a file alone. Say the function both rewrite, as `both`, "
                           f"or name the result {k} uses. Two that build it in one stage are one mission. Two that only read or test wait on nothing: a seam.")
            elif "ruling" in e and on in where and (settles := _settles(where[on][1])) and _said(e["ruling"]) not in settles:
                out.append(f"{k} waits on a ruling {on}'s objectives never hold: {e['ruling']}. "
                           f"Name one of them, word for word: {'; '.join(settles)}")
            elif "seams" in p and _shared(k, e):
                out.append(_shared(k, e))
        if k in loops:
            walk, part = loops[k]
            out.append(f"{_listed(part)} need each other: {' → '.join(walk)}. "
                       f"{'Neither' if len(part) == 2 else 'None'} could ever start.")
        at = places.get(k)
        if aside or at is None or at == i:
            continue
        ons = _on(m, where)
        if not ons and at > i:
            out.append(f"{k} sits in stage {named(i)} and names no need, and its first stage with room is "
                       f"{named(at)}. Place it: {PLACE.format(nn=nn, k=k)}")
            continue
        if not ons:
            out.append(f"{k} sits in stage {named(i)} and names no need. Name the mission it waits on, with the "
                       f"result used or the function both rewrite. Or move it up: {PLACE.format(nn=nn, k=k)}")
            continue
        last = max(ons, key=lambda on: places[on])
        if at < i:
            out.append(f"{k} sits in stage {named(i)}, and its needs end in stage {named(places[last])}. "
                       f"It belongs in stage {named(at)}. Move it up: {PLACE.format(nn=nn, k=k)}")
        else:
            out.append(f"{k} sits in stage {named(i)} and needs {last}, of stage {named(places[last])}. "
                       f"It belongs in stage {named(at)}. Place it: {PLACE.format(nn=nn, k=k)}")
    return out


def holds(p: dict) -> list:
    """Each `word` entry, with its mission. Each holds until its mission stopped, checked, or my lift."""
    return [{"id": k, "on": e.get("on"), "word": e["word"]}
            for k, (_, m) in _where(p).items() for e in of(m) if "word" in e]


def _said(text) -> str:
    """An objective's words, spacing aside."""
    return " ".join(str(text).split())


def _settles(m: dict) -> dict:
    """Each objective of mission m, by its words: whether it is marked."""
    rows = missions.objectives_text(missions.objectives_path(m.get("file") or "", m.get("id"))).split("\n")
    return {_said(rows[i][6:]): mark == "x" for i, mark, _ in missions.objectives(rows)}


def ruled(m: dict, e: dict) -> bool:
    """Whether need E waits on a ruling I already made in mission m: its objective is marked, m still running or not."""
    return "ruling" in e and _settles(m).get(_said(e["ruling"]), False)


def waits(p: dict, k: str, stopped, checked, passed) -> list:
    """Why mission k is not ready, one line per cause; empty when it is."""
    where = _where(p)
    if k not in where:
        return [f"the plan holds no {k}"]
    i, m = where[k]
    if m.get("session"):
        return [f"it already has session {m['session']}"]
    out, seen = [], set()
    for e in of(m):
        on = e.get("on")
        if "ruling" in e and on in where and on != k:
            if not ruled(where[on][1], e):
                out.append(f"{on} has not settled: {_said(e['ruling']).rstrip('.')}")
            continue
        if on in seen:
            continue
        seen.add(on)
        if on == k:
            out.append(f"{k} needs itself")
        elif on not in where:
            out.append(f"{on} is not in the plan")
        elif on not in stopped:
            # A builder stays open until its tester is green, so its marks free its tester, never its stop.
            if tests(m) and where[on][1].get("session") and marked(where[on][1]):
                continue
            out.append(f"{on} still runs" if where[on][1].get("session") else f"{on} has not started")
        elif on not in checked:
            out.append(f"{on} stopped, unchecked")
    for j, s in enumerate((p.get("stages") or [])[:i]):
        if s.get("pause") and stage(p, j) not in passed:
            out.append(f"stage {stage(p, j)}'s pause point is not passed")
    out += [f"part {n} is not built yet" for n in unbuilt(p, m, stopped, checked)]
    # Its writer writes stage by stage; a plan counting no files was written whole before it ran.
    if "files" in m and not written(m):
        out.append(f"{k}'s mission file is not written yet")
    return out


def written(m: dict) -> bool:
    """Whether mission m's file stands; a mission naming none counts as written."""
    return not m.get("file") or os.path.isfile(os.path.join(plans.registry.ROOT, m["file"]))


def marked(m: dict) -> bool:
    """Whether every objective of mission m is marked, in its objectives file."""
    path = missions.objectives_path(m.get("file") or "", m.get("id"))
    found = missions.objectives(missions.objectives_text(path).split("\n"))
    return bool(found) and all(mark == "x" for _, mark, _ in found)


def tester(p: dict, k: str) -> str:
    """The tester that tests mission k, or ""."""
    where = _where(p)
    return next((t for t, (_, m) in where.items() if tests(m) and k in _on(m, where)), "")


def _parts(p: dict) -> dict:
    """Plan P's parts, by number; empty in a plan not cut in parts."""
    return {e.get("part"): e for e in p.get("parts") or [] if isinstance(e, dict)}


def built(p: dict, n, stopped, checked) -> bool:
    """Whether part n is built: it holds missions, and each stopped, checked by its lead."""
    ms = [m for _, m in _where(p).values() if m.get("part") == n]
    return bool(ms) and all(m.get("id") in stopped and m.get("id") in checked for m in ms)


def unbuilt(p: dict, m: dict, stopped, checked) -> list:
    """The parts mission m's part needs that are not built yet, in order."""
    needed = _parts(p).get(m.get("part"), {}).get("needs") or []
    return [n for n in needed if not built(p, n, stopped, checked)]


def to_write(p: dict, stopped, checked) -> list:
    """The ids whose mission file its writer writes now: unwritten, every part its part needs built."""
    return [k for k, (_, m) in _where(p).items()
            if not written(m) and not _launched(m) and not unbuilt(p, m, stopped, checked)]


def part_state(p: dict, n, stopped, checked) -> str:
    """Part n's state: to rule, ruled, planned, building or built."""
    e = _parts(p).get(n, {})
    ms = [m for _, m in _where(p).values() if m.get("part") == n]
    if e.get("ruled") is False:
        return "to rule"
    if not ms:
        return "ruled"
    if built(p, n, stopped, checked):
        return "built"
    return "building" if any(_launched(m) for m in ms) else "planned"


def _parted(p: dict, where: dict) -> list:
    """Each fault of plan P's parts: a mission naming none or one the plan lacks, a part to rule holding one."""
    parts = _parts(p)
    if not parts:
        return []
    out = [f"Part {n} needs itself." if on == n else f"Part {n} needs part {on}, and the plan holds no part {on}."
           for n, e in parts.items() for on in e.get("needs") or [] if on not in parts or on == n]
    for k, (_, m) in where.items():
        n = m.get("part")
        if _launched(m):
            continue
        if n is None:
            out.append(f"{k} names no part. Each mission of a plan in parts names its part.")
        elif n not in parts:
            out.append(f"{k} sits in part {n}, and the plan holds no part {n}.")
        elif parts[n].get("ruled") is False:
            out.append(f"{k} sits in part {n}, which is still to rule. A part not ruled holds no mission.")
    return out


def ready(p: dict, stopped, checked, passed) -> list:
    """The ids ready now, in the plan's order."""
    return [k for k in _where(p) if not waits(p, k, stopped, checked, passed)]


def _entry(m: dict, on: str) -> dict:
    return next((e for e in of(m) if e.get("on") == on and ("word" in e or "ruling" in e)), {})


def _moved(p: dict, k: str, stopped) -> dict:
    """Mission k moved to its stage in plan P, id kept; {} when it already sits there."""
    # A stage left empty between two others stays, so no stage shifts; the last ones go.
    where = _where(p)
    if k not in where:
        raise ValueError(f"The plan holds no {k}.")
    i, m = where[k]
    if _launched(m):
        raise ValueError(f"{k} is already queued or launched, and never moves.")
    at = _places(p, stopped)[k]
    if at is None:
        raise ValueError(f"{k} sits inside a loop of needs, or behind one, so it has no stage. Break the loop first.")
    if at == i:
        return {}
    stages = p["stages"]
    stages[i]["missions"].remove(m)
    while len(stages) <= at:
        stages.append({"name": f"Stage {stage(p, len(stages))}", "missions": []})
    stages[at]["missions"].append(m)
    while stages and not stages[-1].get("missions"):
        stages.pop()
    return {k: k}


def place(nn: str, k: str, stopped=frozenset()) -> dict:
    """Mission k of team lead NN's plan, moved to its stage; raises ValueError for one launched or with no stage."""
    got: dict = {}

    def edit(p: dict):
        got.update(_moved(p, k, stopped))
        return bool(got) and got

    plans.change(nn, edit)
    return got


def restage(nn: str, stopped=frozenset()) -> list:
    """Every mission of team lead NN's plan not launched, moved to its stage; returns the ids moved."""
    got: list = []

    def edit(p: dict):
        for k, at in _places(p, stopped).items():
            if at is not None and not _launched(_where(p)[k][1]) and _where(p)[k][0] != at:
                _moved(p, k, stopped)
                got.append(k)
        return bool(got)

    plans.change(nn, edit)
    return got


def lift(nn: str, k: str, on: str, stopped=frozenset()) -> dict:
    """Mission k's word, or ruling, behind `on` deleted, then k placed; raises ValueError when k holds neither."""
    got: dict = {}

    def edit(p: dict):
        m = _where(p).get(k, (0, {}))[1]
        e = _entry(m, on)
        if not e:
            raise ValueError(f"{k} holds no word nor ruling behind {on}.")
        m["needs"] = [x for x in m["needs"] if x is not e]
        if not m["needs"]:
            del m["needs"]
        if not _launched(m):
            got.update(_moved(p, k, stopped))
        return True

    plans.change(nn, edit)
    return got


def again(nn: str, k: str, account: str, stopped, checked) -> str:
    """Mission k of team lead NN's plan, made ready to launch again on ACCOUNT; returns the seat it held."""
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
                             f"python3 .claude/tools/drive.py keep {nn} {k}, then end it, /9-stop {n}.")
        m["again"] = {"n": n, "account": account}
        for key in ("session", "title", "queued"):
            m.pop(key, None)
        got.append(n)
        return True

    plans.change(nn, edit)
    return got[0]
