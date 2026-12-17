#!/usr/bin/env python3
"""prototype-remove.py — the hook behind /prototype-remove: a prototype subject goes whole."""

# Every session's hold goes too, so none waits on 1100 for a prototype that is gone.

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402
from prototypes import APP, ROUTES, SUBJECT, TAKEN  # noqa: E402

TRIGGER = "/prototype-remove"


def many(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def main() -> None:
    args = hook.words(TRIGGER)
    number = registry.number_of(args.event.get("session_id") or "")
    mine = prototypes.subject_of(number) if number else ""

    words = list(args)
    named_winner = bool(words) and words[-1] == "winner"
    if named_winner:
        words.pop()
    subject = " ".join(words) if words else mine
    if not subject:
        hook.done("This session has no prototype. Nothing was removed.")

    home, routes = os.path.join(APP, subject), os.path.join(ROUTES, subject)
    if not SUBJECT.fullmatch(subject) or subject in TAKEN \
            or not (os.path.isdir(home) or os.path.isdir(routes)):
        hook.done(f"{subject} names no subject. Nothing was removed.")

    pick = prototypes.winner(subject)
    if pick and not named_winner and not prototypes.ends(subject, number):
        hook.done(f"{subject} keeps its winner, {pick}, until the session "
                  "building it removes it. Nothing was removed.\n"
                  f"To remove it anyway, type /prototype-remove {subject} winner")

    generations = len(glob.glob(os.path.join(home, "g*.json")))
    variations = len(glob.glob(os.path.join(routes, "**", "*.tsx"), recursive=True))
    prototypes.remove(subject)
    said = (f"Prototype {subject} successfully removed: "
            f"{many(generations, 'generation')} and {many(variations, 'variation')}.")
    if subject == mine:
        said += " It no longer waits on 1100."
    hook.done(said)


if __name__ == "__main__":
    argparse.ArgumentParser(description=(
        "The hook behind /prototype-remove, its event on stdin. Bare: this session's own prototype. "
        "/prototype-remove profile-header: the subject with that exact name. "
        "/prototype-remove profile-header winner: the same, its locked winner too.")).parse_args()
    main()
