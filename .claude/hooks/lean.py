#!/usr/bin/env python3
"""lean.py — refuses an edit leaving read-first words past their ceiling."""

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402

# A ceiling of None checks nothing: the sweep sets each number as its cuts land.
SHARED = (("CLAUDE.md", ".claude/rules/how-we-work.md", "knowledge/MOC.md"), 1000)
SKILL = (".claude/skills/*/SKILL.md", 2000)

def words(base: str, rel: str, text: dict) -> int:
    """REL's word count, from TEXT when it holds the file's coming content."""
    if rel in text:
        return len(text[rel].split())
    try:
        with open(os.path.join(base, rel), encoding="utf-8") as f:
            return len(f.read().split())
    except OSError:
        return 0


def ceilings(base: str, text: dict) -> list:
    """Each ceiling the files in TEXT would pass."""
    found = []
    group, ceiling = SHARED
    if ceiling and any(rel in group for rel in text):
        total = sum(words(base, rel, text) for rel in group)
        if total > ceiling:
            found.append(f"CLAUDE.md, my rules page and the vault index hold {total} words, past their "
                         f"ceiling of {ceiling}: cut {total - ceiling} first")
    pattern, ceiling = SKILL
    for rel in text:
        if ceiling and fnmatch.fnmatch(rel, pattern):
            total = words(base, rel, text)
            if total > ceiling:
                found.append(f"{rel} holds {total} words, past its ceiling of {ceiling}: cut {total - ceiling} first")
    return found


def coming(event: dict) -> tuple:
    """The edited file's root, its path there, and its content once the edit lands."""
    call = event.get("tool_input") or {}
    path = os.path.realpath(os.path.join(str(event.get("cwd") or hook.ROOT), call.get("file_path") or ""))
    root = os.path.realpath(hook.ROOT)
    copy = re.match(re.escape(root) + r"-fix-\d+(?=" + re.escape(os.sep) + ")", path)
    base = copy.group(0) if copy else root
    rel = os.path.relpath(path, base)
    if rel.startswith(os.pardir):
        return None
    if event.get("tool_name") == "Write":
        return base, rel, call.get("content") or ""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    old, new = call.get("old_string") or "", call.get("new_string") or ""
    return base, rel, (text.replace(old, new) if call.get("replace_all") else text.replace(old, new, 1))


def main() -> None:
    ap = argparse.ArgumentParser(description="With no verb, a PreToolUse hook on Edit and Write.")
    ap.add_argument("verb", nargs="?", choices=["check"], help="check: every breach in PATHS, or in every tracked file")
    ap.add_argument("paths", nargs="*")
    args = ap.parse_args()
    if args.verb == "check":
        paths = args.paths or subprocess.run(["git", "ls-files"], cwd=hook.ROOT, capture_output=True,
                                             text=True).stdout.split()
        text = {}
        for rel in paths:
            if rel in SHARED[0] or fnmatch.fnmatch(rel, SKILL[0]):
                try:
                    with open(os.path.join(hook.ROOT, rel), encoding="utf-8") as f:
                        text[rel] = f.read()
                except (OSError, UnicodeDecodeError):
                    pass
        found = ceilings(hook.ROOT, text)
        print("\n".join(found) or "No breach.")
        sys.exit(1 if found else 0)
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    if not isinstance(event, dict) or event.get("tool_name") not in ("Edit", "Write"):
        return
    edit = coming(event)
    if not edit:
        return
    base, rel, content = edit
    found = ceilings(base, {rel: content})
    if found:
        hook.answering = "PreToolUse"
        hook.done("Refused: " + "; ".join(found[:3]) + (f"; and {len(found) - 3} more" if len(found) > 3 else "")
                  + ". Coding axiom 5 and thinking.md's ceiling rule it. Fix those lines in your edit, then edit again.")


if __name__ == "__main__":
    main()
