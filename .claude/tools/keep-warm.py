#!/usr/bin/env python3
"""keep-warm.py — the command line over lib/warm.py, the keep-warm timer."""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import warm  # noqa: E402


def hour(at: float) -> str:
    return time.strftime("%H:%M", time.localtime(at))


def shown(now: float) -> list:
    """One line per open session, in number order."""
    out = []
    for nn, (s, why) in sorted(warm.standing(now).items()):
        if not why:
            out.append(f"Session {nn}: its line is due now.")
        elif why.startswith("it answered"):
            out.append(f"Session {nn}: next line at {hour(s['called'] + warm.QUIET)}.")
        else:
            out.append(f"Session {nn}: no line, {why}.")
    return out or ["No session is open."]


def main() -> None:
    ap = argparse.ArgumentParser(
        description="The command line over lib/warm.py, the keep-warm timer.",
        epilog="  keep-warm.py show             each open session: its next line, or why it gets none\n"
               "  keep-warm.py once             one pass now, as 1100's timer runs each minute\n\n"
               "1100 runs the timer itself. `once` is for a proof, or while 1100 is down.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=["show", "once"])
    args = ap.parse_args()
    if args.verb == "show":
        print("\n".join(shown(time.time())))
    else:
        sent = warm.once({})
        print(f"Typed the line into session{'s' if len(sent) != 1 else ''} {', '.join(sent)}." if sent
              else "No line was due.")


if __name__ == "__main__":
    main()
