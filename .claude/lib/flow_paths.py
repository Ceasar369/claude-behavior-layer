"""flow_paths.py — who walks a prototype, and their steps, from its generation's record: the check's and my page's one source."""
# A record names "who" walks and their "steps", each with its `ways`, `screens`, `press` and `ends`. One look of one
# thing is one person, one step, one way. A step's charts hold more than its record draws: that shows too, not
# drawn, so a chart that changes later changes the list and nothing hides.
# An end is one thing that can happen: `group` one of GROUPS, `then` what follows, `to` where it leads when
# not the next step, `stays` the same step again, `fill`, `screen` and `who` narrow it.
# An end with no group is a state to look at, as a data set: it leads nowhere.
# An unknown may name its `step`; the generation's `changed` names each step its round changed.

import re

from flow_charts import happens

GROUPS = {"well": "Goes well", "fails": "Fails", "rejected": "Rejected", "hold": "On hold"}
# My Language menu moves a way to its twin by this word: .claude/pages/scripts/prototype.js, spoken().
SPANISH = re.compile(r"\bSpanish\b")
# What a record naming nobody shows: the page itself, at its own address, so a walk always has a step.
NOBODY = {"Anyone": [{"name": "The page", "asked": False, "ways": [
    {"name": "As drawn", "screens": [""], "press": "", "flows": [], "ends": []}]}]}


def listed(generation: dict, key: str) -> list:
    """The record's list KEY, its entries with a name alone."""
    found = generation.get(key)
    return [x for x in found if isinstance(x, dict) and isinstance(x.get("name"), str) and x["name"]] if isinstance(found, list) else []


def charted(generation: dict) -> dict:
    """What can happen in every flow the record draws, by its chart's name."""
    flows = generation.get("flows")
    return {h["chart"]: h for f in (flows if isinstance(flows, list) else []) for h in happens(str(f))}


def held(step: dict, chart: dict) -> list:
    """What STEP's charts hold beside its happy path: every other answer of each diamond, and each edge case."""
    mine = [c for c in step.get("chart") or [] if c in chart]
    diamonds = {chart[c]["at"]: c for c in mine if not chart[c]["edge"]}
    flows = {c.split(" ")[0] for c in mine}
    return [h for c, h in chart.items() if c.split(" ")[0] in flows
            and (c in mine if h["edge"] else h["at"] in diamonds and c != diamonds[h["at"]])]


def meant(one: dict, who: str) -> bool:
    """Whether a way or an end can happen to WHO: its `who` names them, or names nobody."""
    return not one.get("who") or who in one["who"]


def flows_of(way: dict) -> list:
    """The almanac flows WAY's chart boxes cite, by number: "21 Q1 · yes" is flow 21's."""
    boxes = list(way.get("chart") or []) + [e.get("chart") for e in listed(way, "ends")]
    found = {str(b).split(" ")[0] for b in boxes if isinstance(b, str) and b.split(" ")[0].isdigit()}
    return sorted(found, key=int)


def walk(generation: dict) -> dict:
    """Who walks, and each person's steps: {"Individual": [{"name", "asked", "ways": [...]}]}; NOBODY when none does."""
    # An end its way's charts hold and no end cites comes last, not drawn. A step with no way of this person's is left out.
    chart, steps = charted(generation), {s["name"]: s for s in listed(generation, "steps")}
    out = {}
    for person in listed(generation, "who"):
        mine = []
        for name in person.get("steps") or []:
            step = steps.get(name)
            if not step:
                continue
            ways = []
            for way in (w for w in listed(step, "ways") if meant(w, person["name"])):
                drawn = [e for e in listed(way, "ends") if meant(e, person["name"])]
                cited = {e.get("chart") for e in listed(way, "ends")}
                ways.append({"name": way["name"], "screens": [s for s in way.get("screens") or [] if isinstance(s, str)] or [name],
                             "press": way.get("press"), "flows": flows_of(way), "ends": [
                    {"group": e.get("group") or "", "name": e["name"], "then": e.get("then") or "", "to": e.get("to") or "",
                     "stays": e.get("stays") is True or not e.get("group"), "fill": e.get("fill") or e["name"],
                     "screen": e.get("screen") or "", "press": e.get("press", way.get("press")), "drawn": True} for e in drawn]
                    + [{"group": "", "name": h["name"], "drawn": False} for h in held(way, chart) if h["chart"] not in cited]})
            if ways:
                mine.append({"name": name, "asked": step.get("asked") is True, "ways": ways})
        if mine:
            out[person["name"]] = mine
    return out or NOBODY


def pages(generation: dict) -> list:
    """Each page a row on my tab's left opens, as (who, screen): every screen walked, a Spanish way left to its English one."""
    out = []
    for who, steps in walk(generation).items():
        for ways in (s["ways"] for s in steps):
            names = {w["name"] for w in ways}
            out += [(who, x) for w in ways if not (SPANISH.search(w["name"]) and SPANISH.sub("English", w["name"]) in names) for x in w["screens"]]
    return list(dict.fromkeys(out))


def unnamed(chart: dict, cites: list) -> list:
    """Each diamond or edge case no step names. A diamond named covers its every answer."""
    owned = {(c.split(" ")[0], chart[c]["at"]) for c in cites if c in chart}
    left = {}
    for c, h in chart.items():
        if (c.split(" ")[0], h["at"]) not in owned:
            left.setdefault(" ".join(c.split(" ")[:2]), []).append(h["name"])
    return [f"{box}, {' / '.join(n)}: no step names it" for box, n in left.items()]


def gaps(generation: dict) -> list:
    """What a record leaves out of its charts, or names wrong, one line each."""
    chart, steps = charted(generation), {s["name"]: s for s in listed(generation, "steps")}
    people, flows = listed(generation, "who"), bool(generation.get("flows"))
    said = [] if people else ["nobody walks it: name who looks, and their steps, even one"]
    said += [f"{p['name']} walks {s}, which no step names" for p in people for s in p.get("steps") or [] if s not in steps]
    said += [f"{p['name']} walks no step" for p in people if not p.get("steps")]
    cites = []
    for step in steps.values():
        ways = listed(step, "ways")
        said += [] if ways else [f"{step['name']} has no way"]
        for way in ways:
            at = f"{step['name']}, {way['name']}"
            ends = listed(way, "ends")
            cites += way.get("chart") or []
            mine = list(way.get("chart") or []) + [e["chart"] for e in ends if e.get("chart")]
            said += [f"{at} cites {c}, which no chart holds" for c in mine if c not in chart]
            said += [] if way.get("screens") else [f"{at} names no screen"]
            said += [f"{at}: {e['name']} names no group of {', '.join(GROUPS)}" for e in ends
                     if e.get("group") not in GROUPS and (flows or e.get("group"))]
            said += [f"{at}: {h['name']}, not drawn" for h in held(way, chart)
                     if h["chart"] not in {e.get("chart") for e in ends}]
            for e in ends:
                to, _, by = (e.get("to") or "").partition("/")
                if to and (to not in steps or by and by not in {w["name"] for w in listed(steps[to], "ways")}):
                    said.append(f"{at}: {e['name']} leads to {e['to']}, which no step names")
    return said + unnamed(chart, cites)
