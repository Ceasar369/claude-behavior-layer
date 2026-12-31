"""prototype_reach.py — whether a press of mine opens each page and each look a round holds."""
# A page has its row on my tab, by flow_paths.pages, and a Spanish one my Language menu. Looks sharing a group are
# opened from the gallery. A look in no group is a part of one page: nothing opens it alone, so it stands on a page.

from flow_paths import listed, walk
from prototypes import looks

# In a drawing: all it holds, whatever it frames, then its headings, or its words where it has none.
READ = r"""
async function reads(p) {
  // A frame out of view may never load, and would never answer.
  const all = await Promise.all(p.frames().map(f => Promise.race([wait(2000).then(() => ['', [], []]), f.evaluate(() => {
    const flat = s => s.replace(/\s+/g, ' ').trim(), heads = [...document.querySelectorAll('h1, h2, h3')].filter(h => h.getClientRects().length);
    return [document.body.innerHTML, heads.map(h => flat(h.innerText)).filter(Boolean), document.body.innerText.split('\n').map(flat).filter(Boolean)];
  }).catch(() => ['', [], []])])));
  const heads = all.flatMap(a => a[1]);
  return {holds: require('crypto').createHash('sha1').update(all.map(a => a[0]).join('\n')).digest('hex'), says: heads.length ? heads : all.flatMap(a => a[2])};
}
"""

HOW = ("I open a round by pressing alone. Each page is a step of its record, never a look: my tab gives each page a row, and "
       "useSituation() says the step to draw. A look in no group is a part of one page, drawn on it.")


def unreached(generation: dict) -> list:
    """Each page the record's steps name that no person walks, so no row opens it."""
    walked = {x for steps in walk(generation).values() for s in steps for w in s["ways"] for x in w["screens"]}
    named = [x for s in listed(generation, "steps") for w in listed(s, "ways") for x in w.get("screens") or [s["name"]]]
    return [x for x in dict.fromkeys(named) if x not in walked]


def alone(generation: dict, v: dict, opened: list) -> list:
    """What variation V is read on beside the pages OPENED, as (look, screen): each look in no group, then every other page."""
    parts = [str(l["n"]) for l in looks(v)[1]]
    left = [x for steps in walk(generation).values() for s in steps for w in s["ways"] for x in w["screens"] if x not in opened]
    return [(n, "") for n in parts] + [("", x) for x in dict.fromkeys(left)] if parts else []


def faults(v: dict, first: str, read: list) -> list:
    """Each page and look of V no press shows, from what each address drew: READ holds each {look, screen, reads}; FIRST opens it."""
    out, parts = [], {str(l["n"]): l.get("title", "") for l in looks(v)[1]}
    pages = [d for d in read if d["look"] not in parts]
    opening = {d["look"]: d["reads"]["holds"] for d in pages if d["screen"] == first}
    out += [f"its page {d['screen']} opens {first} again: the drawing never reads that step" for d in pages
            if d["screen"] != first and d["reads"]["holds"] == opening.get(d["look"])]
    says = {x for d in pages for x in d["reads"]["says"]}
    for d in (d for d in read if d["look"] in parts):
        holds, name = d["reads"]["holds"], f"its look {d['look']}, {parts[d['look']]},"
        if holds in opening.values():
            continue
        page = next((x["screen"] for x in pages if x["reads"]["holds"] == holds), "")
        if page:
            out.append(f"{name} is its page {page}, and no press on that look opens it")
        elif d["reads"]["says"] and d["reads"]["says"][0] not in says:
            out.append(f"{name} stands on no page: no press of mine opens it")
    return list(dict.fromkeys(out))
