#!/usr/bin/env python3
"""lint-edit.py — a code file just written, linted by Biome alone; red rides beside the edit's result."""

# Lint run only at the ship leaves red unseen between edits. It refuses nothing: the edit landed.
# A project with no Biome of its own lints nothing: the layer serves other projects.

import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402

BIOME = os.path.join(hook.ROOT, "node_modules", ".bin", "biome")
# A code file Biome lints, outside the folders no session writes by hand.
CODE = (rf"^{re.escape(hook.ROOT)}/(?!(?:.*/)?(?:node_modules|state|generated|dist)/)"
        r".+\.(?:tsx?|jsx?|css)$")
# The most lines of Biome's words a session reads beside one edit.
LINES = 40


def code(rel: str) -> bool:
    """Whether REL, a path in the project, is a code file Biome lints here."""
    return bool(re.match(CODE, os.path.join(hook.ROOT, rel)))


def lint(*rels: str, top: str = "") -> str:
    """Biome's words on RELS, under TOP or the project, when one reads red, "" when all read green, missing or ignored."""
    rels = [rel for rel in rels if os.path.isfile(os.path.join(top or hook.ROOT, rel))]
    if not os.path.isfile(BIOME) or not rels:
        return ""
    # A fix's copy holds no Biome settings of its own, so the project's are named.
    named = [f"--config-path={hook.ROOT}", *(os.path.join(top, rel) for rel in rels)] if top else rels
    try:
        got = subprocess.run([BIOME, "check", "--colors=off", "--no-errors-on-unmatched", *named],
                             cwd=hook.ROOT, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return "" if got.returncode == 0 else (got.stdout + got.stderr).strip() or f"Biome exited {got.returncode}."


def main() -> None:
    ap = argparse.ArgumentParser(description="With no verb, a PostToolUse hook on Write and Edit, its event on stdin.")
    ap.add_argument("verb", nargs="?", choices=["red"],
                    help="red FILE...: each FILE Biome reads red, one per line, relative to the project")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--top", default="", help="the folder each FILE is read under: a fix's copy")
    args = ap.parse_args()
    if args.verb == "red":
        files = [rel for rel in args.files if code(rel)]
        # One run reads them all: only a red one is worth a run per file.
        if lint(*files, top=args.top):
            print("\n".join(rel for rel in files if lint(rel, top=args.top)))
        return
    found, _ = hook.written(CODE)
    rel = found.group(0)[len(hook.ROOT) + 1:]
    said = lint(rel)
    if not said:
        sys.exit(0)
    lines = said.splitlines()
    cut = f"\n… {len(lines) - LINES} more lines: run Biome on it." if len(lines) > LINES else ""
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": f"Biome reads `{rel}` red. Fix it next: a red file you wrote holds your /9-stop.\n"
                             + "\n".join(lines[:LINES]) + cut}}))


if __name__ == "__main__":
    main()
