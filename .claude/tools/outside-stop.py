#!/usr/bin/env python3
"""outside-stop.py — my checks on a turn's words, run as Codex, Gemini or Grok ends one."""

import argparse
import importlib.util
import json
import os
import sys

HOOKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks")
# What says back "go on, for this reason": each company's own word.
AGAIN = {"codex": "block", "gemini": "continue", "grok": "block"}


def hook(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(HOOKS, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def last_reply(path: str) -> str:
    """Gemini's last words to me, from its conversation's file: one JSON object a line."""
    said = ""
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                step = json.loads(line)
            except ValueError:
                continue
            if step.get("source") == "MODEL" and step.get("type") == "PLANNER_RESPONSE" and step.get("content"):
                said = step["content"]
    return said


def told(text: str) -> str:
    """What holds TEXT, or "": the faults of hooks/turn-shape.py that hold a turn, each in its own words."""
    # A wording slip holds nothing there: no next message of its own carries a lesson to these AIs.
    shape = hook("turn-shape")
    held = shape.holds(shape.faults(text))
    more = [shape.MOVE_IT] if any(kind == "body" for kind, _, _ in held) else []
    return "\n".join([*(what for _, _, what in held), *more, shape.UNSEEN]) if held else ""


def main() -> None:
    argparse.ArgumentParser(
        description="My checks on a turn's words, run as Codex, Gemini or Grok ends one.",
        epilog="  outside-stop.py codex|gemini|grok     its own Stop event on stdin, its own answer on stdout\n\n"
               ".codex/hooks.json, .agents/hooks.json and .grok/hooks/turn-words.json call it.\n"
               "hooks/turn-shape.py judges the words: the faults that hold a turn go back to\n"
               "the AI, once, in the form it reads; a wording slip holds nothing. Codex and Grok hand their last reply over; Gemini hands only\n"
               "its conversation's file, so the reply is read from it. Any failure lets the turn end.",
        formatter_class=argparse.RawDescriptionHelpFormatter).parse_known_args()
    company = sys.argv[1]
    event = json.load(sys.stdin)
    text = event.get("last_assistant_message") or "" if company != "gemini" else last_reply(event["transcriptPath"])
    # Kept for who leads it, lib/finish.py's read(): its conversation sits in its own company's folder.
    if seat := os.environ.get("LAYER_SESSION"):
        with open(os.path.join(os.environ["LAYER_ROOT"], ".claude", "state", "sessions", seat, "last-words.md"), "w") as f:
            f.write(text.strip() + "\n")
    again = bool(event.get("stop_hook_active") or event.get("continuationActive"))
    why = "" if again else told(text)
    if why:
        print(json.dumps({"decision": AGAIN[company], "reason": why}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # The turn ends all the same. Its seat's folder says why nothing checked it.
        if seat := os.environ.get("LAYER_SESSION"):
            with open(os.path.join(os.environ["LAYER_ROOT"], ".claude", "state", "sessions", seat, "check-fault.txt"), "w") as f:
                f.write(f"{sys.argv[1:]}: {type(e).__name__}: {e}\n")
