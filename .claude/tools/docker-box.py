#!/usr/bin/env python3
"""docker-box.py — starts Docker, runs a stock Ubuntu box for a trial, and quits Docker after.

    python3 .claude/tools/docker-box.py up            Docker answers, started if it was not
    python3 .claude/tools/docker-box.py box NAME      a stock ubuntu:24.04 box named NAME runs
    python3 .claude/tools/docker-box.py down          every box of this tool goes, then Docker quits

A box is a pretend Linux server on this Mac. A session runs its trial in it
with `docker exec NAME <command>`, and installs what it needs there: no
image is ever built. `box --privileged` gives the box a firewall's rights.

`up` opens Docker once and waits until its engine answers. It never quits
and reopens a Docker that is slow to answer: on 23 November a reopened
Docker answered "500 Internal Server Error" for three minutes, and an image
build then hung past 300 seconds. While Docker's app still runs, a quit
under way or a start, it opens nothing and waits. I am never asked to open
Docker by hand.

`down` removes only the boxes this tool started, known by their label, and
quits Docker only when no other container still runs: another session's
trial keeps it. An engine that errors while Docker's app runs is said so,
never as stopped. A refused quit is said, with its line. "Docker quit." is
said only once its engine no longer answers: on 24 November the old tool
said it after a quit it never read.

DOCKER_BOX_DOCKER, DOCKER_BOX_OPEN and DOCKER_BOX_RUNNING name the programs
it calls, for its test alone.
"""

import argparse
import os
import subprocess
import sys
import time

DOCKER = os.environ.get("DOCKER_BOX_DOCKER", "docker")
OPEN = os.environ.get("DOCKER_BOX_OPEN", "open -ga Docker").split()
QUIT = ["osascript", "-e", 'quit app "Docker"'] if "DOCKER_BOX_OPEN" not in os.environ else [*OPEN, "quit"]
# Exits 0 while Docker's app runs: its backend outlives the engine's answers.
RUNNING = os.environ.get("DOCKER_BOX_RUNNING", "pgrep -q -f Docker.app/Contents/MacOS/com.docker.backend").split()
IMAGE = "ubuntu:24.04"
LABEL = "docker-box=1"


def docker(*argv, timeout: int = 60) -> subprocess.CompletedProcess:
    """One docker command, its output kept. A hung one reads as failed."""
    try:
        return subprocess.run([DOCKER, *argv], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(argv, 1, "", f"docker {argv[0]} did not answer in {timeout} s")


def answers() -> subprocess.CompletedProcess:
    """Whether Docker's engine answers, never its command line alone."""
    return docker("version", "--format", "{{.Server.Version}}", timeout=10)


def last_line(r: subprocess.CompletedProcess) -> str:
    """A command's last line said, its error first."""
    return ((r.stderr or r.stdout or "").strip().splitlines()[-1:] or ["no output"])[0]


def running() -> bool:
    """Whether Docker's app still runs, answering or not."""
    return subprocess.run(RUNNING, capture_output=True).returncode == 0


def up(wait: int, step: float) -> str:
    """Docker answers. Opens it once when it does not, and waits up to WAIT seconds.
    Opens nothing while Docker's app still runs: a quit under way ends first.
    Raises RuntimeError, with Docker's last line, when it never answers."""
    if answers().returncode == 0:
        return "Docker answers."
    start = time.monotonic()
    opened = False
    last = ""
    while time.monotonic() - start < wait:
        if not opened and not running():
            subprocess.run(OPEN, capture_output=True)
            opened = True
        r = answers()
        if r.returncode == 0:
            return f"Docker answers, {round(time.monotonic() - start)} s after its start."
        last = last_line(r)
        time.sleep(step)
    if not opened:
        raise RuntimeError(f"Docker's app still runs after {wait} s, its engine not answering, "
                           f"so it was never opened. Its last line: {last}")
    raise RuntimeError(f"Docker does not answer after {wait} s. Its last line: {last}")


def box(name: str, privileged: bool) -> str:
    """A stock box named NAME runs, kept alive until `down`."""
    argv = ["run", "-d", "--name", name, "--label", LABEL]
    if privileged:
        argv.append("--privileged")
    r = docker(*argv, IMAGE, "sleep", "infinity", timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"Box {name} did not start: {last_line(r)}")
    return f"Box {name} runs. Run in it: docker exec {name} <command>"


def down(wait: int, step: float) -> str:
    """Every box of this tool goes. Docker quits when no other container runs.
    Raises RuntimeError when its engine errors while its app runs, when its quit
    is refused, or when its engine still answers after WAIT seconds."""
    r = answers()
    if r.returncode != 0:
        if running():
            raise RuntimeError(f"Docker's app still runs, its engine not answering: {last_line(r)}. "
                               "No box was removed, and Docker was not quit.")
        return "Docker is not running. Nothing to stop."
    mine = docker("ps", "-aq", "--filter", f"label={LABEL}").stdout.split()
    if mine:
        docker("rm", "-f", *mine)
    said = f"{len(mine)} box{'' if len(mine) == 1 else 'es'} removed."
    if docker("ps", "-q").stdout.split():
        return said + " Docker stays: another container runs."
    try:
        q = subprocess.run(QUIT, capture_output=True, text=True, timeout=wait)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{said} Docker's quit was refused: it did not answer in {wait} s.")
    if q.returncode != 0:
        raise RuntimeError(f"{said} Docker's quit was refused: {last_line(q)}")
    start = time.monotonic()
    while time.monotonic() - start < wait:
        if answers().returncode != 0:
            return f"{said} Docker quit."
        time.sleep(step)
    raise RuntimeError(f"{said} Docker's quit was asked, but its engine still answers after {wait} s.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=("up", "box", "down"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("--privileged", action="store_true")
    ap.add_argument("--wait", type=int, default=180)
    ap.add_argument("--step", type=float, default=2)
    a = ap.parse_args()
    try:
        if a.verb == "down":
            print(down(a.wait, a.step))
            return 0
        print(up(a.wait, a.step))
        if a.verb == "box":
            if not a.name:
                ap.error("box takes a name")
            print(box(a.name, a.privileged))
        return 0
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
