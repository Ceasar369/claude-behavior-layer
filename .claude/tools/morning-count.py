#!/usr/bin/env python3
"""morning-count.py — counts how my sessions behaved on one day, from what the disk already holds, with no AI."""

import argparse
import datetime
import os
import posixpath
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import gaps  # noqa: E402
import heavy  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402

GAPS, UNSEEN, OWED, UNPROVEN, WAITED, CARRIED = NAMES = (
    "saves opening a missing-file gap",
    "new test files never seen red",
    "test files owed, not green after their last edit",
    "sessions with no tester, ending without types and style green",
    "hours waited in the test line",
    "answers asking you to carry a message to another session")
STAMP = "%Y-%m-%d %H:%M:%S"
# A session working past midnight is judged as it stood when the 7:00 run reads it.
MORNING = datetime.timedelta(days=1, hours=7)

# A session opened to try my behaviour on made-up work, by its title.
TEST_PANE = re.compile(r"plain-(work|ask)|first-words|(writer|api|resume|checklist|message|mend|third|fourth|skill|"
                       r"verification)-(re)?test$|launch-message|trial-proof|plan-trial|test-loop")
PROJECT = re.compile(rf".*/{re.escape(os.path.basename(registry.ROOT))}(?:-fix-\d+)?/")
# Prototypes, and the almanac's drawings: no product code.
NOT_CODE = re.compile(r"code/(prototypes|almanac/(flows|walks|open|pink|policy|dist|src/generated|src/read))")
TEST_FILE = re.compile(r"\.test\.tsx?$")
A_TEST = re.compile(r"^\s*(?:await\s+)?(?:t\.)?(?:test|it)\(", re.M)
PACKAGE = re.compile(r"code/[\w-]+(?:/(?:backend|frontend|vendors))?")
# Folders with no types or style check of their own.
UNCHECKED = ("code/checks",)
MISSION = re.compile(r"You are mission|mission-rules")
TESTER = re.compile(r"tester|tests your work|reads your work")
ACTION = re.compile(r"\*\*Your move\.?\*\*[.:\s]*(?:Ruling.{0,120}?)?Action\b[:.]?(.*)", re.S)
CARRY = re.compile(r"\b(send|paste|hand)\b.{0,60}\b(message|block|line|words|notes|draft|this|cases)\b.{0,70}"
                   r"\bsession \d\d", re.S | re.I)
NO_CARRY = re.compile(r"whole check|nightly|verdicts|side note, then send")
SEAT = re.compile(r"session (\d\d), in (\S+)")
EXIT = re.compile(r"exit (\S+)")


def ends(text: str, n: int) -> str:
    """TEXT's two ends: a mission names its tester there, a page it quotes in the middle."""
    return text if len(text) <= 2 * n else text[:n] + text[-n:]


def sessions(start: str, until: str) -> list:
    """Each session writing between START and UNTIL, its agents' work joined to it, test panes left out."""
    held, seen = {}, set()
    paths = transcripts.since(datetime.datetime.strptime(start, STAMP), agents=True)
    for path in sorted(paths, key=os.path.getmtime):
        agent = f"{os.sep}subagents{os.sep}" in path
        sid = path.split(f"{os.sep}subagents")[0].split(os.sep)[-1].removesuffix(".jsonl")
        s = held.setdefault(sid, {"title": "", "edits": [], "asked": [], "mission": "", "answers": [], "times": []})
        said = None
        for d in transcripts.records(path):
            s["title"] = s["title"] if agent else d.get("customTitle") or s["title"]
            at = transcripts.when(d, STAMP) if d.get("type") in ("user", "assistant") else ""
            if not at or at > until:
                continue
            # A resumed session's transcript opens on a copy of the old one's records.
            copied = d.get("uuid") in seen
            seen.add(d.get("uuid"))
            s["times"] += [] if copied else [at]
            text = transcripts.texts(d["message"]).strip()
            content = d["message"].get("content")
            blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            if d["type"] == "assistant":
                s["edits"] += [(at, PROJECT.sub("", b["input"].get("file_path") or ""), b["input"]) for b in blocks
                               if b.get("type") == "tool_use" and b["name"] in ("Edit", "Write")
                               and not copied and at >= start]
                said = (at, text) if text and not copied else said
                continue
            for b in blocks:
                if b.get("type") == "tool_result":
                    got = ends(transcripts.texts(b), 1500)
                    s["mission"] += got if MISSION.search(got) else ""
            if agent or not text or d.get("isMeta"):
                continue
            s["asked"].append(ends(text, 4000))
            if said and not copied and not text.startswith(transcripts.HELD):
                s["answers"].append(said)
                said = None
        if said and not agent:
            s["answers"].append(said)
    return [s for s in held.values() if not TEST_PANE.search(s["title"])]


def carried(found: list, day: str) -> int:
    """The answers of DAY whose move is my hands carrying a message."""
    moves = [m[1][:260] for s in found for at, text in s["answers"] if at.startswith(day) and (m := ACTION.search(text))]
    return sum(bool(CARRY.search(m)) and not NO_CARRY.search(m) for m in moves)


def runs(start: str, until: str) -> dict:
    """Each session number's test runs and checks, as this Mac's test line logs them: (when, check, green, files, folder)."""
    out = {}
    with open(heavy.LOG, errors="replace") as f:
        for line in f:
            p = line.rstrip("\n").split(" · ")
            if not start <= p[0] <= until or len(p) < 4 or not (seat := SEAT.match(p[2])):
                continue
            nn, folder = seat.groups()
            green = (m := EXIT.search(line)) is not None and m[1] == "0"
            if p[1] in ("kept", "ends"):
                named = re.findall(r"(?<=\s)\S+\.test\.tsx?", p[-1])
                row = ("", green, [posixpath.normpath(posixpath.join(folder, x)) for x in named], folder)
            elif p[1] == "answers" and "green" in line:
                row = ("", True, [p[-1].strip()], folder)
            elif p[1] == "check":
                row = (p[3], green, [], folder)
            else:
                continue
            out.setdefault(nn, []).append((p[0], *row))
    return out


def covers(run: tuple, path: str) -> bool:
    """Whether a test run ran the test file PATH: named, or its whole folder run."""
    _, check, _, files, folder = run
    return not check and (any(path == f or path.endswith("/" + f) or f.endswith("/" + path) for f in files)
                          if files else path.startswith(folder))


def judged(s: dict, ran: list) -> dict:
    """One session's test files and packages, each against the runs after its edits."""
    tests, packages = {}, {}
    for at, path, new in s["code"]:
        if TEST_FILE.search(path):
            t = tests.setdefault(path, {"added": "", "last": at})
            t["last"] = at
            more = len(A_TEST.findall(new.get("content") or new.get("new_string") or "")) \
                - len(A_TEST.findall(new.get("old_string") or ""))
            t["added"] = t["added"] or (at if more > 0 else "")
        package = (m[0] if (m := PACKAGE.match(path)) else path).replace("/vendors", "/backend")
        if re.search(r"\.tsx?$", path) and not package.startswith(UNCHECKED):
            packages[package] = at
    tester = bool(TESTER.search(s["mission"] + " ".join(s["asked"][:3])))
    new = {p: t for p, t in tests.items() if t["added"]}
    owed = new if tester else tests
    # With a tester, a builder owes its new tests alone: its tester runs the rest, and the checks.
    return {
        "new": len(new), "owed": len(owed), "alone": bool(packages) and not tester,
        "unseen": sum(not any(covers(r, p) and not r[2] and r[0] >= t["added"] for r in ran) for p, t in new.items()),
        "late": sum(not any(covers(r, p) and r[2] and r[0] >= t["last"] for r in ran) for p, t in owed.items()),
        "proven": all(any(r[1] == check and r[2] and r[0] >= at and (r[4].startswith(p) or r[4] in (".", "code"))
                          for r in ran) for p, at in packages.items() for check in ("typecheck", "lint"))}


def built(found: list, day: str, start: str, until: str) -> list:
    """Each session whose last edit of product code fell on DAY, judged."""
    line, out = runs(start, until), []
    for s in found:
        s["code"] = [e for e in s["edits"] if e[1].startswith("code/") and not NOT_CODE.match(e[1])]
        if not s["code"] or not s["code"][-1][0].startswith(day):
            continue
        # A number passes from session to session: only the runs of this one's hours are its own.
        last = datetime.datetime.strptime(max(s["times"]), STAMP) + datetime.timedelta(minutes=12)
        out.append(judged(s, [r for r in line.get(s["title"][:2], [])
                              if min(s["times"]) <= r[0] <= last.strftime(STAMP)]))
    return out


def waited(day: str) -> float:
    """The hours sessions waited in the test line on DAY."""
    since, total = {}, 0.0
    with open(heavy.LOG, errors="replace") as f:
        for p in (line.rstrip("\n").split(" · ") for line in f if line.startswith(day)):
            seat = SEAT.search(p[2]) if len(p) > 2 else None
            if seat and p[1].startswith("waits"):
                since.setdefault(seat[0], p[0])
            elif seat and p[1] in ("starts", "takes its turn") and seat[0] in since:
                a, b = (datetime.datetime.strptime(t, STAMP) for t in (since.pop(seat[0]), p[0]))
                hours = (b - a).total_seconds() / 3600
                # Past four hours, the wait's own run died, and another took its name.
                total += hours if hours < 4 else 0
    return round(total, 1)


def opened(day: str) -> tuple:
    """DAY's saves whose code newly imports a file they do not hold, and all its saves."""
    root, end = registry.ROOT, (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
    saves = gaps.git(root, "log", "--reverse", f"--since={day}T00:00:00", f"--until={end}T00:00:00",
                     "--format=%H").decode().split()
    if not saves:
        return 0, 0
    before = gaps.git(root, "rev-list", "--max-count=1", "--skip=1", saves[0]).decode().split()
    trees = [gaps.tree(root, save, "code/") for save in before + saves]
    # Imports a file loads only as it runs stay out: every day before this one was counted without them.
    said = gaps.read(root, *trees, late=False)
    found, last = 0, None if before else set()
    for tree in trees:
        missing = {(path, to) for path, to in gaps.missing(tree, said)
                   if "/prototypes/" not in path and "generated" not in to and "/dist/" not in to}
        found += last is not None and bool(missing - last)
        last = missing
    return found, len(saves)


def count(day: str) -> dict:
    """DAY's six numbers, each with what it is out of, or None."""
    first = datetime.datetime.fromisoformat(day)
    start, until = ((first + d).strftime(STAMP) for d in (datetime.timedelta(days=-1), MORNING))
    found = sessions(start, until)
    done = built(found, day, start, until)
    add = lambda key: sum(s[key] for s in done)
    return {GAPS: opened(day), UNSEEN: (add("unseen"), add("new")), OWED: (add("late"), add("owed")),
            UNPROVEN: (sum(s["alone"] and not s["proven"] for s in done), add("alone")),
            WAITED: (waited(day), None), CARRIED: (carried(found, day), None)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, epilog="It prints, and keeps nothing: morning-watch.py keeps each day's.")
    ap.add_argument("day", help="as 2026-12-22")
    for name, (n, of) in count(ap.parse_args().day).items():
        print(f"{n}{'' if of is None else f' of {of}'} · {name}")
