#!/usr/bin/env python3
"""band-start.py — starts every package's dev server at once, each writing band 00's log itself."""

import argparse
import glob
import json
import os
import signal
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GRACE = 5    # seconds an ended server has before it is killed
USAGE = """  band-start.py            start them, and wait
  band-start.py --show     name each package and its dev script, and start nothing

project.json's band command runs it, from 1100. It does what `pnpm -r
--parallel dev` did, with one thing left out: no line passes through it.
Each server inherits this program's own output, 1100's log, opened to append.

The packages are pnpm-workspace.yaml's, each with a `dev` script. A dev
script runs as pnpm runs one: by sh, in its package's folder, its own
node_modules/.bin first on PATH, then the workspace's.

It ends as pnpm ended. A server ending on an error ends them all, and this
exits 1. A server ending well is let go. TERM or INT ends them all: they
share this program's process group, as they shared pnpm's."""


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


def run(root: str) -> int:
    """Every server started, then waited for. A nonzero end ends them all."""
    children, over, status = [], threading.Event(), []

    def stop(*_) -> None:
        over.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    # Each server inherits this output: pnpm kept each line its servers wrote, and grew past a gigabyte.
    for folder, name, script in servers(root):
        children.append(subprocess.Popen(["sh", "-c", script], cwd=folder, stdin=subprocess.DEVNULL,
                                         env=environment(root, folder, name)))

    def watch(child: subprocess.Popen) -> None:
        if child.wait() != 0:
            status.append(child.returncode)
            over.set()

    for c in children:
        threading.Thread(target=watch, args=(c,), daemon=True).start()
    # Every server ended well → nothing is left to wait for.
    while not over.wait(1):
        if all(c.poll() == 0 for c in children):
            return 0
    # A group leader's own group holds every server and what it started.
    # They are asked whole: a shell may not pass its signal on.
    if os.getpgrp() == os.getpid():
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        os.killpg(os.getpgrp(), signal.SIGTERM)
    end(children)
    return 1 if status else 0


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
