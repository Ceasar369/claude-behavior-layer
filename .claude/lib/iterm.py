#!/usr/bin/env python3
"""iterm.py — iTerm's real layout, and panes opened on any side."""
# AppleScript is lib/panes.py's and still types into every pane; this is for what AppleScript cannot do.
# A pane opened with a url is a browser pane. Each verb goes through iTerm's Python API.
# The API needs the iterm2 package, which the system python does not carry,
# so a venv under .claude/state/iterm/ holds it, made on first use.

import json
import os
import subprocess
import sys

import panes

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VENV = os.path.join(ROOT, ".claude", "state", "iterm", "venv")
PYTHON = os.path.join(VENV, "bin", "python")
TOOL = os.path.join(ROOT, ".claude", "tools", "iterm.py")

SIDES = ("right", "left", "down", "up")


def ready() -> bool:
    """Make the venv, once. False means it could not be made."""
    if os.path.isfile(PYTHON):
        return True
    try:
        subprocess.run([sys.executable, "-m", "venv", VENV], check=True,
                       capture_output=True, timeout=120)
        subprocess.run([PYTHON, "-m", "pip", "install", "-q", "iterm2"], check=True,
                       capture_output=True, timeout=300)
    except Exception:
        return False
    return os.path.isfile(PYTHON)


# Why the last call came back empty, in the tool's own words. Empty after
# a call that answered.
FAILED = [""]


def call(*args: str) -> str:
    """One run of the tool. Empty means nothing came back, and why() says why."""
    if not ready():
        FAILED[0] = "its Python venv could not be made"
        return ""
    try:
        # Its cookie request can bring iTerm up: panes.clean says why. It
        # takes a place among panes.ASKERS.
        r = panes.ask([PYTHON, TOOL, *args], 30)
    except Exception as e:
        FAILED[0] = str(e) or type(e).__name__
        return ""
    out, lines = r.stdout.strip(), r.stderr.strip().splitlines()
    FAILED[0] = ("" if r.returncode == 0 and out else lines[-1] if lines
                 else f"it exited {r.returncode}" if r.returncode else "it answered nothing")
    return out if r.returncode == 0 else ""


def why() -> str:
    """Why the last call came back empty, or empty when it answered."""
    return FAILED[0]


NO_ROOM = ("No room is left below the launcher's pane. Nothing opened. "
           "Close a finished test session, then try again.")


def unopened() -> str:
    """Why the last pane asked did not open, in one line."""
    if "CANNOT_SPLIT" in why():
        return NO_ROOM
    return "The pane did not open." + (f" iTerm said: {why()}." if why() else "")


def tree() -> list:
    """Every window, each tab's split tree. Empty when iTerm did not answer."""
    try:
        return json.loads(call("tree") or "[]")
    except ValueError:
        return []


def opened(out: str) -> tuple:
    """The new pane's id and its window's id, or two empty strings."""
    parts = out.split()
    return (parts[0], parts[1] if len(parts) > 1 else "") if parts else ("", "")


def split(pane: str, side: str, url: str = "") -> tuple:
    if side not in SIDES:
        return "", ""
    return opened(call("split", "--pane", pane, "--side", side, "--url", url))


def apply_layout(spec: dict) -> bool:
    """Apply an arrangement of existing panes, closing no session; False on an iTerm2 older than API 1.14."""
    return bool(call("layout", "--spec", json.dumps(spec)))


def tab(window: str, url: str = "") -> tuple:
    return opened(call("tab", "--window", window, "--url", url))


def window(url: str = "") -> tuple:
    return opened(call("window", "--url", url))


def close(pane: str) -> bool:
    """Close one pane. A browser pane has no shell to type exit into."""
    return bool(call("close", "--pane", pane))


def name(pane: str, name: str, wait: bool = False, hold: bool = False, free: bool = False) -> bool:
    """Name one pane; a browser pane keeps it until its page sets a new title."""
    # `wait` is for a pane just opened: its page's first title lands first.
    # `hold` keeps the name whatever its program titles itself, until `free`.
    said = [f for f, on in (("--wait", wait), ("--hold", hold), ("--free", free)) if on]
    return bool(call("name", "--pane", pane, "--as", name, *said))


def find(url: str) -> str:
    """The browser pane already showing an address, or empty."""
    return call("find", "--url", url)


def browsers() -> list:
    """Every browser pane open now: its id, the name it was given, the address it opened on."""
    try:
        return json.loads(call("browsers") or "[]")
    except ValueError:
        return []


def screen(pane: str) -> list:
    """A pane's screen, top to bottom: each line as [text, colour "r,g,b" or "", faint] runs; empty when iTerm is silent."""
    try:
        return json.loads(call("screen", "--pane", pane) or "[]")
    except ValueError:
        return []


def window_of(pane: str) -> str:
    """The id of the window holding a pane, or empty."""
    def holds(n):
        return any(holds(c) for c in n["children"]) if "split" in n else n["pane"] == pane
    return next((w["window"] for w in tree() for t in w["tabs"] if holds(t["root"])), "")
