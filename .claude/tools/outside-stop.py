#!/usr/bin/env python3
"""outside-stop.py — my checks on a turn's words, and on the prototype round it shows, run as Codex, Gemini or Grok ends one."""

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
    """What both checks hold against TEXT, or "": each one's own words for it."""
    plain, shape = hook("plain"), hook("turn-shape")
    paths, bare, words = plain.faults(text)
    found = shape.faults(text)
    out = [what for _, _, what in found]
    redo = shape.MOVE_IT if any(kind == "body" for kind, _, _ in found) else shape.REDO
    out += [f"Your turn shows me {', '.join(sorted(set(paths)))}. Say each in plain words."] if paths else []
    out += [f"Your turn names {'; '.join(dict.fromkeys(bare))} with no title. Give each its title."] if bare else []
    out += [f"Your turn says {', '.join(words)} undefined. Define each in plain words."] if words else []
    return "\n".join([*out, shape.WHY, redo, shape.UNSEEN]) if out else ""


def rounds(seat: str | None, again: bool) -> str:
    """Why this seat's turn may not end on the prototype round it shows me, or "": hooks/prototype-hold.py's own words."""
    if not seat:
        return ""
    sys.path.insert(0, os.path.join(os.path.dirname(HOOKS), "lib"))
    import prototype_shown
    return prototype_shown.holds(seat, again)


def main() -> None:
    argparse.ArgumentParser(
        description="My checks on a turn's words, and on the prototype round it shows, run as Codex, Gemini or Grok ends one.",
        epilog="  outside-stop.py codex|gemini|grok     its own Stop event on stdin, its own answer on stdout\n\n"
               ".codex/hooks.json, .agents/hooks.json and .grok/hooks/turn-words.json call it.\n"
               "hooks/plain.py and hooks/turn-shape.py judge the words, unchanged: what they find goes back to\n"
               "the AI, once, in the form it reads. Codex and Grok hand their last reply over; Gemini hands only\n"
               "its conversation's file, so the reply is read from it. A prototype round its check never read, or\n"
               "refused, holds the turn first, by lib/prototype_shown.py. Any failure lets the turn end.",
        formatter_class=argparse.RawDescriptionHelpFormatter).parse_known_args()
    company = sys.argv[1]
    event = json.load(sys.stdin)
    text = event.get("last_assistant_message") or "" if company != "gemini" else last_reply(event["transcriptPath"])
    # Kept for who leads it, lib/finish.py's read(): its conversation sits in its own company's folder.
    if seat := os.environ.get("LAYER_SESSION"):
        with open(os.path.join(os.environ["LAYER_ROOT"], ".claude", "state", "sessions", seat, "last-words.md"), "w") as f:
            f.write(text.strip() + "\n")
    again = bool(event.get("stop_hook_active") or event.get("continuationActive"))
    why = rounds(seat, again) or ("" if again else told(text))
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
