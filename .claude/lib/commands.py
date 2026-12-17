#!/usr/bin/env python3
"""commands.py — what a finished command said, as one line a refusal quotes."""

import subprocess

# What a command exits with when a hold of ours kept its work: any other failure is a crash.
HELD = 3


def last_line(r: subprocess.CompletedProcess) -> str:
    """A command's last line, its error first: "no reason given" when it said nothing."""
    text = (r.stderr or r.stdout).strip().splitlines()
    return text[-1] if text else "no reason given"
