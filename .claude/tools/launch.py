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
import ais  # noqa: E402
import ending  # noqa: E402
import follow  # noqa: E402
import heavy  # noqa: E402
import iterm  # noqa: E402
import launch  # noqa: E402
import night  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import test_panes  # noqa: E402

WHERE = ("right", "left", "down", "up", "tab", "window")


def fail(why: str, held: str = "") -> None:
    """Say why and exit 1, dropping the number this launch held."""
    if held:
        registry.release(held)
    print(why, file=sys.stderr)
    sys.exit(1)


def held_seat(number: str, by: str, row: dict | None = None) -> str:
    """Why a launch of ROW asked as NUMBER may not take that seat, with both proposals; empty when it is free."""
    # A seat counts as held until its session is stopped, even with its tab closed: an outside AI keeps no process.
    n = f"{int(number):02d}" if str(number).isdigit() else str(number)
    entry = registry.entries().get(n)
    if not entry and not registry.work(n) and not registry.reserved(n):
        return ""
    title = (entry or {}).get("title") or f"session {n}'s work"
    spare = next(iter(launch.free(by=by, draws=launch.drawer(row or {}))), "")
    other = f"launching it as {spare}" if spare else "another number, once one is free"
    return (f"Seat {n} is held by {title}, never stopped through `/9-stop {n}`. Nothing launched. "
            f"Read its work. Different work → propose {other}. The same work → propose resuming it "
            f"through `session-resume {n}`. My ruling picks.")


ADVISOR_REFUSED = ("Refused: my newest message to you asks no launch. An item I agreed on your wave → add --agreed \"<wave>.<item>\". "
                   "A session I work with myself → add --for me. "
                   "Clear work goes to my driver's pane, which launches and drives it, or waits on your launch page. "
                   "While my night runs, launch your clear row --for night.")
# A launch my words ask: "launch a session", "launch it", "start two builders". "Launch nothing" asks none.
SEAT = r"(?:sessions?|teams?|helpers?|clones?|advisors?|thinkers?|builders?|drivers?|walkers?)\b"
WORDS = r"(?:\s+(?!(?:no|nothing|none|page|pages|row|rows)\b)[\w'’-]+)"
ASK = re.compile(r"(?<!\bthe )(?<!\bthis )(?<!\bthat )(?<!\byour )(?<!\bmy )(?<!\beach )(?<!\ba )"
                 rf"\b(?:(?:re)?launch\s+(?:it|them|this|that|these|those|one|both|all|\d{{1,2}})\b"
                 rf"|(?:(?:re)?launch|clone){WORDS}{{0,6}}?\s+{SEAT}"
                 rf"|(?:start|open|spin up|kick off)\s+(?:an?|one|two|three|four|five|another|\d)\b{WORDS}{{0,5}}?\s+{SEAT})",
                 re.I)
NIGHT_REFUSED = ("Refused: --for night launches only while my night runs, as tools/night.py says. "
                 "Till then, ready its row on your launch page, for my press.")
NIGHT_PUSH_REFUSED = ("Refused: this night launch's message says push, and my goodnight never did. "
                      "Drop push from it: its commits wait, saved, for my word.")
# A night launch's message saying push, never negated.
PUSH = re.compile(r"(?<!n't )(?<!n’t )(?<!not )(?<!never )\bpush\b", re.I)


# My asks a refusal's ASK leaves out: a launching skill I typed, "Launch a writer", "Have a new session fix it".
LAUNCHES = re.compile(r"\A\s*/session-(?:new|launch|writer|helper|clone|chrome|resume)\b")
WANTS = re.compile(r"\b(?:re)?(?:launch|start|open|send|have|get|use|put|give|spin up|kick off|clone)\b[^.,;:!?\n]{0,60}?"
                   r"\b(?:sessions?|teams?|helpers?|writers?|builders?|missions?|clones?)\b", re.I)


def wants(words: str) -> bool:
    """Whether WORDS ask a launch, more widely than asks(): a wait wrongly skipped costs little."""
    return bool(LAUNCHES.match(words)) or any(
        (hit := WANTS.search(said)) and not panes.NO_ASK.search(said[:hit.end()])
        for said in re.split(r"(?<=[.!?])\s+|\n+", words))


def wanted(caller: str) -> bool:
    """Whether my newest message to session CALLER asks a launch, past every line another session typed there."""
    import transcripts
    import typist
    import yes
    path = registry.entries().get(caller, {}).get("transcript", "") if caller else ""
    if not os.path.isfile(path):
        return False
    for records in (registry.tail(path), transcripts.records(path)):
        kept = typist.into(caller)
        if mine := [words for d, words in yes.each(records)
                    if not typist.typer(kept, transcripts.mine(d), transcripts.stamp(d))]:
            return asks(mine[-1]) or wants(mine[-1])
    return False


def asked(caller: str) -> bool:
    """Whether my newest message to session CALLER asks a launch, a yes to a Ruling asking one included."""
    import yes
    path = registry.entries().get(caller, {}).get("transcript", "") if caller else ""
    return asks((yes.latest(path) or ("", ""))[1])


def asks(words: str) -> bool:
    """Whether WORDS ask a launch."""
    for said in re.split(r"(?<=[.!?])\s+|\n+", words):
        for hit in ASK.finditer(said):
            lead = said[:hit.start()]
            # "Don't wait, launch it" asks one. "Do not push, deploy or launch a session" asks none.
            clause = lead if re.search(r"\bn?or\s+$", lead) else re.split(r"[,;:]", lead)[-1]
            if not panes.NO_ASK.search(clause):
                return True
    return False


AGREED_REFUSED = ("Refused: {} is no item I agreed, on a wave of yours I sent. Nothing launched. Its row waits on your "
                  "launch page, for my press.")
NO_BUILDER = ("Refused: my agree launches a builder alone. A session I think with, and a team, wait on your launch page, "
              "for my press.")


def agreed(caller: str, items: str, message: str) -> str:
    """Why ITEMS, as "11.44, 11.45", launch nothing for session CALLER, or "": I agreed each, and MESSAGE opens a builder."""
    import waves
    held = dict(waves.waves(caller)) if caller else {}
    for named in re.split(r"[,\s]+", items.strip()):
        wave, _, n = named.partition(".")
        path = held.get(int(wave)) if wave.isdigit() else None
        if not path:
            return AGREED_REFUSED.format(named)
        with open(path) as f:
            head, got = waves.parse(f.read())
        if not head.get("sent") or not any(
                it["n"] == n and it.get("agree") and it.get("kind") != "explaining" for it in got):
            return AGREED_REFUSED.format(named)
    return NO_BUILDER if launch.THINKS.search(message) or not message else ""


def refusal(title: str, kind: str, purpose: str, caller: str = "", message: str = "", items: str = "") -> str:
    """Why this launch is refused, or nothing."""
    # My advisor's seat (title ending -advisor) launches a session my newest message asks for, an agreed item's
    # builder, --for me, or --for night.
    # A night launch passes only while my night runs, and says push only when my goodnight does.
    if kind != "session":
        return ""
    if purpose == "night":
        said = night.goodnight().get("said", "")
        if not said:
            return NIGHT_REFUSED
        return NIGHT_PUSH_REFUSED if PUSH.search(message) and not night.pushes(said) else ""
    if items:
        return agreed(caller, items, message)
    # My behaviour lead launches each fix's builder itself.
    if advising.seated(title) and not advising.lead(title) and purpose != "me" and not asked(caller):
        return ADVISOR_REFUSED
    return ""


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


AI_UNSAID = ("Refused: another company's AI launches at once only on my words: --mine \"<my words, quoted>\", "
             "or on its work my ruling set: --work \"<one of `launch.py chart`'s outside rows>\". "
             "Without them, write its row on your launch page, for my press.")


def outside_work(row: dict, work: str) -> str:
    """Why an outside row leaves the work it names, or "": what it left unset, it takes from that work."""
    got = ais.WORK.get(work)
    if not got:
        return f"Refused: no outside AI's work reads \"{work}\". Name one whole: {'; '.join(ais.WORK)}."
    for k in ("ai", "model", "effort"):
        row[k] = row.get(k) or got[k]
        if row[k] != got[k]:
            return (f"Refused: {work} launches {got[k]}, not {row[k]}. "
                    "My words set another: --mine \"<my words, quoted>\".")
    return ""


def off_chart(row: dict, work: str, mine: str, caller: str) -> str:
    """Why a session row names no chart row, nor my words, or ""."""
    # A row naming its work then follows it, and problems() checks what it named.
    if launch.outside(row):
        if work and not mine:
            return outside_work(row, work)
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
offers is a flag here.

  launch.py session [--name "demo skeleton"] [--message "..."] [--number 08]
                    [--work "<its chart row>" | --mine "<my words>"]
                    [--account 1] [--model claude-opus-5-5] [--effort max]
                    [--clone 01] [--from 07] [--where down]
                    [--for me|test|help | --itself] [--agreed "11.44, 11.45"]
                    [--chrome Default|"Profile 1"|"Profile 6"]
  launch.py session --ai codex-1 --mine "<my words>" [--name ...] [--message ...] [--model ...] [--effort ...]
  launch.py session --work "A prototype round" [--name ...] [--message ...]
  launch.py browser --site 3000 [--from 07] [--where down]
  launch.py seat                                the seat a new team lead takes
  launch.py chart                               System's chart: each work, its model, effort and backup;
                                                then each outside AI's work, its account, model and effort
  launch.py page NN [--resume]                  session NN's launch page's launch

`page` runs the launch my press on session NN's launch page started, as a
program of its own. The press marks the rows and hands it the page's lock,
--held. `--resume` picks up a launch whose program died.

--from is a session number or a pane id; left out, the caller's own pane.
--where is right, left, down or up of it, tab or window. Down is the default,
room made first when that pane is too short. A session takes a tab or a
window on my newest words alone.

A session left unset takes what the page would: the first free number from 03,
01 being my advisor's and 02 my behaviour lead's, a team's own ten first for
what its sessions launch, but for a prototype's drawer and its writer, then
the account set on 1100/system, its rule's, else its order's next, and the
model and effort set there.

It prints the new pane's id. A session then waits until it has claimed its
number and received its message, and prints its number. Anything that stops
it is said on stderr, and it exits 1. A message holding a stopping word is
refused: only /9-stop ends a session, and holding off is "Stay idle."

--agreed "<wave>.<item>", several with commas, launches the builder of items I
agreed on a wave of the caller's I sent, my advisor's seat included, with no
press. A session I think with, a team, and an item I never agreed are refused.

--work names the session's row of System's chart, its work whole, as `chart`
prints it. Its model and effort are that row's: a flag left out takes the
row's, and one differing from it is refused. My words win over the chart:
--mine quotes them, and passes only when a message of mine to the caller holds
them. A launch naming neither is refused. A clone, and a successor taking its
seat, keep their own model. A model banned on its account runs its row's
backup, or is refused.

--ai is another company's AI: one account, as codex-1 or gemini-1, or a
company alone, as codex, for its roomiest. It takes a number as Claude does,
on my quoted words alone, and nobody drives it. An outside AI's work, as
`chart` prints it, launches with no words of mine: --work alone sets its
account, model and effort, and a flag differing from them is refused.

--chrome is a Chrome profile's directory: the session starts with that
profile's server, from .claude/chrome-servers.json, and no other Chrome one.
No other session carries them.

--clone is a session's number: the new session starts from that one's
conversation, forked. --site is a port on this machine, or any address; a
browser pane already showing the same site is kept, and its id printed.

My advisor's seat launches a session once my newest message to it asks a
launch, or my yes answers its Ruling asking one. Otherwise only --agreed,
--for me, a session I work with myself, or --for night.
--itself has the session drive itself. Launched by my advisor, that advisor
follows it: it wakes on its finish and any break, and acts on nothing.
--for night marks clear work my advisor launches while my night runs, as
night.py says; its message says push only when my goodnight does.
--for test, help or night marks a pane its caller launched and drives from
launch, a full drive. A caller holding no number launches none. Left out,
nobody drives it. A caller opens four panes --for test at most, closed ones and
those of panes.py open and boot counted. Its launcher alone grants it more, by
panes.py grant.

A new builder waits while more than four runs wait in this Mac's test line,
says so in one line, and goes by itself once four or fewer do. A launch my
newest words ask, --for me, --for test, and a session that runs no test go at once.
So does --pressed, which only a button of mine passes.

Its caller hears every session it launches, from the launch, driven or not:
its finish, its question and its break wake it, nothing armed by hand. One I
work with myself, by its work, its message or a true --for me, wakes it only
at its stop, or on a Wait naming it. My advisor's --for me launch wakes it
on its finish and its break, never on its question to me.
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
    s.add_argument("--chrome", default="")
    s.add_argument("--work", default="")
    s.add_argument("--mine", default="")
    s.add_argument("--agreed", default="")
    s.add_argument("--pressed", action="store_true")
    who = s.add_mutually_exclusive_group()
    who.add_argument("--for", dest="purpose", choices=("me", *successor.LAUNCHED), default="")
    who.add_argument("--itself", action="store_true")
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
        for work, r in ais.WORK.items():
            print(f"{work} · {r['ai']} {r['model']} {r['effort']} · no backup · {r['about']}")
        return

    if args.kind == "seat":
        got = launch.seat()
        if not got:
            fail("No ten is free for a team lead.")
        print(got)
        return

    if why := panes.elsewhere(args.where):
        fail(why)
    anchor = panes.anchor(args.frm)
    if not anchor:
        fail(f"No pane answers to {args.frm or 'this caller'}.")
    row, held = {"kind": args.kind}, ""
    sat = panes.numbers()
    caller = sat.get(panes.me(), "")
    title = registry.entries().get(caller, {}).get("title", "") if caller else ""
    purpose = getattr(args, "purpose", "")
    why = refusal(title, args.kind, purpose, caller, getattr(args, "message", ""), getattr(args, "agreed", ""))
    if why:
        fail(why)
    if purpose in successor.LAUNCHED and not caller:
        fail(f"A pane --for {purpose} is driven by its launcher: launch it from a session holding a number.")
    if args.kind == "session" and (found := ending.refused(args.message)):
        fail(ending.refusal(found))
    # Before a number is held: a wait outlives its hold.
    if args.kind == "session" and not args.pressed and launch.builds({"message": args.message, "work": args.work, "clone": args.clone, "for": purpose}):
        heavy.room(lambda: wanted(caller))
    if args.kind == "browser":
        row["site"] = args.site
        mine = sat.get(anchor, "")
        row["name"] = args.name or (launch.browser_name(mine) if mine else "")
    else:
        # A number picked is held at once, so a launch beside this one picks another.
        asked = {"name": args.name, "message": args.message, "work": args.work}
        n = args.number or next((c for c in launch.free(by=caller, name=args.name, draws=launch.drawer(asked))
                                 if registry.reserve(c)), "")
        if not n:
            fail("No number is free for this launch.")
        if args.number and (why := held_seat(args.number, caller, asked)):
            fail(why)
        held = "" if args.number else n
        row.update(n=f"{int(n):02d}" if str(n).isdigit() else n, name=args.name,
                   message=args.message, account=args.account,
                   model=args.model, effort=args.effort, **{"for": purpose})
        if args.work in ais.WORK and not args.mine:
            args.ai = args.ai or ais.WORK[args.work]["ai"]
        if args.ai:
            row["ai"] = args.ai
            if launch.outside(row) != args.ai.split("-")[0]:
                fail(f"No AI here answers to {args.ai}. Claude's take --account.", held)
            if purpose in successor.LAUNCHED:
                fail("Nobody drives another company's AI: launch it with no --for.", held)
        if args.chrome:
            row["chrome"] = args.chrome
        if args.itself:
            row["drive"] = True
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
    if purpose == "test" and (why := test_panes.take(caller)):
        fail(why, held)
    pane = launch.place(row, {}, {})
    if not pane:
        if purpose == "test":
            test_panes.unopened(caller)
        fail(iterm.unopened(), held)
    print(pane, flush=True)
    launch.start(row, pane, caller)
    if launch.browser(row):
        return
    if not launch.arrive(row, pane, caller):
        fail(row["why"], held)
    print(row["n"], flush=True)
    if purpose in successor.LAUNCHED:
        print(driven(caller, row["n"], purpose))
    elif row.get("drive"):
        if line := followed(caller, row["n"]):
            print(line)
    else:
        successor.say_back(caller, row["n"], str(row.get("message") or ""))


def followed(caller: str, n: str) -> str:
    """CALLER, when my advisor, follows session N, which drives itself: one line, or ""."""
    if not advising.first(caller, registry.entries()):
        return ""
    follow.take(caller, n, "its finish, any break, and what needs me", "its stop")
    return f"{caller} follows {n}, which drives itself: its finish and any break wake you. Your wait arms as your turn ends."


def driven(caller: str, n: str, purpose: str) -> str:
    """CALLER takes session N, launched --for PURPOSE, a full drive: one line."""
    # A refusal exits 1, its pane left running.
    for nn, by in successor.take(caller, [n], launched=purpose):
        fail(f"Not taken {nn}: a thinker drives no session." if by == caller
             else f"Not taken {nn}: session {by} drives it.")
    return f"Taken {n}: a full drive, by its launcher {caller}. `/9-stop {n}` ends it."


if __name__ == "__main__":
    main()
