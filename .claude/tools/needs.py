#!/usr/bin/env python3
"""needs.py — a team lead's plan read by need: its refusals, its ready missions, and my holds.

lib/needs.py works it all out. This reads what it needs from the folder:
a mission stopped is read the Plan page's own way, plan-page.py's state(),
its session's folder gone; checked, from its lead's answer, answers/<id>.md,
whose first line opens "# Holds"; the pause points passed, from the drive's
file. It edits nothing of plan-page.py.

  needs.py check NN [--from MM]  every fault, or that the plan names every need
  needs.py show NN               each mission, its stage, each need, and its state
  needs.py ready NN              the ids ready now, on one line
  needs.py lift NN <id> <on>     id's word behind on deleted, then id placed,
                                 once I lift the hold in chat
  needs.py place NN <id>         id moved to its letter, and renumbered
  needs.py place NN              a plan holding numbers, restaged whole: each
                                 mission not launched moved to its letter
  needs.py again NN <id> <acct>  id, its session gone and unchecked, back on
                                 NN's launch page, to launch again on account
                                 acct, in the seat its session held
  needs.py folds NN [--from MM]  the checks that wait alike, three to a
                                 session, and the sessions that spares; then
                                 each pair of small missions that merges in line
  needs.py chain NN [--from MM]  the longest chain of missions left, in minutes,
                                 each with its need on the one before

A plan holding numbers, lib/needs.py's numbered(), names each mission by
its number, mission 05, with its id beside it where a command takes one:
a move there keeps every id.

--from reads team NN's plan as session MM holds it before NN launches, in
MM's autonomous-drive/NN/, as schedule.py plan does. Each refusal prints
every fault, one line each, then "Nothing was written.", and exits 1.
ready refuses a plan holding a fault, so nothing of it goes out.
"""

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

COMMANDS = ("check", "show", "ready", "lift", "place", "again", "folds", "chain")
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
        return f"{head} · held by your word alone: {e['word']} · lifts on your word in chat"
    for key in ("file", "result"):
        if key in e:
            return f"{head} · {key}: {e[key]}" + (f" · both rewrite {e['both']}" if e.get("both") else "")
    return f"{head} · names no file, result or word"


def show(nn: str, p: dict, stopped: set, checked: set, passed: list) -> None:
    held = needs.numbered(p)
    tags = {m["id"]: plans.tag(m) for m in missions(p)}
    for i, s in enumerate(p.get("stages") or []):
        for m in s.get("missions") or []:
            k = m["id"]
            causes = needs.waits(p, k, stopped, checked, passed)
            word = ("stopped" if k in stopped else "running" if m.get("session") else
                    "queued" if m.get("queued") else "waiting" if causes else "ready")
            # A plan holding numbers names the mission, then the id a command takes.
            print(f"{tags[k]} · {k} · stage {needs.letter(i)} · {word}" if held
                  else f"{k} · stage {chr(ord('A') + i)} · {word}")
            for e in needs.of(m):
                on = e.get("on")
                print(need(e).replace(f"needs {on}", f"needs {tags[on]}, {on}", 1) if held and on in tags else need(e))
            if word == "waiting":
                # A hold's own need line already names it.
                for c in causes:
                    if not c.startswith("held by your word alone"):
                        print(f"{k} waits: {c}.")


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
        print(f"{plans.tag(by[k])} · {k} · {by[k].get('effort')} · {needs.minutes(by[k])} minutes")
        for e in needs.of(by[k]):
            if e.get("on") == was:
                print(need(e).replace(f"needs {was}", f"needs {plans.tag(by[was])}, {was}", 1))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="needs.py")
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
        if verb in ("check", "folds", "chain"):
            sub.add_argument("--from", dest="by", default="")
    args = ap.parse_args(argv)
    nn = f"{int(args.nn):02d}"

    if args.verb in ("check", "folds", "chain") and args.by:
        folder = os.path.join(registry.folder(args.by), "autonomous-drive", nn)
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
            print("Every mission not launched sits at its letter.")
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
    for old, new in names.items():
        if old != new:
            print(f"{old} → {new}")
    if not names or names == {k: k}:
        print(placed(nn, k, bool(names)))
    return 0


def placed(nn: str, k: str, moved: bool) -> str:
    """Where mission K of team lead NN's plan sits now, in one line: moved there, its id kept, or left there."""
    p = plans.plan(nn)
    at, m = next((needs.letter(i), m) for i, s in enumerate(p.get("stages") or [])
                 for m in s.get("missions") or [] if m.get("id") == k)
    if moved:
        return f"{plans.tag(m)} moves to stage {at}, its letter. Its id stays {k}."
    return f"{plans.tag(m)} stays in stage {at}, its letter."


if __name__ == "__main__":
    sys.exit(main())
