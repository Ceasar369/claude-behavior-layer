#!/usr/bin/env python3
"""clock_watch.py — a script launchd runs on the clock: its finding kept for 1100, its button's act, and its timer."""
# tools/unused-watch.py and tools/morning-watch.py each look, and hand over what they found. The rest is the same for both.
# System draws each finding beside the memory guard's: tools/system-page.py reads findings().
# A look costs no token and changes nothing. A session starts only from my press.

import argparse
import contextlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time

import incident
import registry

STATE = os.path.join(registry.ROOT, ".claude", "state", "clock-watch")
TOOLS = os.path.join(registry.ROOT, ".claude", "tools")
NAMES = ("unused", "morning")
# The row of System's chart a pressed session launches on.
WORK = "Code: edits spelled out"
# A fix copy's folder: its timer would outlive it.
COPY = re.compile(r"-fix-\d\d$")


def path(name: str, folder: str = "") -> str:
    """The file holding one watch's finding."""
    return os.path.join(folder or STATE, f"{name}.json")


def findings(folder: str = "") -> list:
    """Each watch's open finding, as System draws the guard's."""
    return [f for name in NAMES for f in (incident.read(path(name, folder)) or {}).get("findings", [])]


def finding(name: str, level: str, title: str, line: str, things: list, lines: list, ask: str) -> dict:
    """One finding: its line, up to five under it, each THING it rests on, and ASK, a pressed session's first message."""
    return {"id": name, "level": level, "title": title, "line": f"{time.strftime('%H:%M')} · {line}",
            "lines": lines[:5], "things": things, "ask": ask,
            "buttons": [{"verb": "wake", "label": "Start a session", "note": "One new session looks into it, then asks you."},
                        {"verb": "dismiss", "label": "Dismiss"}]}


@contextlib.contextmanager
def held(name: str):
    """One watch's record, to change under its lock, then written whole."""
    os.makedirs(STATE, exist_ok=True)
    with incident.lock(STATE):
        d = incident.read(path(name)) or {"findings": [], "dismissed": []}
        yield d
        registry.write_whole(path(name), json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def keep(name: str, found: dict | None) -> bool:
    """Keeps what a look found, or nothing; whether it shows. What I dismissed stays away until something joins it."""
    things = set(found["things"]) if found else set()
    with held(name) as d:
        d["dismissed"] = [t for t in d["dismissed"] if t in things]
        d["findings"] = [found] if things - set(d["dismissed"]) else []
        d["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return bool(d["findings"])


def look(name: str, seek) -> None:
    """One look, kept, and its lines printed. A look that fails is a finding too: silence would read as calm."""
    try:
        found = seek()
    except Exception as e:
        why = f"{type(e).__name__}: {e}"
        found = finding(name, "warn", f"The {name} watch failed", f"The {name} watch failed: {why}", [why], [],
                        f"`.claude/tools/{name}-watch.py look` failed: {why}. Find its cause and tell me the fix before "
                        f"you build it. Done when: the cause is named, its failing run quoted · 10 minutes.")
    shows = keep(name, found)
    print("\n".join([found["line"], *found["lines"]]) if found else "Nothing found.")
    if found and not shows:
        print("Dismissed already: nothing shows.")


def wake(found: dict) -> str:
    """One new session started on a finding, below the lowest seat's pane: its number, or why none started."""
    import panes
    seats = sorted(panes.numbers().values())
    if not seats:
        return "No session started: no pane to open beside."
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "launch.py"), "session", "--name", f"{found['id']} finding",
                        "--work", WORK, "--pressed", "--from", seats[0], "--message", found["ask"]], capture_output=True, text=True)
    said = (r.stderr if r.returncode else r.stdout).strip().splitlines()
    return f"Session {said[-1]} started on it." if not r.returncode and said else \
        f"No session started: {said[-1] if said else 'launch.py said nothing'}"


def act(name: str, verb: str) -> str:
    """A button of one watch's finding, pressed."""
    with held(name) as d:
        found = next(iter(d["findings"]), None)
        if not found or verb not in [b["verb"] for b in found["buttons"]]:
            return "This finding is already closed. Nothing was done."
        if verb == "dismiss":
            d["dismissed"], d["findings"] = found["things"], []
            return "Dismissed. It shows again once something new joins it."
        # Its button goes before the launch, so a second press starts no second session.
        found["buttons"] = [b for b in found["buttons"] if b["verb"] != "wake"]
    said = wake(found)
    with held(name) as d:
        for f in d["findings"]:
            f["lines"] = [said, *f["lines"]][:5]
    return said


def install(name: str, timer: dict) -> str:
    """The watch handed to launchd, on its TIMER. A look the Mac slept through runs as it wakes."""
    if COPY.search(registry.ROOT):
        return "Refused: this is a fix's copy. Land it, then install from the project."
    import project
    label = f"com.behaviour-layer.{name}-watch.{registry.kebab(project.NAME)}"
    plist = os.path.expanduser(f"~/Library/LaunchAgents/{label}.plist")
    log = os.path.join(STATE, f"{name}.log")
    os.makedirs(STATE, exist_ok=True)
    with open(plist, "wb") as f:
        # Background: a look gives way to any work of mine.
        f.write(plistlib.dumps({"Label": label, "ProgramArguments": [
            shutil.which("python3"), os.path.join(TOOLS, f"{name}-watch.py"), "look"],
            "ProcessType": "Background", "WorkingDirectory": registry.ROOT,
            "StandardOutPath": log, "StandardErrorPath": log, **timer}))
    domain = f"gui/{os.getuid()}"
    subprocess.run(["/bin/launchctl", "bootout", f"{domain}/{label}"], capture_output=True)
    for _ in range(10):  # launchd takes a moment to let go of the old one
        r = subprocess.run(["/bin/launchctl", "bootstrap", domain, plist], capture_output=True, text=True)
        if r.returncode == 0:
            break
        time.sleep(0.5)
    return r.stderr.strip() or f"{label} handed to launchd. Its log: {log}"


def main(name: str, seek, timer: dict, does: str, usage: str) -> None:
    """One watch's command line."""
    ap = argparse.ArgumentParser(description=does, epilog=usage, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("look", help="look once, keep the finding for 1100, and print it")
    sub.add_parser("act", help="a button of its finding on 1100").add_argument("what", choices=("wake", "dismiss"))
    sub.add_parser("install", help="hand it to launchd")
    a = ap.parse_args()
    if a.verb == "look":
        look(name, seek)
    else:
        print(act(name, a.what) if a.verb == "act" else install(name, timer))
