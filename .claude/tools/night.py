#!/usr/bin/env python3
"""night.py — whether my night runs, who my advisor is, and which leads run."""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import night  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402


def lines() -> list:
    """What night.py prints."""
    got = night.goodnight()
    if not got:
        return ["No night runs: each ask of mine is mine again."]
    held = registry.entries()
    title = lambda n: held.get(n, {}).get("title") or n
    seat, driven = night.advisor(), successor.driven_all(held)
    out = [f"My night runs since {got['at'][11:16]}. I told session {got['to']}: \"{' '.join(got['said'].split())}\"",
           f"My advisor: {title(seat)}." if seat else "No advisor runs."]
    out += [f"A running lead: {title(n)}, driven by {title(driven[n]) if n in driven else 'nobody'}." for n in night.leads()]
    return out if night.leads() else [*out, "No lead runs."]


if __name__ == "__main__":
    argparse.ArgumentParser(description=(
        f"Prints my night, by {night.RULE}. It starts at my goodnight, to any numbered session, and ends at my own "
        "next message to one. A line a session types does neither.")).parse_args()
    print("\n".join(lines()))
