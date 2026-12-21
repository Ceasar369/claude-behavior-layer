#!/usr/bin/env python3
"""page-opener.py — every session's commands find tools/page-opener's open, node and python3 first."""

# Claude Code sources CLAUDE_ENV_FILE before each shell command, so its PATH holds all session.

import os

OPENER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "tools", "page-opener")

target = os.environ.get("CLAUDE_ENV_FILE")
if target:
    with open(target, "a") as f:
        f.write(f'export PATH="{OPENER}:$PATH"\n')
