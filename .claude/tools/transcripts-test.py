#!/usr/bin/env python3
"""Reason: a line of a kind no test had read broke the reader. Replay my real transcripts through the reader 1100 draws them with."""

import argparse
import contextlib
import glob
import io
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import fix  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402

# A fix's copy keeps the folder it was copied from, whose conversations these are.
if os.path.isfile(copied := os.path.join(ROOT, fix.BASE)):
    with open(copied) as f:
        transcripts.SLUG = json.load(f)["from"].replace("/", "-")


def shown(path: str) -> tuple:
    """Every reply the thread draws, and every one the copy writes."""
    drawn = [s["t"] for t in transcripts.thread(path).turns if t["who"] == "session"
             for s in t["steps"] if s["k"] == "text"]
    copied = [line for who, _, lines, _ in transcripts.turns(path, "00") if who == "Session 00"
              for line in lines if not line.startswith("→ ")]
    return drawn, copied


ap = argparse.ArgumentParser(description=(
    "Reads the newest transcripts of this project, each as a Transcript tab and home read one: its thread, its last "
    "words, whether its turn ended, its turns. One that raises, or logs an error, fails, named by its file. "
    "Nothing is written, and none of their words is printed. In a fix's copy, this project is the one copied."))
ap.add_argument("many", nargs="?", type=int, default=40, help="how many transcripts to read, 40 when none is given")
MANY = ap.parse_args().many
found = sorted((path for base in registry.LIVE
                for path in glob.glob(os.path.expanduser(f"{base}/projects/{transcripts.SLUG}/*.jsonl"))),
               key=os.path.getmtime)[-MANY:]
failed = []
# Guards: every transcript holding a task notice once failed to draw
for path in found:
    logged = io.StringIO()
    try:
        with contextlib.redirect_stderr(logged):
            transcripts.last_said(path)
            transcripts.ended(path)
            shown(path)
    except Exception as e:
        failed.append((path, f"{type(e).__name__}: {e}"))
        continue
    if "Traceback" in logged.getvalue():
        failed.append((path, [line for line in logged.getvalue().splitlines() if line.strip()][-1]))
# Guards: a transcript read on from where it stopped losing or doubling a line a whole read holds
with tempfile.TemporaryDirectory() as top:
    for k, path in enumerate(found[-8:]):
        grown, whole = os.path.join(top, f"{k}.jsonl"), os.path.join(top, f"{k}-whole.jsonl")
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - 3 * registry.TAIL))
            data = f.read()
        # Cut off mid-line too, as a line half written stands.
        for end in (*range(1, len(data), 37_003), len(data)):
            for to, start in ((grown, os.path.getsize(grown) if os.path.exists(grown) else 0), (whole, 0)):
                with open(to, "ab" if start else "wb") as f:
                    f.write(data[start:end])
            registry.TAILS.pop(whole, None)
            transcripts.TURNS.pop(whole, None)
            if any(read(grown) != read(whole) for read in (
                    registry.tail, transcripts.last_said, lambda p: transcripts.turns(p, "00"),
                    lambda p: transcripts.closings(p, "2000"))):
                failed.append((path, f"read on to byte {end}, it is not a whole read's"))
                break
print(f"{len(found)} real transcripts read,{len(found) - len({p for p, _ in failed})} whole."
      if found else "No real transcript was found to read.")
for path, why in failed:
    print(f"  {os.path.basename(path)} failed: {why[:160]}")
sys.exit(1 if failed or not found else 0)
