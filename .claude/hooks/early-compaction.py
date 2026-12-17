#!/usr/bin/env python3
"""early-compaction.py — an automatic compaction that comes early is blocked."""

# A session hands over instead of compacting, yet Claude Code may compact an idle one early on its own.
# Near a full window it runs, since nothing else frees the space.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import context  # noqa: E402

# Percent of its window under which an automatic compaction is early.
# Claude Code's own comes near 97%, as the auto-compact window sits.
EARLY = 90


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict) or event.get("trigger") != "auto":
        sys.exit(0)
    got = context.last(event.get("transcript_path") or "")
    if got is None:
        sys.exit(0)
    pct = context.share(*got)
    if pct >= EARLY:
        sys.exit(0)
    print(json.dumps({"decision": "block",
                      "reason": f"Compaction at {pct}% is early. This session is handed over instead."}))


if __name__ == "__main__":
    main()
