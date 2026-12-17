#!/usr/bin/env python3
"""push-run.py — my push word's run: the commit reaches GitHub at once, then this Mac's own checks run beside GitHub's."""

import argparse
import fcntl
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import panes  # noqa: E402
import transcripts  # noqa: E402

PROOF = ["node", os.path.join("code", "host", "proof.ts"), "--after-push"]
# What every red line ends with.
FIX = ("Fix it at its cause, and never loosen a test to pass. Name each fix in your turn. "
       "Then type /8-ship push again: the same word covers it, {left}.")
USAGE = """\
    push-run.py <commit> <session id> <code|no-code> <began>

hooks/8-ship.py starts it, alone, once a push passes its holds, and returns at
once: the pushing session keeps working meanwhile. One push goes at a time,
holding the ship's RUN_LOCK: the ship tells a second push word to wait.

  1. The ship's secret scan of what leaves, then `git push origin
     <commit>:<branch>`, never forced. A commit GitHub already holds pushes
     nothing. Then the ship's trip line, its SHIPS line and GitHub's watch.
     The lock frees here. GitHub runs the tests; this Mac never runs them
     first: its proof once took 14 minutes before GitHub started, and read
     green where GitHub read red.
  2. A commit changing code then runs this Mac's own checks, the ones GitHub
     cannot: node code/checks/proof.ts --after-push, the take-away check, the
     real vendor tests and the looks. Its output goes to the push's own log,
     where tools/push-watch.py reads that the push changed code. The deploy's
     door waits for it, and refuses while it reads red.
  3. Red → the session hears each red, then: fix it at its cause, never
     loosen a test, name each fix in its turn, then push again on the same
     word. Each red counts one try, as GitHub's reds do; a green on GitHub
     clears the count. After the third, a push waits for me.
  4. Not ready → no try counts: the session hears what to start. The deploy's
     door runs the checks itself when none is kept.

Each line is typed into the pushing session's pane, as my push watcher's
report, the moment it is known."""


def ship():
    """hooks/8-ship.py, loaded: its scan, trip, SHIPS line, watch and tries."""
    spec = importlib.util.spec_from_file_location("ship", os.path.join(ROOT, ".claude", "hooks", "8-ship.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def proven(sha: str, log: str) -> int:
    """This Mac's own checks' exit on `sha`, their output written to `log`: 0 green, 3 not ready, else red."""
    env = {**os.environ, "PROOF_STARTED_BY": "push"}
    with open(log, "w") as out:
        return subprocess.run([*PROOF, sha], cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                              stdout=out, stderr=out).returncode


def reds_of(log: str) -> list:
    """Each red, or not ready's, line the proof's log names."""
    try:
        with open(log) as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    return [x for x in lines if x.startswith(("Red: ", "Not ready: "))]


def log_of(s, sha: str) -> str:
    """The push's own log, where this Mac's checks write."""
    log = os.path.join(s.hook.ROOT, s.PUSHED_LOGS, f"{sha[:8]}.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    return log


def pushed(sha: str, session_id: str, code: bool, began: float, s) -> str:
    """The commit sent to GitHub: the line typed into its session."""
    short = sha[:8]
    base = s.git("rev-parse", "@{u}").stdout.strip()
    if held := s.scan(base):
        s.kept("refused", session_id, began, s.reason(held))
        return f"{short}, your push: nothing reached GitHub. {held}"
    if s.git("merge-base", "--is-ancestor", sha, base).returncode == 0:
        return f"{short}, your push: GitHub already holds it. Nothing was pushed."
    r = s.git("push", "origin", f"{sha}:{s.BRANCH}")
    if r.returncode != 0:
        s.kept("refused", session_id, began, f"git push failed: {s.last_line(r)}"[:120])
        return f"{short}, your push: git push refused: {s.last_line(r)}"
    s.git("fetch", "-q", "origin", s.BRANCH)
    if code and os.path.isfile(os.path.join(s.hook.ROOT, s.PROOF_FILE)):
        # Made before the watch starts: the watch reads it as the push changing code.
        open(log_of(s, sha), "a").close()
    added = s.trip(base, sha, session_id, began, code)
    s.kept(f"pushed {short}", session_id, began)
    watching = s.watch(sha, session_id, code)
    beside = " This Mac's own checks run beside GitHub's." if code else ""
    return " ".join(x for x in (f"{short}, your push reached GitHub.{beside}", added, watching) if x)


def checked(sha: str, session_id: str, code: bool, s, prove=proven) -> str:
    """This Mac's own checks on a pushed commit changing code: a line for red or not ready, else ""."""
    if not code or not os.path.isfile(os.path.join(s.hook.ROOT, s.PROOF_FILE)):
        return ""
    nn, short, log = s.seat(session_id) or "--", sha[:8], log_of(s, sha)
    exit_code = prove(sha, log)
    if exit_code == 0:
        return ""
    if exit_code == 3:
        return (f"{short}, your push: this Mac's own checks were not ready. "
                + " ".join(reds_of(log)) + " Start it: the deploy's door then runs them itself.")
    n = s.counted(nn, True)
    left = "this was its last try" if n >= s.MOST else f"try {n + 1} of {s.MOST}"
    return (f"{short}, your push: this Mac's own checks read red; nothing deploys while they do. "
            + " ".join(reds_of(log)) + f" Its log: {log}. " + FIX.format(left=left))


def run(sha: str, session_id: str, code: bool, began: float, s=None, prove=proven, say=None) -> str:
    """One push word's run, end to end: each line said as it is known, then all of them."""
    s = s or ship()
    lines = []
    for step in (lambda: pushed(sha, session_id, code, began, s),
                 lambda: checked(sha, session_id, code, s, prove)):
        if lines and not lines[0].startswith(f"{sha[:8]}, your push reached GitHub."):
            break
        if line := step():
            lines.append(line)
            if say:
                say(line)
    return " ".join(lines)


def main() -> None:
    if sys.argv[1:2] in (["-h"], ["--help"]):
        argparse.ArgumentParser(description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    sha, session_id, code, began = sys.argv[1:5]
    s = ship()
    # Started from the session's own hook: its pane is this process's too.
    pane = panes.me()

    def say(line: str) -> None:
        if pane:
            panes.say(pane, f"{transcripts.WATCH}{line}")

    lock = os.path.join(s.hook.ROOT, s.RUN_LOCK)
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    with open(lock, "w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        line = pushed(sha, session_id, code == "code", float(began), s)
    say(line)
    if line.startswith(f"{sha[:8]}, your push reached GitHub."):
        if after := checked(sha, session_id, code == "code", s):
            say(after)


if __name__ == "__main__":
    main()
