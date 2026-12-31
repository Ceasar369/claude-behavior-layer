"""held.py — a line one session sends another, held while my unsent words sit in that one's prompt."""
# Typed at once, it would join my words. tools/panes.py's say starts a process of its own that waits here,
# so the sender goes on, and the line goes by itself.

import contextlib
import fcntl
import os
import subprocess
import sys
import time

import follow
import page
import panes
import prompt_box
import registry
import transcripts

TOOL = os.path.join(registry.ROOT, ".claude", "tools", "panes.py")
# Seconds between looks at the prompt.
LOOK = 3
# Seconds between the two looks that must both find it empty: I may be rewriting my words.
AGAIN = 1

HELD = ("Held: my own words sit unsent in session {nn}'s prompt. The line goes by itself once they are gone. "
        "Never type it again.")


def start(nn: str, line: str, past: bool = False) -> None:
    """Hold LINE for session NN in a process of its own, which outlives this call; PAST meets no door as it goes."""
    sid = (registry.entries().get(nn) or {}).get("session_id", "")
    subprocess.Popen([sys.executable, TOOL, "say", "--to", nn, f"--line={line}", "--held", sid,
                      *(["--past"] if past else [])],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)


@contextlib.contextmanager
def turn(nn: str):
    """One held line at a time into session NN."""
    into = os.path.join(registry.ROOT, ".claude", "state", "held")
    os.makedirs(into, exist_ok=True)
    with open(os.path.join(into, f"{nn}.lock"), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def sent_since(nn: str, since: str) -> bool:
    """Whether a line of mine reached session NN since the stamp SINCE."""
    return any(at >= since for _, at, _ in panes.mine_in(nn, registry.entries()))


def gone(nn: str, sid: str) -> tuple:
    """Wait until my words left session NN's prompt: ("", its pane), or why the line can never go, with ""."""
    since = time.strftime(transcripts.STAMP)
    while True:
        held = registry.entries().get(nn)
        if not follow.same({"session": sid}, held, nn):
            return f"session {nn} ended first", ""
        why, _, pane = page.typable(nn, ("idle", "shell", "busy"))
        if (registry.claude_records().get(held.get("session_id")) or {}).get("status") is None:
            return f"Claude left session {nn} first", ""
        # A pane made too short to draw its prompt may hold my words still: only my sending them frees it.
        if not why and clear(pane, nn, since):
            time.sleep(AGAIN)
            if clear(pane, nn, since):
                return "", pane
        time.sleep(LOOK)


def clear(pane: str, nn: str, since: str) -> bool:
    words = prompt_box.unsent(pane)
    return sent_since(nn, since) if words is None else not words
