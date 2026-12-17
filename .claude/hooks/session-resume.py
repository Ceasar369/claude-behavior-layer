#!/usr/bin/env python3
"""session-resume.py — the hook behind /session-resume NN: any seat resumed in a fresh successor."""

import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import handover  # noqa: E402
import hook  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402

TRIGGER = "/session-resume"
LAUNCH = os.path.join(hook.ROOT, ".claude", "tools", "launch.py")


def saved(nn: str, rec: dict) -> str:
    """Saves seat NN's conversation into handovers/K.md when needed: its K, "" when not, None unfound."""
    live = rec.get("session_id") in registry.claude_records()
    have = handover.copies(nn)
    if have and not live:
        return ""
    k = int(have[-1][:-3]) + 1 if have else 1
    into = os.path.join(registry.folder(nn), handover.HANDOVERS)
    os.makedirs(into, exist_ok=True)
    return f"{k}" if transcripts.copy(nn, os.path.join(into, f"{k}.md")) else None


def main() -> None:
    args = hook.words(TRIGGER)
    if not args:
        sys.exit(0)
    if not re.fullmatch(r"\d{1,2}", args[0]):
        hook.done("Name the seat to resume, as in /session-resume 23. Nothing was launched.")
    nn = f"{int(args[0]):02d}"
    named, odd = handover.settings(list(args[1:]))
    if odd:
        hook.done(f"{' '.join(odd)}: not a setting. Name an account, a model or an effort. Nothing was launched.")
    rec = registry.entries().get(nn) or {}
    title = rec.get("title") or transcripts.find(nn)[1]
    if not title:
        hook.done(f"No conversation of seat {nn} in Claude Code's last 30 days. Nothing was launched.")
    k = saved(nn, rec)
    if k is None:
        hook.done(f"Seat {nn}'s conversation would not copy. Nothing was launched.")
    if len(handover.copies(nn)) > handover.LIMIT and (plan := handover.capped(nn)):
        lead, k = plan
        hook.done(f"Seat {nn}, mission {k} of session {lead}'s plan, already handed over {handover.LIMIT} times, "
                  f"its limit. It closes, and session {lead} splits the work left. Nothing was launched.")
    chosen = handover.carried(nn, named)
    # --for me: a resume goes on with a session I had, so my advisor runs one as any session does.
    cmd = [sys.executable, LAUNCH, "session", "--name", title[3:] if re.match(r"\d{2}-", title) else "",
           "--message", handover.message(nn), "--where", "down", "--for", "me"]
    for setting in ("account", "model", "effort"):
        if chosen.get(setting):
            cmd += [f"--{setting}", chosen[setting]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        hook.done(f"{r.stderr.strip() or 'The launch failed.'} Seat {nn} is unchanged.")
    hook.done(f"Session {nn}'s successor successfully launched" + (f", from handovers/{k}.md" if k else "")
              + f". It takes seat {nn} now, and {nn}'s pane closes.")


if __name__ == "__main__":
    argparse.ArgumentParser(description=(
        "The hook behind /session-resume, its event on stdin. /session-resume 23: resume seat 23, prepared "
        "or not. /session-resume 23 account 1 high: with settings of my own.")).parse_args()
    main()
