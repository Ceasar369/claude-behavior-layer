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
import held  # noqa: E402
import iterm  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import prompt_box  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import test_panes  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402

# The pauses, in seconds, before each look for a pane iTerm does not list:
# right after a handover, a number still names its old pane for a moment.
SETTLE = (0, 1, 1, 2)

USAGE = """\
  panes.py open  [--where down] [--from 07] [--cwd DIR]
  panes.py boot  [--where down] [--from 07] [--words "search api"]
                 [--acct 1] [--model sonnet] [--effort medium] [--number 04]
  panes.py say   --to 07 --line "/model opus"
  panes.py close --to 07
  panes.py grant --to 05 --more 1
  panes.py list

Every verb prints pane ids, one to a line, or nothing: a caller reads the
whole output as the answer. Down is the default: it splits the caller's own
pane, the new one below it, room made first when it is too short. A pane that
does not open prints nothing, exits 1, and says why on stderr. A session
takes --where tab or window on my newest words alone. A session I launch
goes on the launch page, or to tools/launch.py as flags, never booted here.

A pane a session opens or boots here is a test pane, and so is one it launches
by launch.py --for test. It opens four at most, empty and closed ones counted;
a fifth is refused. grant lets a session you launched open that many more.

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

say then meets lib/panes.py's door(): a waiting wave. My newest message asking
the send passes it. A line a session sends is kept as that session's, so a
close never reads it as mine.

My own words unsent in the reader's prompt hold a session's line, lib/held.py's:
it goes by itself once they are gone. say then prints no pane, exits 0, and
says so on stderr, opening "Held". A pane too short to draw its prompt cannot
be read: the line is typed at once."""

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


def unadvised(nn: str, until: str = "") -> tuple:
    """Why this session may not type into session NN, then the advisor to tell: ("", "") when it may."""
    held = registry.entries()
    me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""), held)
    if not me or me == nn or not (a := advisor_of(nn, held)) or me == a:
        return "", ""
    if (successor.driven(nn, held) == me or drive.thinker(nn) == me or registry.driver_of(nn) == me or successor.driven(me, held) == nn
            or plans.owners(held).get(me, ("", ""))[0] == nn or ties.launcher(me, held) == nn):
        return "", ""
    # My newest message naming NN, or my yes to your Ruling naming it, opens it; NN's advisor hears too.
    words = (panes.mine_in(me, held, until) or [("", "", "")])[-1][2]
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


def deliver(nn: str, at: str, line: str, me: str, past: bool = False) -> str:
    """Session ME's line into session NN's pane AT: "typed", "held" behind my unsent words, or "" when it never landed."""
    if me != nn and prompt_box.unsent(at):
        held.start(nn, line, past)
        return "held"
    return "typed" if panes.say(at, line, by=me, to=nn) else ""


def release(nn: str, line: str, me: str, sid: str, past: bool) -> None:
    """A held line, typed once my words are gone, or its sender told why it never went."""
    mine = (registry.entries().get(me) or {}).get("session_id", "")
    asked = time.strftime(transcripts.STAMP)
    with held.turn(nn):
        why, at = held.gone(nn, sid)
        # A wave can open, or an advisor take the team, meanwhile. My words that asked the send still ask it.
        if at and not past and (refused := unadvised(nn, asked)[0] or panes.door(nn, line, me, asked)):
            why, at = refused, ""
        if at and panes.say(at, line, by=me, to=nn):
            return
    with held.turn(me):
        _, back = held.gone(me, mine)
        if back:
            panes.say(back, f"Your held line never reached session {nn}: {(why or 'iTerm did not take it').rstrip('.')}. "
                      f"It read: {line}", by=typist.TOOL, to=me)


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
            # held.start()'s own: the reader's session id, and a line that meets no door.
            p.add_argument("--held", default="", help=argparse.SUPPRESS)
            p.add_argument("--past", action="store_true", help=argparse.SUPPRESS)

    g = sub.add_parser("grant")
    g.add_argument("--to", required=True)
    g.add_argument("--more", type=int, required=True)

    sub.add_parser("list")
    args = ap.parse_args()

    if args.verb in ("open", "boot"):
        if why := panes.elsewhere(args.where):
            sys.exit(why)
        # My own shell sits in no session, and counts nothing.
        mine = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
        if mine and (why := test_panes.take(mine)):
            sys.exit(why)
        new = panes.open(args.where, args.frm, args.cwd) if args.verb == "open" else panes.boot(
            args.where, args.frm, args.words, args.acct, args.model, args.effort, args.number)
        if not new:
            if mine:
                test_panes.unopened(mine)
            sys.exit(iterm.unopened())
        print(new)
    elif args.verb == "say":
        if found := ending.refused(args.line):
            sys.exit(ending.refusal(found))
        nn = f"{int(args.to):02d}" if re.fullmatch(r"\d{1,2}", args.to) else ""
        busy, tell = False, ""
        me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
        if args.held:
            release(nn, args.line, me, args.held, args.past)
            return
        if nn:
            why, tell = unadvised(nn)
            if why:
                sys.exit(why)
            # A line left unsent is mine to send: it meets no door.
            if args.enter and (why := panes.door(nn, args.line, me or "")):
                sys.exit(why)
            why, mine, _ = page.typable(nn, ("idle", "shell", "busy"))
            if why:
                sys.exit(why)
            busy = (registry.claude_records().get(mine.get("session_id")) or {}).get("status") == "busy"
        where = f"session {nn}'s pane" if nn else f"pane {args.to}" if args.to else "my own pane"
        at = open_pane(args.to)
        if not at:
            sys.exit(f"Nothing was typed: {where} is not open.")
        went = deliver(nn, at, args.line, me) if nn and me and args.enter else \
            panes.say(at, args.line, enter=args.enter, by=me or "", to=nn)
        if not went:
            sys.exit(f"iTerm did not take the line for {where}, so it may not have been typed.")
        if went == "held":
            print(held.HELD.format(nn=nn), file=sys.stderr)
        else:
            print(at)
        # Its advisor hears what I had typed past it, once. A pane not open hears nothing.
        if tell and (pane := open_pane(tell)):
            deliver(tell, pane, f"Session {me} typed into session {nn}, on my word: {args.line}", me, past=True)
        if busy and went != "held":
            print(f"Typed: session {nn} is working, so the line waits in line, seconds behind a command. "
                  "Never type it again.", file=sys.stderr)
    elif args.verb == "grant":
        nn = f"{int(args.to):02d}" if re.fullmatch(r"\d{1,2}", args.to) else args.to
        me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or ""
        said, granted = test_panes.grant(me, nn, args.more)
        if not granted:
            sys.exit(said)
        print(said)
    elif args.verb == "close":
        print(panes.anchor(args.to) if panes.close(panes.anchor(args.to)) else "")
    else:
        found = panes.ids()
        print("\n".join(sorted(found)) if found else "")


if __name__ == "__main__":
    main()
