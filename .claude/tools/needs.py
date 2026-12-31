#!/usr/bin/env python3
"""needs.py — a team lead's plan read by need: its refusals, its ready missions, and my holds."""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import drive  # noqa: E402
import needs  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402

COMMANDS = ("check", "show", "ready", "write", "parts", "lift", "place", "again", "folds", "chain", "pair")
# The commands --from reads a plan for.
FROM = ("check", "parts", "folds", "chain", "pair")
DONE = "Nothing was written."
HOLDS = "# Holds"


def missions(p: dict) -> list:
    return [m for s in p.get("stages") or [] for m in s.get("missions") or []]


def seen(nn: str, p: dict) -> tuple:
    """The ids stopped, and the ids checked by their lead, in team lead NN's plan P."""
    plan_page = page.tool("plan-page")
    held, live = registry.entries(), registry.claude_records()
    stopped, checked = set(), set()
    for m in missions(p):
        m = {**m, **plans.found(m, held, nn)}
        if plan_page.state(m, held, live, None)[2] == " done":
            stopped.add(m["id"])
        try:
            with open(os.path.join(registry.folder(nn), "answers", f"{m['id']}.md")) as f:
                if f.readline().startswith(HOLDS):
                    checked.add(m["id"])
        except OSError:
            pass
    return stopped, checked


def refused(lines: list) -> int:
    for line in lines:
        print(line)
    print(DONE)
    return 1


def need(e: dict) -> str:
    """One need's line, as show prints it."""
    head = f"  needs {e.get('on')}"
    if "word" in e:
        return f"{head} · held by your word: {e['word']} · lifts once {e.get('on')} stops, checked"
    if "ruling" in e:
        return f"{head} · your ruling: {e['ruling']} · lifts once you make it there"
    for key in ("file", "result"):
        if key in e:
            return f"{head} · {key}: {e[key]}" + (f" · both rewrite {e['both']}" if e.get("both") else "")
    return f"{head} · names no file, result, word or ruling"


def tagged(m: dict) -> str:
    """Mission m as tag() names it, with the id a command takes beside it when the tag lacks it: mission 05, A5."""
    return plans.tag(m) + ("" if plans.tag(m).endswith(m["id"]) else f", {m['id']}")


def show(nn: str, p: dict, stopped: set, checked: set, passed: list) -> None:
    tags = {m["id"]: tagged(m) for m in missions(p)}
    for i, s in enumerate(p.get("stages") or []):
        for m in s.get("missions") or []:
            k = m["id"]
            causes = needs.waits(p, k, stopped, checked, passed)
            word = ("stopped" if k in stopped else "running" if m.get("session") else
                    "queued" if m.get("queued") else "waiting" if causes else "ready")
            print(f"{tags[k].replace(', ', ' · ')} · stage {needs.stage(p, i)} · {word}")
            for e in needs.of(m):
                on = e.get("on")
                print(need(e).replace(f"needs {on}", f"needs {tags[on]}", 1) if on in tags else need(e))
            if word == "waiting":
                for c in causes:
                    print(f"{k} waits: {c}.")


def parts(p: dict, stopped: set, checked: set) -> None:
    """Each part of plan P, one line: its number, name, what it builds, its state, and when a later one is written."""
    if not p.get("parts"):
        print("This plan is not cut in parts.")
        return
    for e in p["parts"]:
        n, state = e.get("part"), needs.part_state(p, e.get("part"), stopped, checked)
        line = f"Part {n} · {e.get('name')}" + (f" · builds {e['builds']}" if e.get("builds") else "") + f" · {state}"
        left = [str(on) for on in e.get("needs") or [] if not needs.built(p, on, stopped, checked)]
        if left and state in ("ruled", "planned"):
            line += f" · written once part{'s' if len(left) > 1 else ''} {listed(left)} {'are' if len(left) > 1 else 'is'} built"
        print(line)


def listed(words: list) -> str:
    return " and ".join(words) if len(words) < 3 else ", ".join(words[:-1]) + f" and {words[-1]}"


def folds(p: dict) -> None:
    """Each fold of plan P, one line: its missions, what each waits on, and what waits on them. Then the sum."""
    by = {m["id"]: m for m in missions(p)}
    found = needs.folds(p)
    for ks in found:
        ons = [plans.tag(by[e["on"]]) for e in needs.of(by[ks[0]]) if e.get("on") in by]
        after = [plans.tag(m) for m in missions(p) if any(e.get("on") == ks[0] for e in needs.of(m))]
        print(f"{listed([plans.tag(by[k]) for k in ks])} fold into one session: "
              f"each waits on {listed(list(dict.fromkeys(ons))) or 'nothing'}, and "
              + (f"{listed(after)} wait{'s' if len(after) == 1 else ''} on each." if after else "nothing waits on them."))
    spared = sum(len(ks) - 1 for ks in found)
    print(f"{len(found)} fold{'' if len(found) == 1 else 's'} spare{'s' if len(found) == 1 else ''} "
          f"{spared} session{'' if spared == 1 else 's'}." if found else "No checks wait alike: nothing folds.")
    for a, k in needs.lines(p):
        print(f"{plans.tag(by[a])} and {plans.tag(by[k])} run in line, both small: they merge into one session.")


def chain(nn: str, p: dict, stopped: set) -> None:
    """Plan P's longest chain among the missions left: its count and minutes, then each mission, its need on the one before under it."""
    by = {m["id"]: m for m in missions(p)}
    total, ids = needs.chain(p, stopped)
    if not ids:
        print(f"Session {nn}'s plan holds no chain: no mission is left, or its needs loop.")
        return
    print(f"Session {nn}'s longest chain: {len(ids)} mission{'' if len(ids) == 1 else 's'}, about {total} minutes.")
    for was, k in zip([None] + ids, ids):
        print(f"{tagged(by[k]).replace(', ', ' · ')} · {by[k].get('effort')} · {needs.minutes(by[k])} minutes")
        for e in needs.of(by[k]):
            if e.get("on") == was:
                print(need(e).replace(f"needs {was}", f"needs {tagged(by[was])}", 1))
    wide(p, by)


def wide(p: dict, by: dict) -> None:
    """Each stage's count of plan P's missions, with each need keeping the next stage's out of one short of nine."""
    stages = needs.widths(p)
    for at, (i, n, held) in enumerate(stages):
        head = f"Stage {needs.stage(p, i)} holds {n} mission{'' if n == 1 else 's'}"
        if any(map(needs.whole, p["stages"][i]["missions"])):
            print(f"{head}: one for each area it builds, and its tester when it has one.")
        elif n >= needs.CAP:
            print(f"{head}.")
        elif not held:
            print(f"{head}, short of nine: " + ("no work is left past it." if at == len(stages) - 1 else
                                                "no need holds the next stage behind it."))
        else:
            print(f"{head}, short of nine:")
            for e, ms in held:
                on = e.get("on")
                print(f"  {listed([plans.tag(m) for m in ms])}"
                      + need(e)[1:].replace(f"needs {on}", f"need{'s' if len(ms) == 1 else ''} {tagged(by[on])}", 1))
        ms = p["stages"][i]["missions"]
        least, most, over, small = needs.uneven(ms) if any(map(needs.tests, ms)) else (0, 0, [], "")
        if most:
            print(f"  It writes {least} to {most} files a mission: " + (
                f"{listed(over)} hold{'s' if len(over) == 1 else ''} over twice the smallest, {small}." if over else
                "none over twice the smallest."))


USAGE = """\
lib/needs.py works it all out. This reads what it needs from the folder: a mission stopped (its
session's folder gone), checked (from its lead's answer, answers/<id>.md, whose first line opens
"# Holds"), and the pause points passed, from the drive's file.

  needs.py check NN [--from MM]  every fault, or that the plan names every need
  needs.py show NN               each mission, its stage, each need, and its state
  needs.py ready NN              the ids ready now, on one line
  needs.py write NN              the ids whose mission its writer writes now:
                                 unwritten, each part their part needs built
  needs.py parts NN [--from MM]  each part, what it builds, and its state: to
                                 rule, ruled, planned, building or built
  needs.py lift NN <id> <on>     id's word behind on deleted, then id placed,
                                 once I lift the hold in chat, or made the
                                 ruling in a session with no objectives file
  needs.py pair NN [<on>...] [--tester] [--from MM]
                                 the pair the plan hands a new mission needing
                                 each on: its stage's letter, then the next
                                 there; --tester, the tester of their stage
  needs.py place NN <id>         id moved to its stage, its id kept
  needs.py place NN              the plan restaged whole: each mission not
                                 launched moved to its stage
  needs.py again NN <id> <acct>  id, its session gone and unchecked, back on
                                 NN's launch page, to launch again on account
                                 acct, in the seat its session held
  needs.py folds NN [--from MM]  the checks that wait alike, three to a
                                 session, and the sessions that spares; then
                                 each pair of small missions that merges in line
  needs.py chain NN [--from MM]  the longest chain of missions left, in minutes,
                                 each with its need on the one before; then
                                 each stage's count of missions, and what
                                 holds one short of nine, and, for a stage
                                 holding a tester, how even its files are

A tester, a mission on lib/needs.py's TESTER protocol, is ready once each mission it needs has every
objective marked: they stay open until it is green. A need holding a ruling lifts once the objective it
names is marked, its session still running. Any other waits for each to stop, checked.

A mission is named as lib/plans.py's tag() names it, mission AC. A plan written before pairs carries
its id beside it where a command takes one: mission 05, A5. A move keeps every id.

--from reads team NN's plan as session MM holds it before NN launches, in MM's drive folder, under
NN/, as schedule.py plan does. Each refusal prints every fault, one line each, then "Nothing was
written.", and exits 1. ready refuses a plan holding a fault, so nothing of it goes out.
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="needs.py", description="A team lead's plan read by need.",
                                 epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    verbs = ap.add_subparsers(dest="verb", required=True)
    for verb in COMMANDS:
        sub = verbs.add_parser(verb)
        sub.add_argument("nn")
        if verb in ("lift", "again"):
            sub.add_argument("id")
        if verb == "place":
            sub.add_argument("id", nargs="?", default="")
        if verb == "lift":
            sub.add_argument("on")
        if verb == "again":
            sub.add_argument("account")
        if verb == "pair":
            sub.add_argument("ons", nargs="*")
            sub.add_argument("--tester", action="store_true")
        if verb in FROM:
            sub.add_argument("--from", dest="by", default="")
    args = ap.parse_args(argv)
    nn = f"{int(args.nn):02d}"

    if args.verb in FROM and args.by:
        folder = os.path.join(drive.home(args.by), nn)
        try:
            with open(os.path.join(folder, plans.PLAN)) as f:
                p = json.load(f)
        except (OSError, ValueError):
            return refused([f"No plan stands in {os.path.relpath(folder, registry.ROOT)}/."])
        stopped, checked = set(), set()
    else:
        p = plans.plan(nn)
        stopped, checked = seen(nn, p)

    if args.verb in ("check", "ready"):
        wrong = needs.faults(p, nn, stopped)
        if wrong:
            return refused(wrong)
        if args.verb == "check":
            print(f"Session {nn}'s plan names every need.")
        else:
            print(" ".join(needs.ready(p, stopped, checked, drive.read(nn).get("passed", []))) or "None ready.")
        return 0
    if args.verb == "show":
        show(nn, p, stopped, checked, drive.read(nn).get("passed", []))
        return 0
    if args.verb == "write":
        print(" ".join(needs.to_write(p, stopped, checked)) or "None to write now.")
        return 0
    if args.verb == "parts":
        parts(p, stopped, checked)
        return 0
    if args.verb == "pair":
        if needs.written_before_pairs(p):
            print(f"Session {nn}'s plan was written before pairs: it keeps its ids until it ends.")
            return 0
        held = {m.get("id") for m in missions(p)}
        gone = [f"The plan holds no {on}." for on in args.ons if on not in held]
        got = "" if gone else needs.pair(p, args.ons, args.tester)
        if not got:
            return refused(gone or ["No letter names a stage past 26, so no name is left for it."])
        print(got)
        return 0
    if args.verb == "folds":
        folds(p)
        return 0
    if args.verb == "chain":
        chain(nn, p, stopped)
        return 0

    k = args.id
    if args.verb == "place" and not k:
        try:
            moved = needs.restage(nn, stopped)
        except ValueError as e:
            return refused([str(e)])
        for k in moved:
            print(placed(nn, k, True))
        if not moved:
            print("Every mission not launched sits at its stage.")
        return 0
    if args.verb == "again":
        if args.account not in accounts.KNOWN:
            return refused([f"Account {args.account} is not on this Mac's list. "
                            f"Pick one of {', '.join(accounts.KNOWN)}."])
        try:
            n = needs.again(nn, k, args.account, stopped, checked)
        except ValueError as e:
            return refused([str(e)])
        print(f"{k} launches again on account {args.account}, in seat {n}, once queued.")
        print(page.tool("schedule").plan(nn))
        return 0
    try:
        if args.verb == "lift":
            names = needs.lift(nn, k, args.on, stopped)
            print(f"{k}'s hold behind {args.on} lifted.")
        else:
            names = needs.place(nn, k, stopped)
    except ValueError as e:
        return refused([str(e)])
    print(placed(nn, k, bool(names)))
    return 0


def placed(nn: str, k: str, moved: bool) -> str:
    """Where mission K of team lead NN's plan sits now, in one line: moved there, its id kept, or left there."""
    p = plans.plan(nn)
    at, m = next((needs.stage(p, i), m) for i, s in enumerate(p.get("stages") or [])
                 for m in s.get("missions") or [] if m.get("id") == k)
    if moved:
        return f"{plans.tag(m)} moves to stage {at}. Its id stays {k}."
    return f"{plans.tag(m)} stays in stage {at}."


if __name__ == "__main__":
    sys.exit(main())
