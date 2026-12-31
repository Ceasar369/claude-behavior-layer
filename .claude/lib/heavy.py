#!/usr/bin/env python3
"""heavy.py — this Mac's one line for heavy work, as a tool takes it: a walk, the simulated iPhone, a hidden browser."""
# code/checks/test-limit.ts holds the line, its rules and its places: test runs and checks take it there.
# Its heavy-turn.ts waits for the turn, says what it waits on, and holds it until the work here ends or dies.
# Work already inside a turn takes none: it would wait on itself.

import contextlib
import os
import re
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# A fix copy holds no code/: it takes the project's own line.
DOOR = os.path.join(re.sub(r"-fix-\d\d$", "", ROOT), "code", "host", "heavy-turn.ts")
# What every turn waited, as test-limit.ts logs it.
LOG = os.path.join(os.environ.get("TEST_LIMIT_DIR", "/var/tmp/project-test-limit"), "log")
# A run still waiting logs it each minute: one silent longer is gone.
SILENT = 90
HELD = "TEST_LIMIT_HELD"
# With more runs than this waiting, no new builder starts. A waiting launch counts them again every EACH seconds.
FULL, EACH = 4, 5
# The log's end, in bytes: far past what SILENT seconds write.
END = 1 << 18
# One program's threads share its turn.
SHARED, INSIDE = threading.Lock(), []


def queued() -> int:
    """How many runs wait in the line now, by the log's end: each whose last word, SILENT seconds old at most, is a wait."""
    # A run behind its own session's other run is not in the line yet: it is not counted.
    try:
        with open(LOG, "rb") as f:
            f.seek(max(0, os.path.getsize(LOG) - END))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return 0
    since, waiting = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - SILENT)), set()
    for stamp, event, who, *_ in (parts for line in lines if len(parts := line.split(" · ")) > 2):
        if stamp < since:
            continue
        if event.startswith(("waits for ", "waits on ")):
            waiting.add(who)
        elif event.startswith(("starts", "takes its turn")):
            waiting.discard(who)
    return len(waiting)


def room(asked=lambda: False) -> None:
    """Returns once FULL runs or fewer wait, or once ASKED says my words want it now; a wait is said once."""
    said = False
    while (n := queued()) > FULL and not asked():
        if not said:
            print(f"The launch waits: {n} test runs wait in this Mac's line. It goes by itself once {FULL} or fewer do. "
                  "Leave this command running.", file=sys.stderr, flush=True)
            said = True
        time.sleep(EACH)


def waits(what: str) -> list:
    """The seconds each of WHAT's last five turns that waited took to come."""
    try:
        with open(LOG) as f:
            lines = [line.rstrip("\n").split(" · ") for line in f if f" · {what} of " in line]
    except OSError:
        return []
    asked, out = {}, []
    for stamp, event, who, *_ in (line for line in lines if len(line) > 2):
        try:
            at = time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            continue
        first, last = asked.pop(who, (at, at))
        if at - last > SILENT:
            first = at
        if event.startswith("waits "):
            asked[who] = (first, at)
        elif event.startswith("takes its turn") and at > first:
            out.append(round(at - first))
    return out[-5:]


def relayed(door, what: str) -> None:
    """Each line the door says, then, once it waits, when its turn comes."""
    since, told = time.time(), None
    with door.stderr:
        for line in door.stderr:
            print(line, end="", file=sys.stderr, flush=True)
            if " waits " not in line:
                continue
            took = sorted(waits(what))
            usual = took[len(took) // 2] if took else 0
            if not took:
                end = "when its turn comes is unknown: no wait like it was timed"
            elif time.time() > since + usual:
                end = f"its turn is later than the usual {usual} seconds: when it comes is unknown"
            else:
                end = (f"its turn comes about {time.strftime('%H:%M', time.localtime(since + usual))}, {usual} seconds after it "
                       f"asked, the middle of the last {len(took)} wait{'s' if len(took) > 1 else ''}")
            if end != told:
                print(f"heavy: {end}.", file=sys.stderr, flush=True)
                told = end


def taken(what: str, told):
    """The door's process once the turn is this program's, or None where there is no line to take."""
    node = shutil.which("node")
    if os.environ.get(HELD) or sys.platform != "darwin" or not node or not os.path.exists(DOOR):
        return None
    door = subprocess.Popen([node, DOOR, what], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=told or subprocess.PIPE, text=True)
    if not told:
        threading.Thread(target=relayed, args=(door, what), daemon=True).start()
    said = door.stdout.readline().strip()
    if not said.startswith("yours "):
        # A broken line never stops the work it only orders.
        print(f"heavy: the line did not answer, so {what} starts without its turn.", file=sys.stderr)
        freed(door)
        return None
    os.environ[HELD] = said.removeprefix("yours ")
    return door


def freed(door) -> None:
    door.stdin.close()
    door.wait()
    door.stdout.close()


def unlined() -> None:
    """From here on, this program takes no turn: I wait on its work, a prototype's round."""
    with SHARED:
        INSIDE.append(None)


@contextlib.contextmanager
def turn(what: str, told=None):
    """WHAT's turn in the line, held while the block runs; what it waits on goes to TOLD, a file, or to stderr."""
    with SHARED:
        INSIDE.append(INSIDE[0] if INSIDE else taken(what, told))
    try:
        yield
    finally:
        with SHARED:
            door = INSIDE.pop()
            if door and not INSIDE:
                os.environ.pop(HELD, None)
                freed(door)
