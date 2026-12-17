#!/usr/bin/env python3
"""mission-close.py — proves a mission's finish lines, so its session stops without waiting on its lead's check."""

import argparse
import os
import re
import shlex
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import missions  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402

USAGE = """\
  mission-close.py NN    session NN's own mission, from its own session, in the background

It reads the mission's objectives file. Each Run line is proven by a run
kept, as proven.py says, only a file NN wrote voiding a test, or its command
runs again and its output is read against what follows the line's arrow. All
hold → the mission's answer is written in its lead's folder, its report and
its conversation kept there, and the session stops itself through 9-stop.
The next mission then launches, and the lead reads the report after.

Exit 1 → nothing was written. A red line is the session's to fix. A line
whose words it cannot read is the lead's to check, as before."""

QUOTED = re.compile(r"`([^`]+)`")
# A command that writes is never run: its lead reads that line.
SILENCED = re.compile(r"\d?>\s*(?:/dev/null|&\d)")
WRITES = re.compile(r">|\b(?:rm|mv|cp|tee|kill|psql|docker)\s|\bsed -i|\bgit (?:add|commit|push|checkout|reset|stash)\b"
                    r"|test-data|\bpnpm (?:-s )?(?:(?:build|seed|migrate)\b|spec\b(?! --check))|\bnode \S*run/spec\.ts\b(?! --check)")
TESTS = re.compile(r"^node \S*test-limit\.ts node (?:src/run/test\.ts|--test)\s")
CHECK = re.compile(r"^pnpm (?:-s )?(typecheck|lint)$")
# Seconds one command may take, its wait for this Mac included.
LONGEST = 1200


def parts(row: str) -> tuple:
    """A Run line's command, its pieces joined, and what it says the command prints."""
    said, _, expects = row.strip().removeprefix("Run:").partition("→")
    return " && ".join(QUOTED.findall(said)), expects.strip()


def own_changes(nn: str):
    """For one test file, the newest change proven.py asks about, among the files session NN wrote by hand."""
    # A machine's test reads its whole folder, where others always write: their own tests prove their changes.
    # No test reads another test's file. A file a command writes whole follows the code it reads.
    rec, made = registry.entries().get(nn) or {}, {x.get("file") for x in transcripts.noted(transcripts.WROTE)}
    listed = subprocess.run(["git", "-C", registry.ROOT, "ls-files", "-co", "--exclude-standard", "-z", "--", "code"],
                            capture_output=True, text=True).stdout.split("\0")
    at = {f: os.path.getmtime(p) for f in listed if f not in made and os.path.isfile(p := os.path.join(registry.ROOT, f))}
    mine = transcripts.writers({f for f, t in at.items() if time.strftime(transcripts.STAMP, time.localtime(t))
                                >= rec.get("claimed", "")}, nn, {nn: rec})
    return lambda test: lambda paths: max(((at[f], f) for f in mine if (f == test or ".test." not in f) and any(
        f == p or f.startswith(p.rstrip("/") + "/") for p in paths)), default=(0.0, ""))


def proven_whole(command: str, nn: str, tool, runs: dict) -> bool:
    """Whether runs kept already prove every piece of COMMAND."""
    at, proofs = ".", 0
    for piece in re.split(r"\s*(?:&&|;)\s*", command):
        proofs += bool(CHECK.match(piece) or TESTS.match(piece))
        if move := re.fullmatch(r"cd (\S+)", piece):
            at = os.path.normpath(os.path.join(at, move[1]))
        elif check := CHECK.match(piece):
            if not tool.check_verdict(check[1], at, runs["all"], runs["lanes"])[0]:
                return False
        elif TESTS.match(piece) and "|" not in piece:
            try:
                words = shlex.split(piece)
            except ValueError:
                return False
            files = [os.path.normpath(os.path.join(at, w)) for w in words if re.search(r"\.test\.[cm]?[jt]sx?$", w)]
            if not files or any(w.startswith("--test-name-pattern") for w in words) or not all(
                    tool.verdict(f, nn, runs["mine"], runs["lanes"], runs["changed"](f))[0] for f in files):
                return False
        elif not re.fullmatch(r"echo \w+|set [-+]a|\. \./\.env\.example", piece):
            return False
    return proofs > 0


def judged(expects: str, out: str, code: int):
    """Whether OUT is what a Run line expects: True, False, or None when its words are the lead's to read."""
    lines = [x.strip() for x in out.splitlines() if x.strip()]
    held = []
    if re.match(r"nothing\b", expects):
        held.append(not lines)
    if re.search(r"\b0 fail\b", expects):
        # grep exits 1 when it counts 0, so that exit is no red where the line expects a 0.
        held.append((code == 0 or "`0`" in expects) and bool(re.search(r"· 0 fail\b", out))
                    and not re.search(r"· [1-9]\d* fail\b", out))
    held += [x in lines for x in re.findall(r"\bthen `([^`]+)`", expects)]
    if re.search(r"\bnumbers? above 0\b|\bor more\b", expects):
        held.append(bool(lines) and all(x.isdigit() and int(x) > 0 for x in lines))
    elif first := re.match(r"`([^`]+)`(?:,? or `([^`]+)`)?", expects):
        held.append(any(x in lines for x in first.groups() if x))
    if "one line for each" in expects and (words := re.findall(r'"([^"]+)"', expects)):
        held.append(bool(lines) and all(any(w in x for w in words) for x in lines))
    if re.match(r"its script and its results\b", expects):
        held.append(code == 0 and len(lines) > 1)
    return all(held) if held else None


def ran(command: str) -> tuple:
    """COMMAND's output and its exit, from the project's root."""
    try:
        r = subprocess.run(["bash", "-c", command], cwd=registry.ROOT, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=LONGEST)
    except subprocess.TimeoutExpired:
        return f"It passed {LONGEST // 60} minutes.", 1
    return r.stdout, r.returncode


def line(row: str, nn: str, tool, runs: dict) -> tuple:
    """One Run line: "holds", "red" or "its lead's", and why."""
    command, expects = parts(row)
    command = command.replace("<your session's number>", nn)
    if not command:
        return "its lead's", "it names no command"
    if proven_whole(command, nn, tool, runs):
        return "holds", "proven by runs kept"
    if WRITES.search(SILENCED.sub("", command)):
        return "its lead's", "its command may write"
    out, code = ran(command)
    said = judged(expects, out, code)
    if said is None:
        return "its lead's", "no tool reads what it expects"
    last = " / ".join(x.strip() for x in out.splitlines() if x.strip())[-200:]
    return ("holds", "run again") if said else ("red", f"run again, it printed: {last or 'nothing'}")


def refusal(nn: str) -> str:
    """Why session NN's mission closes another way, or ""."""
    owned = plans.owners(registry.entries()).get(nn)
    if not owned:
        return f"Session {nn} runs no plan's mission."
    if not drive.driving(drive.read(owned[0])):
        return "I never handed this plan to its lead, so its missions stop on my word."
    if helpers := successor.launched(nn):
        return f"Its helpers still run: {', '.join(helpers)}. Check and stop each first."
    if not os.path.isfile(os.path.join(registry.folder(nn), drive.REPORT)):
        return "It wrote no report. Run `/session-report` first: your lead reads it after you stop."
    path = missions.found(nn)[1]
    rows = missions.objectives_text(path).split("\n")
    found = missions.objectives(rows)
    if not found:
        return f"{path} holds no objective."
    left = [rows[i][6:] for i, mark, _ in found if mark != "x"]
    return f"Not marked yet: {'; '.join(left)}" if left else ""


def close(nn: str) -> int:
    """Proves session NN's mission, then writes its answer; 0 once every line holds."""
    if why := refusal(nn):
        print(f"Nothing was closed. {why}")
        return 1
    lead, k = plans.owners(registry.entries())[nn]
    tool = page.tool("proven")
    runs = {"all": tool.kept_runs(), "mine": tool.runs_of(nn), "lanes": tool.lanes(), "changed": own_changes(nn)}
    rows, read = missions.objectives_text(missions.found(nn)[1]).split("\n"), []
    for i, _, under in missions.objectives(rows):
        for row in (r for r in under if r.strip().startswith("Run:")):
            read.append((rows[i][6:], *line(row, nn, tool, runs)))
            print(" · ".join(read[-1][1:] + read[-1][:1]), flush=True)
    if any(state == "red" for _, state, _ in read):
        print("Nothing was closed. Fix each red line, then run this again.")
        return 1
    if any(state != "holds" for _, state, _ in read):
        print("Nothing was closed. Your lead reads the lines marked its own: end your turn, your work done.")
        return 1
    answer = os.path.join(registry.folder(lead), "answers", f"{k}.md")
    os.makedirs(os.path.dirname(answer), exist_ok=True)
    registry.write_whole(answer, "\n".join([
        f"# Holds: its own proofs pass · read to {time.strftime('%Y-%m-%dT%H:%M:%S')}", "## Your moves",
        *(f"- {what} {why[0].upper()}{why[1:]}." for what, _, why in read)]) + "\n")
    drive.keep(lead, k, nn)
    print(f"Every line of {k} holds. Your work is kept for your lead, session {lead}. "
          "Call the Skill tool with `9-stop` now: your lead reads your report after.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="mission-close.py", description=__doc__, epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("number", metavar="NN", type=lambda n: f"{int(n):02d}")
    sys.exit(close(ap.parse_args().number))
