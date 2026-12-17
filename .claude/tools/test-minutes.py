#!/usr/bin/env python3
"""test-minutes.py — each test run over two minutes in one stage of a lead's plan."""

USAGE = """test-minutes.py — each test run over two minutes in one stage of a lead's plan.

  test-minutes.py 20 A     lead 20's stage A

Each mission's conversation is found by its title, never its number alone: a
number is handed out again once its session ends. A test run is a Bash call
running tests, or a flow's proof run. Its minutes run from its call to its result; a run sent to the
background runs until the notice it waited on.

The stage's longest mission is the one whose session ran longest, first turn
to last. Only its runs made the stage longer, so only they are marked.
"""

import datetime
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))

import registry
import transcripts

SLOW = 2.0
MARK = "← longest mission"
NONE = "No test run over two minutes."
WIDTH = 90

TEST = re.compile(r"node\s+(?:\S+\s+)*--test\b|src/run/test\.ts|test-limit\.ts|test-host|whole-test-run"
                  r"|\b(?:npm|pnpm|yarn)\s+(?:run\s+)?test\b|(?:^|[;&|]\s*|\s)(?:python3?\s+)?\S*-test\.py\b"
                  r"|\bnode\s+\S*-proof\.ts\b")
# A command's opening cd, dropped when it is printed.
CD = re.compile(r"^\s*cd\s+\S+\s*(?:&&|;)\s*")
READERS = re.compile(r"^\s*(?:cat|grep|head|tail|sed|less|wc|ls|rg|git)\b")
NOTICE = re.compile(r"<task-id>([^<]+)</task-id>.*?<status>(?:completed|failed|killed)</status>", re.S)


def is_test(command: str) -> bool:
    """A Bash command running tests, never one only reading a test file."""
    return bool(TEST.search(command)) and not READERS.match(command)


def conversations(title: str, accounts: list, since: float = 0) -> list:
    """Every transcript whose last title is TITLE, written since SINCE."""
    pattern = re.compile(r'"customTitle":\s*' + re.escape(json.dumps(title)))
    found = []
    for base in accounts:
        for path in glob.glob(os.path.join(base, "*.jsonl")):
            if os.path.getmtime(path) < since:
                continue
            with open(path, errors="ignore") as f:
                if not pattern.search(f.read()):
                    continue
            if transcripts.title_of(path) == title:
                found.append(path)
    return found


def runs(path: str) -> list:
    """Each test run in one transcript: its start, its end, its minutes and its command."""
    calls, tasks, done = {}, {}, []
    for d in transcripts.records(path):
        at = transcripts.moment(d)
        if at is None:
            continue
        if d.get("type") == "queue-operation" or isinstance((d.get("message") or {}).get("content"), str):
            text = d.get("content") or (d.get("message") or {}).get("content") or ""
            for task in NOTICE.findall(text if isinstance(text, str) else ""):
                if task in tasks:
                    start, command = tasks.pop(task)
                    done.append((start, at, command))
            continue
        content = (d.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "tool_use" and block.get("name") == "Bash":
                command = block.get("input", {}).get("command", "")
                if is_test(command):
                    calls[block["id"]] = (at, command)
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                start, command = calls.pop(block["tool_use_id"])
                task = (d.get("toolUseResult") or {}).get("backgroundTaskId") if isinstance(d.get("toolUseResult"), dict) else ""
                if task:
                    tasks[task] = (start, command)
                else:
                    done.append((start, at, command))
    return [{"start": s, "end": e, "minutes": (e - s).total_seconds() / 60, "command": c} for s, e, c in done]


def span(paths: list) -> tuple:
    """A mission's first turn and its last, across its transcripts."""
    times = [transcripts.moment(d) for p in paths for d in transcripts.records(p)
             if d.get("type") in ("user", "assistant")]
    times = [t for t in times if t]
    return (min(times), max(times)) if times else (None, None)


def clock(t: datetime.datetime) -> str:
    return t.astimezone().strftime("%H:%M")


def duration(minutes: float) -> str:
    s = round(minutes * 60)
    return f"{s // 60} min {s % 60:02d} s"


def short(command: str) -> str:
    one = " ".join(CD.sub("", command).split())
    return one if len(one) <= WIDTH else one[:WIDTH - 1] + "…"


def lines(missions: list, find) -> list:
    """The stage's lines: its longest mission, then each run over two minutes, in time order."""
    out, found, longest = [], {}, (None, datetime.timedelta(0))
    for m in missions:
        if not m.get("session") or not m.get("title"):
            out.append(f"{m['id']} · not launched")
            continue
        paths = find(m["title"])
        if not paths:
            out.append(f"{m['id']} · no conversation titled {m['title']}")
            continue
        first, last = span(paths)
        found[m["id"]] = paths
        if first and last - first > longest[1]:
            longest = (m["id"], last - first, first, last)
    head = []
    if longest[0]:
        k, length, first, last = longest
        head.append(f"Longest mission: {k}, {length.total_seconds() / 60:.0f} minutes, {clock(first)} to {clock(last)}.")
    slow = sorted(((k, r) for k, paths in found.items() for p in paths for r in runs(p) if r["minutes"] > SLOW),
                  key=lambda kr: kr[1]["start"])
    for k, r in slow:
        mark = f"  {MARK}" if k == longest[0] else ""
        out.append(f"{k} · {duration(r['minutes'])} · {clock(r['start'])} · {short(r['command'])}{mark}")
    if not slow:
        out.append(NONE)
    return head + out


def stage(lead: str, letter: str) -> list:
    """Stage LETTER's missions, in lead LEAD's plan."""
    with open(os.path.join(registry.folder(lead), "stages.json")) as f:
        plan = json.load(f)
    for s in plan["stages"]:
        if s["name"] == f"Stage {letter}":
            return s["missions"]
    sys.exit(f"Lead {lead}'s plan holds no stage {letter}.")


def main(argv: list) -> int:
    if argv[:1] in (["-h"], ["--help"]):
        import argparse
        argparse.ArgumentParser(prog="test-minutes.py", description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    if len(argv) != 2:
        print(USAGE.strip(), file=sys.stderr)
        return 2
    lead, letter = argv[0], argv[1].upper()
    missions = stage(lead, letter)
    accounts = [os.path.expanduser(f"{a}/projects/{transcripts.SLUG}") for a in registry.LIVE]
    queued = min((m.get("queued", "") for m in missions), default="")
    since = datetime.datetime.fromisoformat(queued).timestamp() if queued else 0
    for line in lines(missions, lambda title: conversations(title, accounts, since)):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
