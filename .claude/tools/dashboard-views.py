#!/usr/bin/env python3
"""dashboard-views.py — what 1100 finds in each session, and the tools it draws with; imported, never run."""

import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import follow  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
from prototypes import APP  # noqa: E402

# Each page tool, loaded whole, so 1100 reads each file the page's own way:
# every tab kind's, by page.TAB_KINDS, the team tab's, and the advisor's
# panel's.
tools = {kind: page.tool(name) for kind, (_, name) in page.TAB_KINDS.items()}
clarify, gallery, launcher, handover, shots, explanation, teams, tests = (
    tools[k] for k in ("clarify", "prototype", "launch", "handover", "shots", "explanation",
                       "teams", "tests"))
plan_page = page.tool("plan-page")
advisor = page.tool("advisor-page")


# ---- the line under each -----------------------------------------------------

def stage_at(nn: str, held: dict, live: dict) -> int:
    """The current stage's place in the plan, from 0: the first holding a mission not stopped."""
    stages = plans.plan(nn)["stages"]
    stopped = [all(plan_page.state({**m, **plans.found(m, held, nn)}, held, live, None)[2] == " done"
                   for m in s.get("missions", [])) for s in stages]
    return stopped.index(False) if False in stopped else len(stages) - 1


def plan_line(nn: str, at: int) -> str:
    p = plans.plan(nn)
    return f"Stage {plans.stage(p, at)} of {len(p['stages'])}"


def proto_line(subject: str) -> str:
    gens = prototypes.generations(os.path.join(APP, subject))
    if not gens:
        return subject
    newest = gallery.load(gens[-1][1])
    many = len(newest.get("variations", []))
    return f"{subject} · G{newest.get('generation', gens[-1][0])} · {many} variation{'' if many == 1 else 's'}"


def launch_line(nn: str) -> str:
    rows = launcher.read(nn)
    web = sum(1 for r in rows if r.get("kind") == "browser")
    count = lambda k, word: f"{k} {word}{'' if k == 1 else 's'}" if k else ""
    return " · ".join(x for x in (count(len(rows) - web, "session"), count(web, "browser")) if x)


def heard() -> list:
    """Every file whose write can move home or a page 1100 draws."""
    # The numbers come from the folder's listing: a tick reads no record.
    held = [n for n in registry.listing(registry.WORK) if re.fullmatch(r"\d{2}", n)]
    out = registry.watched(held)
    for nn in held:
        answers = os.path.join(registry.folder(nn), "answers")
        out += [launcher.path(nn), os.path.join(registry.folder(nn), "stages.json"),
                drive.path(nn), os.path.join(registry.folder(nn), successor.FILE),
                follow.path(nn), prototypes.subject_file(nn), answers]
        out += [os.path.join(answers, n) for n in registry.listing(answers)]
        if subject := prototypes.subject_of(nn):
            out.append(os.path.join(APP, subject))
    return out + shots.heard() + explanation.heard() + tests.heard()
