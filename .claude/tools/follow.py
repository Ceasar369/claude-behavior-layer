#!/usr/bin/env python3
"""follow.py — one seat following others, live."""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import finish  # noqa: E402
import follow  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import waves  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))


def seat(n: str) -> str:
    if not re.fullmatch(r"\d{1,2}", n):
        sys.exit(f"{n}: a seat's number, like 31.")
    return f"{int(n):02d}"


def refused(mm: str, nn: str, quote: str = "") -> str:
    """Why seat MM cannot follow NN, or ""; QUOTE, once my words, is no longer read."""
    held = registry.entries()
    if nn == mm:
        return f"Refused {nn}: it is this seat."
    if nn not in held:
        return f"Refused {nn}: no session holds it."
    if successor.drivers(held).get(nn) == mm:
        return f"Refused {nn}: you drive it, and the drive already wakes you when you move next."
    return ""


USAGE = """\
A follower takes a session to follow, then arms its one wait,
transcript.py wait with no session named, in the background, and ends its
turn. The wait returns once a session it follows or drives has answered,
and Claude Code wakes the follower, which answers in its own role, never
typing into it, and arms the same wait again.

  follow.py take 01 10 --for "T" --ends "E"
                                              01 follows 10, for T, until E
  follow.py take 01 10 --waves --for "T" --ends "E"
                                              01, my advisor, follows what 10 waits on me for
  follow.py release 01 10                     01 stops following 10
  follow.py 10                                this seat, following 10, waits

take writes the follow into the follower's folder and says one line, then
the session's state and how to read its newest turn. A follow taken again
takes the new words and keeps its place. Refused: a session the seat
drives, the seat itself, and a number no session holds. Following types
nothing into the other session, so it takes no words of mine. --mine is
still taken, and read by nothing.

--waves wakes 01 only on a turn of 10 that writes a newer wave, waits on me
(Ruling, Action or Answer), names 01 in its move, or ended after 01's own
Action naming 10.

release lets a follow go. A bare number, its follow taken, becomes the one
wait.
"""


def main() -> None:
    if len(sys.argv) == 2 and re.fullmatch(r"\d{1,2}", sys.argv[1]):
        nn = seat(sys.argv[1])
        mm = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
        if not mm:
            sys.exit("This session holds no number.")
        if nn not in follow.following(mm):
            sys.exit(refused(mm, nn, "") or f"Take session {nn} first.")
        os.execv(sys.executable, [sys.executable, os.path.join(TOOLS, "transcript.py"), "wait", "--awake"])

    ap = argparse.ArgumentParser(description="One seat following others, live.", epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    t = sub.add_parser("take")
    t.add_argument("number")
    t.add_argument("follows")
    t.add_argument("--for", dest="why", required=True)
    t.add_argument("--ends", required=True)
    t.add_argument("--mine", default="")
    t.add_argument("--waves", action="store_true")
    r = sub.add_parser("release")
    r.add_argument("number")
    r.add_argument("follows", nargs="+")
    args = ap.parse_args()
    mm = seat(args.number)

    if args.verb == "release":
        them = [seat(n) for n in args.follows]
        follow.release(mm, them)
        for nn in them:
            print(f"Released {nn}.")
        return

    nn = seat(args.follows)
    if why := refused(mm, nn, args.mine):
        sys.exit(why)
    again = nn in follow.following(mm)
    got = follow.take(mm, nn, args.why, args.ends, args.waves)
    print(f"{'Following' if not again else 'Still following'} {nn}, {got['title']}: for {got['for']}. "
          f"It ends when {got['ends']}.")
    before = follow.mark(nn, 1)
    if args.waves:
        k, head, _ = waves.open_wave(nn)
        print("Its new waves, and each turn whose move waits on me or names you, wake you. " + (
            f"Wave {k} is open, and waits on me: answer it now." if k and not head.get("sent")
            else f"Its newest turn's move waits on me: advise on it now. Read it: "
                 f"python3 .claude/tools/transcript.py new {nn}" + (f" --since {before}" if before else "")
            if follow.asks(finish.read(nn, before)) else "Nothing of it waits on me."))
        return
    print(f"Its state: {finish.word(finish.read(nn, before))}. Read its newest turn: "
          f"python3 .claude/tools/transcript.py new {nn}" + (f" --since {before}" if before else ""))


if __name__ == "__main__":
    main()
