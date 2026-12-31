#!/usr/bin/env python3
"""handover.py — a seat handed to a fresh session, and the press that types it into a seat's pane."""

import json
import os
import re
import time

import accounts
import context
import finish
import hear
import launch
import missions
import page
import panes
import plans
import ports
import registry
import successor
import wake

HANDOVERS = "handovers"
# What a seat's session writes there right before it goes, by REPORT_LINE. A mission's final report sits elsewhere:
# mission-close.py writes that one, unless its session did.
REPORT = "report.md"
REPORT_LINE = "/session-report handover"
# Stand-in: seconds a session has to write it.
REPORTING = 300
# The finishes of a session that can write none.
MUTE = ("full", "capped", "error")
# The handovers a plan's small mission takes, one that only reads, searches or tests; its fourth is refused. No other seat has a cap.
LIMIT = 3
# What a stuck session writes in its folder before its seat goes: what blocks, what it tried, what failed, how things run.
STUCK = "stuck.md"
# The skills a session working by a checklist runs, as each saved conversation lists them.
LISTED = re.compile(r"^→ ran (?:coder|session)-checklist\b", re.M)
RESUME = "resume.json"
ACCOUNTS = sorted(set(registry.ACCOUNTS.values()))
# A model or an effort that takes System's, whatever the seat was named.
SYSTEM = "system"
# An account picked as the order's next, over one resume.json keeps.
NEXT = "next"

FILE = "handover.json"
RESUME_LINE = "/session-resume"
# Claude Code records a prompt a hook blocked with these words, then the hook's sentence.
BLOCKED = "operation blocked by hook:"
# The states that take a line as a fresh prompt.
SAFE = ("idle", "shell")
# Seconds each step may take: the copy and the launch, which waits out a
# claim, and the successor's first turn, which takes the seat.
LAUNCHING = registry.CLAIM + 60
SEATING = 300
# Stand-in: how long Handed over shows before the page goes.
CLEARS = 2.5
# A press's steps, in order. One that fails says why instead.
STEPS = ("saving", "launching", "done")


def settings(words: list) -> tuple:
    """The settings my words name (account A, model M, effort E, any order), and the words left over."""
    # A bare effort word is its effort, so "account 3 max" names both. "system" takes System's.
    got, odd, i = {}, [], 0
    while i < len(words):
        w = words[i].lower()
        then = words[i + 1] if i + 1 < len(words) else ""
        if w == "account" and then in ACCOUNTS:
            got["account"], i = then, i + 2
        elif w == "model" and then:
            got["model"], i = SYSTEM if then.lower() == SYSTEM else then, i + 2
        elif w == "effort" and then.lower() in (*panes.EFFORTS, SYSTEM):
            got["effort"], i = then.lower(), i + 2
        elif w in panes.EFFORTS:
            got["effort"], i = w, i + 1
        else:
            odd.append(words[i])
            i += 1
    return got, odd


def copies(nn: str) -> list:
    """Session NN's saved conversations, oldest first: 1.md, 2.md."""
    try:
        names = os.listdir(os.path.join(registry.folder(nn), HANDOVERS))
    except OSError:
        return []
    return sorted((n for n in names if re.fullmatch(r"\d+\.md", n)), key=lambda n: int(n[:-3]))


def written(nn: str, name: str) -> float:
    """When a file of seat NN's handovers was written, 0 when it holds none."""
    try:
        return os.path.getmtime(os.path.join(registry.folder(nn), HANDOVERS, name))
    except OSError:
        return 0.0


def reads(nn: str) -> list:
    """What seat NN's successor reads: the report, then each conversation it lacks, the last one always."""
    # The first conversation saved after a report is the one it was written in. With no report, all are read.
    kept, at = copies(nn), written(nn, REPORT)
    if not at:
        return kept
    return [REPORT, *([n for n in kept if written(nn, n) > at][1:] or kept[-1:])]


def by_checklist(nn: str) -> bool:
    """Whether seat NN works by a checklist: its plan marks its mission so, or a session of it ran the skill."""
    if (owned := plans.owners(registry.entries()).get(nn)) and plans.mission(*owned).get("checklist") is True:
        return True
    for name in copies(nn):
        with open(os.path.join(registry.folder(nn), HANDOVERS, name), encoding="utf-8", errors="replace") as f:
            if LISTED.search(f.read()):
                return True
    return False


def capped(nn: str) -> tuple:
    """The plan whose mission seat NN works, as (its lead, the mission's id), or () for a seat with no cap."""
    # A small mission handed over past LIMIT is too big: it closes, and its lead splits the work left. One that
    # builds by a checklist outlives its sessions, and is never split.
    return () if by_checklist(nn) else plans.owners(registry.entries()).get(nn, ())


def saved(nn: str) -> dict:
    """The settings resume.json keeps for session NN's successor, or none."""
    try:
        with open(os.path.join(registry.folder(nn), RESUME)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def keep(nn: str, named: dict) -> None:
    """Write the settings named into resume.json. A setting not named stays."""
    merged = {**saved(nn), **named}
    registry.write_whole(os.path.join(registry.folder(nn), RESUME), json.dumps(merged) + "\n")


def named(nn: str) -> dict:
    """The model and effort seat NN's launch named: lib/launch.py's NAMED."""
    # Stand-in: a seat launched before that file existed names its own claude line's model and effort.
    got = launch.named_of(nn)
    if got is not None:
        return got
    mine = registry.entries().get(nn) or {}
    rec = registry.claude_records().get(mine.get("session_id")) or {}
    return own(int(rec.get("pid") or 0))


def carried(nn: str, words: dict | None = None) -> dict:
    """What seat NN's successor launches on: my words, then resume.json, then what its seat was named."""
    # A setting left out takes System's, as any launch does; so does an account the list no longer holds.
    got = {**named(nn), **saved(nn), **(words or {})}
    if got.get("account") not in ACCOUNTS:
        got.pop("account", None)
    return {k: got[k] for k in ("account", "model", "effort") if got.get(k) and got[k] != SYSTEM}


def message(nn: str) -> str:
    """The successor's first message: take the seat, read what reads() names, go on."""
    # A driven seat ends its turn: its driver's next words are its work. hooks/unwatched.py arms its wait again.
    # Otherwise a team lead's successor takes the plan, and any other lays out its next steps.
    press = progress(nn)
    by = press.get("by", "") if press.get("step") == "launching" else ""
    drives = successor.line(nn)
    if by and by_checklist(nn) and not press.get("stuck"):
        # Its list holds its next line, so it waits for no word of its driver's.
        go = f"Then run `/session-resume`, and go on by your checklist at once. Session {by} drives you."
    elif by:
        go = (f"Then run `{drives}`. " if drives else "") + (
            f"Then stay idle. Session {by} drives you: its next words are what you do next.")
    else:
        go = f"Then run `{drives or '/session-resume'}`."
    seated = (f"First, run the skill `0-session` with exactly `{nn} keep`. "
              f"It gives you session {nn}'s number, name and folder, and retires its old pane. ")
    if by and press.get("stuck"):
        # The old conversation would hand over the view that got stuck.
        file = missions.file(nn)
        walk = os.path.join(os.path.dirname(file), f"{os.path.basename(file).split('-')[0]}-walk", "")
        return (f"{seated}Its last session got stuck, and you bring fresh eyes. Read your mission, `{file}`, whole, and its "
                f"objectives beside it. Then read `.claude/state/sessions/{nn}/{STUCK}`: what blocks, what was tried, "
                f"what failed, and each start command. Start a server or a walk by that command alone. Then read its saved walk, `{walk}`, if it exists. Its conversation sits in "
                f"`.claude/state/sessions/{nn}/{HANDOVERS}/`: open it only for a fact these files lack. "
                f"Look for another way in, and never repeat a try {STUCK} lists. {go}")
    files = reads(nn)
    listed = ", then ".join(f"`.claude/state/sessions/{nn}/{HANDOVERS}/{n}`" for n in files)
    what = ("the report your predecessor wrote, then my last conversation with it" if REPORT in files
            else f"my conversation with session {nn}")
    return (f"{seated}Then read {listed}, whole, in this order: {what}. You now hold its seat. "
            f"Open any other file there only for a fact these lack. {go}")


# ---- the press ----------------------------------------------------------------

def path(nn: str) -> str:
    return os.path.join(registry.folder(nn), FILE)


def failure(copy: str, then: str) -> str:
    """A step failing after the save: the copy first, then what failed."""
    return (f"Saved as {copy}. " if copy else "Saved. ") + then


def progress(nn: str) -> dict:
    """The press running on seat NN, or the last one, which failed. Nothing when none."""
    try:
        with open(path(nn)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(got, dict):
        return {}
    if got.get("step") in STEPS and not ports.alive(got.get("pid", 0)):
        if got["step"] == "done":
            return {}
        cut = (f"press was cut short when {'session ' + got['by'] if got.get('by') else 'its program'} "
               f"stopped. Hand over again.")
        return {"step": "failed", "said": failure(got.get("copy", ""), "Then its " + cut)
                if got["step"] == "launching" else "Its " + cut}
    return got


def note(nn: str, **press) -> None:
    """Write the press's step, and the process running it."""
    # A new file each time, so the folder's watch hears it.
    registry.write_whole(path(nn), json.dumps({**press, "pid": os.getpid()}) + "\n")


def size(transcript: str) -> int:
    try:
        return os.path.getsize(transcript)
    except OSError:
        return 0


def status(session_id: str) -> str:
    return (registry.claude_records().get(session_id) or {}).get("status", "")


def answer(transcript: str, at: int, seconds: float) -> str:
    """The sentence a hook blocked my line with, read past byte `at`; empty when none came in time."""
    got = []

    def blocked() -> bool:
        try:
            with open(transcript, "rb") as f:
                f.seek(at)
                lines = f.read().split(b"\n")
        except OSError:
            return False
        for line in lines:
            if BLOCKED.encode() not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict) and d.get("type") == "system" and isinstance(d.get("content"), str):
                got.append(d["content"].partition(BLOCKED)[2].strip())
                return True
        return False

    hear.until(blocked, files=[transcript], seconds=seconds)
    return got[0] if got else ""


def report(nn: str, mine: dict, pane: str) -> str:
    """Has seat NN's session write REPORT, from what it holds, and waits for that turn's end; why not, or ""."""
    # One that writes none in time is handed over without: its successor reads its conversations, by reads().
    sid, before = mine.get("session_id", ""), written(nn, REPORT)
    if finish.read(nn)["kind"] in MUTE or len(copies(nn)) >= LIMIT and capped(nn):
        return ""
    if not panes.say(pane, REPORT_LINE, clear=True):
        return page.gone(nn)
    over = lambda: written(nn, REPORT) > before and status(sid) in SAFE
    folder = registry.folder(nn)
    if not hear.until(over, seconds=REPORTING, files=[folder, os.path.join(folder, HANDOVERS), mine.get("transcript", "")]) \
            and status(sid) not in SAFE:
        return f"Session {nn} still writes its report. Hand it over again once its turn ends."
    return ""


def press(nn: str, mine: dict, pane: str, pick: dict, since: int, by: str = "", stuck: bool = False) -> None:
    """The press, step by step; a step that fails ends it, saying why. `by` is the driver, "" when I press."""
    # Each line waits for the hook before it to answer.
    transcript, sid = mine.get("transcript", ""), mine.get("session_id", "")
    failed = lambda said: note(nn, step="failed", said=said, by=by)
    # A stuck session's report is its STUCK page, already written.
    if not stuck and (why := report(nn, mine, pane)):
        return failed(why)
    # The account picked, else the one saved for this handover, else my
    # account rule's for the model and effort it launches on, else the
    # order's next. NEXT picks the order's next over all three. A saved
    # one the list no longer holds is passed over. take() moves the order
    # on, so it runs only when needed.
    acct = pick["account"] if pick["account"] in ACCOUNTS else ""
    if not acct and pick["account"] != NEXT:
        kept, now = carried(nn), {"model": accounts.model(), "effort": accounts.effort()}
        model, effort = (now[k] if pick.get(k) == SYSTEM else pick.get(k) or kept.get(k) or now[k]
                         for k in ("model", "effort"))
        acct = kept.get("account", "") or accounts.ruled(model, effort)
    acct = acct or accounts.take()
    # A model or an effort goes in the line only when picked. One left out
    # is session-resume's: carried(), then System's.
    step = {"since": since, "copy": "", "by": by, "stuck": stuck,
            "typed": f"{RESUME_LINE} {nn} account {acct}" + "".join(
                f" {k} {pick[k]}" for k in ("model", "effort") if pick.get(k))}
    note(nn, step="launching", **step)
    at = size(transcript)
    if not panes.say(pane, step["typed"], clear=True):
        return failed(page.gone(nn))
    said = answer(transcript, at, LAUNCHING)
    if "successfully" not in said:
        return failed(said or f"{RESUME_LINE} never answered.")
    step["copy"] = copy = (re.search(r"handovers/\d+\.md", said) or [""])[0]
    seat = lambda: (registry.entries().get(nn) or {}).get("session_id")
    if not hear.until(lambda: seat() not in (None, sid), seconds=SEATING,
                      files=[registry.WORK, registry.folder(nn), os.path.join(registry.folder(nn), registry.RECORD)]):
        return failed(failure(copy, f"Then seat {nn}'s successor never took it."))
    note(nn, step="done", **step)
    time.sleep(CLEARS)
    try:
        os.remove(path(nn))
    except OSError:
        pass


def own(pid: int) -> dict:
    """The model and effort a session's own claude line named, when it did."""
    line = next((c for p, _, c in wake.table() if p == pid), "")
    return {k: m.group(1) for k in ("model", "effort") if (m := re.search(rf"--{k}\s+(\S+)", line))}


def unwritten(nn: str) -> bool:
    """Whether seat NN's session wrote no STUCK page of its own: none, or an earlier session's."""
    try:
        wrote = os.path.getmtime(os.path.join(registry.folder(nn), STUCK))
    except OSError:
        return True
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(wrote)) < (registry.entries().get(nn) or {}).get("claimed", "")


def hand(nn: str, by: str, stuck: bool = False) -> str:
    """Seat NN handed over by the driver at seat BY, through the press; one line, "successfully" or why not."""
    # It picks nothing, so the successor launches on carried(), then System's settings.
    why, mine, pane = page.typable(nn, SAFE)
    if why:
        return why
    if progress(nn).get("step") in STEPS:
        return f"A handover of seat {nn} already runs. Nothing was typed."
    if stuck and not missions.file(nn):
        return f"Seat {nn} works no mission file, so a fresh session would start blind. Hand it over without --stuck."
    if stuck and unwritten(nn):
        return (f"Session {nn} wrote no {STUCK} yet. Type it the line team-drive's stall.md gives, under "
                "Two in a row. Then hand it over.")
    pick = {"account": "", "model": "", "effort": ""}
    since = context.crossed(mine.get("transcript", ""), context.threshold())
    note(nn, step="saving", since=since, by=by)
    press(nn, mine, pane, pick, since, by, stuck=stuck)
    got = progress(nn)
    if got.get("step") == "failed":
        return got.get("said", "The handover failed.")
    return f"Seat {nn} successfully handed over. Its successor holds it now."
