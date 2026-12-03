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
  needs.py again NN <id> <acct>  id, its session gone and unchecked, back on
                                 NN's launch page, to launch again on account
                                 acct, in the seat its session held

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

COMMANDS = ("check", "show", "ready", "lift", "place", "again")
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
            return f"{head} · {key}: {e[key]}"
    return f"{head} · names no file, result or word"


def show(nn: str, p: dict, stopped: set, checked: set, passed: list) -> None:
    for i, s in enumerate(p.get("stages") or []):
        for m in s.get("missions") or []:
            k = m["id"]
            causes = needs.waits(p, k, stopped, checked, passed)
            word = ("stopped" if k in stopped else "running" if m.get("session") else
                    "queued" if m.get("queued") else "waiting" if causes else "ready")
            print(f"{k} · stage {chr(ord('A') + i)} · {word}")
            for e in needs.of(m):
                print(need(e))
            if word == "waiting":
                # A hold's own need line already names it.
                for c in causes:
                    if not c.startswith("held by your word alone"):
                        print(f"{k} waits: {c}.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="needs.py")
    verbs = ap.add_subparsers(dest="verb", required=True)
    for verb in COMMANDS:
        sub = verbs.add_parser(verb)
        sub.add_argument("nn")
        if verb in ("lift", "place", "again"):
            sub.add_argument("id")
        if verb == "lift":
            sub.add_argument("on")
        if verb == "again":
            sub.add_argument("account")
        if verb == "check":
            sub.add_argument("--from", dest="by", default="")
    args = ap.parse_args(argv)
    nn = f"{int(args.nn):02d}"

    if args.verb == "check" and args.by:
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

    k = args.id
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
        print(f"{old} → {new}")
    if not names:
        at = next(chr(ord("A") + i) for i, s in enumerate(plans.plan(nn).get("stages") or [])
                  if any(m.get("id") == k for m in s.get("missions") or []))
        print(f"{k} stays in stage {at}, its letter.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
