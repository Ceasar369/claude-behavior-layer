#!/usr/bin/env python3
"""ports.py — the command line over lib/ports.py: stop this session's servers, or find a free shift."""

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ports  # noqa: E402
import project  # noqa: E402
import registry  # noqa: E402


def held() -> dict:
    """Each project's shift on this Mac, by its folder: ~/*/*/.claude/."""
    found = {}
    for claude in glob.glob(os.path.join(os.path.expanduser("~"), "*", "*", ".claude")):
        root = os.path.dirname(claude)
        if os.path.isfile(os.path.join(claude, "project.json")) or os.path.isfile(os.path.join(root, project.SHIFT_FILE)):
            found[root] = project.shift(root)
    return found


def free() -> int:
    taken = held()
    for root, by in sorted(taken.items(), key=lambda x: x[1]):
        print(f"{by:>6}  {root}")
    left = [s for s in range(0, 50001, 10000) if s not in taken.values()]
    if not left:
        print("Every shift from 0 to 50000 is held. Nothing is free.")
        return 1
    print(f"Free: {left[0]}")
    return 0


def stop(asked: list) -> int:
    number = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    if not number:
        print("This session holds no number, so no port is its own. Nothing stopped.")
        return 1
    table = ports.processes()
    mine = ports.mine(number, table, ports.listeners())
    if theirs := [p for p in asked if not ports.own(p, number) and p not in mine]:
        print(f"Refused: {', '.join(map(str, theirs))} is outside band {number}, and no program you started "
              "holds it. Nothing stopped.")
        return 1
    keep = ports.spared(table)
    failed = False
    for port in asked:
        pids = ports.serving(port, table) - keep
        if not pids:
            print(f"{port} had nothing running.")
            continue
        left = ports.halt(pids)
        if left or ports.answering(port):
            failed = True
            print(f"{port} did not stop: {', '.join(map(str, left)) or 'its port still answers'}.")
        else:
            print(f"{port} successfully stopped: {len(pids)} "
                  f"process{'' if len(pids) == 1 else 'es'}.")
    return 1 if failed else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=(
        "hooks/guard.py points a refused kill here; /9-stop sweeps a whole band with lib/ports.py."))
    sub = ap.add_subparsers(dest="verb", required=True)
    p = sub.add_parser("stop", help="stop this session's own servers", description=(
        "Each port stops with everything serving it. A port is this session's in its band, or where a "
        "program it or its agents started holds it. Any other is refused, and nothing stops. No Claude Code is ever stopped."))
    p.add_argument("ports", nargs="+", type=int)
    sub.add_parser("free", help="the lowest shift no project on this Mac holds", description=(
        "Reads every project at ~/*/*/.claude/, its project.json's fixed shift, else its state file's, and "
        "prints the lowest of 0, 10000 … 50000 none holds. A new project writes it into its own project.json, "
        "so no two projects share ports."))
    args = ap.parse_args()
    sys.exit(free() if args.verb == "free" else stop(args.ports))


if __name__ == "__main__":
    main()
