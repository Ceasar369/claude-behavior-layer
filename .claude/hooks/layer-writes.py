#!/usr/bin/env python3
"""layer-writes.py — a turn that wrote a live layer file past the guard is held once.

A UserPromptSubmit and Stop hook, with no skill behind it. live-layer.py
refuses an Edit or a Write of my layer. A shell command or a script names
no path it can read, so it can still write one live. At each prompt this
notes when the turn started, in the session's own folder. At the turn's
end it lists each layer file changed since then whose content no landing
and no copy's base holds. Such a file was written live, past the guard:
its fix belongs in the session's copy, landed through tools/fix.py.

A file a landing wrote, or an undo put back, matches a digest in a
landing's record or a copy's base, and passes. A session with no number,
or no start noted, passes. A turn held once ends the second time, so it
never loops. Its time per turn is the stat of every layer file.
"""

import glob
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import fix  # noqa: E402
import hook  # noqa: E402
import registry  # noqa: E402

# The turn's start, as seconds since the epoch, in the session's own folder.
START = "turn-start"


def digest(path: str) -> str:
    """As tools/fix.py's digest(): its SHA-256, or a link's target's name."""
    if os.path.islink(path):
        return "link:" + os.readlink(path)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def known(root: str) -> dict:
    """Each layer file's digests that a landing wrote or a copy holds as live."""
    out = {}
    records = glob.glob(os.path.join(root, ".claude", "state", "fix", "*", "landing.json"))
    for path in records:
        try:
            with open(path) as f:
                landed = json.load(f).get("landed") or {}
        except (OSError, ValueError, AttributeError):
            continue
        for rel, d in landed.items():
            out.setdefault(rel, set()).add(d)
    for path in glob.glob(os.path.join(fix.home(root, "*"), fix.BASE)):
        try:
            with open(path) as f:
                files = json.load(f).get("files") or {}
        except (OSError, ValueError, AttributeError):
            continue
        for rel, d in files.items():
            out.setdefault(rel, set()).add(d)
    return out


def written(root: str, since: float) -> list:
    """Each layer file changed after SINCE whose content nothing landed."""
    fresh = []
    for rel in fix.files(root):
        try:
            if os.lstat(os.path.join(root, rel)).st_mtime > since:
                fresh.append(rel)
        except OSError:
            continue
    if not fresh:
        return []
    held = known(root)
    return [rel for rel in fresh if digest(os.path.join(root, rel)) not in held.get(rel, ())]


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or os.path.exists(os.path.join(hook.ROOT, fix.BASE)):
        return
    nn = registry.number_of(event.get("session_id") or "")
    if not nn:
        return
    mark = os.path.join(registry.folder(nn), START)
    if event.get("hook_event_name") == "UserPromptSubmit":
        os.makedirs(os.path.dirname(mark), exist_ok=True)
        with open(mark, "w") as f:
            f.write(f"{time.time()}\n")
        return
    if event.get("hook_event_name") != "Stop" or event.get("stop_hook_active"):
        return
    try:
        with open(mark) as f:
            since = float(f.read().strip())
    except (OSError, ValueError):
        return
    files = written(hook.ROOT, since)
    if files:
        print(json.dumps({"decision": "block", "reason": (
            f"This turn, {len(files)} live layer file{'' if len(files) == 1 else 's'} changed, landed by no fix: "
            f"{', '.join(files)}. A shell write passes the guard. Put each back, build it in your copy "
            f"through python3 .claude/tools/fix.py copy {nn}, then check and land it. Say it in your turn. "
            "Another session's write, or a layer update, is said as that, and the turn ends.")}))


if __name__ == "__main__":
    main()
