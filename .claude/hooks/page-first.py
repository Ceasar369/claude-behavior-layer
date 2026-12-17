#!/usr/bin/env python3
"""page-first.py — refuses an edit of a page's file until its prototype is locked in, my words name it, or its mission lists it."""

# A page's look starts from a prototype I pick, 5-coder's Step 1, never straight in code.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import missions  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402

PAGE = re.compile(r"^code/(?:[^/]+/frontend/src/.+\.(?:tsx|css)|docs/.+\.(?:tsx|mdx|css))$")
REFUSAL = ("Refused: {rel} is a page, and its look starts from a prototype. Run `4-prototype` on it; "
           "once I lock a winner, you build it. My yes to your build, my words naming the file, or your mission's "
           "`## Your folder` listing it, lift this.")


def page(rel: str) -> bool:
    """Whether REL, from the project's root, is a page's file, never a test."""
    return bool(PAGE.match(rel)) and ".test." not in rel


def building(nn: str) -> bool:
    """Whether this session NN holds a subject I am picking in, or builds a locked winner."""
    # builder() names a winner's number even once another session took it; its title shows the seat's holder.
    return bool(nn) and (bool(prototypes.subject_of(nn)) or any(
        b[0] == nn and b[1] for b in map(prototypes.builder, prototypes.winners())))


# My page's Send of a wave I agreed: a yes to the session's build too.
SENT = re.compile(r"^/(?:2-clarify|clarify-items)\b")


def named(transcript: str, rel: str) -> bool:
    """Whether my latest message names REL or its file, or says yes to the session's build."""
    # A plain "Yes." to a look drawn on my live pages lifts it: I never list file names.
    import transcripts
    import yes
    said = transcripts.newest_mine(transcript) if transcript else ""
    return bool(said) and (rel in said or os.path.basename(rel) in said
                           or bool(yes.YES.match(said) or SENT.match(said)))


# A mission's section listing the parts its session writes, as team-mission Step 3 writes it.
FOLDER = re.compile(r"^## Your folder\n(.*?)(?=^## |\Z)", re.M | re.S)


def listed(nn: str, rel: str) -> bool:
    """Whether session NN's mission lists REL's file among the parts it writes."""
    path = missions.file(nn) if nn else ""
    got = FOLDER.search(missions.objectives_text(path)) if path else None
    return bool(got and re.search(rf"(?<![\w.-]){re.escape(os.path.basename(rel))}(?!\w)", got.group(1)))


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("tool_name") not in ("Edit", "Write"):
        return
    path = (event.get("tool_input") or {}).get("file_path") or ""
    if not isinstance(path, str) or not path:
        return
    full = os.path.realpath(os.path.join(str(event.get("cwd") or hook.ROOT), path))
    rel = os.path.relpath(full, os.path.realpath(hook.ROOT))
    if not page(rel):
        return
    nn = registry.number_of(event.get("session_id") or "", registry.entries())
    if building(nn) or named(str(event.get("transcript_path") or ""), rel) or listed(nn, rel):
        return
    hook.answering = "PreToolUse"
    hook.done(REFUSAL.format(rel=rel))


if __name__ == "__main__":
    main()
