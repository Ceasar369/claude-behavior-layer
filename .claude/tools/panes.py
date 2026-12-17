#!/usr/bin/env python3
"""panes.py — the command line over lib/panes.py, for anything that cannot import Python."""

import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import drive  # noqa: E402
import ending  # noqa: E402
import follow  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402

# The pauses, in seconds, before each look for a pane iTerm does not list:
# right after a handover, a number still names its old pane for a moment.
SETTLE = (0, 1, 1, 2)

USAGE = """\
  panes.py open  [--where down] [--from 07] [--cwd DIR]
  panes.py boot  [--where down] [--from 07] [--words "search api"]
                 [--acct 1] [--model sonnet] [--effort medium] [--number 04]
  panes.py say   --to 07 --line "/model opus" [--dropped "<why>"]
  panes.py close --to 07
  panes.py list

Every verb prints pane ids, one to a line, or nothing: a caller reads the
whole output as the answer. Down is the default: it splits the caller's own
pane, the new one below it. A session I launch goes on the launch page, or
to tools/launch.py as flags, never booted here.

say refuses a line holding a stopping word, lib/ending.py's: only /9-stop
ends a session, and holding off is "Stay idle." It types nothing to a session
Claude is gone from, whose shell would run the line as a command, nor to one
a permission question holds, where Return would pick its first option. Left
untyped, it prints nothing, exits 1, and says why on stderr.

To a session still working, say types all the same: Claude Code holds it in
line, and lib/sendnow.py sends it past a running command within seconds. It
prints the pane, exits 0, and names the busy reader on stderr, opening
"Typed", so no caller types it again.

say refuses a line into a team lead on a running advisor's list, from any
session but that advisor: the team hears through its advisor alone. The
lead's driver, its drive's thinker, and any session the lead drives, plans
or launched are exempt. A line from outside any session, mine, is typed.

say then meets lib/panes.py's door(): a waiting wave, a session I typed into
lately, and my newest message's sentences naming the reader. My newest
message asking a send passes the first two, and is never carried. A ruling
left out on purpose passes with --dropped "<why>". A line a session sends is
kept as that session's, so a close never reads it as mine."""

def advisor_of(nn: str, held: dict) -> str:
    """The running advisor whose list holds team lead NN, or "": a second advisor never counts."""
    # A session with no plan leads no team.
    if not plans.plan(nn).get("stages") and not registry.driver_of(nn):
        return ""
    for a, listed in advising.lists(held):
        kept = listed.get(nn)
        if kept and follow.same(kept, held.get(nn), nn):
            return a
    return ""


def unadvised(nn: str) -> tuple:
    """Why this session may not type into session NN, then the advisor to tell: ("", "") when it may."""
    held = registry.entries()
    me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""), held)
    if not me or me == nn or not (a := advisor_of(nn, held)) or me == a:
        return "", ""
    if (successor.driven(nn, held) == me or drive.thinker(nn) == me or registry.driver_of(nn) == me or successor.driven(me, held) == nn
            or plans.owners(held).get(me, ("", ""))[0] == nn or ties.launcher(me, held) == nn):
        return "", ""
    # My newest message naming NN, or my yes to your Ruling naming it, opens it; NN's advisor hears too.
    words = (panes.mine_in(me, held) or [("", "", "")])[-1][2]
    if panes.names(words, nn, (held.get(nn) or {}).get("title", "")):
        return "", a
    return (f"Refused: session {nn} leads a team session {a} advises. The team hears through its advisor "
            f"alone. Nothing was typed. Urgent work goes to session {a}, through `session-message`."), ""


def open_pane(to: str) -> str:
    """The pane `to` names, once iTerm lists it, else ""; iTerm not answering, taken as named."""
    # Found again on each look, so a successor's new pane is found once its record names it.
    for pause in SETTLE:
        time.sleep(pause)
        at = panes.anchor(to)
        listed = panes.ids()
        if at and (listed is None or at in listed):
            return at
    return ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)

    for verb in ("open", "boot"):
        p = sub.add_parser(verb)
        p.add_argument("--where", choices=panes.WHERE, default="down")
        p.add_argument("--from", dest="frm", default="")
        if verb == "open":
            p.add_argument("--cwd", default="")
        else:
            p.add_argument("--words", default="")
            p.add_argument("--acct", choices=sorted(panes.CONFIG), default="1")
            p.add_argument("--model", default="")
            p.add_argument("--effort", choices=panes.EFFORTS, default="")
            p.add_argument("--number", default="")

    for verb in ("say", "close"):
        p = sub.add_parser(verb)
        p.add_argument("--to", default="")
        if verb == "say":
            p.add_argument("--line", required=True)
            p.add_argument("--no-enter", dest="enter", action="store_false")
            p.add_argument("--dropped", default="")

    sub.add_parser("list")
    args = ap.parse_args()

    if args.verb == "open":
        print(panes.open(args.where, args.frm, args.cwd))
    elif args.verb == "boot":
        print(panes.boot(args.where, args.frm, args.words, args.acct,
                         args.model, args.effort, args.number))
    elif args.verb == "say":
        if found := ending.refused(args.line):
            sys.exit(ending.refusal(found))
        nn = f"{int(args.to):02d}" if re.fullmatch(r"\d{1,2}", args.to) else ""
        busy, tell = False, ""
        me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
        if nn:
            why, tell = unadvised(nn)
            if why:
                sys.exit(why)
            # A line left unsent is mine to send: it meets no door.
            if args.enter and (why := panes.door(nn, args.line, me or "", args.dropped)):
                sys.exit(why)
            why, mine, _ = page.typable(nn, ("idle", "shell", "busy"))
            if why:
                sys.exit(why)
            busy = (registry.claude_records().get(mine.get("session_id")) or {}).get("status") == "busy"
        where = f"session {nn}'s pane" if nn else f"pane {args.to}" if args.to else "my own pane"
        at = open_pane(args.to)
        if not at:
            sys.exit(f"Nothing was typed: {where} is not open.")
        if not panes.say(at, args.line, enter=args.enter, by=me or "", to=nn):
            sys.exit(f"iTerm did not take the line for {where}, so it may not have been typed.")
        print(at)
        # Its advisor hears what I had typed past it, once. A pane not open hears nothing.
        if tell and (pane := open_pane(tell)):
            panes.say(pane, f"Session {me} typed into session {nn}, on my word: {args.line}", by=me or "", to=tell)
        if busy:
            print(f"Typed: session {nn} is working, so the line waits in line, seconds behind a command. "
                  "Never type it again.", file=sys.stderr)
        if args.dropped.strip():
            print(f"Dropped my ruling: {' '.join(args.dropped.split())} Show me why under Done.", file=sys.stderr)
    elif args.verb == "close":
        print(panes.anchor(args.to) if panes.close(panes.anchor(args.to)) else "")
    else:
        found = panes.ids()
        print("\n".join(sorted(found)) if found else "")


if __name__ == "__main__":
    main()
