#!/usr/bin/env python3
"""docker-box.py — starts Docker, runs a stock Ubuntu box for a trial, and quits Docker after."""

import argparse
import os
import subprocess
import sys
import time

USAGE = """  docker-box.py up            Docker answers, started if it was not
  docker-box.py box NAME      a stock ubuntu:24.04 box named NAME runs
  docker-box.py down          every box of this tool goes, then Docker quits

A box is a pretend Linux server on this Mac. A session runs its trial in it
with `docker exec NAME <command>`, and installs what it needs there: no
image is ever built. `box --privileged` gives the box a firewall's rights.

`up` opens Docker once and waits until its engine answers. While Docker's
app still runs, a quit under way or a start, it opens nothing and waits. I
am never asked to open Docker by hand.

`down` removes only the boxes this tool started, known by their label, and
quits Docker only when no other container still runs: another session's
trial keeps it. An engine that errors while Docker's app runs is said so,
never as stopped. A refused quit is said, with its line. "Docker quit." is
said only once its engine no longer answers, and every process of its app
has closed, through Docker's own quit."""

# DOCKER_BOX_DOCKER, DOCKER_BOX_OPEN, DOCKER_BOX_RUNNING and DOCKER_BOX_APP are for its test alone.
DOCKER = os.environ.get("DOCKER_BOX_DOCKER", "docker")
# Docker's own command opens and quits it, its window and helpers whole: a quit
# through the app leaves them running.
OPEN = os.environ.get("DOCKER_BOX_OPEN", f"{DOCKER} desktop start --detach").split()
QUIT = [DOCKER, "desktop", "stop"] if "DOCKER_BOX_OPEN" not in os.environ else [*OPEN, "quit"]
# Exits 0 while Docker's app runs: its backend outlives the engine's answers.
RUNNING = os.environ.get("DOCKER_BOX_RUNNING", "pgrep -q -f Docker.app/Contents/MacOS/com.docker.backend").split()
# Prints one line per process of Docker's app still running: its window and
# its helpers too, which outlive its backend.
APP = os.environ.get("DOCKER_BOX_APP", "pgrep -f /Applications/Docker.app/").split()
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


def app_left() -> int:
    """How many processes of Docker's app still run, its window and helpers among them."""
    out = subprocess.run(APP, capture_output=True, text=True).stdout
    return len(out.split())


def up(wait: int, step: float) -> str:
    """Docker answers: opened once when it does not, waiting up to WAIT seconds."""
    # Never quit and reopen a Docker slow to answer: a reopened Docker answers
    # "500 Internal Server Error" for minutes, and hangs what runs next.
    if answers().returncode == 0:
        return "Docker answers."
    start = time.monotonic()
    opened = False
    last = ""
    while time.monotonic() - start < wait:
        if not opened and not running():  # a quit under way ends first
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
    """Every box of this tool goes. Docker quits when no other container runs."""
    r = answers()
    if r.returncode != 0:
        if running() or app_left():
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
        # Docker's own stop waits for its whole app, up to WAIT seconds.
        argv = [*QUIT, "--timeout", str(wait)] if "DOCKER_BOX_OPEN" not in os.environ else QUIT
        q = subprocess.run(argv, capture_output=True, text=True, timeout=wait + 10)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{said} Docker's quit was refused: it did not answer in {wait} s.")
    if q.returncode != 0:
        raise RuntimeError(f"{said} Docker's quit was refused: {last_line(q)}")
    start = time.monotonic()
    while time.monotonic() - start < wait:
        if answers().returncode != 0 and not app_left():
            return f"{said} Docker quit."
        time.sleep(step)
    if answers().returncode == 0:
        raise RuntimeError(f"{said} Docker's quit was asked, but its engine still answers after {wait} s.")
    raise RuntimeError(f"{said} Docker's quit was asked, and its engine stopped, but {app_left()} of its "
                       f"app's processes still run after {wait} s. Docker opens again only once they "
                       "close: quit Docker Desktop.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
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
