#!/usr/bin/env python3
"""drive.py — what my team lead drives, kept in its drive.json, and what its page shows of it."""

import json
import os
import re
import shutil
import time

import follow
import page
import plans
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
# tools/drive.py exits PAUSED on reaching a pause
# point. tools/schedule.py's fire exits LAUNCHED once every row launched.
PAUSED = 3
LAUNCHED = 0

# A flow's looks pictures, for my eyes on its driver's Screenshots tab:
# looks/<flow>/<look>/<ending>-<width>.png, as each console's looks test saves them.
LOOKS = "looks"

# A closed session's report, the one file of its folder every close keeps.
REPORT = "report.md"

# What a close keeps beyond the report and the transcript, each path beside
# its reason, one line each: - `lessons.md` · Handover: a successor resumes from it.
KEPT = "kept.md"
KEPT_LINE = re.compile(r"^- `(.+?)` · (.+)$")

# What a page reads from a kept folder, kept whenever the closed folder holds it.
STANDING = {
    LOOKS: "My Screenshots tab shows a flow's looks pictures from it.",
    plans.PLAN: "The Teams page draws a closed team's plan from it.",
    "missions": "The Teams page reads a closed team's finish lines from it.",
}

# A drive's folder in its driver's own, tools/drive.py's, and its record
# there, named as a team lead's is.
FOLDER = "drive"


def home(nn: str) -> str:
    """Seat NN's drive folder."""
    return os.path.join(registry.folder(nn), FOLDER)


def record(nn: str) -> dict:
    """The drive seat NN runs, launched or took, as its record keeps it, or {}."""
    try:
        got = json.loads(registry.kept(os.path.join(home(nn), FILE), registry.words) or "")
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def held(nn: str) -> bool:
    """Whether I put seat NN's drive on hold, its own or its driver's."""
    if state(nn) == "paused":
        return True
    up = driver(nn)
    return record(nn).get("state") == "paused" or bool(up) and record(up).get("state") == "paused"


def driven_by(by: str) -> dict:
    """A drive record's fields naming seat BY its driver: its number, and the session holding it now."""
    # The session id too, so a reused number never drives it.
    return {"by": by, "by_session": (registry.entries().get(by) or {}).get("session_id", "")}


def driver(nn: str) -> str:
    """The seat driving seat NN's drive, while that session or its successor holds it, else ""."""
    d = record(nn)
    by = str(d.get("by", ""))
    held = registry.entries().get(by) if by else None
    return by if follow.same({"session": d.get("by_session", "")}, held, by) else ""


def thinker(nn: str) -> str:
    """The thinker answering team lead NN's driver, where it types what no rule settles, else ""."""
    by = driver(nn)
    d = record(by) if by else {}
    # "answers" names one that took the plan's writer's place; the writer stays "thinker".
    return str(d.get("answers") or d.get("thinker") or "")


# ---- the file -------------------------------------------------------------------

def path(nn: str) -> str:
    return os.path.join(registry.folder(nn), FILE)


def read(nn: str) -> dict:
    """Team lead NN's drive, or {} when it never took one."""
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
    """running, paused or ended, or "" when team lead NN drives nothing."""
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
    """Team lead NN takes the drive of each key: "plan", a stage's letter, or a mission's id."""
    d = read(nn)
    was = words(d) if driving(d) else []
    held = list(was)
    for k in keys:
        if k == PLAN:
            held = [PLAN]  # the plan holds every other key
        elif PLAN not in held and k not in held:
            held.append(k)
    fresh = not driving(d) or (PLAN in held and PLAN not in was)
    # A paused drive stays paused, so a successor taking its seat's drive again never undoes my pause.
    d = {"drive": " ".join(held), "state": d["state"] if driving(d) else "running",
         "taken": time.strftime(transcripts.STAMP) if fresh else d["taken"],
         "closed": d.get("closed", {}), "passed": d.get("passed", [])}
    if PLAN in held:
        # DONE: stages I closed before the drive, with when each last session stopped.
        for at, when in (done or {}).items():
            d["closed"].setdefault(at, when)
    return write(nn, d)


def pause(nn: str) -> dict:
    d = read(nn)
    return write(nn, {**d, "state": "paused"}) if d.get("state") == "running" else d


def reach(nn: str, point: str) -> dict:
    """The drive pauses at POINT, marked passed so "Resume the drive." goes on past it."""
    d = read(nn)
    return write(nn, {**d, "state": "paused", "passed": d["passed"] + [point]})


def resume(nn: str) -> dict:
    d = read(nn)
    return write(nn, {**d, "state": "running"}) if d.get("state") == "paused" else d


def close(nn: str, at: str, said: str) -> str:
    """Stage AT's summary kept as summaries/AT.md, then the stage marked closed; returns the path."""
    # A close never opens the next letter: a mission of a later letter may already run.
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
    """Where mission K's work is kept, in team lead NN's folder."""
    # One folder per mission, so a number used again never overwrites one.
    return os.path.join(registry.folder(nn), REPORTS, k)


def summary(nn: str, at: str) -> str:
    """Where stage AT's summary is kept, in team lead NN's folder."""
    return os.path.join(registry.folder(nn), SUMMARIES, f"{at}.md")


def waiting(nn: str, k: str, words: str) -> str:
    """What finished mission K left, added to the file waiting for the next stage's close; returns it."""
    out = os.path.join(registry.folder(nn), POINTS, WAITING)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "a") as f:
        f.write(f"## {k}\n\n{words.strip()}\n\n")
    return out


def batch(nn: str, at: str) -> str:
    """Every point waiting, moved into points/AT.md as one batch: that file, or "" with none."""
    src = os.path.join(registry.folder(nn), POINTS, WAITING)
    out = os.path.join(registry.folder(nn), POINTS, f"{at}.md")
    if os.path.isfile(src):
        with open(src) as f, open(out, "a") as g:
            g.write(f.read())
        os.remove(src)
    return out if os.path.isfile(out) else ""


def stopped(nn: str, k: str, number: str) -> str:
    """When mission K's session NUMBER stopped, written as a bookmark is, or ""."""
    # The kept transcript's third line names the session's own; its last record is the stop.
    try:
        with open(os.path.join(report(nn, k), f"transcript-{number}.md")) as f:
            head = [f.readline() for _ in range(3)]
    except OSError:
        return ""
    own = head[2].strip().removeprefix("Transcript: ") if head[2].startswith("Transcript: ") else ""
    return max((transcripts.stamp(d) for d in registry.tail(own) if d.get("timestamp")), default="")


def named(said: list) -> dict:
    """Each "path: reason" a closer typed, as {path: reason}; no reason keeps "" for unkept() to refuse."""
    out = {}
    for s in said:
        path, _, why = s.partition(":")
        out[path.strip().strip("`").rstrip("/")] = why.strip()
    return out


def unkept(number: str, more: dict) -> list:
    """Why each path a closer named cannot be kept from session NUMBER's folder; [] when all can."""
    src = os.path.realpath(registry.folder(number))
    why = []
    for path, reason in more.items():
        at = os.path.realpath(os.path.join(src, path))
        if not reason:
            why.append(f"`{path}` names no reason")
        elif not path or os.path.isabs(path) or not at.startswith(src + os.sep):
            why.append(f"`{path}` is outside its folder")
        elif not os.path.exists(at):
            why.append(f"`{path}` is not in its folder")
    return why


def keep(nn: str, k: str, number: str, more: dict | None = None) -> list:
    """Session NUMBER's report, transcript, STANDING and MORE, kept in team lead NN's reports/K/; returns each path."""
    src, dst = registry.folder(number), report(nn, k)
    reasons = {p: w for p, w in STANDING.items() if os.path.exists(os.path.join(src, p))} | (more or {})
    kept = []
    for rel in [REPORT, *reasons]:
        at = os.path.join(src, rel)
        files = [at] if os.path.isfile(at) else [os.path.join(b, n) for b, _, ns in os.walk(at) for n in sorted(ns)]
        for f in files:
            to = os.path.join(dst, os.path.relpath(f, src))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copy2(f, to)
            kept.append(to)
    if reasons:
        path = os.path.join(dst, KEPT)
        try:
            with open(path) as f:
                before = dict(m.groups() for l in f if (m := KEPT_LINE.match(l.rstrip("\n"))))
        except OSError:
            before = {}
        with open(path, "w") as f:  # both keeps' lines, so a mission kept twice catches up
            f.write("".join(f"- `{p}` · {w}\n" for p, w in (before | reasons).items()))
        kept.append(path)
    out = os.path.join(dst, f"transcript-{number}.md")
    if transcripts.copy(number, out):
        kept.append(out)
    return kept


# ---- what the Plan page shows ---------------------------------------------------

def line(nn: str, act: str) -> str:
    """The line a press of a plan button types into team lead NN."""
    if act == "pause":
        return PAUSE
    if act == "resume":
        return RESUME
    return handed(nn, PLAN) if act == PLAN else ""


def busy(nn: str) -> bool:
    """Whether team lead NN works now."""
    mine = registry.entries().get(nn) or {}
    return (registry.claude_records().get(mine.get("session_id")) or {}).get("status") == "busy"


def handed(nn: str, key: str) -> str:
    """The line that hands team lead NN the plan, a stage or a mission."""
    # A command typed into a working session waits for its turn's end; plain words land at its next step.
    return f"Drive {'the plan' if key == PLAN else key}." if busy(nn) else f"{DRIVE} {key}"


def controls(nn: str, d: dict) -> str:
    """The plan's two buttons in the team bar, Drive the whole plan and play/pause; a press types its line."""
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
    "work": "drive drives each session · team-check checks each finish",
    "close": "drive keeps each transcript, then stops each session · a short summary in chat",
}


def hour(when) -> str:
    """WHEN, a stamp or epoch seconds, on this Mac's clock, with its weekday when not today."""
    if isinstance(when, str):
        try:
            at = time.strptime(when, transcripts.STAMP)
        except ValueError:
            return ""
    else:
        at = time.localtime(when)
    return time.strftime("%H:%M" if at[:3] == time.localtime()[:3] else "%a %H:%M", at)


def moments(d: dict, at: str, missions: list, done: bool, launch: bool) -> str:
    """Stage AT's three moments, launch, work and close, while a drive runs or is paused."""
    if not driving(d):
        return ""
    kicked = any(m.get("session") for m in missions)
    # Launched once one session claimed; its time is the first queue stamp.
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
