#!/usr/bin/env python3
"""live-layer.py — refuses an edit of a live layer file, or of a file another working session wrote."""

# A saved edit of my layer reaches every running session at its next call, half-built or not,
# so a fix is built in the session's own copy and lands whole, through tools/fix.py.
# No session is troubled by work it did not do. A file a neighbour wrote by shell passes unseen:
# reading those means parsing every transcript whole, seconds per edit.

import glob
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import fix  # noqa: E402
import hook  # noqa: E402
import registry  # noqa: E402

TOOLS = ("Edit", "Write", "NotebookEdit")
# Each transcript's reading: how far, and the project files it wrote, one file per transcript.
CACHE = os.path.join(hook.ROOT, ".claude", "state", "live-layer")
SHARED = os.path.join(".claude", "state") + os.sep
NEIGHBOUR = ("Refused: {rel} is session {nn}'s work, and session {nn} works now. Session {nn} fixes "
             "its own file: say so in one line, and go on. This lifts when session {nn} sits idle or stops, when "
             "git holds the file as saved, or when my latest message names the file, or says yes to your Ruling "
             "naming it.")


def wrote(transcript: str) -> set:
    """The project files one transcript wrote by Write, Edit or NotebookEdit, read from where it stopped."""
    import transcripts
    kept = os.path.join(CACHE, os.path.basename(transcript) + ".json")
    try:
        with open(kept) as f:
            at, files = json.load(f)
    except (OSError, ValueError):
        at, files = 0, []
    try:
        size = os.path.getsize(transcript)
    except OSError:
        return set()
    if size < at:
        at, files = 0, []
    if size == at:
        return set(files)
    with open(transcript, "rb") as f:
        f.seek(at)
        chunk = f.read(size - at)
    whole = chunk[:chunk.rfind(b"\n") + 1]
    found = set(files)
    for line in whole.split(b"\n"):
        if b'"tool_use"' not in line or not any(t.encode() in line for t in TOOLS):
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for b in (d.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and (target := transcripts.written(b)):
                rel = transcripts.project_path(target)
                if not rel.startswith(os.pardir):
                    found.add(rel)
    os.makedirs(CACHE, exist_ok=True)
    tmp = f"{kept}.{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump([at + len(whole), sorted(found)], f)
    os.replace(tmp, kept)
    return found


def seat_wrote(nn: str, held: dict) -> set:
    """What seat NN's sessions wrote: its transcript, its subagents' and its earlier ones."""
    import transcripts
    path = (held.get(nn) or {}).get("transcript") or ""
    if not os.path.isfile(path):
        return set()
    found = set()
    for said in [path, *transcripts.handed(nn)]:
        for one in [said, *glob.glob(f"{said[:-len('.jsonl')]}/subagents/*.jsonl")]:
            found |= wrote(one)
    return found


def neighbour(rel: str, me: str, held: dict) -> str:
    """The working session, never this one, that wrote REL where this one did not, or ""."""
    if rel.startswith(SHARED) or (me and rel in seat_wrote(me, held)):
        return ""
    live = registry.claude_records()
    other = next((nn for nn in sorted(held) if nn != me and registry.pid_of(held[nn], live)
                  and rel in seat_wrote(nn, held) and not idle(held[nn], live) and not seamed(rel, me, nn, held)), "")
    return "" if other and shipped(rel) else other


def seamed(rel: str, me: str, nn: str, held: dict) -> bool:
    """Whether one plan's seam on REL names sessions ME and NN, each by its mission, or by its number outside the plan."""
    import plans
    owned = plans.owners(held)

    def both(lead: str, seam: dict) -> bool:
        ours = {n: owned[n][1] for n in (me, nn) if owned.get(n, ("",))[0] == lead}
        return all(ours[n] in (seam.get("missions") or []) if n in ours else n in (seam.get("sessions") or [])
                   for n in (me, nn))
    return any(s.get("file") == rel and both(lead, s)
               for lead in {owned[n][0] for n in (me, nn) if n in owned}
               for s in plans.plan(lead).get("seams") or [] if isinstance(s, dict))


def idle(mine: dict, live: dict) -> bool:
    """Whether a running session's turn is over, with no work or test of its own still running."""
    import wake
    rec = live.get(mine.get("session_id") or "")
    try:
        return wake.over(rec, mine) and not wake.waiting(rec, mine)
    except Exception:  # unread, it counts as working: its file stays its own
        return False


def shipped(rel: str) -> bool:
    """Whether REL stands as git last saved it. Git failing, or ignoring it, says no."""
    try:
        said = subprocess.run(["git", "status", "--porcelain", "--ignored", "--", rel], cwd=hook.ROOT,
                              capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return said.returncode == 0 and not said.stdout.strip()


def clashing(rel: str) -> bool:
    """Whether an open merge clashes on REL: every session meets it broken already, and only an edit mends it."""
    try:
        said = subprocess.run(["git", "ls-files", "--unmerged", "--", rel], cwd=hook.ROOT, capture_output=True, text=True,
                              timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return said.returncode == 0 and bool(said.stdout.strip())


def named(transcript: str, rel: str) -> bool:
    """Whether my latest message names REL, or its file's name, or says yes to a Ruling naming it."""
    import yes
    said = (yes.latest(transcript) or ("", ""))[1]
    return bool(said) and (rel in said or os.path.basename(rel) in said)


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("tool_name") not in TOOLS:
        return
    call = event.get("tool_input") or {}
    path = call.get("file_path") or call.get("notebook_path") or ""
    if not isinstance(path, str) or not path or os.path.exists(os.path.join(hook.ROOT, fix.BASE)):
        return
    full = os.path.realpath(os.path.join(str(event.get("cwd") or hook.ROOT), path))
    root = os.path.realpath(hook.ROOT)
    # A fix copy's file is the project file it lands on: a neighbour's stays theirs there too.
    copy = re.match(re.escape(root) + r"-fix-\d+" + re.escape(os.sep) + r"(.+)", full)
    rel = copy.group(1) if copy else os.path.relpath(full, root)
    if rel.startswith(os.pardir):
        return
    held = registry.entries()
    nn = registry.number_of(event.get("session_id") or "", held) or "NN"
    hook.answering = "PreToolUse"
    if fix.layer(rel) and not copy and not clashing(rel):
        hook.done(f"Refused: {rel} is a live layer file. Every running session would meet this edit at "
                  f"its next call. Edit it in your copy: {os.path.join(fix.home(hook.ROOT, nn), rel)}. "
                  f"No copy yet: python3 .claude/tools/fix.py copy {nn}. Then fix.py check {nn}. "
                  f"Nothing refuses it → fix.py land {nn}. One changing what I see, or my standards, "
                  f"waits for my ruling first.")
    other = neighbour(rel, "" if nn == "NN" else nn, held)
    if other and not named(str(event.get("transcript_path") or ""), rel):
        hook.done(NEIGHBOUR.format(rel=rel, nn=other))


if __name__ == "__main__":
    main()
