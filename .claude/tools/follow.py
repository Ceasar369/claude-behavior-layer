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
import transcripts  # noqa: E402
import waves  # noqa: E402
import yes  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))


def seat(n: str) -> str:
    if not re.fullmatch(r"\d{1,2}", n):
        sys.exit(f"{n}: a seat's number, like 31.")
    return f"{int(n):02d}"


def numbers(words: str) -> list:
    """Each seat number WORDS hold, a title's or a path's own digits aside."""
    return [int(n) for n in re.findall(r"(?<![\w/-])\d{1,2}(?![\w/-])", words)]


def titled(words: str, title: str) -> bool:
    """Whether WORDS name a session by its TITLE, its number aside; one word, like "advisor", is no title."""
    slug = re.sub(r"^\d{2}-", "", title)
    return "-" in slug and bool(re.search(rf"(?<![\w-])(?:\d{{2}}-)?{re.escape(slug)}(?![\w-])", words))


def plain(words: str) -> str:
    return " ".join(words.split()).lower()


def asked(path: str, nn: str, quote: str) -> bool:
    """Whether I typed QUOTE in transcript PATH, sent a file holding it, or said yes to a Ruling holding it, and it names session NN."""
    # The session reads what my words mean. Code proves only that I typed them, about this session.
    rec, want = registry.entries().get(nn) or {}, plain(quote)
    by_title = titled(quote, rec.get("title", ""))
    if not want or not (by_title or int(nn) in numbers(quote)) or not (path and os.path.isfile(path)):
        return False
    for d, words in yes.each(transcripts.records(path)):
        said, at = plain(words), transcripts.stamp(d)
        # A number names the session holding it when I typed. Under three words, the quote is my whole message.
        if (by_title or not at or at >= rec.get("claimed", "")) and (
                want == said or len(want.split()) >= 3 and (
                    want in said or any(want in plain(text) for text in yes.handed(words, at)))):
            return True
    return False


def refused(mm: str, nn: str, quote: str) -> str:
    """Why seat MM cannot follow NN on my words QUOTE, or ""."""
    held = registry.entries()
    if nn == mm:
        return f"Refused {nn}: it is this seat."
    if nn not in held:
        return f"Refused {nn}: no session holds it."
    if successor.drivers(held).get(nn) == mm:
        return f"Refused {nn}: you drive it, and the drive already wakes you on its every turn."
    if not asked((held.get(mm) or {}).get("transcript", ""), nn, quote):
        return (f"Refused {nn}: a seat follows another only on my words, quoted, however I worded it: "
                f"--mine \"<my words, as I typed them, naming session {nn}>\". My yes to your Ruling counts, and a file I sent you: "
                f"quote the line. No words of mine ask it → ask it in a Ruling naming session {nn}, once. "
                "The one you wait on types into your pane, and helpers launched together wake you by "
                "`transcript.py wait --all`, as drive says.")
    return ""


USAGE = """\
A follower takes a session to follow, then arms its one wait,
transcript.py wait with no session named, in the background, and ends its
turn. The wait returns once a session it follows or drives has answered,
and Claude Code wakes the follower, which answers in its own role, never
typing into it, and arms the same wait again.

  follow.py take 01 10 --mine "W" --for "T" --ends "E"
                                              01 follows 10 on my words W, for T, until E
  follow.py take 01 10 --waves --mine "W" --for "T" --ends "E"
                                              01, my advisor, follows what 10 waits on me for
  follow.py release 01 10                     01 stops following 10
  follow.py 10                                this seat, following 10, waits

take writes the follow into the follower's folder and says one line, then
the session's state and how to read its newest turn. A follow taken again
takes the new words and keeps its place. Refused: a session the seat
drives, the seat itself, a number no session holds, and a follow whose
--mine I never typed in the seat's conversation, or that names no such
session, by its number or title. The seat reads what my words mean; the
tool proves I typed them. Any message of mine counts, however old, and
so does a file it names, unchanged since I sent it: quote its line.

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
