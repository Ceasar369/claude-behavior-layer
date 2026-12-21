#!/usr/bin/env python3
"""band-start.py — starts every package's dev server at once, each writing band 00's log itself."""

import argparse
import collections
import glob
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GRACE = 5      # seconds an ended server has before it is killed
TRIES = 3      # restarts a failed server gets before it waits, red, for a fix
PAUSE = 2      # seconds between a failure and its restart
HEALTHY = 300  # seconds of running that give a restarted server its tries back
USAGE = """  band-start.py            start them, and wait
  band-start.py --show     name each package and its dev script, and start nothing

project.json's band command runs it, from 1100. It does what `pnpm -r
--parallel dev` did, with one thing left out: no line is kept. Each
server inherits this program's own output, 1100's log, opened to append.
A server's error output alone passes through it, to keep its last line.

The packages are pnpm-workspace.yaml's, each with a `dev` script. A dev
script runs as pnpm runs one: by sh, in its package's folder, its own
node_modules/.bin first on PATH, then the workspace's.

One failing server never ends the others. It is restarted alone, up to
three tries. Past three, it waits, red, for a fix: failed(), the file
1100's System page reads, names its error line. A server ending well is
let go. TERM or INT ends them all: they share this program's process
group. With no server left running, this exits: 1 when one failed."""


def patterns(root: str) -> list:
    """The folders pnpm-workspace.yaml names under `packages:`, in its order."""
    out, inside = [], False
    with open(os.path.join(root, "pnpm-workspace.yaml")) as f:
        for line in f:
            if line.rstrip() == "packages:":
                inside = True
            elif inside and line.strip().startswith("- "):
                out.append(line.strip()[2:].strip().strip("\"'"))
            elif inside and line.strip() and not line.startswith(" "):
                break
    return out


def servers(root: str) -> list:
    """Each package with a dev script, sorted: its folder, its name, its script."""
    out = []
    for pattern in patterns(root):
        for folder in sorted(glob.glob(os.path.join(root, pattern))):
            path = os.path.join(folder, "package.json")
            if "node_modules" in folder.split(os.sep) or not os.path.isfile(path):
                continue
            with open(path) as f:
                got = json.load(f)
            script = (got.get("scripts") or {}).get("dev")
            if script:
                out.append((folder, got.get("name") or os.path.basename(folder), script))
    return sorted(out)


def environment(root: str, folder: str, name: str) -> dict:
    """What a dev script finds in its environment, as pnpm hands it."""
    bins = [os.path.join(folder, "node_modules", ".bin"), os.path.join(root, "node_modules", ".bin")]
    return {**os.environ, "PATH": os.pathsep.join([*bins, os.environ.get("PATH", "")]),
            "INIT_CWD": root, "npm_lifecycle_event": "dev", "npm_package_name": name,
            "npm_package_json": os.path.join(folder, "package.json")}


def failed(root: str) -> str:
    """The file naming each failed server by its folder under root: its error line, tries, and whether it waits."""
    return os.path.join(root, ".claude", "state", "servers", "band-00", "failed.json")


COLOUR = re.compile(rb"\x1b\[[0-9;?]*[A-Za-z]")


def error_line(lines, code: int) -> str:
    """The last line naming an error, else the last line written, else the exit code."""
    said = [x for x in (COLOUR.sub(b"", x).decode(errors="replace").strip() for x in lines) if x]
    named = [x for x in said if re.search(r"error|cannot|failed|not found", x, re.I)]
    return (named or said or [f"ended with code {code}"])[-1][:300]


class Server:
    """One dev server: its process, its last error lines, its failure and its tries."""

    def __init__(self, root: str, folder: str, name: str, script: str):
        self.root, self.folder, self.name, self.script = root, folder, name, script
        self.key = os.path.relpath(folder, root)
        self.proc, self.copier, self.started, self.due, self.tries = None, None, 0.0, 0.0, 0
        self.line, self.at = "", 0
        self.lines = collections.deque(maxlen=40)

    def start(self) -> None:
        self.lines.clear()
        self.proc = subprocess.Popen(["sh", "-c", self.script], cwd=self.folder, stdin=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, env=environment(self.root, self.folder, self.name))
        self.started, self.due = time.time(), 0.0
        self.copier = threading.Thread(target=self.copy, args=(self.proc.stderr,), daemon=True)
        self.copier.start()

    def copy(self, pipe) -> None:
        for line in iter(pipe.readline, b""):
            self.lines.append(line)
            try:
                os.write(2, line)
            except OSError:
                pass

    def waits(self) -> bool:
        """Down for good: ended, with no restart to come."""
        return self.proc is None and not self.due


def record(root: str, band: list) -> None:
    """failed(), rewritten whole: each server that failed and has not run HEALTHY seconds since."""
    out = {s.key: {"line": s.line, "tries": s.tries, "waits": s.waits(), "at": s.at} for s in band if s.line}
    path = failed(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(out, f, indent=1)
    os.replace(path + ".tmp", path)


def end(children: list) -> None:
    """Each server still running ended, and killed past GRACE seconds."""
    for c in children:
        if c.poll() is None:
            c.terminate()
    for c in children:
        try:
            c.wait(GRACE)
        except subprocess.TimeoutExpired:
            c.kill()


def watch(band: list, now: float) -> bool:
    """One look at every server: a due restart made, a failure taken. True when failed() must change."""
    moved = False
    for s in band:
        if s.due and now >= s.due:
            s.tries += 1
            s.start()
            moved = True
        if s.proc is None:
            continue
        code = s.proc.poll()
        if code is None:
            if s.line and now - s.started > HEALTHY:
                s.line, s.tries, moved = "", 0, True
            continue
        if code == 0:
            s.proc = None
            continue
        s.copier.join(2)
        s.line, s.at, s.proc, moved = error_line(s.lines, code), int(now), None, True
        s.due = now + PAUSE if s.tries < TRIES else 0.0
    return moved


def run(root: str) -> int:
    """Every server started, then watched until TERM, or until none is left running."""
    over = threading.Event()

    def stop(*_) -> None:
        over.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    band = [Server(root, *s) for s in servers(root)]
    record(root, band)
    for s in band:
        s.start()
    while not over.wait(0.5):
        if watch(band, time.time()):
            record(root, band)
        if all(s.waits() for s in band):
            return 1 if any(s.line for s in band) else 0
    # A group leader's own group holds every server and what it started.
    # They are asked whole: a shell may not pass its signal on.
    if os.getpgrp() == os.getpid():
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        os.killpg(os.getpgrp(), signal.SIGTERM)
    end([s.proc for s in band if s.proc])
    return 0


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description=__doc__, epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", action="store_true", help="name each package and its dev script, and start nothing")
    args, rest = ap.parse_known_args(argv)
    if args.show and not rest:
        for folder, _, script in servers(ROOT):
            print(f"{os.path.relpath(folder, ROOT)}: {script[:60]}")
        return 0
    if argv:
        print("band-start.py takes no words, or --show.", file=sys.stderr)
        return 2
    return run(ROOT)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
