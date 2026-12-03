#!/usr/bin/env python3
"""drive.py — what my team lead drives, kept on disk, and what its page shows of it.

I hand my team lead a session, a stage or my whole plan to drive. What it
drives, and whether that drive runs, is paused or has ended, is one file
in its own folder, drive.json.

    {"drive": "plan", "state": "running", "taken": "2026-10-02T15:41:00",
     "closed": {"A": "2026-10-02T13:53:07", "B": "2026-10-02T16:20:11"},
     "passed": ["A1"]}

`drive` holds the words each take handed it, in order, as its drive line
takes them: plan, a stage's letter, or mission ids. The plan holds every
other, so taking it replaces them. `taken` is when the drive was taken,
or when the plan joined it. `closed` holds each stage closed, with when.
A stage already done when the plan was taken is one I closed, before
`taken`. Its time is when its last session stopped, read once at the
take, from each mission's kept transcript. "" when no kept transcript
says.

A plan names its pause points: a stage or a mission carrying `"pause":
true` pauses the drive once it is closed, or once its work is kept. A
stage's point, until passed, holds every later letter: none of its
missions goes out.
`passed` holds each point the drive paused at, so resuming goes on past it.

A take keeps a paused drive paused, so a successor taking its seat's
drive again never undoes my pause. An ended drive taken again starts
afresh, its closed stages kept.

Each driven session's work is kept before its stop, in the team lead's
reports/<id>/: its folder without its screenshots, but its looks/
pictures, and its transcript. Each mission has its own
folder, so a number used again never overwrites one. Each closed stage's
summary is kept in summaries/<letter>.md, the words said in chat.

The team bar carries the plan's two buttons: Drive the whole plan, green
and checked once the plan is driven, then play/pause, pause while the
drive runs, play while it is paused, greyed while nothing is driven. A
press types the line I could type myself. While a drive is on, each stage
row shows its three moments, launch, work and close: ✓ done, ● now, – later,
and ‖ in place of ● while paused. A close never opens the next letter: a
mission of a later letter may already run.

Imported, never run.
"""

import json
import os
import shutil
import time

import page
import registry
import transcripts

FILE = "drive.json"
REPORTS = "reports"
SUMMARIES = "summaries"
# Finished missions' points, in the team lead's folder: those waiting, then one file per stage's close.
POINTS = "points"
WAITING = "waiting.md"
PLAN = "plan"
STATES = ("running", "paused", "ended")

# What a press of the plan's button types, as I would type it myself. 1100
# types RESUME too, into a driving team lead capped on its own account.
PAUSE = "Pause the drive."
RESUME = "Resume the drive."

# The command that hands a team lead what it drives, before the drive's words.
DRIVE = "/1-team drive"

# What a skill acts on is a tool's exit code, never the words it prints.
# tools/drive.py and tools/autonomous-drive.py exit PAUSED on reaching a pause
# point. tools/schedule.py's fire exits LAUNCHED once every row launched.
PAUSED = 3
LAUNCHED = 0

# The registry's own files in a session's folder. They describe the seat,
# never the work, so they stay behind when the work is kept.
SEAT = (registry.RECORD, registry.RESERVED)

# A screenshot stays behind too. The report's words carry what it showed.
SHOTS = (".png", ".jpg", ".jpeg")

# But a flow's looks pictures, for my eyes on its driver's Screenshots tab:
# looks/<flow>/<look>/<ending>-<width>.png, as each console's looks test saves them.
LOOKS = "looks"

# An autonomous drive's folder in its driver's own, tools/autonomous-drive.py's,
# and its record there, named as a team lead's is.
AUTONOMOUS = "autonomous-drive"


def autonomous(nn: str) -> dict:
    """The autonomous drive seat NN runs, as its record keeps it, or {}."""
    try:
        with open(os.path.join(registry.folder(nn), AUTONOMOUS, FILE)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def held(nn: str) -> bool:
    """Whether I put seat NN's drive on hold: its own drive paused, or the
    autonomous drive it runs, or was launched by, at a pause point."""
    if state(nn) == "paused":
        return True
    d = autonomous(nn)
    return d.get("state") == "paused" or bool(d.get("by")) and autonomous(str(d["by"])).get("state") == "paused"


def thinker(nn: str) -> str:
    """The seat team lead NN types a behaviour no rule settles into: the
    thinker answering its driver's drive. One that took the place of the
    plan's writer is "answers", and the writer stays "thinker". "" for a
    lead no driver launched."""
    by = str(autonomous(nn).get("by", ""))
    d = autonomous(by) if by else {}
    return str(d.get("answers") or d.get("thinker") or "")


# ---- the file -------------------------------------------------------------------

def path(nn: str) -> str:
    return os.path.join(registry.folder(nn), FILE)


def read(nn: str) -> dict:
    """Aeam lead NN's drive, or {} when it never took one."""
    try:
        with open(path(nn)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(got, dict) or got.get("state") not in (*STATES, "") or not isinstance(got.get("drive"), str):
        return {}
    return {"drive": " ".join(got["drive"].split()), "state": got["state"], "taken": str(got.get("taken", "")),
            "closed": {str(k): str(v) for k, v in (got.get("closed") or {}).items()},
            "passed": [str(p) for p in got.get("passed") or []]}


def state(nn: str) -> str:
    """running, paused or ended, or "" when aeam lead NN drives nothing."""
    return read(nn).get("state", "")


def driving(d: dict) -> bool:
    """Whether a drive is on: running, or paused until I resume it."""
    return d.get("state") in ("running", "paused")


def words(d: dict) -> list:
    """What a drive holds: plan, stage letters, mission ids."""
    return d.get("drive", "").split()


def write(nn: str, d: dict) -> dict:
    """The drive, written whole at once, so a reader never sees half."""
    registry.write_whole(path(nn), json.dumps(d, indent=1) + "\n")
    return d


def take(nn: str, keys: list, done=None) -> dict:
    """Aeam lead NN takes the drive of each key: "plan", a stage's letter,
    or a mission's id. `done` is each stage already done at a take of the
    plan, closed by me before the drive, with when its last session
    stopped. A stage already closed keeps its time."""
    d = read(nn)
    was = words(d) if driving(d) else []
    held = list(was)
    for k in keys:
        if k == PLAN:
            held = [PLAN]
        elif PLAN not in held and k not in held:
            held.append(k)
    fresh = not driving(d) or (PLAN in held and PLAN not in was)
    d = {"drive": " ".join(held), "state": d["state"] if driving(d) else "running",
         "taken": time.strftime(transcripts.STAMP) if fresh else d["taken"],
         "closed": d.get("closed", {}), "passed": d.get("passed", [])}
    if PLAN in held:
        for at, when in (done or {}).items():
            d["closed"].setdefault(at, when)
    return write(nn, d)


def pause(nn: str) -> dict:
    d = read(nn)
    return write(nn, {**d, "state": "paused"}) if d.get("state") == "running" else d


def reach(nn: str, point: str) -> dict:
    """The drive pauses at pause point POINT, a stage's letter or a mission's
    id, marked passed so "Resume the drive." goes on past it."""
    d = read(nn)
    return write(nn, {**d, "state": "paused", "passed": d["passed"] + [point]})


def resume(nn: str) -> dict:
    d = read(nn)
    return write(nn, {**d, "state": "running"}) if d.get("state") == "paused" else d


def close(nn: str, at: str, said: str) -> str:
    """Stage AT's summary, the words said in chat, kept as summaries/AT.md.
    Then the stage is marked closed, with no drive when none was taken.
    Returns the summary's path."""
    out = summary(nn, at)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write(said.strip("\n") + "\n")
    d = read(nn) or {"drive": "", "state": "", "taken": "", "closed": {}, "passed": []}
    d["closed"][at] = time.strftime(transcripts.STAMP)
    write(nn, d)
    return out


def end(nn: str) -> dict:
    return write(nn, {**read(nn), "state": "ended"})


# ---- each mission's work, and each stage's summary ---------------------------------

def report(nn: str, k: str) -> str:
    """Where mission K's work is kept, in aeam lead NN's folder."""
    return os.path.join(registry.folder(nn), REPORTS, k)


def summary(nn: str, at: str) -> str:
    """Where stage AT's summary is kept, in aeam lead NN's folder."""
    return os.path.join(registry.folder(nn), SUMMARIES, f"{at}.md")


def waiting(nn: str, k: str, words: str) -> str:
    """What finished mission K left, waiting for the next stage's close, in
    the one file its lead sends up there. Returns that file."""
    out = os.path.join(registry.folder(nn), POINTS, WAITING)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "a") as f:
        f.write(f"## {k}\n\n{words.strip()}\n\n")
    return out


def batch(nn: str, at: str) -> str:
    """Every point waiting, moved into points/AT.md as one batch: the file,
    or "" when none waits and none was sent for AT. Run twice, it names the
    same file."""
    src = os.path.join(registry.folder(nn), POINTS, WAITING)
    out = os.path.join(registry.folder(nn), POINTS, f"{at}.md")
    if os.path.isfile(src):
        with open(src) as f, open(out, "a") as g:
            g.write(f.read())
        os.remove(src)
    return out if os.path.isfile(out) else ""


def stopped(nn: str, k: str, number: str) -> str:
    """When mission K's session NUMBER stopped, written as a bookmark is.

    Its kept transcript, in reports/K/, names the session's own on its
    third line. That one's last record is its stop. "" when either is gone.
    """
    try:
        with open(os.path.join(report(nn, k), f"transcript-{number}.md")) as f:
            head = [f.readline() for _ in range(3)]
    except OSError:
        return ""
    own = head[2].strip().removeprefix("Transcript: ") if head[2].startswith("Transcript: ") else ""
    return max((transcripts.stamp(d) for d in registry.tail(own) if d.get("timestamp")), default="")


def keep(nn: str, k: str, number: str) -> list:
    """Session NUMBER's work, kept for mission K in aeam lead NN's
    reports/K/: every file of its folder but its screenshots, its looks/
    folder whole, then its transcript, as transcripts.copy writes one.
    Returns every path kept.

    Kept again, a file replaces the one it kept before, so a mission
    kept twice catches up.
    """
    src, dst = registry.folder(number), report(nn, k)
    looks = os.path.join(src, LOOKS)
    kept = []
    for base, _, names in os.walk(src):
        for n in sorted(names):
            if (base == src and n in SEAT) or (n.lower().endswith(SHOTS) and not
                                               os.path.join(base, "").startswith(os.path.join(looks, ""))):
                continue
            to = os.path.join(dst, os.path.relpath(os.path.join(base, n), src))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copy2(os.path.join(base, n), to)
            kept.append(to)
    out = os.path.join(dst, f"transcript-{number}.md")
    if transcripts.copy(number, out):
        kept.append(out)
    return kept


# ---- what the Plan page shows ---------------------------------------------------

def line(nn: str, act: str) -> str:
    """The line a press of a plan button types into aeam lead NN.

    Drive the whole plan types /1-team drive plan. A command typed into a
    working session waits until its turn ends, while plain words land at
    its next step, so a team lead at work takes "Drive the plan." Pause
    and Resume type their own words, which land either way.
    """
    if act == "pause":
        return PAUSE
    if act == "resume":
        return RESUME
    return handed(nn, PLAN) if act == PLAN else ""


def busy(nn: str) -> bool:
    """Whether aeam lead NN works now. A command typed into a working
    session waits until its turn ends, while plain words land at its next
    step."""
    mine = registry.entries().get(nn) or {}
    return (registry.claude_records().get(mine.get("session_id")) or {}).get("status") == "busy"


def handed(nn: str, key: str) -> str:
    """The line that hands aeam lead NN the plan, a stage or a mission:
    /1-team drive A2, or "Drive A2." while it works."""
    return f"Drive {'the plan' if key == PLAN else key}." if busy(nn) else f"{DRIVE} {key}"


def controls(nn: str, d: dict) -> str:
    """The plan's two buttons, in the team bar: Drive the whole plan, green
    and checked once the plan is driven, then play/pause, pause while the
    drive runs, play while it is paused, greyed while nothing is driven. A
    press types its line."""
    planned = driving(d) and PLAN in words(d)
    act = {"running": "pause", "paused": "resume"}.get(d.get("state", ""), "")

    def tip(a: str) -> str:
        return page.esc(f'Types "{line(nn, a)}" into your team lead\'s chat')

    return (f'<button class="btn ask{" taken" if planned else ""}" title="{tip(PLAN)}" '
            f'onclick="pressType(this,\'\', true, \'\', \'{PLAN}\')">'
            f'{page.icon("check" if planned else "drive", 11)}Drive the whole plan</button>'
            + (f'<button class="btn ask sq" title="{tip(act)}" onclick="pressType(this,\'\', true, \'\', \'{act}\')">'
               f'{page.icon("play" if act == "resume" else "pause", 11)}</button>' if act
               else f'<button class="btn ask sq" title="Nothing is driven" disabled>{page.icon("pause", 11)}</button>'))


# Each moment's skills, shown on hover.
SKILLS = {
    "kick": "team-mission writes each ready mission · plan-page.py queue · schedule.py fire, from its launch page",
    "work": "session-control drives each session · team-check checks each finish",
    "close": "session-control keeps each transcript, then stops each session · a short summary in chat",
}


def hour(when) -> str:
    """A time on this Mac's clock, as a row and a finish show it: 14:05 today,
    Mon 18:00 on another day. `when` is a stamp, or epoch seconds."""
    if isinstance(when, str):
        try:
            at = time.strptime(when, transcripts.STAMP)
        except ValueError:
            return ""
    else:
        at = time.localtime(when)
    return time.strftime("%H:%M" if at[:3] == time.localtime()[:3] else "%a %H:%M", at)


def moments(d: dict, at: str, missions: list, done: bool, launch: bool) -> str:
    """Stage AT's three moments, while a drive runs: launch, work, close.

    Shown whatever the drive holds, a session, a stage or the whole plan,
    as long as one is running or paused.

    A stage is launched once one of its sessions claimed, at its first
    queue stamp. Its work is done once every mission stopped: `done`. It is
    closed once the drive closed it, or I did before the drive. `launch`
    marks a row holding Launch page: a stage none of whose missions launched.
    """
    if not driving(d):
        return ""
    kicked = any(m.get("session") for m in missions)
    kick = min((m["queued"] for m in missions if m.get("queued")), default="") if kicked else ""
    closed = d["closed"].get(at)
    paused = d["state"] == "paused"
    work = (("ok", "✓", "") if done else ("nx", "‖" if paused else "●", "paused" if paused else "")
            if kicked else ("no", "–", ""))

    def mo(cls: str, mark: str, word: str, tip: str, when: str = "") -> str:
        return (f'<span class="mo {cls}" title="{page.esc(tip)}"><b>{mark}</b>{word}'
                + (f'<span class="t">{page.esc(when)}</span>' if when else "") + "</span>")

    arrow = '<span class="ar">→</span>'
    return ('<div class="mom">'
            + mo("ok" if kicked else "no", "✓" if kicked else "–", "Kick off", SKILLS["kick"], hour(kick))
            + (f'<button type="button" class="btn lp" title="The launch page Stage {at}\'s missions launch from" '
               f'onclick="launchPage(\'{at}\')">{page.icon("launch", 11)}Launch page</button>' if launch else "")
            + arrow + mo(*work[:2], "Work", SKILLS["work"], work[2])
            + arrow + mo("ok" if closed is not None else "no", "✓" if closed is not None else "–", "Close",
                         SKILLS["close"], hour(closed or ""))
            + "</div>")


# The whole plan's head, and each stage row's moments. Launch page asks
# 1100's hub to open the team lead's launch page, or opens it in place when
# the page stands alone.
STYLE = """<style>
  #items .phead { display:flex; align-items:center; flex-wrap:wrap; gap:8px 12px; margin:0 0 14px; }
  #items .phead h1.q { margin:0; }
  #items .mom { display:flex; flex-wrap:wrap; align-items:center; gap:4px 10px; margin:0 0 8px; font-size:12px; }
  #items .mom .mo { display:inline-flex; align-items:center; gap:6px; color:var(--text); cursor:help; }
  #items .mom .mo b { width:1.1em; text-align:center; }
  #items .mom .mo.ok b { color:var(--green); }
  #items .mom .mo.nx b { color:var(--blue); }
  #items .mom .mo.no { color:var(--dim); }
  #items .mom .mo.no b { color:var(--grey); }
  #items .mom .t { color:var(--dim); }
  #items .mom .ar { color:var(--grey); }
  #items .mom .btn.lp { height:22px; padding:0 8px; font-size:11px; }
</style>
<script>
function launchPage(at) {
  if (parent === window) location.href = location.pathname.replace('/plan/', '/launch/');
  else parent.postMessage({ws: 1, open: 'launch', stage: at}, '*');
}
</script>
"""
