#!/usr/bin/env python3
"""usual.py — how long each run usually takes, as my Tests tab says it under Usually."""

import argparse
import html
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import page  # noqa: E402
import serve  # noqa: E402

MESSAGE = "usual.py NN                  what runs now on session NN's Tests tab, then a run starting now"
USAGE = f"""
  {MESSAGE}
  usual.py NN <test file> …    each test file or tool test file too, named from the project's root

What runs now is read from 1100 itself, session NN's tab as it serves
it: each row of its table, its start, its Usually, and its end by that,
its start plus its usual time. So the time printed is the tab's own
number, never one worked out again beside it. GitHub's checks show there
once their push is out.

A run starting now, a proof, a push, a deploy or a named test file, has
tools/tests-page.py's usual_now(): the middle of its kind's last five
green runs, read where the tab reads it.

A run with no usual time kept reads unknown. A session telling me how
long a run takes, or when it ends, says this time, and never another.
"""

# Each table of what runs or waits now, first on the tab, and one of its
# rows: its cells, and the epoch its time so far ticks from.
TABLE = re.compile(r'<table class="tp-where">.*?</table>', re.S)
ROW = re.compile(r"<tr><td>.*?</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td></tr>", re.S)
SINCE = re.compile(r'data-since="(\d+)"')
UNIT = {"s": 1, "min": 60}


def running(nn: str) -> list:
    """Each run going now on session NN's tab: (what, where, start epoch, its Usually or ""); OSError when 1100 is down."""
    with urllib.request.urlopen(f"http://127.0.0.1:{serve.PORT}{serve.address('tests', nn)}", timeout=10) as r:
        got = r.read().decode("utf-8", "replace")
    # What ended sits in a table of its own, under Earlier today: never read here.
    tables = "".join(TABLE.findall(got.split('<div class="tp-before">')[0]))
    out = []
    for what, where, _, so_far, usual in ROW.findall(tables):
        if since := SINCE.search(so_far):
            out.append((html.unescape(re.sub(r"<[^>]+>", "", what)).strip(), where, int(since.group(1)), usual.strip()))
    return out


def line(what: str, where: str, since: int, usual: str) -> str:
    """One run going now: its start, its usual time, and its end by it."""
    start = f"{what} · {where} · started {time.strftime('%H:%M', time.localtime(since))}"
    # The Tests tab writes "unknown" for a run with no usual time kept.
    if not usual or usual == "unknown":
        return f"{start} · unknown"
    amount, unit = usual.split()
    end = since + int(amount) * UNIT[unit]
    near = (f"ends near {time.strftime('%H:%M', time.localtime(end))}" if end > time.time()
            else "past its usual time")
    return f"{start} · usually {usual} · {near}"


def main() -> int:
    if sys.argv[1:2] in (["-h"], ["--help"]):
        argparse.ArgumentParser(prog="usual.py", description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    if len(sys.argv) < 2 or not re.fullmatch(r"\d\d", sys.argv[1]):
        print(MESSAGE, file=sys.stderr)
        return 2
    nn = sys.argv[1]
    try:
        rows = running(nn)
    except OSError as e:
        print(f"1100 does not answer, so what runs now is unknown: {e}", file=sys.stderr)
        return 1
    print(f"Running now, on session {nn}'s Tests tab:" if rows else f"Nothing runs now, on session {nn}'s Tests tab.")
    for row in rows:
        print("  " + line(*row))
    print("A run starting now:")
    for what, said in page.tool("tests-page").usual_now(sys.argv[2:]):
        print(f"  {what} · usually {said}" if said != "unknown" else f"  {what} · unknown")
    print("  GitHub's checks · unknown until the push is out: its row then says it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
