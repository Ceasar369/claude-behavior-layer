#!/usr/bin/env python3
"""drive.py — the team-drive skill's tool: a lead's plan, moment by moment, and a drive over teams."""

import argparse
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import drive  # noqa: E402
import needs  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import revision  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import waves  # noqa: E402
from missions import objectives_path  # noqa: E402

USAGE = """A lead's plan: taking it, pausing it, resuming it, keeping each session's
work, closing a stage, ending it.

  drive.py take 90 plan            the plan, a stage's letter, or mission ids: what I hand it
  drive.py pause 90                "Pause the drive.", or my "hold"
  drive.py resume 90               "Resume the drive."
  drive.py keep 90 B1              B1's session's report and transcript, into 90's reports/B1/
  drive.py keep 90 B1 --keep "lessons.md: Handover: B2 resumes from it"   and one more file, with its reason
  drive.py batch 90 B1 <<'EOF'     what finished B1 left, stale lines and stand-ins, waiting for the next stage's close
  drive.py close 90 B <<'EOF'      B's summary as said in chat, into summaries/B.md, then B closed
  drive.py end 90                  the drive ended, once its end holds
  drive.py show 90                 the finish list, the drive, then where it stands
  drive.py finish 90 <<'EOF'       each line I agreed joins the finish list, red
  drive.py green 90 2 <<'EOF'      line 2 green, its proof on stdin
  drive.py out 90 2 <<'EOF'        line 2 ruled out, my words on stdin
  drive.py point 90 A A1           a pause point after stage A, and after mission A1

A pause point fires by itself. Once its stage is closed, or its mission's
work kept, the next verb pauses the drive there, says what finished, and
exits lib/drive.py's PAUSED. "Resume the drive." goes on past it.

The drive itself is lib/drive.py's file. Every verb but keep ends on where
the drive stands, and its next step, read from the plan and the drive.

A session's work is kept before its stop, while its folder stands. keep
refuses a mission whose session already stopped, since its number may
run another session by now.

The end names what still holds it: an open stage, a running session, work
not kept, a red finish line. A stage closes once none of its sessions
runs, and never opens the next. A stage's pause point, until passed,
holds every later stage.

A team another seat's drive launched reports to it: close and end first
tell its lead to type into that seat's pane, named by driver(). The points
waiting move into one file at each close, for its thinker's pane.

A drive over teams: its record sits in the driver's drive folder,
lib/drive.py's home(), as drive.json.

  drive.py take 30 05              driver 30 takes the plan of teams thinker 05 wrote, and it runs
  drive.py take 50 05              team 50 takes the plan 05 wrote for it, once 50 is claimed
  drive.py row 05 50               team 50's row, alone on 05's launch page, for schedule.py fire
  drive.py resume 05               "Resume the drive." past a pause point before a team
  drive.py chain 01 05             a row of teams with no driver: 01, my advisor's seat, holds its record
  drive.py seat 01 50              team 50's plan, put in seat 50's own folder before anyone claims it
  drive.py next 40                 team 40's lead: the next team's red lines, or its row, on 40's own page
  drive.py thinker 50              the seat team lead 50 types a behaviour no rule settles into
  drive.py thinker 30 06           06 answers driver 30's drive now, in its thinker's place
  drive.py end 05                  the drive marked ended; a driver's, only on its thinker's word
  drive.py revise 05               a plan's revision opened beside its drive, its plan copied first
  drive.py revised 05              the revision closed on its three proofs, and when kept
  drive.py unrevise 05             a revision I give up, before a driver takes the plan: its copy back

take tells its two forms apart by the plan waiting: one 05 wrote for
seat 50 is a team's take; a plan of teams in 05's folder is a driver's,
and moves into the driver's folder with each waiting team's. Teams in a
row run with no driver: a row's first message is "/team-drive take NN".

knowledge/0010-playbook/0011-teams/teams-protocols/protocol-revising-a-plan.md
rules a revision. The drive itself:
knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/."""

plan_page = page.tool("plan-page")
# tools/needs.py reads stopped and checked the Plan page's way.
needs_tool = page.tool("needs")

# The verbs of a drive over teams, and take's second form: take 50 05.
TEAM_VERBS = ("row", "seat", "next", "chain", "thinker", "revise", "revised", "unrevise")
TEAMS = "teams.json"
CHOICES = ("account", "model", "effort")
# A mission carrying this mark stops mid-drive to ask.
NOT_RULED = re.compile(r"\bnot ruled\b", re.I)
# The thinker's word ending its drive, as it types it into its driver's pane.
ENDS = "Session {}, my thinker, ends the drive."
# The plan as revise found it, beside it: what unrevise puts back.
COPY = "revision-copy"
# What a plan is in its session's folder, beside its drive folder. The drive's own folder goes back last: it holds the open record.
PARTS = (TEAMS, plans.PLAN, "launch.json", "missions")
VERDICTS = ("unchanged", "edited", "new", "moved", "dropped")
# A verdict saying the revision changed its mission: it takes a proof.
CHANGED = ("edited", "new", "moved")
# What the whole read found of a mission, kept from one revision to the next.
READ = ("flows", "neighbours")


def stages(nn: str) -> list:
    """The plan, as (stage, [(mission, stopped)]), each mission with the session it became."""
    held, live = registry.entries(), registry.claude_records()
    out = []
    p = plans.plan(nn)
    for i, s in enumerate(p.get("stages", [])):
        ms = [{**m, **plans.found(m, held, nn)} for m in s.get("missions", [])]
        out.append((plans.stage(p, i), [(m, plan_page.state(m, held, live, None)[2] == " done") for m in ms]))
    return out


def tags(ms: list) -> str:
    """Each mission's id, as lib/plans.py's tag() names it, joined by commas."""
    return ", ".join(plans.tag(m) for m in ms)


def coming(nn: str, m: dict) -> bool:
    """Whether queued mission M, with no session yet, is on its way."""
    # Its session claims a number seconds after its launch.
    if any(r.get("kind") != "browser" and registry.kebab(str(r.get("name", ""))) == registry.kebab(m["name"])
           and not str(r.get("status", "")).startswith("failed") for r in plan_page.launcher.read(nn)):
        return True
    try:
        return time.time() - time.mktime(time.strptime(m["queued"], plan_page.STAMP)) < registry.CLAIM
    except ValueError:
        return False


def sends(nn: str, live: list) -> str:
    """Each unsent answer the team lead sends before the wait, by the Plan page's need(), or ""."""
    held = registry.entries()
    got = [f"{m['id']}'s answer" for m in live if plan_page.need(nn, m, held) == "send"]
    return f"send {' and '.join(got)}, through `team-drive` Step 3, then " if got else ""


def finish_lines(nn: str) -> list:
    """The finish list, numbered, its state beside each line, with its proof or my words."""
    return [f"{i} · {l['state']} · {l['line']}" + (f" · {l['said']}" if l.get("said") else "")
            for i, l in enumerate(plans.plan(nn).get("finish", []), 1)]


def finish_count(nn: str) -> list:
    """How many of the list's lines are green, those ruled out uncounted. No list says nothing."""
    left = [l for l in plans.plan(nn).get("finish", []) if l["state"] != "out"]
    return [f"Finish list: {sum(l['state'] == 'green' for l in left)} of {len(left)} green."] if left else []


def stands(nn: str, d: dict, resumed: bool = False) -> list:
    """Where the drive stands, then its next step, one line each."""
    said = [f"Drive: {d.get('drive') or 'nothing'}, {d.get('state') or 'not taken'}."] + finish_count(nn)
    if d.get("state") == "paused":
        return said + ['Next: nothing launches or stops until "Resume the drive."']
    if not drive.driving(d):
        return said
    first = "handle each finish that came while paused, by the states, then " if resumed else ""
    wait = lambda live, pre="": (f"Next: {first}{pre}{sends(nn, live)}"
                                 f"wait on {' '.join(plans.tag(m) for m in live)}.")
    plan, keys = stages(nn), drive.words(d)
    if drive.PLAN not in keys:
        held = [(m, gone) for at, ms in plan for m, gone in ms if at in keys or m["id"] in keys]
        live = [m for m, gone in held if m.get("session") and not gone]
        said += [f"{m['id']} has no session yet." for m, _ in held if not m.get("session")]
        if not live:
            return said + ["Every session it drives has stopped.", "Next: end the drive."]
        return said + [f"It drives {tags(live)}.", wait(live)]
    p = plans.plan(nn)
    stopped, checked = needs_tool.seen(nn, p)
    wrong = needs.faults(p, nn, stopped)
    if wrong:
        return said + wrong + [f"Next: name each need, or place each mission, through `team-stages`, "
                               f"until python3 .claude/tools/needs.py check {nn} passes."]
    live = [m for _, ms in plan for m, gone in ms if m.get("session") and not gone]
    on_way = [m["id"] for _, ms in plan for m, _ in ms if m.get("queued") and not m.get("session") and coming(nn, m)]
    back = revision.holds(nn, p)
    ready = [k for k in needs.ready(p, stopped, checked, d["passed"]) if k not in on_way and k not in back]
    waiting = [(m["id"], needs.waits(p, m["id"], stopped, checked, d["passed"]) + ([back[m["id"]]] if m["id"] in back else []))
               for _, ms in plan for m, _ in ms if not m.get("session") and m["id"] not in ready + on_way]
    unchecked = [(k, c) for k, cs in waiting for c in cs if c.endswith("stopped, unchecked")]
    shut = next((at for at, ms in plan if all(gone for _, gone in ms) and at not in d["closed"]), "")
    said += ([f"Ready, with no session yet: {' '.join(ready)}."] if ready else []) + (
        [f"On its way, no number claimed yet: {' '.join(on_way)}."] if on_way else []) + [
        f"It runs {tags(live)}." if live else "Nothing runs."]
    said += [f"{k} waits: {c}." for k, c in unchecked]
    if shut:
        said.append(f"Stage {shut} has stopped.")
    one = len(ready) == 1
    steps = ([f"launch {' '.join(ready)} while {'a seat is' if one else 'seats are'} free: write "
              f"{'its mission' if one else 'each mission'}, queue {'it' if one else 'them'}, fire the launch page"]
             if ready else []) + ([f"wait for {' '.join(on_way)} to claim a number"] if on_way else []) + (
        [f"close stage {shut}"] if shut else []) + [
        f"bring me {k}'s wait, that turn: check {c.split()[0]}'s kept work again, launch {c.split()[0]} "
        f"again, or my word removes that need" for k, c in unchecked] + (
        [f"hold {' and '.join(back)} until the open revision closes, through `drive.py revised`"]
        if back else [])
    if live:
        return said + [wait(live, "".join(f"{s}, then " for s in steps))]
    if steps:
        return said + [f"Next: {first}{', then '.join(steps)}."]
    if all(gone for _, ms in plan for _, gone in ms):
        return said + ["Every stage is closed.", "Next: end the plan."]
    return said + [f"{k} waits: {c}." for k, cs in waiting for c in cs] + [
        "Next: bring me each wait above, that turn."]


def kept(nn: str, m: dict) -> bool:
    """Whether mission M's work sits in its report folder: its session's transcript, or another company's AI's report."""
    # Another company's AI keeps no transcript here: its report.md is its finish, as lib/finish.py reads it.
    name = drive.REPORT if m.get("ai") else f"transcript-{m['session']}.md"
    return os.path.isfile(os.path.join(drive.report(nn, m["id"]), name))


def holds(nn: str, d: dict) -> list:
    """Everything holding the drive's end. None means it holds."""
    keys = drive.words(d)
    whole = drive.PLAN in keys
    out = []
    for at, ms in stages(nn):
        mine = [(m, gone) for m, gone in ms if whole or at in keys or m["id"] in keys]
        out += [f"{plans.tag(m)} has not stopped." for m, gone in mine if m.get("session") and not gone]
        out += [f"{m['id']} never launched." for m, _ in mine if not m.get("session")]
        if whole and at not in d["closed"]:
            out.append(f"Stage {at} is not closed.")
        # Work and summaries are the drive's to keep only for what it ran.
        # A stage closed before the plan was taken was mine.
        if (at in d["closed"] and d["closed"][at] >= d["taken"]) if whole else mine:
            out += [f"{m['id']}'s work is not in {os.path.relpath(drive.report(nn, m['id']), registry.ROOT)}/."
                    for m, _ in mine if m.get("session") and not kept(nn, m)]
            if whole and not os.path.isfile(drive.summary(nn, at)):
                out.append(f"Stage {at}'s summary is not in "
                           f"{os.path.relpath(drive.summary(nn, at), registry.ROOT)}.")
    if whole:
        out += [f"Finish line {i} is red: {l['line']}"
                for i, l in enumerate(plans.plan(nn).get("finish", []), 1) if l["state"] == "red"]
    return out


def reached(nn: str, d: dict) -> tuple:
    """The drive, paused at the first pause point reached and not passed, with what to say of it."""
    # Only a drive of the plan closes a stage; a mission's point holds in any drive holding it.
    if d.get("state") != "running":
        return d, []
    keys = drive.words(d)
    whole = drive.PLAN in keys
    p = plans.plan(nn)
    for i, s in enumerate(p.get("stages", [])):
        at = plans.stage(p, i)
        due = [(at, f"stage {at}", os.path.relpath(drive.summary(nn, at), registry.ROOT))
               ] if whole and s.get("pause") and at in d["closed"] else []
        due += [(m["id"], m["id"], os.path.relpath(drive.report(nn, m["id"]), registry.ROOT) + "/")
                for m in s.get("missions", []) if m.get("pause") and m.get("session") and kept(nn, m)
                and (whole or at in keys or m["id"] in keys)]
        for point, name, look in due:
            if point not in d["passed"]:
                done = [m["id"] for _, ms in stages(nn) for m, gone in ms if gone] + [
                    m["id"] for m in s.get("missions", []) if m.get("session") and kept(nn, m)]
                return drive.reach(nn, point), [
                    f"Pause point reached: after {name}. Nothing new launches.",
                    f"Finished: {', '.join(dict.fromkeys(done))}. Look at {look}."]
    return d, []


# ---- a drive over teams: its record, its plans, its launches, its revision ----------

def rel(p: str) -> str:
    return os.path.relpath(p, registry.ROOT)


def load(p: str) -> dict:
    try:
        with open(p) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def write(p: str, d: dict) -> None:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    os.replace(p + ".tmp", p)


def stamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def record_path(nn: str) -> str:
    return os.path.join(drive.home(nn), drive.FILE)


def driver(nn: str) -> str:
    """The seat whose drive launched team NN, while that session or its successor holds it, or ""."""
    return drive.driver(nn)


def chained(dd: str) -> bool:
    """Whether DD's seat holds a row of teams with no driver."""
    return bool(drive.record(dd).get("chain"))


def plans_of(nn: str) -> list:
    """Each plan the drive runs, as (whose, stages.json path, plan): the driver's, then each team's."""
    out = []
    own = os.path.join(registry.folder(nn), plans.PLAN)
    if os.path.isfile(own):
        out.append((f"Session {nn}'s plan", own, load(own)))
    for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []):
        launched = os.path.join(registry.folder(t["seat"]), plans.PLAN)
        p = launched if os.path.isfile(launched) else os.path.join(drive.home(nn), t["seat"], plans.PLAN)
        out.append((f"Team {t['seat']}'s plan", p, load(p)))
    return out


def missions(p: dict) -> list:
    return [m for s in p.get("stages", []) for m in s.get("missions", [])]


def check_plans(nn: str) -> list:
    held = plans_of(nn)
    if not held:
        return [f"Session {nn} holds no plan: write its stages.json, or its teams.json for several teams."]
    out = []
    for whose, path, p in held:
        if not missions(p):
            out.append(f"{whose} is not written: {rel(path)} holds no mission.")
            continue
        # Every plan runs by need: lib/needs.py refuses a kind, and a later
        # mission naming no need. Nothing of a plan held here has stopped.
        out += [f"{whose}: {w}" for w in needs.faults(p, os.path.basename(os.path.dirname(path)))]
        if not p.get("finish"):
            out.append(f"{whose} holds no finish list: keep it through `drive.py finish`.")
    for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []):
        if t.get("waits") and not t.get("launch"):
            out.append(f"Team {t['seat']} waits on teams {', '.join(t['waits'])}, with no launch list: "
                       f"keep one through `teams.py wait`.")
    return out


def check_missions(nn: str) -> list:
    out = []
    for whose, _, p in plans_of(nn):
        for m in missions(p):
            if m.get("session"):
                continue
            try:
                with open(os.path.join(registry.ROOT, m.get("file", ""))) as f:
                    body = f.read()
            except OSError:
                body = ""
            if not body:
                out.append(f"{whose}: {m['id']}'s mission is not written: {m.get('file') or 'no file named'}.")
            elif body.splitlines()[0].rstrip().endswith("· notes"):
                out.append(f"{whose}: {m['id']}'s mission is still notes: write it whole, through `team-mission`.")
            for i, line in enumerate(body.splitlines(), 1):
                if NOT_RULED.search(line):
                    out.append(f"{whose}: {m['id']}'s mission marks a point not ruled, on line {i}: "
                               f"send it in a wave, then write my ruling in its place.")
            path = os.path.join(registry.ROOT, objectives_path(m.get("file", ""), m["id"]))
            if not os.path.isfile(path):
                out.append(f"{whose}: {m['id']} has no objectives file: {rel(path)}.")
    return out


def launches(nn: str) -> list:
    """Each launch the drive makes, as (what, its row): unlaunched missions, then unlaunched teams."""
    out = []
    for whose, path, p in plans_of(nn):
        page_rows = load(os.path.join(os.path.dirname(path), "launch.json")).get("rows", [])
        found = lambda mid: next((r for r in page_rows if isinstance(r, dict) and r.get("mission") == mid), None)
        out += [(f"{whose}: {m['id']}", found(m["id"])) for m in missions(p) if not m.get("session")]
    for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []):
        if not os.path.isfile(os.path.join(registry.folder(t["seat"]), registry.RECORD)):
            out.append((f"Team {t['seat']}'s row", t))
    return out


def check_launches(nn: str) -> list:
    """Each launch names its model and effort, and any account I named is this Mac's and fits its model."""
    out = []
    for what, c in launches(nn):
        if c is None:
            out.append(f"{what} has no row on its launch page: run `schedule.py plan`.")
            continue
        left = [k for k in CHOICES if k != "account" and not c.get(k)]
        if left:
            out.append(f"{what} names no {' and no '.join(left)}.")
        elif not c.get("account"):
            continue
        elif str(c["account"]) not in accounts.KNOWN:
            out.append(f"{what} names account {c['account']}, which this Mac does not hold.")
    return out


def check_waves(nn: str) -> list:
    seats = [nn] + [t["seat"] for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", [])
                    if os.path.isdir(registry.folder(t["seat"]))]
    out = []
    for s in seats:
        k, _, _ = waves.open_wave(s)
        if k:
            out.append(f"Session {s}'s wave {k} is open: send it, or close it.")
    return out


# The plan's own lines a revision closes on, its third proof.
LINES = (("Every plan written", check_plans), ("Every mission written", check_missions),
         ("Every launch's row, model and effort set", check_launches), ("Every wave sent", check_waves))


def plan_check(nn: str) -> tuple:
    """Each of the plan's lines, holding or with its gaps. Whether every line holds."""
    out, every = [], True
    for title, run in LINES:
        gaps = run(nn)
        every &= not gaps
        out.append(f"{title}: {'fails' if gaps else 'holds'}.")
        out += [f"  {g}" for g in gaps]
    return out, every


def holder(nn: str) -> str:
    """The seat holding the plan NN's open revision revises: the driver that took it, or NN."""
    return str(revision.record(nn).get("drive") or nn)


def driven(nn: str) -> bool:
    """Whether NN's plan is already driven: a driver took it, its drive started, or a mission launched."""
    return (holder(nn) != nn or os.path.isfile(record_path(nn))
            or any(m.get("session") for _, _, p in plans_of(nn) for m in missions(p)))


def named(nn: str) -> list:
    """Each mission of each plan NN's revision revises, as it names it: a team's carries its seat, as 30-A1."""
    nn = holder(nn)
    own = os.path.join(registry.folder(nn), plans.PLAN)
    return [("" if path == own else os.path.basename(os.path.dirname(path)) + "-") + m["id"]
            for _, path, p in plans_of(nn) for m in missions(p)]


def rows(nn: str) -> dict:
    """The revision's row of each mission, by its name."""
    got = revision.record(nn).get("missions")
    return {k: v for k, v in got.items() if isinstance(v, dict)} if isinstance(got, dict) else {}


def unproven(nn: str) -> tuple:
    """What NN's revision still lacks, as (verdicts, proofs), one line each."""
    verdicts, proofs = [], []
    held = rows(nn)
    for mid in named(nn):
        row_of = held.get(mid, {})
        if row_of.get("verdict") not in VERDICTS:
            verdicts.append(f"{mid} holds no verdict: one of {', '.join(VERDICTS)}.")
        elif row_of["verdict"] == "dropped":
            verdicts.append(f"{mid} is dropped, and still in its plan.")
        elif not str(row_of.get("line", "")).strip():
            verdicts.append(f"{mid} is {row_of['verdict']}, and quotes no line it rests on.")
        elif row_of["verdict"] in CHANGED and not str(row_of.get("proof", "")).strip():
            proofs.append(f"{mid} is {row_of['verdict']}, with no proof: its fresh read against its rule.")
    return verdicts, proofs


def plan_at(nn: str, seat: str) -> str:
    """The folder holding team SEAT's plan before its launch: NN's own, or SEAT's."""
    own = registry.folder(seat)
    return own if registry.planned(seat) == nn else os.path.join(drive.home(nn), seat)


def row(nn: str, seat: str, at: str = "") -> tuple:
    """Team SEAT's row, alone on AT's or NN's launch page: what to say, and whether a pause point held it."""
    at = at or nn
    import launch  # its iTerm imports cost a second, so only a row loads it
    t = next((t for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []) if t["seat"] == seat), None)
    if not t:
        sys.exit(f"No team sits at {seat} in session {nn}'s plan of teams.")
    if not os.path.isfile(os.path.join(plan_at(nn, seat), plans.PLAN)):
        sys.exit(f"Team {seat}'s plan is not in {rel(plan_at(nn, seat))}/.")
    d = drive.record(nn)
    if d.get("state") == "paused":
        sys.exit(f"The drive is paused before team {d.get('at')}: nothing launches until \"Resume the drive.\"")
    if t.get("pause") and seat not in d.get("passed", []):
        write(record_path(nn), {**d, "state": "paused", "at": seat, "passed": d.get("passed", []) + [seat]})
        done = [f"team {x['seat']}" for x in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", [])
                if drive.read(x["seat"]).get("state") == "ended"]
        return (f"Pause point reached: before team {seat} launches. Nothing new launches.\n"
                f"Finished: {', '.join(done) or 'no team yet'}. Look at each team's report.md.\n"
                f"Next: tell me so, then wait. \"Resume the drive.\" → `drive.py resume {nn}`, "
                "then this row again."), True
    with launch.LOCK:
        if launch.read(at):
            sys.exit(f"Session {at}'s launch page holds rows: fire or clear them first.")
        launch.save(at, [{"n": seat, "name": t["name"], "message": f"/team-drive take {nn}",
                          **{k: str(t[k]) for k in CHOICES if t.get(k)}}])
    return (f"Team {seat}'s row is on session {at}'s launch page. "
            f"Next: `python3 .claude/tools/schedule.py fire {at}`."), False


def next_team(ss: str) -> tuple:
    """Lead SS's next team: its row on SS's page once its list holds no red, else each red line; and the exit."""
    nn = driver(ss)
    if not nn or not chained(nn):
        sys.exit(f"Session {ss} leads no team of a row with no driver.")
    teams = load(os.path.join(registry.folder(nn), TEAMS)).get("teams", [])
    waiting = [t for t in teams if t.get("launch") and registry.planned(t["seat"]) == nn]
    if not waiting:
        return [f"No team waits after session {ss}'s. The row ends on session {ss}'s thinker's word."], 0
    t = waiting[0]
    red = [(k, l["line"]) for k, l in enumerate(t["launch"], 1) if l["state"] == "red"]
    if red:
        return [f"Team {t['seat']} waits on {len(red)} red line{'s' if len(red) != 1 else ''}. Run each command; "
                f"once it prints what the line says, mark it: `python3 .claude/tools/teams.py green {nn} {t['seat']} K`, "
                "its output on stdin. Then run next again.",
                *[f"  {k}. {line}" for k, line in red]], 1
    said, paused = row(nn, t["seat"], ss)
    return [said], drive.PAUSED if paused else 0


def advise(verb: str, *args) -> None:
    """My advisor's list, kept by the drive itself, through advisor-page.py; a failure prints one line."""
    try:
        getattr(page.tool("advisor-page"), verb)(*args)
    except Exception as e:
        print(f"My advisor's list did not change: {e}. The drive goes on.")


def unlaunched(p: dict) -> dict:
    """Plan P with each mission unlaunched: no queue stamp, no session."""
    for m in missions(p):
        for k in ("queued", "session", "title"):
            m.pop(k, None)
    return p


def team_take(seat: str, nn: str) -> list:
    """Team SEAT takes the plan NN wrote for it, moved into SEAT's folder; its lead joins my advisor's list."""
    src, dst = os.path.join(drive.home(nn), seat), registry.folder(seat)
    there = registry.planned(seat) == nn
    if not there and not os.path.isfile(os.path.join(src, plans.PLAN)):
        sys.exit(f"Session {nn} holds no plan for team {seat}.")
    if not os.path.isfile(os.path.join(dst, registry.RECORD)):
        sys.exit(f"Seat {seat} is not claimed yet.")
    if there:
        # The plan waited in the seat's own folder: it is the team's from now.
        write(os.path.join(dst, plans.PLAN), unlaunched(load(os.path.join(dst, plans.PLAN))))
        os.remove(os.path.join(dst, registry.PLANNED))
        return taken_by(seat, nn)
    if os.path.exists(os.path.join(dst, plans.PLAN)):
        sys.exit(f"Session {seat} already holds a plan.")
    old, new = rel(src) + "/", rel(dst) + "/"
    for here, _, files in os.walk(src):
        for name in files:
            frm = os.path.join(here, name)
            to = os.path.join(dst, os.path.relpath(frm, src))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(frm) as f:
                body = f.read().replace(old, new)
            if name == plans.PLAN:
                body = json.dumps(unlaunched(json.loads(body)), indent=1) + "\n"
            with open(to, "w") as f:
                f.write(body)
    shutil.rmtree(src)
    return taken_by(seat, nn)


def taken_by(seat: str, nn: str) -> list:
    """Team SEAT's plan, taken: its record names NN, and its lead joins my advisor's list."""
    # NN's team list keeps the lead's session beside its seat, so a new session on that
    # seat is never NN's team: registry.driver_of().
    write(record_path(seat), {**drive.driven_by(nn), "started": stamp()})
    teams = os.path.join(registry.folder(nn), TEAMS)
    got = load(teams)
    sid = (registry.entries().get(seat) or {}).get("session_id", "")
    if sid and any(t.get("seat") == seat for t in got.get("teams", [])):
        write(teams, {**got, "teams": [{**t, "session": sid} if t.get("seat") == seat else t
                                       for t in got["teams"]]})
    advise("join", [seat], nn)
    p = plans.plan(seat)
    return [f"Team {seat} holds its plan: {len(p.get('stages', []))} stages, {len(missions(p))} missions.",
            f"Next: `python3 .claude/tools/drive.py take {seat} plan`."]


def drive_from(dd: str, mm: str) -> list:
    """Driver DD takes the drive thinker MM prepared, its plans moved into DD's folder."""
    # An open revision's record stays with MM, its writer, and notes DD, where its plan now sits.
    teams, src, dst = os.path.join(registry.folder(mm), TEAMS), drive.home(mm), drive.home(dd)
    r = revision.record(mm)
    stays = {drive.FILE, revision.FILE} if r.get("state") == "open" else {drive.FILE}
    if not os.path.isfile(teams):
        sys.exit(f"Session {mm} holds no plan of teams.")
    if not os.path.isfile(os.path.join(registry.folder(dd), registry.RECORD)):
        sys.exit(f"Seat {dd} is not claimed yet.")
    if os.path.exists(os.path.join(registry.folder(dd), TEAMS)) or os.path.exists(dst):
        sys.exit(f"Session {dd} already holds a drive.")
    old, new = rel(src) + "/", rel(dst) + "/"
    moved = [(teams, os.path.join(registry.folder(dd), TEAMS))]
    for here, _, files in os.walk(src):
        moved += [(os.path.join(here, name), os.path.join(dst, os.path.relpath(os.path.join(here, name), src)))
                  for name in files if here != src or name not in stays]
    for frm, to in moved:
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(frm) as f:
            body = f.read().replace(old, new)
        with open(to, "w") as f:
            f.write(body)
    os.remove(teams)
    if revision.FILE in stays:
        write(os.path.join(src, revision.FILE), {**r, "drive": dd})
        for name in set(os.listdir(src)) - {revision.FILE}:
            gone = os.path.join(src, name)
            shutil.rmtree(gone) if os.path.isdir(gone) else os.remove(gone)
    else:
        shutil.rmtree(src, ignore_errors=True)
    write(record_path(dd), {"started": stamp(), "state": "running", "thinker": mm})
    advise("join", [mm, dd], dd)
    n = len(load(os.path.join(registry.folder(dd), TEAMS)).get("teams", []))
    return [f"Session {dd} drives {n} team{'s' if n != 1 else ''}, prepared by session {mm}, its thinker.",
            f"Next: `python3 .claude/tools/teams.py show {dd}`, then each team waiting on nothing: its row, then its fire."]


def moved_text(body: str, pairs: list) -> str:
    for old, new in pairs:
        body = body.replace(old, new)
    return body


def seat_plan(nn: str, seat: str) -> list:
    """Team SEAT's plan moved from NN's folder into SEAT's own, before anyone claims SEAT."""
    src, dst = os.path.join(drive.home(nn), seat), registry.folder(seat)
    if registry.planned(seat) == nn and not os.path.isdir(src):
        return [f"Team {seat}'s plan already sits in {rel(dst)}/."]
    if not os.path.isfile(os.path.join(src, plans.PLAN)):
        sys.exit(f"Session {nn} holds no plan for team {seat}.")
    if not any(t["seat"] == seat for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", [])):
        sys.exit(f"No team sits at {seat} in session {nn}'s plan of teams.")
    if os.path.exists(os.path.join(dst, registry.RECORD)) or registry.work(seat):
        sys.exit(f"Seat {seat}'s folder is not empty. Nothing moved.")
    os.makedirs(dst, exist_ok=True)
    registry.write_whole(os.path.join(dst, registry.PLANNED), nn + "\n")
    old, new = rel(src) + "/", rel(dst) + "/"
    for here, _, files in os.walk(src):
        for name in files:
            frm = os.path.join(here, name)
            to = os.path.join(dst, os.path.relpath(frm, src))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(frm) as f:
                body = moved_text(f.read(), [(old, new)])
            with open(to, "w") as f:
                f.write(body)
    shutil.rmtree(src)
    # Another team's plan, and the record's own files, name this one's old place too.
    others = [plan_at(nn, t["seat"]) for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", [])
              if registry.planned(t["seat"]) == nn and t["seat"] != seat]
    for top in [drive.home(nn), *others]:
        for here, _, files in os.walk(top):
            for name in files:
                with open(os.path.join(here, name), "rb") as f:
                    raw = f.read()
                if old.encode() in raw:
                    with open(os.path.join(here, name), "wb") as f:
                        f.write(raw.replace(old.encode(), new.encode()))
    p = load(os.path.join(dst, plans.PLAN))
    return [f"Team {seat}'s plan sits in {rel(dst)}/: {len(missions(p))} missions. Nobody holds seat {seat} yet."]


def chain(aa: str, mm: str) -> list:
    """Seat AA, my advisor's, holds a row of teams with no driver, moved there from MM's folder."""
    teams, src, dst = os.path.join(registry.folder(mm), TEAMS), drive.home(mm), drive.home(aa)
    if not os.path.isfile(teams):
        sys.exit(f"Session {mm} holds no plan of teams.")
    if not os.path.isfile(os.path.join(registry.folder(aa), registry.RECORD)):
        sys.exit(f"Seat {aa} is not claimed yet.")
    if os.path.exists(os.path.join(registry.folder(aa), TEAMS)) or os.path.exists(dst):
        sys.exit(f"Session {aa} already holds a drive.")
    if revision.record(mm).get("state") == "open":
        sys.exit(f"Session {mm}'s revision is open: close it first.")
    was = load(os.path.join(src, drive.FILE))
    old, new = rel(src) + "/", rel(dst) + "/"
    held = [(teams, os.path.join(registry.folder(aa), TEAMS))]
    for here, _, files in os.walk(src):
        held += [(os.path.join(here, n), os.path.join(dst, os.path.relpath(os.path.join(here, n), src)))
                 for n in files if not (here == src and n == drive.FILE)]
    for frm, to in held:
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(frm, "rb") as f:
            raw = f.read()
        try:
            raw = moved_text(raw.decode(), [(old, new)]).encode()
        except UnicodeDecodeError:
            pass
        with open(to, "wb") as f:
            f.write(raw)
    os.remove(teams)
    shutil.rmtree(src)
    write(record_path(aa), {
        "started": was.get("started") or stamp(), "state": was.get("state", "running"), "chain": True,
        "thinker": str(was.get("thinker") or mm), **({"answers": str(was["answers"])} if was.get("answers") else {})})
    # Each team's lead, and each plan waiting in its own seat, names this seat from now.
    for t in load(os.path.join(registry.folder(aa), TEAMS)).get("teams", []):
        s = t["seat"]
        if drive.record(s).get("by") == mm:
            write(record_path(s), {**drive.record(s), **drive.driven_by(aa)})
        if registry.planned(s) == mm:
            registry.write_whole(os.path.join(registry.folder(s), registry.PLANNED), aa + "\n")
    advise("join", [aa, str(was.get("answers") or was.get("thinker") or mm)], aa)
    n = len(load(os.path.join(registry.folder(aa), TEAMS)).get("teams", []))
    return [f"Session {aa} holds a row of {n} teams with no driver. Its thinker stays session "
            f"{was.get('answers') or was.get('thinker') or mm}.",
            f"Next: `seat {aa} SS` for each team not launched, then the first one's row, for my press."]


def answers(dd: str, mm: str) -> list:
    """Session MM answers driver DD's drive from now on, in its thinker's place, kept as "answers"."""
    d = drive.record(dd)
    was = str(d.get("answers") or d.get("thinker") or "")
    if not was:
        sys.exit(f"Session {dd} drives no drive a thinker prepared.")
    if not os.path.isfile(os.path.join(registry.folder(mm), registry.RECORD)):
        sys.exit(f"Seat {mm} is not claimed yet.")
    write(record_path(dd), {**d, "answers": mm})
    advise("join", [mm], dd)
    return [f"Session {mm} is session {dd}'s thinker now, in place of session {was}." if mm != was
            else f"Session {mm} is session {dd}'s thinker already."]


def revise(nn: str) -> list:
    """NN's revision, opened beside its drive: its plan copied first, then its record written open."""
    r = revision.record(nn)
    if r.get("state") == "open":
        return [f"Session {nn}'s revision is already open, since {r.get('opened')}. Nothing changed."]
    if not plans_of(holder(nn)):
        sys.exit(f"Session {nn} holds no plan to revise.")
    folder, copy = registry.folder(nn), os.path.join(registry.folder(nn), COPY)
    shutil.rmtree(copy, ignore_errors=True)
    os.makedirs(copy)
    for part in (*PARTS, os.path.basename(drive.home(nn))):
        src = os.path.join(folder, part)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(copy, part), dirs_exist_ok=True)
        elif os.path.isfile(src):
            shutil.copy2(src, os.path.join(copy, part))
    write(os.path.join(drive.home(nn), revision.FILE), {
        "state": "open", "opened": stamp(), **({"since": r["closed"]} if r.get("closed") else {}),
        "copied": sorted(p for p in os.listdir(copy)),
        "missions": {k: {f: v[f] for f in READ if f in v} for k, v in rows(nn).items()}})
    since = f" Study only what changed since {r['closed']}, when the last one closed." if r.get("closed") else ""
    return [f"Session {nn}'s revision is open. Its plan's copy is {rel(copy)}/.{since}",
            f"Its drive runs on. Until `drive.py revised {nn}`, only a mission reading unchanged, "
            f"with every mission it needs unchanged, launches.",
            f"Its record is {rel(os.path.join(drive.home(nn), revision.FILE))}: one row per mission, {len(named(nn))} today."]


def revised(nn: str) -> list:
    """NN's revision, closed on its three proofs, its close time kept."""
    r = revision.record(nn)
    if r.get("state") != "open":
        sys.exit(f"Session {nn} holds no open revision.")
    verdicts, proofs = unproven(nn)
    failing, every = plan_check(holder(nn))
    failing = [l.strip() for l in failing if l.endswith(": fails.") or l.startswith("  ")]
    # Once a driver holds the plan, the check reads its waves: the plan's writer's own are read here.
    left = check_waves(nn) if holder(nn) != nn else []
    if left:
        failing, every = failing + ["Every wave of the plan's writer sent: fails.", *left], False
    out = []
    for title, gaps in (("Every mission holds its verdict", verdicts), ("Every changed mission is proven", proofs),
                        ("The plan's check holds", [] if every else failing)):
        out.append(f"{title}: {'fails' if gaps else 'holds'}.")
        out += [f"  {g}" for g in gaps]
    if verdicts or proofs or not every:
        print("\n".join(out))
        sys.exit("Not closed: fix each line that fails, then run it again. Nothing was written.")
    held = rows(nn)
    changed = sum(held[m]["verdict"] in CHANGED for m in named(nn))
    write(os.path.join(drive.home(nn), revision.FILE), {**{k: v for k, v in r.items() if k != "copied"},
                                                        "state": "closed", "closed": stamp()})
    shutil.rmtree(os.path.join(registry.folder(nn), COPY), ignore_errors=True)
    return out + [f"Session {nn}'s revision is closed: {len(named(nn))} missions hold their verdict, "
                  f"{changed} changed and proven. "
                  + ("Each mission it held back launches once ready." if driven(nn) else "A driver may take the plan.")]


def unrevise(nn: str) -> list:
    """A revision I give up: NN's plan back as its copy, part by part."""
    # The drive's folder goes last, so a run cut short still reads open and goes on. A plan a
    # driver took is never lifted: its copy would write over launched work.
    r = revision.record(nn)
    if r.get("state") != "open":
        sys.exit(f"Session {nn} holds no open revision.")
    if driven(nn):
        sys.exit(f"Refused: session {nn}'s plan is driven, by session {holder(nn)}. Its copy would write over "
                 f"launched work. Close it through `drive.py revised {nn}`. Nothing changed.")
    folder, copy = registry.folder(nn), os.path.join(registry.folder(nn), COPY)
    if not os.path.isdir(copy):
        sys.exit(f"Session {nn}'s revision kept no copy of its plan: {rel(copy)}/ is gone. Nothing changed.")
    kept_read = {k: {f: v[f] for f in READ if f in v} for k, v in rows(nn).items()
                 if v.get("verdict") in (None, "", "unchanged")}
    home = os.path.basename(drive.home(nn))
    parts = (*PARTS, home)
    copied = r.get("copied") if isinstance(r.get("copied"), list) else [p for p in parts if os.path.exists(os.path.join(copy, p))]
    for part in parts:
        here, there = os.path.join(folder, part), os.path.join(copy, part)
        if part in copied and not os.path.exists(there):
            continue  # put back by a run cut short
        if os.path.isdir(here):
            shutil.rmtree(here)
        elif os.path.exists(here):
            os.remove(here)
        if os.path.exists(there):
            os.replace(there, here)
    shutil.rmtree(copy, ignore_errors=True)
    before = load(os.path.join(drive.home(nn), revision.FILE))
    earlier = before.get("missions") if isinstance(before.get("missions"), dict) else {}
    if kept_read or before:
        write(os.path.join(drive.home(nn), revision.FILE), {
            **before, "state": "lifted", "lifted": stamp(),
            "missions": {**earlier, **{k: v for k, v in kept_read.items() if v}}})
    return [f"Session {nn}'s plan is as its revision found it. Nothing holds it.",
            f"Kept: the read of {sum(bool(v) for v in kept_read.values())} missions it never changed."]


def record_holds(nn: str) -> str:
    """What still holds driver NN's drive open, in one sentence, or ""."""
    # A drive with a thinker ends on its thinker's word alone, ENDS, typed into the driver's pane.
    d = drive.record(nn)
    mm = str(d.get("answers") or d.get("thinker") or "")
    if not mm:
        return ""
    held = registry.entries()
    running = sorted(s for s in successor.taken(nn) if s in held)
    if running:
        return (f"session {nn} still drives session {', '.join(running)}. Close it first, through "
                f"`/9-stop {running[0]}`.")
    path = (held.get(nn) or {}).get("transcript", "")
    said = transcripts.records(path) if os.path.isfile(path) else []
    if not any(transcripts.mine(r).startswith(ENDS.format(mm)) and transcripts.stamp(r) >= d.get("started", "")
               for r in said if r.get("type") == "user"):
        return (f"session {mm}, its thinker, has not ended the drive. Wait for its line "
                f"\"{ENDS.format(mm)}\" in your pane.")
    return ""


def record_end(nn: str) -> None:
    """Driver NN's drive record, ended once nothing holds it, and its seats off my advisor's list."""
    if why := record_holds(nn):
        sys.exit(f"Refused: {why} The drive goes on.")
    try:
        os.remove(record_path(nn))
    except OSError:
        sys.exit(f"Session {nn} runs no drive.")
    try:
        os.rmdir(drive.home(nn))
    except OSError:
        pass
    advise("leave", nn)
    print(f"Session {nn}'s drive ended.")


def two(nn: str, other: str, verb: str) -> str:
    if not re.fullmatch(r"\d{2}", other or ""):
        sys.exit(f"{verb} names a second two-digit seat.")
    return other


def teams_main(verb: str, nn: str, keys: list) -> None:
    """The verbs of a drive over teams: each prints its lines, or exits on its refusal."""
    other = keys[0] if keys else ""
    if verb == "thinker" and not other:
        mm = drive.thinker(nn)
        print(f"Session {mm} is session {nn}'s thinker." if mm else f"Session {nn} has no thinker.")
    elif verb == "thinker":
        print("\n".join(answers(nn, two(nn, other, verb))))
    elif verb == "row":
        said, paused = row(nn, two(nn, other, verb))
        print(said)
        if paused:
            sys.exit(drive.PAUSED)
    elif verb == "seat":
        print("\n".join(seat_plan(nn, two(nn, other, verb))))
    elif verb == "chain":
        print("\n".join(chain(nn, two(nn, other, verb))))
    elif verb == "next":
        said, code = next_team(nn)
        print("\n".join(said))
        sys.exit(code)
    elif verb == "take":
        mm = two(nn, other, verb)
        waiting = registry.planned(nn) == mm or os.path.isfile(os.path.join(drive.home(mm), nn, plans.PLAN))
        print("\n".join(team_take(nn, mm) if waiting else drive_from(nn, mm)))
    else:
        print("\n".join({"revise": revise, "revised": revised, "unrevise": unrevise}[verb](nn)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=["take", "pause", "resume", "keep", "close", "end", "show", "finish", "green",
                                     "out", "point", "batch", *TEAM_VERBS])
    ap.add_argument("nn")
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--keep", action="append", default=[])
    args = ap.parse_args()
    nn = f"{int(args.nn):02d}"
    if args.verb in TEAM_VERBS or args.verb == "take" and args.keys and re.fullmatch(r"\d{2}", args.keys[0]):
        if not os.path.isdir(registry.folder(nn)):
            sys.exit(f"Session {nn} has no folder.")
        teams_main(args.verb, nn, args.keys)
        return
    # A drive over teams paused at a team's pause point, or its record's end, once no plan of its own drives.
    if args.verb in ("resume", "end") and not drive.driving(drive.read(nn)) and drive.record(nn):
        if args.verb == "end":
            record_end(nn)
            return
        d = drive.record(nn)
        if d.get("state") == "paused":
            write(record_path(nn), {**d, "state": "running", "at": ""})
            print(f"Resumed. Next: `python3 .claude/tools/drive.py row {nn} {d.get('at')}`, then fire it.")
            return
    plan = stages(nn)
    letters = [at for at, _ in plan]
    ids = {m["id"]: (m, gone) for _, ms in plan for m, gone in ms}
    d = drive.read(nn)

    if args.verb == "take":
        wrong = [k for k in args.keys if k != drive.PLAN and k not in letters and k not in ids]
        if not plan:
            sys.exit(f"Session {nn} holds no plan.")
        if not args.keys or wrong:
            sys.exit(f"take names the plan, a stage's letter or mission ids. Not {' '.join(wrong) or 'nothing'}.")
        # Each stage done before the plan was taken, not yet closed: when its last session stopped.
        done = {at: max((drive.stopped(nn, m["id"], m["session"]) for m, _ in ms if m.get("session")), default="")
                for at, ms in plan if all(gone for _, gone in ms) and at not in d.get("closed", {})
                } if drive.PLAN in args.keys + drive.words(d) else {}
        d = drive.take(nn, args.keys, done)
    elif args.verb == "pause":
        d = drive.pause(nn)
    elif args.verb == "resume":
        d = drive.resume(nn)
    elif args.verb == "keep":
        if len(args.keys) != 1 or args.keys[0] not in ids:
            sys.exit("keep names one mission id of the plan.")
        m, gone = ids[args.keys[0]]
        if not m.get("session"):
            sys.exit(f"{m['id']} has no session. Nothing to keep.")
        if gone or not os.path.isdir(registry.folder(m["session"])):
            sys.exit(f"{plans.tag(m)} has stopped. Its folder went with it.")
        if why := drive.unkept(m["session"], more := drive.named(args.keep)):
            sys.exit(f"Kept nothing of {plans.tag(m)}: " + "; ".join(why) + ".")
        got = drive.keep(nn, m["id"], m["session"], more)
        print(f"Kept {plans.tag(m)}: {len(got)} files, in "
              f"{os.path.relpath(drive.report(nn, m['id']), registry.ROOT)}/.")
        print("\n".join(os.path.relpath(p, registry.ROOT) for p in got))
        d, said = reached(nn, d)
        if said:
            print("\n".join(said + [f"Next: stop {plans.tag(m)}, as its finish asks. Then nothing launches "
                                    f"or stops until \"Resume the drive.\""]))
            sys.exit(drive.PAUSED)
        return
    elif args.verb == "batch":
        if len(args.keys) != 1 or args.keys[0] not in ids:
            sys.exit("batch names one mission id of the plan.")
        words = sys.stdin.read().strip()
        if not words:
            sys.exit(f"batch takes what {args.keys[0]} left on stdin.")
        out = drive.waiting(nn, args.keys[0], words)
        print(f"Waiting in {os.path.relpath(out, registry.ROOT)}. It goes up at the next stage's close.")
        return
    elif args.verb == "point":
        if not plan:
            sys.exit(f"Session {nn} holds no plan.")
        wrong = [k for k in args.keys if k not in letters and k not in ids]
        if not args.keys or wrong:
            sys.exit(f"point names stage letters or mission ids. Not {' '.join(wrong) or 'nothing'}.")

        def paused(p: dict) -> dict:
            for i, s in enumerate(p["stages"]):
                if plans.stage(p, i) in args.keys:
                    s["pause"] = True
                for m in s.get("missions", []):
                    if m["id"] in args.keys:
                        m["pause"] = True
            return p
        p = plans.change(nn, paused)
        print("Pause points: " + ", ".join(
            [f"after stage {plans.stage(p, i)}" for i, s in enumerate(p["stages"]) if s.get("pause")]
            + [f"after {m['id']}" for s in p["stages"] for m in s.get("missions", []) if m.get("pause")]) + ".")
        return
    elif args.verb == "close":
        if drive.PLAN not in drive.words(d) or not drive.driving(d):
            sys.exit("Only a drive of the plan closes a stage.")
        if len(args.keys) != 1 or args.keys[0] not in letters:
            sys.exit("close names one stage's letter.")
        at = args.keys[0]
        left = [m for a, ms in plan if a == at for m, gone in ms if not gone]
        if left:
            sys.exit(f"Stage {at} still runs: {tags(left)}.")
        words = sys.stdin.read().strip()
        if not words:
            sys.exit(f"close takes stage {at}'s summary on stdin, the words said in chat.")
        print(f"Kept {os.path.relpath(drive.close(nn, at, words), registry.ROOT)}.")
        d = drive.read(nn)
    elif args.verb == "end":
        if not drive.driving(d):
            sys.exit(f"Session {nn} drives nothing.")
        held = holds(nn, d)
        if held:
            print("\n".join(held))
            sys.exit(1)
        d = drive.end(nn)
    elif args.verb in ("finish", "green", "out"):
        if not plan:
            sys.exit(f"Session {nn} holds no plan.")
        words = sys.stdin.read().strip()

        def finished(p: dict) -> None:
            got = p.setdefault("finish", [])
            if args.verb == "finish":
                if not words:
                    sys.exit("finish takes the lines I agreed on stdin, one per line.")
                got += [{"line": w.strip(), "state": "red"} for w in words.splitlines() if w.strip()]
            else:
                if len(args.keys) != 1 or not args.keys[0].isdigit() or not 1 <= int(args.keys[0]) <= len(got):
                    sys.exit(f"{args.verb} names one line of the finish list, 1 to {len(got)}.")
                if not words:
                    sys.exit(f"{args.verb} takes {'its proof' if args.verb == 'green' else 'my words'} on stdin.")
                got[int(args.keys[0]) - 1].update(state=args.verb, said=words)
        plans.change(nn, finished)
    listed = finish_lines(nn) if args.verb in ("show", "finish", "green", "out") else []
    d, said = reached(nn, d)
    out = listed + said + stands(nn, d, args.verb == "resume")
    tells, up = [], driver(nn) if args.verb in ("close", "end") else ""
    if up and chained(up):
        # A row of teams with no driver: no act goes up, and its own push launches the next.
        if args.verb == "end":
            tells.append(f"once your push reads green on GitHub and on the real tests it starts, run "
                         f"`python3 .claude/tools/drive.py next {nn}`, then what it prints")
    elif up:
        news = (f"stage {args.keys[0]} closed, its summary in "
                f"{os.path.relpath(drive.summary(nn, args.keys[0]), registry.ROOT)}"
                if args.verb == "close" else "your plan ended")
        tells.append(f"type into session {up}'s pane, with `session-message`, that {news}")
    points = (drive.batch(nn, args.keys[0] if args.verb == "close" else "end")
              if args.verb in ("close", "end") else "")
    if points:
        where, mm = os.path.relpath(points, registry.ROOT), drive.thinker(nn)
        if mm:
            what = f"stage {args.keys[0]}'s points" if args.verb == "close" else "your plan's last points"
            tells.append(f"type into session {mm}'s pane, with `session-message`, that {what} wait in {where}")
        else:
            out.insert(len(out) - 1, f"Points kept in {where}.")
    if tells:
        tell = ", then ".join(tells)
        if out[-1].startswith("Next: "):
            out[-1] = f"Next: {tell}, then {out[-1][6:]}"
        else:
            out.append(f"Next: {tell}.")
    print("\n".join(out))
    if said:
        sys.exit(drive.PAUSED)


if __name__ == "__main__":
    main()
