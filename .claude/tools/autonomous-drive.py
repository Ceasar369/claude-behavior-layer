#!/usr/bin/env python3
"""autonomous-drive.py — a drive prepared whole. In it, how to build never waits on me, and how a flow behaves is always mine to rule.

  autonomous-drive.py check 05          every line the drive needs, each holding or naming its fix
  autonomous-drive.py start 05          the check, then the drive marked running, once every line holds
  autonomous-drive.py row 05 50        team 50's row, alone on 05's launch page, for schedule.py fire
  autonomous-drive.py resume 05         "Resume the drive." past a pause point before a team
  autonomous-drive.py take 50 05        team 50 takes the plan 05 wrote for it, once 50 is claimed
  autonomous-drive.py chain 01 05       a row of teams with no driver: 01, my advisor's seat, holds its record
  autonomous-drive.py seat 01 50        team 50's plan, put in seat 50's own folder before anyone claims it
  autonomous-drive.py next 40           team 40's lead: the next team's red lines, or its row, on 40's own page
  autonomous-drive.py drive 30 05       driver 30 takes the whole drive thinker 05 prepared, and it runs
  autonomous-drive.py thinker 50        the seat team lead 50 types a behaviour no rule settles into
  autonomous-drive.py thinker 30 06    06 answers driver 30's drive now, in its thinker's place
  autonomous-drive.py end 05            the drive marked ended; a driver's, only on its thinker's word
  autonomous-drive.py revise 05         a written plan's revision opened, its plan copied first; nothing takes it
  autonomous-drive.py revised 05        the revision closed, once its three proofs hold
  autonomous-drive.py unrevise 05       a revision I give up: the plan back as its copy, and nothing held

A drive's driver holds its plan in its own folder. Over one session or
one team, that is its stages.json: one session is a plan of one mission.
Over several teams, it is its teams.json, as tools/teams.py keeps it. A
team already launched holds its plan in its own folder. A team not
launched yet has its plan written in the driver's autonomous-drive/<seat>/:
stages.json and missions/, as the driver's own would be. At launch, take
moves it into the team's folder, so the plan has one writer at a time.

A drive over several teams is prepared by one session, its thinker, and
run by another, its driver. drive moves the plan of teams and each
waiting team's plan from the thinker's folder into the driver's, and the
driver's drive.json names its thinker: the seat a lead types a behaviour
no rule settles into. Another seat taking its place is "answers" there:
each lead then types into it, lib/drive.py's thinker(), and the drive
ends on its word. "thinker" stays the plan's writer, whose folder
lib/revision.py reads.

Teams in a row run with no driver. My advisor's seat holds the drive's
record, its plan of teams and its thinker: chain moves both there, from
the thinker's folder or from a driver's, and marks the record "chain".
Nobody drives its teams' leads. Each team's plan sits in its own seat's
folder from then: seat moves it there, and lib/registry.py's PLANNED keeps
it, unclaimed. My advisor launches the first team, its row on 01's launch
page, fired by my press. Each lead carries its team to its push. Its green
push launches the next team itself: next names the red lines left on the
next team's list, then puts that team's row on the lead's own page, for
schedule.py fire. A driver stays only when several teams run together.

The drive keeps my advisor's list itself, advise(): drive puts its
thinker and its driver on it, take each team's lead, and end takes back
what that driver's drive put there. A team's missions never join.

Each plan's launch page, launch.json beside its stages.json, holds a row
for each mission not yet launched, as tools/schedule.py plan puts them:
its model and effort named, as The Models chart gives them. Each team's
row in teams.json names its model and effort too, as teams.py set keeps
them. An account is named only where I set one: one left unnamed is
System's at launch, lib/launch.py's start().

The check reads, and never writes:

  plans      each plan stands, names every need, and holds a finish list
  missions   each mission is written whole, beside its objectives file, and
             marks no point not ruled
  run        every objective, finish line and launch-list line is a Run line
  needs me   no mission thinks, prototypes, discovers or walks with me
  launches   every mission holds its row, and every launch names its model
             and effort; an account it names is this Mac's, and pinned to
             no other family
  waves      no wave of the driver's, nor of a launched team's, is open
  revision   shown, never failing: whether a revision of the plan is open,
             and what it holds back
  usage      shown, never failing: each account the drive may use, System's
             order and each one named, with only the windows that apply,
             each its percent used and its reset

A window an account never reported shows as unread. A model's own window
shows only when the drive runs that model and the account reports it.

The check also lists each pause point. One before a team, `"pause": true`
in teams.json, is held here: row pauses the drive there, in its own
drive.json, launches nothing until resume, and exits lib/drive.py's
PAUSED. A plan's own pause points are tools/drive.py's.

A plan written and not yet driven is revised under a hold. revise copies
the plan beside it, revision-copy/, then writes revision.json in the
plan's autonomous-drive/, open. While it is open, start, drive and take
still run: the drive builds what the revision spares. A mission launches
only when its row reads unchanged, and so does every mission it needs.
Every other one waits for revised: lib/revision.py's held(), which the
launch page and tools/drive.py read. The record stays in the seat that
opened it, and drive notes in it the driver that took the plan, where
revised then reads the plan. Once driven, unrevise refuses: its copy
would write over launched work. The record is that writer's: under
"missions", one row per mission, a team's named with its seat, as 30-A1.
A row holds its verdict, the line it rests on, its proof once the mission
changed, and what the whole read found, kept for the next revision: its
flows and its file neighbours. revised closes it on three proofs: every
mission holds its verdict, every changed mission its proof, and the
check's other lines hold. It counts them, and judges none. unrevise puts
the copy back, and keeps the read of each mission never changed. A record
that will not parse reads as open.

knowledge/0010-playbook/0011-teams/teams-protocols/protocol-revising-a-plan.md
rules a revision. Everything else:
knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/.
"""

import argparse
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import models  # noqa: E402
import needs  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import revision as revisions  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import waves  # noqa: E402
from missions import objectives_path, objectives_text  # noqa: E402

HOME = "autonomous-drive"
RECORD = "drive.json"
TEAMS = "teams.json"
WINDOWS = ("five_hour", "seven_day")
CHOICES = ("account", "model", "effort")
# A mission naming one of these needs me while it runs.
NEEDS_ME = re.compile(r"/3-thinker|/4-prototype|/7-walk|protocol-my-walk")
RUN = re.compile(r"Run: `[^`]+`")
# A mission carrying this mark stops mid-drive to ask.
NOT_RULED = re.compile(r"\bnot ruled\b", re.I)
# The thinker's word ending its drive, as it types it into its driver's pane.
ENDS = "Session {}, my thinker, ends the drive."
REVISION = revisions.FILE
# The plan as revise found it, beside it: what unrevise puts back.
COPY = "revision-copy"
# What a plan is in its session's folder. The drive's own folder goes back last: it holds the open record.
PARTS = (TEAMS, plans.PLAN, "launch.json", "missions", HOME)
VERDICTS = ("unchanged", "edited", "new", "moved", "dropped")
# A verdict saying the revision changed its mission: it takes a proof.
CHANGED = ("edited", "new", "moved")
# What the whole read found of a mission, kept from one revision to the next.
READ = ("flows", "neighbours")


def rel(p: str) -> str:
    return os.path.relpath(p, registry.ROOT)


def home(nn: str) -> str:
    return os.path.join(registry.folder(nn), HOME)


def load(p: str) -> dict:
    try:
        with open(p) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def driver(nn: str) -> str:
    """The seat whose drive launched team NN, as take recorded it. None gives ""."""
    return str(load(os.path.join(home(nn), RECORD)).get("by", ""))


def plans_of(nn: str) -> list:
    """Each plan the drive runs, as (whose, its stages.json path, its plan):
    the driver's own, then each team's of its teams.json."""
    out = []
    own = os.path.join(registry.folder(nn), plans.PLAN)
    if os.path.isfile(own):
        out.append((f"Session {nn}'s plan", own, load(own)))
    for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []):
        launched = os.path.join(registry.folder(t["seat"]), plans.PLAN)
        p = launched if os.path.isfile(launched) else os.path.join(home(nn), t["seat"], plans.PLAN)
        out.append((f"Team {t['seat']}'s plan", p, load(p)))
    return out


def missions(p: dict) -> list:
    return [m for s in p.get("stages", []) for m in s.get("missions", [])]


def objectives(m: dict) -> str:
    """Mission M's objectives file, whole, as lib/missions.py names it."""
    return os.path.join(registry.ROOT, objectives_path(m.get("file", ""), m["id"]))


def text(p: str) -> str:
    try:
        with open(p) as f:
            return f.read()
    except OSError:
        return ""


# ---- each line of the check -------------------------------------------------------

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
            body = text(os.path.join(registry.ROOT, m.get("file", "")))
            if not body:
                out.append(f"{whose}: {m['id']}'s mission is not written: {m.get('file') or 'no file named'}.")
            elif body.splitlines()[0].rstrip().endswith("· notes"):
                out.append(f"{whose}: {m['id']}'s mission is still notes: write it whole, through `team-mission`.")
            for i, line in enumerate(body.splitlines(), 1):
                if NOT_RULED.search(line):
                    out.append(f"{whose}: {m['id']}'s mission marks a point not ruled, on line {i}: "
                               f"send it in a wave, then write my ruling in its place.")
            if not os.path.isfile(objectives(m)):
                out.append(f"{whose}: {m['id']} has no objectives file: {rel(objectives(m))}.")
    return out


def check_run(nn: str) -> list:
    out = []
    for whose, _, p in plans_of(nn):
        for m in missions(p):
            if m.get("session") or not os.path.isfile(objectives(m)):
                continue
            lines = objectives_text(objectives(m)).splitlines()
            for i, line in enumerate(lines):
                if not re.match(r"\s*- \[[ x]\] ", line):
                    continue
                proof = next((l.strip() for l in lines[i + 1:] if l.strip()), "")
                if proof.startswith("Yours:"):
                    out.append(f"{whose}: {m['id']}'s objective on line {i + 1} is a Yours line: prove it "
                               f"before the drive, or keep {m['id']} in a regular drive.")
                elif not RUN.match(proof):
                    out.append(f"{whose}: {m['id']}'s objective on line {i + 1} has no Run line.")
        for k, l in enumerate(p.get("finish", []), 1):
            if l.get("state") == "red" and not RUN.search(l.get("line", "")):
                out.append(f"{whose}: finish line {k} has no Run command: {l.get('line', '')}")
    for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []):
        for k, l in enumerate(t.get("launch", []), 1):
            if l.get("state") == "red" and not RUN.search(l.get("line", "")):
                out.append(f"Team {t['seat']}: launch-list line {k} has no Run command: {l.get('line', '')}")
    return out


def check_needs_me(nn: str) -> list:
    out = []
    for whose, _, p in plans_of(nn):
        for m in missions(p):
            if m.get("session"):
                continue
            hit = NEEDS_ME.search(text(os.path.join(registry.ROOT, m.get("file", ""))))
            if hit or "discovery" in m.get("name", "").lower():
                out.append(f"{whose}: {m['id']} needs me while it runs ({hit.group(0) if hit else 'discovery'}): "
                           f"keep it in a regular drive.")
    return out


def family(model: str) -> str:
    return models.family(model) or model


def pin_clash(account: str, model: str) -> bool:
    """Whether ACCOUNT is pinned to a family other than MODEL's: its sessions would run another model."""
    pinned = accounts.pinned(account)
    return bool(pinned) and family(pinned) != family(model)


def launches(nn: str) -> list:
    """Each launch the drive makes, as (what, its row): each mission not
    launched yet, by its row on its plan's launch page, None when it has
    none; then each team not launched yet, by its row in teams.json."""
    out = []
    for whose, path, p in plans_of(nn):
        page = load(os.path.join(os.path.dirname(path), "launch.json")).get("rows", [])
        row = lambda mid: next((r for r in page if isinstance(r, dict) and r.get("mission") == mid), None)
        out += [(f"{whose}: {m['id']}", row(m["id"])) for m in missions(p) if not m.get("session")]
    for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []):
        if not os.path.isfile(os.path.join(registry.folder(t["seat"]), registry.RECORD)):
            out.append((f"Team {t['seat']}'s row", t))
    return out


def check_launches(nn: str) -> list:
    """Each launch names its model and effort. Its account is System's at
    launch unless I named one: one named is this Mac's, and fits its model."""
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
        elif pin_clash(str(c["account"]), c["model"]):
            out.append(f"{what} runs {c['model']} on account {c['account']}, pinned to "
                       f"{family(accounts.pinned(str(c['account'])))}.")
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


# ---- usage ----------------------------------------------------------------------

def windows(account: str, families: set) -> list:
    """The windows that apply to ACCOUNT, as (name, window or None): five-hour,
    seven-day, then each model's own it reports for a family the drive runs."""
    got = finish.limits(account)
    own = sorted(k for k in got if k not in WINDOWS and any(f and f in k for f in families))
    return [(k, got.get(k) if isinstance(got.get(k), dict) and "used_percentage" in got.get(k, {}) else None)
            for k in (*WINDOWS, *own)]


def when(epoch: float) -> str:
    """A reset on this Mac's clock, and how far it is from now."""
    left = max(0, int(epoch - time.time()) // 60)
    far = f"{left // 1440} days" if left >= 2880 else f"{left // 60} hours" if left >= 120 else f"{left} minutes"
    return f"{time.strftime('%b %-d at %H:%M', time.localtime(epoch))}, in {far}"


def usage(nn: str) -> list:
    """Each account the drive may launch on: each in System's order, which
    every launch naming none takes at launch, and each one a launch names."""
    picked = [c for _, c in launches(nn) if c]
    fams = {family(c["model"]) for c in picked if c.get("model")} | {family(accounts.model())}
    order = accounts.read()["order"] or [accounts.FALLBACK]
    held = sorted({str(c["account"]) for c in picked if c.get("account")} | set(order))
    out = []
    for a in held:
        if a not in accounts.KNOWN:
            continue
        n = sum(str(c.get("account")) == a for c in picked)
        shown = []
        for name, w in windows(a, fams):
            if not w:
                shown.append(f"{name} unread")
                continue
            reset = f", resets {when(w['resets_at'])}" if w.get("resets_at") else ""
            shown.append(f"{name} {w['used_percentage']}% used{reset}")
        tail = " In System's order." if a in order else ""
        out.append(f"  Account {a}, {n} named: {'; '.join(shown)}.{tail}")
    unnamed = sum(not c.get("account") for c in picked)
    out.append(f"  {unnamed} launch{'es take' if unnamed != 1 else ' takes'} System's order at launch, "
               f"past any account logged out or at its limit.")
    return out


def points(nn: str) -> list:
    """Each pause point the drive holds: after a stage, after a mission, before a team."""
    out = []
    for whose, _, p in plans_of(nn):
        for i, s in enumerate(p.get("stages", [])):
            out += [f"  {whose}: after {m['id']}." for m in s.get("missions", []) if m.get("pause")]
            out += [f"  {whose}: after stage {chr(65 + i)}."] if s.get("pause") else []
    out += [f"  Before team {t['seat']} launches."
            for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []) if t.get("pause")]
    return out or ["  None."]


revision = revisions.record


def holder(nn: str) -> str:
    """The seat holding the plan NN's open revision revises: the driver that took it, or NN."""
    return str(revision(nn).get("drive") or nn)


def driven(nn: str) -> bool:
    """Whether NN's plan is already driven: a driver took it, its drive started, or a mission launched."""
    return (holder(nn) != nn or os.path.isfile(os.path.join(home(nn), RECORD))
            or any(m.get("session") for _, _, p in plans_of(nn) for m in missions(p)))


def check_revision(nn: str) -> list:
    """The check's revision line, never failing: what an open revision holds back."""
    r = revision(nn)
    if r.get("state") != "open":
        return ["Revision: none open."]
    back = 0
    for _, path, p in plans_of(nn):
        seat = os.path.basename(os.path.dirname(path))
        back += len(revisions.held(p, nn, "" if seat == nn else f"{seat}-"))
    return [f"Revision: open since {r.get('opened')}. Only a mission reading unchanged, with every mission "
            f"it needs unchanged, launches until `autonomous-drive.py revised {nn}`.",
            f"  Held back: {back} of {len(named(nn))} missions."]


def named(nn: str) -> list:
    """Each mission of each plan NN's revision revises, as it names it: a team's carries its seat, as 30-A1."""
    nn = holder(nn)
    own = os.path.join(registry.folder(nn), plans.PLAN)
    return [("" if path == own else os.path.basename(os.path.dirname(path)) + "-") + m["id"]
            for _, path, p in plans_of(nn) for m in missions(p)]


def rows(nn: str) -> dict:
    """The revision's row of each mission, by its name."""
    got = revision(nn).get("missions")
    return {k: v for k, v in got.items() if isinstance(v, dict)} if isinstance(got, dict) else {}


def unproven(nn: str) -> tuple:
    """What NN's revision still lacks, as (verdicts, proofs), one line each: a
    mission with no verdict or no line it rests on, then a changed one with no proof."""
    verdicts, proofs = [], []
    held = rows(nn)
    for mid in named(nn):
        row = held.get(mid, {})
        if row.get("verdict") not in VERDICTS:
            verdicts.append(f"{mid} holds no verdict: one of {', '.join(VERDICTS)}.")
        elif row["verdict"] == "dropped":
            verdicts.append(f"{mid} is dropped, and still in its plan.")
        elif not str(row.get("line", "")).strip():
            verdicts.append(f"{mid} is {row['verdict']}, and quotes no line it rests on.")
        elif row["verdict"] in CHANGED and not str(row.get("proof", "")).strip():
            proofs.append(f"{mid} is {row['verdict']}, with no proof: its fresh read against its rule.")
    return verdicts, proofs


LINES = (("Every plan written", check_plans), ("Every mission written", check_missions),
         ("Every objective a Run line", check_run), ("No mission needs me", check_needs_me),
         ("Every launch's row, model and effort set", check_launches), ("Every wave sent", check_waves))


def check(nn: str) -> tuple:
    """Each line, holding or with its gaps, then the revision, usage and pause points. Whether every line holds."""
    out, every = [], True
    for title, run in LINES:
        gaps = run(nn)
        every &= not gaps
        out.append(f"{title}: {'fails' if gaps else 'holds'}.")
        out += [f"  {g}" for g in gaps]
    out += check_revision(nn) + ["Usage:"] + usage(nn) + ["Pause points:"] + points(nn)
    out.append("Ready: every line holds." if every else "Not ready: fix each line that fails, then check again.")
    return out, every


# ---- the drive, its launches and its end ----------------------------------------

def stamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def write(p: str, d: dict) -> None:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    os.replace(p + ".tmp", p)


def plan_at(nn: str, seat: str) -> str:
    """The folder holding team SEAT's plan before its launch: NN's own, or
    SEAT's, where `seat` put it."""
    own = registry.folder(seat)
    return own if registry.planned(seat) == nn else os.path.join(home(nn), seat)


def row(nn: str, seat: str, page: str = "") -> tuple:
    """Team SEAT's row, alone on PAGE's launch page, NN's when none is named, its first
    message the take: what to say, and whether a pause point held it instead."""
    page = page or nn
    import launch  # its iTerm imports cost a second, so only a row loads it
    t = next((t for t in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", []) if t["seat"] == seat), None)
    if not t:
        sys.exit(f"No team sits at {seat} in session {nn}'s plan of teams.")
    if not os.path.isfile(os.path.join(plan_at(nn, seat), plans.PLAN)):
        sys.exit(f"Team {seat}'s plan is not in {rel(plan_at(nn, seat))}/.")
    d = load(os.path.join(home(nn), RECORD))
    if d.get("state") == "paused":
        sys.exit(f"The autonomous drive is paused before team {d.get('at')}: nothing launches until \"Resume the drive.\"")
    if t.get("pause") and seat not in d.get("passed", []):
        write(os.path.join(home(nn), RECORD), {**d, "state": "paused", "at": seat,
                                               "passed": d.get("passed", []) + [seat]})
        done = [f"team {x['seat']}" for x in load(os.path.join(registry.folder(nn), TEAMS)).get("teams", [])
                if load(os.path.join(registry.folder(x["seat"]), "drive.json")).get("state") == "ended"]
        return (f"Pause point reached: before team {seat} launches. Nothing new launches.\n"
                f"Finished: {', '.join(done) or 'no team yet'}. Look at each team's report.md.\n"
                f"Next: tell me so, then wait. \"Resume the drive.\" → `autonomous-drive.py resume {nn}`, "
                "then this row again."), True
    with launch.LOCK:
        if launch.read(page):
            sys.exit(f"Session {page}'s launch page holds rows: fire or clear them first.")
        launch.save(page, [{"n": seat, "name": t["name"], "message": f"/autonomous-drive take {nn}",
                          **{k: str(t[k]) for k in CHOICES if t.get(k)}}])
    return (f"Team {seat}'s row is on session {page}'s launch page. "
            f"Next: `python3 .claude/tools/schedule.py fire {page}`."), False


def chained(dd: str) -> bool:
    """Whether DD's seat holds a row of teams with no driver."""
    return bool(load(os.path.join(home(dd), RECORD)).get("chain"))


def next_team(ss: str) -> tuple:
    """Lead SS's next team in its row of teams: its row put on SS's own
    launch page once every line of its list is green or out, else each red
    line's command to run and mark. What to say, and the exit."""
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
    """My advisor's list, kept by the drive itself, through advisor-page.py:
    drive joins its thinker and its driver, take each team's lead, and end
    takes back what its driver's drive added. A team's missions never join.
    No advisor running changes nothing. A failure prints one line, and the
    drive goes on."""
    try:
        import page  # the page tools load only when the list moves
        getattr(page.tool("advisor-page"), verb)(*args)
    except Exception as e:
        print(f"My advisor's list did not change: {e}. The drive goes on.")


def take(seat: str, nn: str) -> list:
    """Team SEAT takes the plan NN wrote for it: its files move into SEAT's
    folder, each path naming the new place, each mission unlaunched. Its
    lead joins my advisor's list."""
    src, dst = os.path.join(home(nn), seat), registry.folder(seat)
    there = registry.planned(seat) == nn
    if not there and not os.path.isfile(os.path.join(src, plans.PLAN)):
        sys.exit(f"Session {nn} holds no plan for team {seat}.")
    if not os.path.isfile(os.path.join(dst, registry.RECORD)):
        sys.exit(f"Seat {seat} is not claimed yet.")
    if there:
        # The plan waited in the seat's own folder: it is the team's from now.
        p = load(os.path.join(dst, plans.PLAN))
        for m in missions(p):
            for k in ("queued", "session", "title"):
                m.pop(k, None)
        write(os.path.join(dst, plans.PLAN), p)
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
                p = json.loads(body)
                for m in missions(p):
                    for k in ("queued", "session", "title"):
                        m.pop(k, None)
                body = json.dumps(p, indent=1) + "\n"
            with open(to, "w") as f:
                f.write(body)
    shutil.rmtree(src)
    return taken_by(seat, nn)


def taken_by(seat: str, nn: str) -> list:
    """Team SEAT's plan, taken: its record names NN, and its lead joins my advisor's list."""
    write(os.path.join(home(seat), RECORD), {"by": nn, "started": stamp()})
    advise("join", [seat], nn)
    p = plans.plan(seat)
    return [f"Team {seat} holds its plan: {len(p.get('stages', []))} stages, {len(missions(p))} missions.",
            "Next: run `/1-team drive plan`."]


def drive_from(dd: str, mm: str) -> list:
    """Driver DD takes the drive thinker MM prepared: MM's plan of teams and
    each waiting team's plan move into DD's folder, each path naming the new
    place, and DD's record names MM as its thinker. Both join my
    advisor's list. An open revision's record stays with MM, its writer,
    and notes DD, where its plan now sits."""
    teams = os.path.join(registry.folder(mm), TEAMS)
    r = revision(mm)
    stays = {RECORD, REVISION} if r.get("state") == "open" else {RECORD}
    if not os.path.isfile(teams):
        sys.exit(f"Session {mm} holds no plan of teams.")
    if not os.path.isfile(os.path.join(registry.folder(dd), registry.RECORD)):
        sys.exit(f"Seat {dd} is not claimed yet.")
    if os.path.exists(os.path.join(registry.folder(dd), TEAMS)) or os.path.exists(home(dd)):
        sys.exit(f"Session {dd} already holds a drive.")
    old, new = rel(home(mm)) + "/", rel(home(dd)) + "/"
    moved = [(teams, os.path.join(registry.folder(dd), TEAMS))]
    for here, _, files in os.walk(home(mm)):
        moved += [(os.path.join(here, name), os.path.join(home(dd), os.path.relpath(os.path.join(here, name), home(mm))))
                  for name in files if here != home(mm) or name not in stays]
    for frm, to in moved:
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(frm) as f:
            body = f.read().replace(old, new)
        with open(to, "w") as f:
            f.write(body)
    os.remove(teams)
    if REVISION in stays:
        write(os.path.join(home(mm), REVISION), {**r, "drive": dd})
        for name in set(os.listdir(home(mm))) - {REVISION}:
            gone = os.path.join(home(mm), name)
            shutil.rmtree(gone) if os.path.isdir(gone) else os.remove(gone)
    else:
        shutil.rmtree(home(mm), ignore_errors=True)
    write(os.path.join(home(dd), RECORD), {"started": stamp(), "state": "running", "thinker": mm})
    advise("join", [mm, dd], dd)
    n = len(load(os.path.join(registry.folder(dd), TEAMS)).get("teams", []))
    return [f"Session {dd} drives {n} team{'s' if n != 1 else ''}, prepared by session {mm}, its thinker.",
            f"Next: `python3 .claude/tools/teams.py show {dd}`, then each team waiting on nothing: its row, then its fire."]


def moved_text(body: str, pairs: list) -> str:
    for old, new in pairs:
        body = body.replace(old, new)
    return body


def seat_plan(nn: str, seat: str) -> list:
    """Team SEAT's plan moved from NN's folder into SEAT's own, each path
    naming the new place, before anyone claims SEAT. A claim keeps it."""
    src, dst = os.path.join(home(nn), seat), registry.folder(seat)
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
    for top in [home(nn), *others]:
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
    """Seat AA, my advisor's, holds a row of teams with no driver: its plan
    of teams and its record move there from MM's folder, MM a thinker or a
    driver. Each lead's record names AA from now."""
    teams, src = os.path.join(registry.folder(mm), TEAMS), home(mm)
    if not os.path.isfile(teams):
        sys.exit(f"Session {mm} holds no plan of teams.")
    if not os.path.isfile(os.path.join(registry.folder(aa), registry.RECORD)):
        sys.exit(f"Seat {aa} is not claimed yet.")
    if os.path.exists(os.path.join(registry.folder(aa), TEAMS)) or os.path.exists(home(aa)):
        sys.exit(f"Session {aa} already holds a drive.")
    if revision(mm).get("state") == "open":
        sys.exit(f"Session {mm}'s revision is open: close it first.")
    was = load(os.path.join(src, RECORD))
    old, new = rel(src) + "/", rel(home(aa)) + "/"
    held = [(teams, os.path.join(registry.folder(aa), TEAMS))]
    for here, _, files in os.walk(src):
        held += [(os.path.join(here, n), os.path.join(home(aa), os.path.relpath(os.path.join(here, n), src)))
                 for n in files if not (here == src and n == RECORD)]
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
    write(os.path.join(home(aa), RECORD), {
        "started": was.get("started") or stamp(), "state": was.get("state", "running"), "chain": True,
        "thinker": str(was.get("thinker") or mm), **({"answers": str(was["answers"])} if was.get("answers") else {})})
    # Each team's lead, and each plan waiting in its own seat, names this seat from now.
    for t in load(os.path.join(registry.folder(aa), TEAMS)).get("teams", []):
        s = t["seat"]
        p = os.path.join(home(s), RECORD)
        if load(p).get("by") == mm:
            write(p, {**load(p), "by": aa})
        if registry.planned(s) == mm:
            registry.write_whole(os.path.join(registry.folder(s), registry.PLANNED), aa + "\n")
    advise("join", [aa, str(was.get("answers") or was.get("thinker") or mm)], aa)
    n = len(load(os.path.join(registry.folder(aa), TEAMS)).get("teams", []))
    return [f"Session {aa} holds a row of {n} teams with no driver. Its thinker stays session "
            f"{was.get('answers') or was.get('thinker') or mm}.",
            f"Next: `seat {aa} SS` for each team not launched, then the first one's row, for my press."]


def answers(dd: str, mm: str) -> list:
    """Session MM answers driver DD's drive from now on, in its thinker's
    place: the record keeps it as "answers", beside the plan's writer. It
    joins my advisor's list."""
    d = load(os.path.join(home(dd), RECORD))
    was = str(d.get("answers") or d.get("thinker") or "")
    if not was:
        sys.exit(f"Session {dd} drives no drive a thinker prepared.")
    if not os.path.isfile(os.path.join(registry.folder(mm), registry.RECORD)):
        sys.exit(f"Seat {mm} is not claimed yet.")
    write(os.path.join(home(dd), RECORD), {**d, "answers": mm})
    advise("join", [mm], dd)
    return [f"Session {mm} is session {dd}'s thinker now, in place of session {was}." if mm != was
            else f"Session {mm} is session {dd}'s thinker already."]


def revise(nn: str) -> list:
    """NN's revision, opened: its plan copied beside it first, then its record
    written open, the read of an earlier revision kept. Run again, it changes nothing."""
    r = revision(nn)
    if r.get("state") == "open":
        return [f"Session {nn}'s revision is already open, since {r.get('opened')}. Nothing changed."]
    held = plans_of(nn)
    if not held:
        sys.exit(f"Session {nn} holds no plan to revise.")
    if driven(nn):
        sys.exit(f"Session {nn}'s drive already runs: a revision is of a plan before its drive.")
    folder, copy = registry.folder(nn), os.path.join(registry.folder(nn), COPY)
    shutil.rmtree(copy, ignore_errors=True)
    os.makedirs(copy)
    for part in PARTS:
        src = os.path.join(folder, part)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(copy, part))
        elif os.path.isfile(src):
            shutil.copy2(src, os.path.join(copy, part))
    write(os.path.join(home(nn), REVISION), {
        "state": "open", "opened": stamp(), "copied": [p for p in PARTS if os.path.exists(os.path.join(copy, p))],
        "missions": {k: {f: v[f] for f in READ if f in v} for k, v in rows(nn).items()}})
    return [f"Session {nn}'s revision is open. Its plan's copy is {rel(copy)}/.",
            f"A driver may take the plan. Until `autonomous-drive.py revised {nn}`, only a mission reading "
            f"unchanged, with every mission it needs unchanged, launches.",
            f"Its record is {rel(os.path.join(home(nn), REVISION))}: one row per mission, {len(named(nn))} today."]


def revised(nn: str) -> list:
    """NN's revision, closed on its three proofs. One failing prints each gap, and writes nothing."""
    r = revision(nn)
    if r.get("state") != "open":
        sys.exit(f"Session {nn} holds no open revision.")
    verdicts, proofs = unproven(nn)
    said, every = check(holder(nn))
    # The check's failing lines, each with its gaps: what it prints above its revision.
    cut = next(i for i, l in enumerate(said) if l.startswith("Revision:"))
    failing = [l.strip() for l in said[:cut] if l.endswith(": fails.") or l.startswith("  ")]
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
    write(os.path.join(home(nn), REVISION), {**{k: v for k, v in r.items() if k != "copied"},
                                             "state": "closed", "closed": stamp()})
    shutil.rmtree(os.path.join(registry.folder(nn), COPY), ignore_errors=True)
    return out + [f"Session {nn}'s revision is closed: {len(named(nn))} missions hold their verdict, "
                  f"{changed} changed and proven. "
                  + ("Each mission it held back launches once ready." if driven(nn) else "A driver may take the plan.")]


def unrevise(nn: str) -> list:
    """A revision I give up: NN's plan back as its copy, part by part, the
    drive's folder last, so a run cut short still reads open and goes on.
    The read of each mission the revision never changed is kept."""
    r = revision(nn)
    if r.get("state") != "open":
        sys.exit(f"Session {nn} holds no open revision.")
    if driven(nn):
        sys.exit(f"Refused: session {nn}'s plan is driven, by session {holder(nn)}. Its copy would write over "
                 f"launched work. Close it through `autonomous-drive.py revised {nn}`. Nothing changed.")
    folder, copy = registry.folder(nn), os.path.join(registry.folder(nn), COPY)
    if not os.path.isdir(copy):
        sys.exit(f"Session {nn}'s revision kept no copy of its plan: {rel(copy)}/ is gone. Nothing changed.")
    kept = {k: {f: v[f] for f in READ if f in v} for k, v in rows(nn).items()
            if v.get("verdict") in (None, "", "unchanged")}
    copied = r.get("copied") if isinstance(r.get("copied"), list) else [p for p in PARTS if os.path.exists(os.path.join(copy, p))]
    for part in PARTS:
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
    before = load(os.path.join(home(nn), REVISION))
    earlier = before.get("missions") if isinstance(before.get("missions"), dict) else {}
    if kept or before:
        write(os.path.join(home(nn), REVISION), {**before, "state": "lifted", "lifted": stamp(),
                                                 "missions": {**earlier, **{k: v for k, v in kept.items() if v}}})
    return [f"Session {nn}'s plan is as its revision found it. Nothing holds it.",
            f"Kept: the read of {sum(bool(v) for v in kept.values())} missions it never changed."]


def holds(nn: str) -> str:
    """What still holds driver NN's drive open, in one sentence, or "".

    A drive with a thinker ends on its thinker's word alone, typed into
    the driver's pane since the drive started: ENDS. Until then, and while
    any session the driver drives still runs, its end is refused. A drive
    with no thinker, one run here or a team's lead's, ends as before."""
    d = load(os.path.join(home(nn), RECORD))
    mm = str(d.get("answers") or d.get("thinker") or "")
    if not mm:
        return ""
    held = registry.entries()
    running = sorted(s for s in successor.taken(nn) if s in held)
    if running:
        return (f"session {nn} still drives session {', '.join(running)}. Close it first, through "
                f"`/close-session {running[0]}`.")
    path = (held.get(nn) or {}).get("transcript", "")
    said = transcripts.records(path) if os.path.isfile(path) else []
    if not any(transcripts.mine(r).startswith(ENDS.format(mm)) and transcripts.stamp(r) >= d.get("started", "")
               for r in said if r.get("type") == "user"):
        return (f"session {mm}, its thinker, has not ended the drive. Wait for its line "
                f"\"{ENDS.format(mm)}\" in your pane.")
    return ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=["check", "start", "row", "resume", "take", "drive", "thinker", "end",
                                     "chain", "seat", "next", "revise", "revised", "unrevise"])
    ap.add_argument("nn")
    ap.add_argument("other", nargs="?", default="")
    args = ap.parse_args()
    nn = f"{int(args.nn):02d}"
    if not os.path.isdir(registry.folder(nn)):
        sys.exit(f"Session {nn} has no folder.")
    if args.verb == "thinker" and not args.other:
        mm = drive.thinker(nn)
        print(f"Session {mm} is session {nn}'s thinker." if mm else f"Session {nn} has no thinker.")
        return
    if args.verb in ("row", "take", "drive", "thinker", "chain", "seat") and not re.fullmatch(r"\d{2}", args.other):
        sys.exit(f"{args.verb} names a second two-digit seat.")
    if args.verb in ("check", "start"):
        lines, every = check(nn)
        print("\n".join(lines))
        if not every:
            sys.exit(1)
        if args.verb == "start":
            write(os.path.join(home(nn), RECORD), {"started": stamp(), "state": "running"})
            print(f"The autonomous drive runs, from {rel(home(nn))}/{RECORD}.")
    elif args.verb == "row":
        said, paused = row(nn, args.other)
        print(said)
        if paused:
            sys.exit(drive.PAUSED)
    elif args.verb == "take":
        print("\n".join(take(nn, args.other)))
    elif args.verb == "drive":
        print("\n".join(drive_from(nn, args.other)))
    elif args.verb == "chain":
        print("\n".join(chain(nn, args.other)))
    elif args.verb == "seat":
        print("\n".join(seat_plan(nn, args.other)))
    elif args.verb == "next":
        said, code = next_team(nn)
        print("\n".join(said))
        sys.exit(code)
    elif args.verb == "thinker":
        print("\n".join(answers(nn, args.other)))
    elif args.verb in ("revise", "revised", "unrevise"):
        print("\n".join({"revise": revise, "revised": revised, "unrevise": unrevise}[args.verb](nn)))
    elif args.verb == "resume":
        p = os.path.join(home(nn), RECORD)
        d = load(p)
        if d.get("state") != "paused":
            sys.exit(f"Session {nn}'s autonomous drive is not paused.")
        write(p, {**d, "state": "running", "at": ""})
        print(f"Resumed. Next: `python3 .claude/tools/autonomous-drive.py row {nn} {d.get('at')}`, then fire it.")
    elif args.verb == "end":
        if why := holds(nn):
            sys.exit(f"Refused: {why} The drive goes on.")
        try:
            os.remove(os.path.join(home(nn), RECORD))
        except OSError:
            sys.exit(f"Session {nn} runs no autonomous drive.")
        try:
            os.rmdir(home(nn))
        except OSError:
            pass
        advise("leave", nn)
        print(f"Session {nn}'s autonomous drive ended.")


if __name__ == "__main__":
    main()
