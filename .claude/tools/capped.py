#!/usr/bin/env python3
"""capped.py — runs one walk, cut whole at five minutes: no session waits on a walk past it."""

import argparse
import os
import signal
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import heavy  # noqa: E402

CAP = int(os.environ.get("WALK_CAP", "300"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="python3 .claude/tools/capped.py python3 .claude/state/sessions/NN/walk/ends.py   that walk, cut at five minutes")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="the walk's command, whole")
    command = [w for w in parser.parse_args().command if w != "--"] or parser.error("name the walk's command")
    # The five minutes count from its turn, never from its wait.
    with heavy.turn("a walk"):
        run = subprocess.Popen(command, start_new_session=True)
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda s, _: (os.killpg(run.pid, s), sys.exit(128 + s)))
        try:
            sys.exit(run.wait(timeout=CAP))
        except subprocess.TimeoutExpired:
            os.killpg(run.pid, signal.SIGKILL)
            print(f"capped: cut at {CAP} seconds. No walk passes it: walk fewer paths at once.", file=sys.stderr)
            sys.exit(124)


if __name__ == "__main__":
    main()
