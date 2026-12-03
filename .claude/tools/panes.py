#!/usr/bin/env python3
"""panes.py — the command line over lib/panes.py.

A hook imports the library. Anything that cannot import Python calls this.

Every verb prints pane ids, one to a line, or nothing at all. Nothing else
is printed, so a caller reads the whole output as the answer.

say refuses a line holding a stopping word, lib/ending.py's: only
/9-session-stop and /reaper end a session, and holding off is "Stay idle."

say to a session Claude is gone from types nothing: its process ended with
no stop, and the shell left in its pane would run the line as a command.
Nor does say to a session a permission question holds: Return would pick
its first option. A pane iTerm no longer lists is looked for again for a
few seconds: right after a handover, a number still names its old pane
for a moment. Whatever say leaves untyped, it prints nothing, exits 1,
and its one sentence goes to stderr, so no caller takes it for sent.

say to a session still working types the line all the same: Claude Code
holds it in line, and lib/sendnow.py sends it past a running command,
within seconds. It prints the pane, exits 0, and names the busy reader on stderr, opening "Typed", so no
caller types it again.

say refuses a line into an advised team's lead, a team lead on a running
advisor's list, from any session but that advisor: the team hears
through its advisor alone. A drive's chain and a walk's stay exempt: the
lead's driver, its drive's thinker, and any session the lead drives,
plans or launched. A line from outside any session, mine, is typed.

A line a session sends is kept, lib/typist.py's, so a close never reads it
as mine. One left in the prompt, --no-enter, is not: I send it.

  panes.py open  [--where down] [--from 07] [--cwd DIR]
  panes.py boot  [--where down] [--from 07] [--words "search api"]
                 [--acct 1] [--model sonnet] [--effort medium] [--number 04]
  panes.py say   --to 07 --line "/model opus"
  panes.py close --to 07
  panes.py list

Down is the default. It splits the caller's own pane, so the new one
opens below it, in the same tab. A session I launch is placed on the
launch page, or passed as flags to tools/launch.py, never booted here.
"""

import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import ending  # noqa: E402
import follow  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import typist  # noqa: E402

# The pauses, in seconds, before each look for a pane iTerm does not list.
SETTLE = (0, 1, 1, 2)

# An advisor's list, in its folder: tools/advisor-page.py's LIST.
ADVISING = "advising.json"


def advisor_of(nn: str, held: dict) -> str:
    """The running advisor whose list holds team lead NN, or "": a second
    advisor never counts. A session with no plan leads no team."""
    if not plans.plan(nn).get("stages") and not registry.driver_of(nn):
        return ""
    live = registry.claude_records()
    for a, rec in sorted(held.items()):
        title = str(rec.get("title", ""))
        if not title.endswith("-advisor") or title.endswith("-second-advisor") or live.get(rec.get("session_id")) is None:
            continue
        kept = follow.records(os.path.join(registry.folder(a), ADVISING)).get(nn)
        if kept and follow.same(kept, held.get(nn), nn):
            return a
    return ""


def unadvised(nn: str) -> str:
    """Why this session may not type into session NN, or "" when it may:
    NN leads a team an advisor holds, and this session is neither that
    advisor nor in NN's drive or walk chain."""
    held = registry.entries()
    me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""), held)
    if not me or me == nn or not (a := advisor_of(nn, held)) or me == a:
        return ""
    if (successor.driven(nn, held) == me or drive.thinker(nn) == me or registry.driver_of(nn) == me or successor.driven(me, held) == nn
            or plans.owners(held).get(me, ("", ""))[0] == nn or (held.get(me) or {}).get("by") == nn):
        return ""
    return (f"Refused: session {nn} leads a team session {a} advises. The team hears through its advisor "
            f"alone. Nothing was typed. Urgent work goes to session {a}, through `message`.")


def open_pane(to: str) -> str:
    """The pane `to` names, once iTerm lists it, else "". A number's pane is
    found again on each look, so a successor's new pane is found once its
    record names it. iTerm not answering, the pane is taken as named."""
    for pause in SETTLE:
        time.sleep(pause)
        at = panes.anchor(to)
        listed = panes.ids()
        if at and (listed is None or at in listed):
            return at
    return ""


def main() -> None:
    ap = argparse.ArgumentParser()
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
        busy = False
        if nn:
            if why := unadvised(nn):
                sys.exit(why)
            why, mine, _ = page.typable(nn, ("idle", "shell", "busy"))
            if why:
                sys.exit(why)
            busy = (registry.claude_records().get(mine.get("session_id")) or {}).get("status") == "busy"
        where = f"session {nn}'s pane" if nn else f"pane {args.to}" if args.to else "my own pane"
        at = open_pane(args.to)
        if not at:
            sys.exit(f"Nothing was typed: {where} is not open.")
        held = registry.entries()
        me = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", ""), held)
        to = nn or next((n for n, r in held.items() if r.get("pane") == at), "")
        if me and to and args.enter:
            typist.note(to, args.line, me)
        if not panes.say(at, args.line, enter=args.enter):
            sys.exit(f"iTerm did not take the line for {where}, so it may not have been typed.")
        print(at)
        if busy:
            print(f"Typed: session {nn} is working, so the line waits in line, seconds behind a command. "
                  "Never type it again.", file=sys.stderr)
    elif args.verb == "close":
        print(panes.anchor(args.to) if panes.close(panes.anchor(args.to)) else "")
    else:
        found = panes.ids()
        print("\n".join(sorted(found)) if found else "")


if __name__ == "__main__":
    main()
