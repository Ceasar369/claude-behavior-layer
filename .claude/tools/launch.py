#!/usr/bin/env python3
"""launch.py — start a session, or open a browser pane, from flags alone."""

import argparse
import os
import re
import signal
import sys
import threading

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import advising  # noqa: E402
import ending  # noqa: E402
import iterm  # noqa: E402
import launch  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402

WHERE = ("right", "left", "down", "up", "tab", "window")


def fail(why: str, held: str = "") -> None:
    """Say why and exit 1, dropping the number this launch held."""
    if held:
        registry.release(held)
    print(why, file=sys.stderr)
    sys.exit(1)


def held_seat(number: str, by: str) -> str:
    """Why a launch asked as NUMBER may not take that seat, with both proposals; empty when it is free."""
    # A seat counts as held until its session is stopped, even with its tab closed: an outside AI keeps no process.
    n = f"{int(number):02d}" if str(number).isdigit() else str(number)
    entry = registry.entries().get(n)
    if not entry and not registry.work(n) and not registry.reserved(n):
        return ""
    title = (entry or {}).get("title") or f"session {n}'s work"
    spare = next(iter(launch.free(by=by)), "")
    other = f"launching it as {spare}" if spare else "another number, once one is free"
    return (f"Seat {n} is held by {title}, never stopped through `/9-stop {n}`. Nothing launched. "
            f"Read its work. Different work → propose {other}. The same work → propose resuming it "
            f"through `session-resume {n}`. My ruling picks.")


ADVISOR_REFUSED = ("My advisor launches only a session I work with myself: add --for me. "
                   "Clear work goes to my driver's pane, which launches and drives it. "
                   "Once my newest message says goodnight, launch your clear row --for night.")
NIGHT_REFUSED = ("Refused: --for night launches only once my newest message to you says I go to sleep. "
                 "Till then, ready its row on your launch page, for my press.")
NIGHT_PUSH_REFUSED = ("Refused: this night launch's message says push, and my goodnight never did. "
                      "Drop push from it: its commits wait, saved, for my word.")
# My words saying I go to sleep, and my word push, each never negated.
NOT = r"(?<!n't )(?<!n’t )(?<!not )(?<!never )"
GOODNIGHT = re.compile(NOT + r"\b(?:good ?night|(?:go|going|head|heading|off) to (?:sleep|bed)|"
                             r"I(?:'m| am)? (?:going to )?sleep(?:ing)?)\b", re.I)
PUSH = re.compile(NOT + r"\bpush\b", re.I)


def goodnight(caller: str) -> str:
    """My newest message to session CALLER when it says I go to sleep, else ""."""
    # Any later word of mine ends the night.
    import transcripts
    import typed
    path = registry.entries().get(caller, {}).get("transcript", "") if caller else ""
    if not os.path.isfile(path):
        return ""
    def said_in(records: list) -> list:
        return [x for d in records if d.get("type") in ("user", "attachment")
                and (x := transcripts.mine(d)) and typed.mine(x)]

    said = said_in(transcripts.back(path, said_in))
    return said[-1] if said and GOODNIGHT.search(said[-1]) else ""


def refusal(title: str, kind: str, purpose: str, caller: str = "", message: str = "") -> str:
    """Why this launch is refused, or nothing."""
    # My advisor's seat (title ending -advisor) launches a session --for me, or --for night.
    # A night launch passes only once my newest message to its caller says I go to sleep,
    # and says push only when that goodnight does.
    if kind != "session":
        return ""
    if purpose == "night":
        said = goodnight(caller)
        if not said:
            return NIGHT_REFUSED
        return NIGHT_PUSH_REFUSED if PUSH.search(message) and not PUSH.search(said) else ""
    if advising.seated(title) and purpose != "me":
        return ADVISOR_REFUSED
    return ""


FINISH_REFUSED = ("Refused: a finish names each test file its builder changed, as `introduction.test.ts`, "
                  "or \"each test file you changed\". Its package's whole run is the builder's last step, once.")
# A test file, as a finish names it: introduction.test.ts, agenda-test.py.
TEST_FILE = re.compile(r"[\w./-]+[.-]test\.\w+")


def finish_refused(message: str) -> bool:
    """True when the message's finish, its words after "Done when:", asks for tests yet names no test file."""
    # "the docs' tests passing" would run a package's whole suite repeatedly.
    finish = message.partition("Done when:")[2]
    return bool(re.search(r"\btests?\b", finish, re.I) and not TEST_FILE.search(finish)
                and "test file" not in finish.lower())


NO_FINISH = ("Refused: this first message names no finish, so its session never knows when to end. Nothing launched. "
             "End it on \"Done when: <what is true at the end, and its proof> · <N> minutes.\" Several → each ends on "
             "its minutes, a semicolon between. A session to think with me → \"Done when: I agree your wave.\"")
NO_MINUTES = ("Refused: this finish line ends on no minutes: \"{line}\". Nothing launched. End it on your estimate, "
              "as \"Done when: the 41 files read clean · 30 minutes.\"")
MINUTES = re.compile(r"· \d+ minutes?\b")
# Its objectives file is a mission's Done when, as talking.md rules.
MISSION = re.compile(r"\byour mission\b.*\bobjectives\b", re.S)


def unfinished(row: dict, purpose: str = "") -> str:
    """Why a session row's first message may not launch with the finish it names, or ""."""
    # No message: its brief is typed once it runs. My agree is mine to time, so it carries no minutes.
    message = str(row.get("message") or "")
    if not message or purpose == "test" or launch.keeps_own(row) or MISSION.search(message) \
            or advising.seated("-" + registry.kebab(row.get("name") or "")):
        return ""
    finish = message.partition("Done when:")[2].strip()
    if not finish:
        return NO_FINISH
    if re.search(r"\bI agree\b", finish):
        return ""
    line = next((p.strip() for p in re.split(r";|\n", finish) if p.strip() and not MINUTES.search(p)), "")
    return NO_MINUTES.format(line=line.rstrip(".")) if line else ""


MINE_UNSAID = ("Refused: --mine quotes my words, and no message of mine to this session holds them. "
               "Quote them whole, or name its row: --work \"<its Work cell, whole>\".")


def said_mine(caller: str, words: str) -> bool:
    """Whether a message of mine to session CALLER holds WORDS, spacing and case aside."""
    # My feedback or side note on a wave of its own I sent counts too: feedback naming a
    # helper's model otherwise left its launch refused.
    import transcripts
    import waves
    path = registry.entries().get(caller, {}).get("transcript", "") if caller else ""
    want = " ".join(words.split()).lower()
    if not want or not caller:
        return False
    said = [x for d in (transcripts.records(path) if os.path.isfile(path) else ())
            if d.get("type") in ("user", "attachment") and (x := transcripts.mine(d))]
    for _, wave in waves.waves(caller):
        try:
            with open(wave) as f:
                head, items = waves.parse(f.read())
        except OSError:
            continue
        if head.get("sent"):
            said += [str(head.get("note", "")), *(str(it.get("feedback", "")) for it in items)]
    return any(want in " ".join(x.split()).lower() for x in said)


AI_UNSAID = ("Refused: another company's AI launches at once only on my words: --mine \"<my words, quoted>\". "
             "Without them, write its row on your launch page, for my press.")


def off_chart(row: dict, work: str, mine: str, caller: str) -> str:
    """Why a session row names no chart row, nor my words, or ""."""
    # A row naming its work then follows it, and problems() checks what it named.
    if launch.outside(row):
        return "" if mine and said_mine(caller, mine) else MINE_UNSAID if mine else AI_UNSAID
    if launch.keeps_own(row):
        return ""
    if mine:
        return "" if said_mine(caller, mine) else MINE_UNSAID
    if not work:
        return launch.NO_ROW
    row["work"] = work
    launch.take_row(row)
    return ""


USAGE = """\
The launch page is for me. This is for a skill: every value the page
offers is a flag here, "drive itself" as a message opening with /team-drive itself.

  launch.py session [--name "demo skeleton"] [--message "..."] [--number 08]
                    [--work "<its chart row>" | --mine "<my words>"]
                    [--account 1] [--model claude-opus-5-5] [--effort max]
                    [--clone 01] [--from 07] [--where down] [--for me|test|help]
  launch.py session --ai codex-1 --mine "<my words>" [--name ...] [--message ...] [--model ...] [--effort ...]
  launch.py browser --site 3000 [--from 07] [--where down]
  launch.py seat                                the seat a new team lead takes
  launch.py chart                               System's chart: each work, its model, effort and backup
  launch.py page NN [--resume]                  session NN's launch page's launch

`page` runs the launch my press on session NN's launch page started, as a
program of its own. The press marks the rows and hands it the page's lock,
--held. `--resume` picks up a launch whose program died.

--from is a session number or a pane id; left out, the caller's own pane.
--where is right, left, down or up of it, tab or window. Down is the default.

A session left unset takes what the page would: the first free number, then
the account set on 1100/system, its rule's, else its order's next, and the
model and effort set there.

It prints the new pane's id. A session then waits until it has claimed its
number and received its message, and prints its number. Anything that stops
it is said on stderr, and it exits 1. A message holding a stopping word is
refused: only /9-stop ends a session, and holding off is "Stay idle." So is a
finish asking for tests while naming no test file, and a message naming no
"Done when:", each of its lines ending on "· N minutes". "Done when: I agree
your wave." needs no minutes. A clone, a successor, an advisor, a mission, a
--for test pane and a launch with no message name none.

--work names the session's row of System's chart, its work whole, as `chart`
prints it. Its model and effort are that row's: a flag left out takes the
row's, and one differing from it is refused. My words win over the chart:
--mine quotes them, and passes only when a message of mine to the caller holds
them. A launch naming neither is refused. A clone, and a successor taking its
seat, keep their own model. A model banned on its account runs its row's
backup, or is refused.

--ai is another company's AI: one account, as codex-1 or gemini-1, or a
company alone, as codex, for its roomiest. It takes a number as Claude does,
on my quoted words alone, and nobody drives it.

--clone is a session's number: the new session starts from that one's
conversation, forked. --site is a port on this machine, or any address; a
browser pane already showing the same site is kept, and its id printed.

--for me marks a session I work with myself. My advisor's seat launches no
other but at night: clear work goes to my driver's pane.
--for night marks clear work my advisor launches once my newest message to it
says I go to sleep; its message says push only when my goodnight does.
--for test, help or night marks a pane its caller launched and drives from
launch, a full drive. A caller holding no number launches none. Left out,
nobody drives it.
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Start a session, or open a browser pane, from flags alone.",
                                 epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="kind", required=True)
    s = sub.add_parser("session")
    s.add_argument("--name", default="")
    s.add_argument("--message", default="")
    s.add_argument("--number", default="")
    s.add_argument("--account", default="")
    s.add_argument("--ai", default="")
    s.add_argument("--model", default="")
    s.add_argument("--effort", default="")
    s.add_argument("--clone", default="")
    s.add_argument("--work", default="")
    s.add_argument("--mine", default="")
    s.add_argument("--for", dest="purpose", choices=("me", *successor.LAUNCHED), default="")
    b = sub.add_parser("browser")
    b.add_argument("--site", required=True)
    b.add_argument("--name", default="")
    for p in (s, b):
        p.add_argument("--from", dest="frm", default="")
        p.add_argument("--where", choices=WHERE, default="down")
    sub.add_parser("seat")
    sub.add_parser("chart")
    g = sub.add_parser("page")
    g.add_argument("nn")
    g.add_argument("--held", type=int, default=-1)
    g.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    if args.kind == "page":
        if not re.fullmatch(r"\d{2}", args.nn):
            fail("page takes a session number, like 07.")

        # A signal can land while this thread holds the page's file lock, so
        # another thread fails the rows still booting.
        def cut(*_):
            threading.Thread(target=lambda: (launch.unboot(args.nn), os._exit(1)), daemon=True).start()

        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, cut)
        launch.run(args.nn, args.held, args.resume)
        return

    if args.kind == "chart":
        for work, r in launch.chart().items():
            b = r["backup"]
            print(f"{work} · {r['model']} {r['effort'] or 'default'} · backup {b['model']} "
                  f"{b['effort'] or 'default'} · {r['about']}")
        return

    if args.kind == "seat":
        got = launch.seat()
        if not got:
            fail("No ten is free for a team lead.")
        print(got)
        return

    anchor = panes.anchor(args.frm)
    if not anchor:
        fail(f"No pane answers to {args.frm or 'this caller'}.")
    row, held = {"kind": args.kind}, ""
    sat = panes.numbers()
    caller = sat.get(panes.me(), "")
    title = registry.entries().get(caller, {}).get("title", "") if caller else ""
    purpose = getattr(args, "purpose", "")
    why = refusal(title, args.kind, purpose, caller, getattr(args, "message", ""))
    if why:
        fail(why)
    if purpose in successor.LAUNCHED and not caller:
        fail(f"A pane --for {purpose} is driven by its launcher: launch it from a session holding a number.")
    if args.kind == "session" and (found := ending.refused(args.message)):
        fail(ending.refusal(found))
    if args.kind == "session" and finish_refused(args.message):
        fail(FINISH_REFUSED)
    if args.kind == "session" and (why := unfinished(
            {"message": args.message, "name": args.name, "clone": args.clone}, purpose)):
        fail(why)
    if args.kind == "browser":
        row["site"] = args.site
        mine = sat.get(anchor, "")
        row["name"] = args.name or (launch.browser_name(mine) if mine else "")
    else:
        # A number picked is held at once, so a launch beside this one picks another.
        n = args.number or next((c for c in launch.free(by=caller, name=args.name)
                                 if registry.reserve(c)), "")
        if not n:
            fail("No number is free for this launch.")
        if args.number and (why := held_seat(args.number, caller)):
            fail(why)
        held = "" if args.number else n
        row.update(n=f"{int(n):02d}" if str(n).isdigit() else n, name=args.name,
                   message=args.message, account=args.account,
                   model=args.model, effort=args.effort)
        if args.ai:
            row["ai"] = args.ai
            if launch.outside(row) != args.ai.split("-")[0]:
                fail(f"No AI here answers to {args.ai}. Claude's take --account.", held)
            if purpose in successor.LAUNCHED:
                fail("Nobody drives another company's AI: launch it with no --for.", held)
        if args.clone:
            row["clone"] = f"{int(args.clone):02d}" if args.clone.isdigit() else args.clone
        why = off_chart(row, args.work, args.mine, caller)
        if why:
            fail(why, held)
    if args.where == "window":
        row["win"] = "new"
    elif args.where == "tab":
        row["win"] = "L:" + iterm.window_of(anchor)
    else:
        row["at"] = {"anchor": "p:" + anchor, "side": args.where}

    wrong = launch.problems([row])
    if wrong:
        fail(" ".join(w.replace("Row 1: ", "") for w in wrong), held)
    if args.kind == "session" and not held:
        if not registry.reserve(row["n"]):
            fail(f"{row['n']} is held by another launch.")
        held = row["n"]
    if launch.browser(row):
        shown = iterm.find(launch.address(row))
        if shown:
            print(shown)
            return
    pane = launch.place(row, {}, {})
    if not pane:
        fail("The pane did not open." + (f" iTerm said: {iterm.why()}." if iterm.why() else ""), held)
    print(pane, flush=True)
    launch.start(row, pane)
    if launch.browser(row):
        return
    if not launch.arrive(row, pane, caller):
        fail(row["why"], held)
    print(row["n"], flush=True)
    if purpose in successor.LAUNCHED:
        print(driven(caller, row["n"], purpose))
    else:
        successor.say_back(caller, row["n"], str(row.get("message") or ""))


def driven(caller: str, n: str, purpose: str) -> str:
    """CALLER takes session N, launched --for PURPOSE, a full drive: one line."""
    # A refusal exits 1, its pane left running.
    for nn, by in successor.take(caller, [n], launched=purpose):
        fail(f"Not taken {nn}: a thinker drives no session." if by == caller
             else f"Not taken {nn}: session {by} drives it.")
    return f"Taken {n}: a full drive, by its launcher {caller}. `/9-stop {n}` ends it."


if __name__ == "__main__":
    main()
