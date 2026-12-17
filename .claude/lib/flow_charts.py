"""flow_charts.py — what can happen in a built flow, read from its almanac chart."""
# A diamond's arrow is a situation (the flow turns); a box with double side bars is an edge case (the step stays).
# Each is named by its flow and box: "35 QL · nothing found" for an arrow, "35 T1" for an edge case.
# A double-barred box a diamond's arrow opens is that arrow's own end, so it is named once, as the situation.

import glob
import os
import re

import registry

FLOWS = os.path.join(registry.ROOT, "code", "almanac", "flows")
CHART = re.compile(r"\n  chart: \{\s*mermaid: `((?:\\`|[^`])*)`")
# A box, as its id then its shape: a diamond's words, or a double-barred box's.
DIAMOND = re.compile(r'\b(\w+)\{"?(.*?)"?\}')
TROUBLE = re.compile(r'\b(\w+)\[\["(.*?)"\]\]', re.S)
ARROW = re.compile(r"^\s*(\w+)(?:\{[^}]*\})?\s*--\s*\"?(.+?)\"?\s*-->\s*(\w+)", re.M)
INLINE = re.compile(r"\b(\w+)\{[^}]*\}\s*--\s*\"?(.+?)\"?\s*-->\s*(\w+)")


def chart_of(flow: str) -> str:
    """Flow FLOW's main chart, its ticks plain; "" for a flow with no file."""
    for f in glob.glob(os.path.join(FLOWS, "*", f"{glob.escape(flow)}-*.ts")) + glob.glob(
            os.path.join(FLOWS, "*", f"{glob.escape(flow)}.ts")):
        with open(f) as text:
            m = CHART.search(text.read())
        if m:
            return m.group(1).replace("\\`", "`")
    return ""


def words(label: str) -> str:
    """A box's title: its first line, with no tick and no step's number."""
    return re.sub(r"^\d+\s*·\s*", "", label.strip().strip("`").split("\n")[0].strip())


def happens(flow: str) -> list:
    """What can happen in flow FLOW, in its chart's order: each {"chart", "at", "name", "edge", "to"}."""
    # An edge case's `at` is its own box.
    chart = chart_of(flow)
    diamonds = {m.group(1): words(m.group(2)) for m in DIAMOND.finditer(chart)}
    found, ends = {}, set()
    for m in sorted([*ARROW.finditer(chart), *INLINE.finditer(chart)], key=lambda m: m.start(2)):
        at, said, to = m.group(1), m.group(2).strip(), m.group(3)
        if at not in diamonds:
            continue
        ends.add(to)
        # A bare yes or no says nothing without its question.
        name = f"{diamonds[at]} {said}" if said in ("yes", "no") else said
        found[f"{flow} {at} · {said}"] = (m.start(2), {"at": at, "name": name[:1].upper() + name[1:], "edge": False, "to": to})
    for m in TROUBLE.finditer(chart):
        if m.group(1) not in ends:
            found[f"{flow} {m.group(1)}"] = (m.start(), {"at": m.group(1), "name": words(m.group(2)), "edge": True, "to": ""})
    return [{"chart": key, **one} for key, (_, one) in sorted(found.items(), key=lambda kv: kv[1][0])]
