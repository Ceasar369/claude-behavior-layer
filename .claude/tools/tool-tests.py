#!/usr/bin/env python3
"""Picks a changed file's own test file, and runs only that."""

import argparse
import contextlib
import fcntl
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLAUDE = os.path.dirname(HERE)
ROOT = os.path.dirname(CLAUDE)
FOLDERS = ("tools", "hooks", "lib")
# Where a test file lives.
TESTS = ("tools", "hooks")
# One test file's longest run, in seconds.
LIMIT = 900
# A test file this long, in seconds, is heavy.
HEAVY = 10
# The turn: the one lock every run on this Mac takes, a test file at a time.
TURN = os.environ.get("TOOL_TESTS_TURN", "/tmp/tool-tests.turn")
# What judges a test file still proven by its last green run, and the word that runs it all the same.
PROVEN = os.path.join(HERE, "proven.py")
AGAIN = "--again"
REFUSAL = ("tool-tests: name each changed file: tool-tests.py pick|run <file>…\n"
           "It runs each one's own test file, never all of them.")
HELP = """
A changed file under .claude/tools, .claude/hooks or .claude/lib runs the one test file carrying its name, then
-test.py: tools/clarify-page.py runs tools/clarify-page-test.py. A module's underscores read as hyphens there:
lib/stall_alarm.py runs tools/stall-alarm-test.py. A file inside a tool's folder takes the folder's name. A changed
test file runs itself. Nothing else runs.

It never follows what loads a file: lib/page.py loads most pages, so following loads picked 70 of 76 test files,
near 40 minutes, on every session that changed one. A session runs the tests of what it changed, and never waits on
tests of files it never changed. A tool another file breaks unseen is the price, and the day one does, a full run
comes back as its own ruling, never as a wider pick here.

  tool-tests.py pick <file>...   each changed file's own test file, one a line, sorted
  tool-tests.py run <file>...    runs them, each verdict, then the whole one
  tool-tests.py run --again <file>...  runs them, even those a green run still proves

A test file any session's newest run left green, nothing its three folders hold changed since, never runs again:
its line says "not run again", with that earlier result, as proven.py green judges it. A red one always runs. So does
every file of a push's proof.

One test file runs on this Mac at a time, whichever session started it. Each takes the turn, one lock file, before
it starts, and gives it back as it ends, or as its run dies. A run finding the turn taken prints one line,
"waits · behind ...", and goes on the moment it is free. Two runs at once went red together: one session's clarify
page test failed 13 tests while another session ran the same file, and passed alone. So a test file started
directly comes through here by itself: page-opener/line.sh sends it.

A file outside .claude/ picks nothing. A changed file with no test of its own prints under "no test:". With no file
named, it refuses: it never runs all of them.
"""


def relative(path: str) -> str:
    """A changed file as the project names it: .claude/tools/drive.py."""
    full = os.path.realpath(os.path.abspath(path))
    rel = os.path.relpath(full, os.path.realpath(ROOT))
    return rel if not rel.startswith("..") else ""


def is_test(rel: str) -> bool:
    parts = rel.split("/")
    return len(parts) == 3 and parts[1] in TESTS and parts[2].endswith("-test.py")


def own_tests(rel: str) -> list:
    """A changed file's own test file, by its name, in either folder tests live in."""
    # One file's name per pick: a second one would be a wider rule.
    parts = rel.split("/")
    stem = (parts[2][:-3] if len(parts) == 3 and parts[2].endswith(".py") else parts[2]).replace("_", "-")
    return [f".claude/{d}/{stem}-test.py" for d in TESTS
            if os.path.isfile(os.path.join(CLAUDE, d, f"{stem}-test.py"))]


def pick(changed: list) -> tuple:
    """(each changed file's own test file, sorted; each changed file under .claude/'s three folders with none)."""
    picked, alone = set(), []
    for rel in (r for r in (relative(c) for c in changed) if r):
        parts = rel.split("/")
        if parts[0] != ".claude" or len(parts) < 3 or parts[1] not in FOLDERS:
            continue
        got = [rel] if is_test(rel) else own_tests(rel)
        picked.update(got)
        if not got and rel not in alone:
            alone.append(rel)
    return sorted(picked), sorted(alone)


def said(picked: list, alone: list) -> str:
    return "".join(f"{t}\n" for t in picked) + ("no test:\n" + "".join(f"{a}\n" for a in alone) if alone else "")


def turn(test: str):
    """The turn, taken for TEST: the open lock file, to close once it ends."""
    # Taken already, it says once what holds it, then waits. A run that dies gives the turn back: the lock goes with its process.
    held = os.open(TURN, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        time.sleep(0.2)  # its holder writes its name right after taking it
        holder = os.pread(held, 200, 0).decode("utf-8", "replace").strip() or "another run"
        print(f"waits · {test} · behind {holder}", flush=True)
        fcntl.flock(held, fcntl.LOCK_EX)
    os.ftruncate(held, 0)
    os.pwrite(held, f"{os.path.basename(test)}, started at {time.strftime('%H:%M:%S')}".encode(), 0)
    return held


def line(test: str):
    """This Mac's line for heavy work, taken for TEST when it opens a browser or last took HEAVY seconds; else nothing."""
    with open(os.path.join(ROOT, test), encoding="utf-8") as f:
        slow = "trial.browsers(" in f.read()
    try:
        with open(os.path.splitext(TURN)[0] + ".log", encoding="utf-8") as f:
            took = re.findall(rf"· {re.escape(test)} · (\d+)s", f.read())
    except OSError:
        took = []
    if not slow and int((took or ["0"])[-1]) < HEAVY:
        return contextlib.nullcontext()
    sys.path.insert(0, os.path.join(CLAUDE, "lib"))
    import heavy
    return heavy.turn(os.path.basename(test))


def answered(picked: list) -> dict:
    """Each picked test file a green run still proves, with that earlier result, as proven.py green judges; a push's proof asks none."""
    if os.environ.get("TEST_LIMIT_FIRST") == "push" or not os.path.isfile(PROVEN):
        return {}
    try:
        r = subprocess.run([sys.executable, PROVEN, "green", *picked], capture_output=True, text=True, cwd=ROOT, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return {}
    return dict(m.groups() for m in re.finditer(r"^proven · (\S+) · (.+)$", r.stdout, re.M))


def run(picked: list, again: bool = False) -> bool:
    """Each test file, one at a time on this Mac, at utility priority, its verdict as it ends. True when all are green."""
    red = 0
    earlier = {} if again else answered(picked)
    for test in picked:
        if test in earlier:
            print(f"green {test} · not run again: {earlier[test]}. {AGAIN} runs it all the same.", flush=True)
            continue
        # The Mac's line before the turn: a light test never waits behind a heavy one still in line.
        with line(test):
            held = turn(test)
            start = time.time()
            try:
                r = subprocess.run(["taskpolicy", "-c", "utility", sys.executable, os.path.join(ROOT, test)],
                                   capture_output=True, text=True, cwd=ROOT, timeout=LIMIT,
                                   env={**os.environ, "LINE_JOINED": "1"})
                green, out = r.returncode == 0, r.stdout + r.stderr
            except subprocess.TimeoutExpired as e:
                green = False
                out = f"{e.stdout or ''}{e.stderr or ''}\nCut off after {LIMIT} seconds."
                out = out if isinstance(out, str) else out.decode("utf-8", "replace")
            finally:
                os.close(held)
            seconds = time.time() - start
        print(f"{'green' if green else 'red  '} {test} · {seconds:.0f} s", flush=True)
        # Its end, one line in the log beside the turn, for 1100's Tests tab:
        # its start's epoch, its verdict, its seconds, and the Claude pid it ran under.
        with open(os.path.splitext(TURN)[0] + ".log", "a", encoding="utf-8") as f:
            f.write(f"{start:.0f} · {'green' if green else 'red'} · {test} · {seconds:.0f}s"
                    f" · claude {os.environ.get('CLAUDE_PID', '')} · pid {os.getpid()}\n")
        if not green:
            red += 1
            print("".join(f"    {line}\n" for line in out.rstrip().splitlines()[-30:]), end="", flush=True)
    if red:
        print(f"RED: {red} of {len(picked)} test files.")
    else:
        print(f"OK: {len(picked)} test file{'' if len(picked) == 1 else 's'} green.")
    return not red


def main(argv: list) -> int:
    if {"-h", "--help"} & set(argv):
        argparse.ArgumentParser(prog="tool-tests.py", description=__doc__, epilog=HELP,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(["-h"])
    if len(argv) < 2 or argv[0] not in ("pick", "run"):
        print(REFUSAL, file=sys.stderr)
        return 2
    again = AGAIN in argv
    picked, alone = pick([a for a in argv[1:] if a != AGAIN])
    print(said(picked, alone), end="", flush=True)
    if argv[0] == "pick":
        return 0
    if not picked:
        print("Nothing to run: these files have no test file of their own.")
        return 0
    return 0 if run(picked, again) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
