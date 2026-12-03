#!/usr/bin/env python3
"""follow.py — one seat following others, live.

A follower takes a session to follow, then arms its one wait,
tools/transcript.py wait with no session named, in the background, and
ends its turn. The wait returns once a session it follows or drives has
answered, and Claude Code wakes the follower, which answers in its own
role, never typing into it, and arms the same wait again.

  follow.py take 01 10 --for "T" --ends "E"   01 follows 10, for T, until E
  follow.py release 01 10                     01 stops following 10
  follow.py 10                                this seat follows 10, then waits

take writes the follow into the follower's folder, lib/follow.py's FILE,
and says one line, then the session's state and how to read its newest
turn, since it may already wait on someone. The running wait hears it, so a press never stops it.
A follow taken again takes the new words and keeps its place. A session
the seat drives is refused: the drive already wakes it on every turn.
So is the seat itself, and a number no session holds. So is a follow my
latest words never asked: a seat follows another only on my words, and
my Follow press types "Follow session NN". Words asking it say follow and
its number.

  follow.py take 01 10 --waves --for "T" --ends "E"   01, my advisor, follows what 10 waits on me for

--waves is my advisor's follow, taken by the my-advisor skill: my words
for that skill ask it only when they say follow, naming 10 or no number.
The skill alone takes none. Only a turn of 10 writing
a newer wave, whose move is a Ruling, an Action or an Answer, or ended
after 01's own Action naming 10, wakes 01: lib/follow.py's wakes(). It says whether 10 already waits on me.
While 10 drives another session, it is refused: my advisor waits for my
call, and the wait releases it once 10 takes a drive.

release lets a follow go: its end held, or my stop line came. The wait
hears that too. A session stopped, or another on its number, is released
by the wait itself.

A bare number is the follow of a session whose skill named no task: it
takes the follow, if not taken, then becomes the one wait.
"""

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
import transcripts  # noqa: E402
import waves  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))


def seat(n: str) -> str:
    if not re.fullmatch(r"\d{1,2}", n):
        sys.exit(f"{n}: a seat's number, like 31.")
    return f"{int(n):02d}"


def asked(path: str, nn: str, on_waves: bool = False) -> bool:
    """Whether my latest words in transcript PATH ask a follow of NN. The
    tail is read first, the whole file only when it holds none of mine.
    A waves follow is asked by my words for my advisor, or for a second
    opinion, holding the word follow, naming NN or no number. "The
    following wave" asks none."""
    for records in (registry.tail(path), transcripts.records(path) if os.path.isfile(path) else []):
        said = [w for w in (transcripts.mine(d) for d in records if d.get("type") in ("user", "attachment")) if w]
        if said:
            words = said[-1]
            numbers = [int(n) for n in re.findall(r"(?<!\d)\d{1,2}(?!\d)", words)]
            if re.search(r"(?i)\b(my[- ]advisor|second[- ]opinion)\b", words):
                return on_waves and bool(re.search(r"(?i)\bfollow\b", words)) and (not numbers or int(nn) in numbers)
            return bool(re.search(r"(?i)\bfollow", words)) and int(nn) in numbers
    return False


def refused(mm: str, nn: str, on_waves: bool = False) -> str:
    """Why seat MM cannot follow NN, or ""."""
    held = registry.entries()
    if nn == mm:
        return f"Refused {nn}: it is this seat."
    if nn not in held:
        return f"Refused {nn}: no session holds it."
    if successor.drivers(held).get(nn) == mm:
        return f"Refused {nn}: you drive it, and the drive already wakes you on its every turn."
    if on_waves and (them := follow.drives(nn, held)):
        return (f"Refused {nn}: it drives {follow.said(them)}. My advisor follows it only while it drives no other. "
                "Wait for my call.")
    if not asked((held.get(mm) or {}).get("transcript", ""), nn, on_waves):
        return (f"Refused {nn}: my latest words ask no follow of it. A seat follows another only on my words. "
                "The one you wait on types into your pane, and helpers launched together wake you by "
                "`transcript.py wait --all`, as session-control says.")
    return ""


def main() -> None:
    if len(sys.argv) == 2 and re.fullmatch(r"\d{1,2}", sys.argv[1]):
        nn = seat(sys.argv[1])
        mm = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
        if not mm:
            sys.exit("This session holds no number.")
        if nn not in follow.following(mm):
            if why := refused(mm, nn):
                sys.exit(why)
            follow.take(mm, nn, "", "")
        os.execv(sys.executable, [sys.executable, os.path.join(TOOLS, "transcript.py"), "wait", "--awake"])

    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="verb", required=True)
    t = sub.add_parser("take")
    t.add_argument("number")
    t.add_argument("follows")
    t.add_argument("--for", dest="why", required=True)
    t.add_argument("--ends", required=True)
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
    if why := refused(mm, nn, args.waves):
        sys.exit(why)
    again = nn in follow.following(mm)
    got = follow.take(mm, nn, args.why, args.ends, args.waves)
    print(f"{'Following' if not again else 'Still following'} {nn}, {got['title']}: for {got['for']}. "
          f"It ends when {got['ends']}.")
    before = follow.mark(nn, 1)
    if args.waves:
        k, head, _ = waves.open_wave(nn)
        print("Its new waves, and each turn whose move waits on me, wake you. " + (
            f"Wave {k} is open, and waits on me: answer it now." if k and not head.get("sent")
            else f"Its newest turn's move waits on me: advise on it now. Read it: "
                 f"python3 .claude/tools/transcript.py new {nn}" + (f" --since {before}" if before else "")
            if follow.asks(finish.read(nn, before)) else "Nothing of it waits on me."))
        return
    print(f"Its state: {finish.word(finish.read(nn, before))}. Read its newest turn: "
          f"python3 .claude/tools/transcript.py new {nn}" + (f" --since {before}" if before else ""))


if __name__ == "__main__":
    main()
