#!/usr/bin/env python3
"""outside-hold.py — a wave ends the turn that writes it, for Codex, Gemini and Grok too."""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))

WHY = ("Refused: your wave is on my page, written this turn. A wave ends the turn that writes it. End your turn now, its "
       "items in chat, and wait for my answer. Only clarify-page.py still runs. My next message starts a new turn.")


def held(seat: str, event: dict) -> bool:
    import ais
    import registry
    home = registry.folder(seat)
    if not os.path.isdir(os.path.join(home, registry.WAVES)) or "clarify-page.py" in json.dumps(event):
        return False
    import waves
    wave, head, _ = waves.open_wave(seat)
    if not wave or head.get("sent"):
        return False
    run = registry.loaded(os.path.join(ais.RUNS, f"{registry.loaded(os.path.join(home, registry.RECORD))['pid']}.json"))
    written = registry.born(os.path.join(home, registry.WAVES, f"wave-{wave}.md"))
    return run["status"] == "busy" and written * 1000 >= run["statusUpdatedAt"]


def main() -> None:
    argparse.ArgumentParser(
        description="A wave ends the turn that writes it, for Codex, Gemini and Grok too: what hooks/wave-written.py is for Claude.",
        epilog="  outside-hold.py codex|gemini|grok     its event before a tool runs, on stdin; a refusal, or nothing, on stdout\n\n"
               ".codex/hooks.json, .agents/hooks.json and .grok/hooks/turn-words.json call it. A seat holding an\n"
               "unsent wave written since its turn began is refused every tool but clarify-page.py, which fixes\n"
               "or closes it. A turn's start is read from the status watch() publishes, lib/ais.py's RUNS.\n"
               "Any failure lets the call run: a guard never blocks an AI by a fault.",
        formatter_class=argparse.RawDescriptionHelpFormatter).parse_known_args()
    company, seat = sys.argv[1], os.environ.get("LAYER_SESSION", "")
    try:
        stands = bool(seat) and held(seat, json.load(sys.stdin))
    except Exception:
        stands = False
    if company == "gemini":
        print(json.dumps({"decision": "deny", "reason": WHY} if stands else {"decision": "allow"}))
    elif stands:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": WHY}}))


if __name__ == "__main__":
    main()
