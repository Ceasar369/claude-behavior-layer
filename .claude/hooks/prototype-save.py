#!/usr/bin/env python3
"""prototype-save.py — the hook behind /prototype-save: this session lets go of its prototype, for later."""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import prototype_shown  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402

TRIGGER = "/prototype-save"


def main() -> None:
    args = hook.words(TRIGGER)
    number = registry.number_of(args.event.get("session_id") or "")
    subject = prototypes.subject_of(number) if number else ""
    if not subject:
        hook.done("This session holds no prototype. Nothing was saved.")
    if pick := prototypes.winner(subject):
        hook.done(f"{subject} is locked in, as {pick}. It already shows on my Prototypes page, under Picked. "
                  "Nothing was saved.")
    if why := prototype_shown.before_shown(number, subject):
        # The library shows what is saved, so this turn goes on, to check it first.
        if hook.answering == "UserPromptSubmit":
            hook.answering = hook.ASIDE
        hook.done(f"Not saved yet. {why}. Then run `python3 .claude/tools/prototype.py save {number}`. Its skill's own "
                  "words ask nothing more.")
    prototypes.stamp(number, subject)
    prototypes.release(number)
    hook.done(f"Prototype {subject} successfully saved. My Prototypes page lists it under Not picked, as session "
              f"{number}'s.")


if __name__ == "__main__":
    argparse.ArgumentParser(description=(
        "The hook behind /prototype-save, its event on stdin. /prototype-save: this session lets go of its "
        "prototype, for later.")).parse_args()
    main()
