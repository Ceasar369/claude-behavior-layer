#!/usr/bin/env python3
"""fix.py — a session's own copy of my layer, where a fix is built and tested, and its landing.

A fix to my layer never edits a live file: every running session would
meet a half-built hook or tool at its next call. A session builds in a
copy, tests there, and lands the proven fix whole, in one step.

  fix.py copy NN     session NN's copy, made once; prints its folder
  fix.py check NN    what NN's fix would land, and who could trip; changes nothing
  fix.py land NN     the fix, landed whole, its undo kept
  fix.py undo NN     NN's last landing, taken back
  fix.py end NN      NN's copy, removed once it holds no fix; its undo stays

The copy sits beside this project, as <project>-fix-NN, outside it. Its
tools, hooks and tests run on its own files, and on its own empty
.claude/state/, never on a real session's. It holds the layer, lib/fix.py's
LAYER: .claude/ but its state and its worktrees, CLAUDE.md, and the
playbook. Beside it, it takes what its tests read but no fix holds,
TAKEN: .mcp.json, whose Playwright pin lib/trial.py's browsers() reads.
That is never in BASE, so a check never lists it and a landing never
writes it. Nothing else is copied. hooks/live-layer.py refuses an edit
of the live layer, and names the copy.

BASE, in the copy's root, keeps each copied file's digest as it was made.
What a fix changed is what differs from it: a file changed, added or
removed there.

A copy already there is refused: a second would lose the first's work.
A copy makes no copy of itself.

check says the fix, file by file, then four things, and lands nothing:
  each live file changed since the copy was made, which refuses the
      landing: another session's work would be overwritten unseen;
  the copy's own tests of what the fix changed, run in the copy through
      its tool-tests.py: a red refuses the landing. A test a check saw
      green is not run again while its own file and the changed files it
      covers stay as that run saw them, so a landing right after a check
      runs none twice. GREEN, in the copy's root, keeps what each saw;
  each running session that used a changed file today, by its transcript:
      a skill it called, a tool or hook its commands named;
  each thing the fix removes, a whole file, or a command or an option of
      a tool: refused while a session that used that file still runs.
      The new way lands beside the old, and the old goes later.
Nothing refuses it → the session shows its lines in its turn, and lands
at once. I read them after, never before.

land checks again. Then, holding the landing lock, UNDO's folder, it checks
each file for a move once more, keeps each file it is about to replace
or remove, and its record, in UNDO, and only then writes them all: a fix
of new files alone keeps its undo too, and a crash midway leaves no file
landed unrecorded. A check's tests take long
enough for another landing to write meanwhile: on 25 November session
98 landed workstation.py at 20:20:53, inside session 95's tests, and
95's landing, checked at 20:20:52, wrote over it at 20:21:21. A refusal
names the session whose kept landing wrote the file, and when.

It restarts nothing: 1100 takes its own new code by itself. Each file
it writes is dated as written now, never as
in the copy: 1100's watch restarts on a file of its own newer than any
it saw, and a fix built before 1100 last started is older. The copy then
holds no fix: its BASE is the landed files. undo puts the kept files
back, dated now too, and removes what the landing added, unless a landed
file changed since, which it names. One landing is kept per session:
the next replaces it.
"""

import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import fix as layer  # noqa: E402  lib/fix.py: which files are the layer

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE, files = layer.BASE, layer.files
# What a copy takes beside the layer, for its tests, and never lands: the browser tests' Playwright pin.
TAKEN = (".mcp.json",)
# A session's last landing, under the project's own state: the files as they were.
UNDO = os.path.join(".claude", "state", "fix")
# In the copy's root: each test a check saw green, as covered() saw its files.
GREEN = "fix-green.json"
# The folders whose files carry a test file of their own, tool-tests.py's.
TESTED = tuple(os.path.join(".claude", d) + os.sep for d in ("tools", "hooks", "lib"))
# A tool's commands and options, as argparse names them.
NAMED = re.compile(r"""add_(?:argument|parser)\(\s*["'](-{0,2}[\w-]+)["']""")
CHOICES = re.compile(r"choices=\(([^)]*)\)")
SKILL = re.compile(r"^\.claude/skills/([^/]+)/SKILL\.md$")


def home(nn: str) -> str:
    """Where session NN's copy sits: beside the project, outside it."""
    return layer.home(ROOT, nn)


def digest(path: str) -> str:
    """One file's content, as its SHA-256. A link is its target's name."""
    if os.path.islink(path):
        return "link:" + os.readlink(path)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def copy(nn: str) -> str:
    """Session NN's copy, made whole, with its BASE. Returns its folder.
    Raises RuntimeError when one is already there, or this is a copy."""
    if os.path.exists(os.path.join(ROOT, BASE)):
        raise RuntimeError("This folder is a copy itself. A copy makes no copy.")
    dest = home(nn)
    if os.path.exists(dest):
        raise RuntimeError(f"Session {nn}'s copy is already there: {dest}. Nothing was copied.")
    kept = {}
    for rel in files(ROOT):
        to = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), to, follow_symlinks=False)
        kept[rel] = digest(to)
    for rel in TAKEN:
        if os.path.isfile(os.path.join(ROOT, rel)):
            shutil.copy2(os.path.join(ROOT, rel), os.path.join(dest, rel))
    with open(os.path.join(dest, BASE), "w") as f:
        json.dump({"session": nn, "from": ROOT, "files": kept}, f, indent=1)
    return dest


def base(nn: str) -> dict:
    """Session NN's BASE. Raises RuntimeError when it has no copy."""
    try:
        with open(os.path.join(home(nn), BASE)) as f:
            return json.load(f)
    except (OSError, ValueError):
        raise RuntimeError(f"Session {nn} has no copy. Make it first: fix.py copy {nn}.")


def fix(nn: str) -> tuple:
    """Session NN's fix, as (changed, added, removed): each a sorted list of
    layer paths, against its BASE."""
    kept, there = base(nn)["files"], files(home(nn))
    changed = [r for r in there if r in kept and digest(os.path.join(home(nn), r)) != kept[r]]
    return changed, [r for r in there if r not in kept], sorted(set(kept) - set(there))


def drifted(nn: str, changed: list, added: list, removed: list) -> list:
    """Each live file the fix would overwrite unseen: changed or gone since
    the copy was made, or new there under an added file's name."""
    kept = base(nn)["files"]
    out = []
    for r in changed + removed:
        live = os.path.join(ROOT, r)
        if not os.path.lexists(live) or digest(live) != kept[r]:
            out.append(r)
    return sorted(out + [r for r in added if os.path.lexists(os.path.join(ROOT, r))])


def landed_by(rel: str) -> tuple:
    """The kept landing that wrote or removed the live REL as it is now:
    (its session, its time on this Mac's clock). (None, None) when none did."""
    live = os.path.join(ROOT, rel)
    now = digest(live) if os.path.lexists(live) else None
    try:
        kept = sorted(os.listdir(os.path.join(ROOT, UNDO)))
    except OSError:
        kept = []
    for n in kept:
        path = os.path.join(ROOT, UNDO, n, "landing.json")
        try:
            with open(path) as f:
                was = json.load(f)
        except (OSError, ValueError):
            continue
        if (now and was.get("landed", {}).get(rel) == now) or (not now and rel in was.get("removed", [])):
            return n, datetime.datetime.fromtimestamp(os.stat(path).st_mtime).strftime("%H:%M:%S")
    return None, None


def moved(nn: str, rels: list) -> list:
    """Each of RELS, the live files moved since NN's copy, refused: the
    file, who wrote it and when, and what NN does next."""
    lines = []
    for r in rels:
        who, when = landed_by(r)
        lines += [f"Refused: the live {r} changed since the copy was made.",
                  (f"  Session {who} landed it at {when}." if who else "  No landing kept here wrote it.")
                  + f" Move your copy aside, make it again with fix.py copy {nn}, put your change back, then land."]
    return lines


@contextlib.contextmanager
def held():
    """The landing lock, UNDO's folder locked, held until the block ends:
    one landing or undo writes at a time. It leaves no file behind."""
    path = os.path.join(ROOT, UNDO)
    os.makedirs(path, exist_ok=True)
    fd = os.open(path, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def tool_tests(nn: str, *argv) -> subprocess.CompletedProcess:
    """The copy's tool-tests.py, run in the copy."""
    return subprocess.run([sys.executable, os.path.join(".claude", "tools", "tool-tests.py"), *argv],
                          capture_output=True, text=True, cwd=home(nn))


def covered(nn: str, paths: list) -> dict:
    """Each test the copy picks for PATHS, as the files it covers: itself
    and those of PATHS that picked it, each with its digest now."""
    found = {}
    for p in (p for p in paths if p.startswith(TESTED) and p.endswith(".py")):
        for test in tool_tests(nn, "pick", p).stdout.splitlines():
            if test == "no test:":
                break
            found.setdefault(test, {test}).add(p)
    return {t: {p: digest(os.path.join(home(nn), p)) for p in sorted(ps)} for t, ps in sorted(found.items())}


def tested(nn: str, paths: list) -> tuple:
    """The copy's own tests of PATHS, run in the copy: (green, its lines).
    No path with a test of its own → green, and one line saying so. A test
    whose covered files stand as its last green saw them is not run."""
    now = covered(nn, paths)
    if not now:
        return True, ["No changed file carries a test of its own."]
    kept = os.path.join(home(nn), GREEN)
    try:
        with open(kept) as f:
            was = json.load(f)
    except (OSError, ValueError):
        was = {}
    due = [t for t in now if was.get(t) != now[t]]
    said = [f"green {t} · not run again: unchanged since its green" for t in now if t not in due]
    if not due:
        return True, said
    r = tool_tests(nn, "run", *due)
    out = (r.stdout + r.stderr).strip().splitlines()
    for words in (line.split() for line in out):
        if words[:1] == ["green"] and words[1] in due:
            was[words[1]] = now[words[1]]
    with open(kept, "w") as f:
        json.dump(was, f, indent=1)
    return r.returncode == 0, said + out


def running(nn: str) -> dict:
    """Each running session but NN, as its number and its transcript's path."""
    sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
    import page  # the page library loads only when a landing is checked
    import registry
    held = registry.entries()
    return {n: held[n].get("transcript", "") for n, (colour, _, _) in sorted(page.colours().items())
            if n != nn and colour != "grey" and n in held}


def name(rel: str) -> str:
    """How a session's calls name a layer file: a skill by its name, any
    other by its path under .claude/."""
    m = SKILL.match(rel)
    return m.group(1) if m else rel.removeprefix(".claude" + os.sep)


def users(paths: list, sessions: dict) -> dict:
    """For each of PATHS, the running sessions whose calls named it today,
    lowest first: a Skill call of its name, or a command holding its path."""
    today = datetime.date.today().isoformat()
    found = {p: set() for p in paths}
    for n, transcript in sessions.items():
        try:
            lines = open(transcript, errors="ignore").read().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            content = (d.get("message") or {}).get("content")
            when = str(d.get("timestamp", ""))
            try:
                when = datetime.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone().date().isoformat()
            except ValueError:
                continue
            if d.get("type") != "assistant" or when != today or not isinstance(content, list):
                continue
            for b in content:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                called = b.get("input") or {}
                said = json.dumps(called)
                for p in paths:
                    if (SKILL.match(p) and b.get("name") == "Skill" and called.get("skill") == name(p)) \
                            or (not SKILL.match(p) and name(p) in said):
                        found[p].add(n)
    return {p: sorted(ns) for p, ns in found.items() if ns}


def named(text: str) -> set:
    """Each command and option a tool's code names, through argparse."""
    out = set(NAMED.findall(text))
    for inside in CHOICES.findall(text):
        out |= set(re.findall(r"""["']([\w-]+)["']""", inside))
    return out


def gone(nn: str, changed: list, removed: list) -> dict:
    """What the fix removes, by file: the whole file, or each command and
    option its code named before and names no more."""
    out = {r: ["the whole file"] for r in removed}
    for r in changed:
        if not r.endswith(".py"):
            continue
        with open(os.path.join(ROOT, r), errors="ignore") as f:
            before = named(f.read())
        with open(os.path.join(home(nn), r), errors="ignore") as f:
            lost = sorted(before - named(f.read()))
        if lost:
            out[r] = lost
    return out


def check(nn: str) -> tuple:
    """What session NN's fix would land, as (lines, lands): the lines I
    read, and whether nothing refuses it."""
    changed, added, removed = fix(nn)
    if not (changed or added or removed):
        return [f"Session {nn}'s copy holds no fix: nothing differs from what it copied."], False
    lines = [f"Session {nn}'s fix: {len(changed)} changed, {len(added)} added, {len(removed)} removed."]
    lines += [f"  {word:8}{r}" for word, rs in (("changed", changed), ("added", added), ("removed", removed)) for r in rs]
    refused = moved(nn, drifted(nn, changed, added, removed))
    lines += refused
    lands = not refused
    green, said = tested(nn, changed + added)
    lines += [f"  {s}" for s in said]
    if not green:
        lines.append("Refused: the copy's tests are not green.")
        lands = False
    used = users(changed + removed, running(nn))
    for r, ns in sorted(used.items()):
        lines.append(f"  Used today by running session{'' if len(ns) == 1 else 's'} {', '.join(ns)}: {r}")
    for r, lost in sorted(gone(nn, changed, removed).items()):
        for what in lost:
            lines.append(f"  Removes {what}: {r}")
        if r in used:
            lines.append(f"Refused: {r} loses {', '.join(lost)} while session "
                         f"{', '.join(used[r])} still runs, and used it today.")
            lands = False
    lines.append("Nothing refuses it. It lands now: fix.py land " + nn + "." if lands
                 else "Nothing landed.")
    return lines, lands


def land(nn: str) -> list:
    """Session NN's fix, landed whole, its undo kept. Returns its lines.
    Raises RuntimeError, with check's lines, when anything refuses it, or
    a live file moved while its tests ran."""
    lines, lands = check(nn)
    if not lands:
        raise RuntimeError("\n".join(lines))
    with held():
        return write(nn, lines)


def write(nn: str, lines: list) -> list:
    """Session NN's checked fix, written, once no live file moved since
    its check. The landing lock is held."""
    changed, added, removed = fix(nn)
    refused = moved(nn, drifted(nn, changed, added, removed))
    if refused:
        raise RuntimeError("\n".join(lines[:-1] + refused + ["Nothing landed."]))
    kept = base(nn)
    undo = os.path.join(ROOT, UNDO, nn)
    shutil.rmtree(undo, ignore_errors=True)
    os.makedirs(undo)
    for r in changed + removed:
        to = os.path.join(undo, "files", r)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, r), to, follow_symlinks=False)
    # The record is kept before any live write: a crash midway never leaves a file landed with none.
    landed = {r: digest(os.path.join(home(nn), r)) for r in changed + added}
    with open(os.path.join(undo, "landing.json"), "w") as f:
        json.dump({"changed": changed, "added": added, "removed": removed, "landed": landed}, f, indent=1)
    for r in changed + added:
        live, new = os.path.join(ROOT, r), os.path.join(ROOT, r) + ".landing"
        os.makedirs(os.path.dirname(live), exist_ok=True)
        shutil.copy(os.path.join(home(nn), r), new, follow_symlinks=False)
        os.replace(new, live)
        kept["files"][r] = landed[r]
    for r in removed:
        os.remove(os.path.join(ROOT, r))
        del kept["files"][r]
    with open(os.path.join(home(nn), BASE), "w") as f:
        json.dump(kept, f, indent=1)
    return lines[:-1] + [f"Session {nn}'s fix successfully landed: {len(changed) + len(added) + len(removed)} "
                         f"file{'' if len(changed) + len(added) + len(removed) == 1 else 's'}. "
                         f"To take it back: fix.py undo {nn}."]


def undo(nn: str) -> str:
    """Session NN's last landing, taken back: each file as it was. The fix
    stays in its copy. Raises RuntimeError when there is none, or a landed
    file changed since."""
    kept_at = os.path.join(ROOT, UNDO, nn)
    try:
        with open(os.path.join(kept_at, "landing.json")) as f:
            was = json.load(f)
    except (OSError, ValueError):
        raise RuntimeError(f"Session {nn} keeps no landing to take back.")
    with held():
        return put_back(nn, was)


def put_back(nn: str, was: dict) -> str:
    """Session NN's landing WAS, taken back, once no landed file changed
    since. A file a crashed landing never wrote is still as before, so it
    counts as unchanged. The landing lock is held."""
    kept_at = os.path.join(ROOT, UNDO, nn)
    since = []
    for r, d in sorted(was["landed"].items()):
        live, old = os.path.join(ROOT, r), os.path.join(kept_at, "files", r)
        now = digest(live) if os.path.lexists(live) else None
        before = digest(old) if os.path.lexists(old) else None
        if now not in (d, before):
            since.append(r)
    if since:
        raise RuntimeError(f"Refused: {', '.join(since)} changed since it landed. Nothing was taken back.")
    kept = base(nn)
    for r in was["changed"] + was["removed"]:
        live = os.path.join(ROOT, r)
        os.makedirs(os.path.dirname(live), exist_ok=True)
        shutil.copy(os.path.join(kept_at, "files", r), live + ".landing", follow_symlinks=False)
        os.replace(live + ".landing", live)
        kept["files"][r] = digest(live)
    for r in was["added"]:
        with contextlib.suppress(FileNotFoundError):
            os.remove(os.path.join(ROOT, r))
        kept["files"].pop(r, None)
    for r in was["landed"]:  # a crashed landing's half-written file
        with contextlib.suppress(FileNotFoundError):
            os.remove(os.path.join(ROOT, r) + ".landing")
    with open(os.path.join(home(nn), BASE), "w") as f:
        json.dump(kept, f, indent=1)
    shutil.rmtree(kept_at)
    n = len(was["changed"]) + len(was["added"]) + len(was["removed"])
    return f"Session {nn}'s landing is taken back: {n} file{'' if n == 1 else 's'} as before. Its fix stays in its copy."


def end(nn: str) -> str:
    """Session NN's copy, removed whole, once it holds no fix. Its kept undo
    stays, under the project. Raises RuntimeError when it has no copy, or
    its fix is not landed: removing it would lose that work."""
    base(nn)
    changed, added, removed = fix(nn)
    if n := len(changed) + len(added) + len(removed):
        raise RuntimeError(f"Refused: session {nn}'s copy holds a fix not landed, {n} file{'' if n == 1 else 's'}. "
                           f"Land it first: fix.py land {nn}. Nothing was removed.")
    shutil.rmtree(home(nn))
    return f"Session {nn}'s copy is ended: {home(nn)} is gone. Its last landing's undo stays."


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=("copy", "check", "land", "undo", "end"))
    ap.add_argument("session")
    a = ap.parse_args()
    if not re.fullmatch(r"\d{2}", a.session):
        ap.error("a session is its two digits, as 02")
    try:
        if a.verb == "copy":
            print(f"Session {a.session}'s copy is made: {copy(a.session)}. Build and test there. "
                  "Nothing live changed.")
        elif a.verb == "check":
            lines, _ = check(a.session)
            print("\n".join(lines))
        elif a.verb == "land":
            print("\n".join(land(a.session)))
        elif a.verb == "undo":
            print(undo(a.session))
        else:
            print(end(a.session))
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
