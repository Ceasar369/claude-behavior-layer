#!/usr/bin/env python3
"""mission-close.py — proves a session's finish lines and files its report, so it stops itself, nothing typed."""

import argparse
import datetime
import json
import os
import re
import shlex
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import missions  # noqa: E402
import needs  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402

USAGE = """\
  mission-close.py NN    session NN's own finish, from its own session, in the background

A session on no plan, a helper or a builder, first writes each end state of
its first message's "Done when:" in objectives.md, in its own folder:

  # <its work> · objectives

  - [x] <the end state>
    Run: `<a command proving it>` → `<what it prints>`

Each line takes its Run, its mark set once it holds. Its launcher takes the
lead's place in all that follows, its title the mission's id. Its report
opens on the finish it was asked. A line it cannot turn green: it stays, and
asks its launcher.

It reads the mission's objectives file. Each Run line is proven by a run
kept, as proven.py says, only a file NN wrote voiding a test, or its command
runs again and its output is read against what follows the line's arrow. All
hold → the mission's answer and its report are written in its lead's folder,
its conversation kept there, and the session stops itself through 9-stop.
The next mission then launches, and the lead reads the report after.

A session that changed code/ closes only once its work is green too: the types
and the style of each package it changed, and each test file it changed, by any
session's run begun after its own last change there. What is missing is named,
with the command of each check. A mission its stage's tester follows is left
out: that tester runs them.

The report holds each line with its output, each file the session changed,
and its findings: the lines of findings.md in its own folder, if it wrote
one. A session that wrote its own report.md keeps that one instead.

Exit 1 → nothing was closed. A red line is the session's to fix, and nothing
is written. A line whose words it cannot read is the lead's to check, in the
report, written all the same."""

# A backtick written \` stays inside its command.
QUOTED = re.compile(r"`((?:\\.|[^`\\])+)`")
# A command that writes is never run: its lead reads that line.
SILENCED = re.compile(r"\d?>\s*(?:/dev/null|&\d)")
WRITES = re.compile(r"\b(?:rm|mv|cp|tee|kill|psql|docker)\s|\bsed -i|\bgit (?:add|commit|push|checkout|reset|stash)\b"
                    r"|test-data|\bpnpm (?:-s )?(?:(?:build|seed|migrate)\b|spec\b(?! --check))|\bnode \S*run/spec\.ts\b(?! --check)")
# A > inside quotes sends nothing to a file, unless the quoted words are themselves run.
IN_QUOTES = re.compile(r"""'[^']*'|"(?:[^"\\`$]|\\.)*\"""")
RUNS_WORDS = re.compile(r"\b(?:(?:ba|da|z)?sh|eval|awk|perl|ruby)\b|\bpython3? -c|\bnode -e")
TESTS = re.compile(r"^node \S*test-limit\.ts node (?:src/run/test\.ts|--test)\s")
CHECK = re.compile(r"^pnpm (?:-s )?(typecheck|lint)$")
TEST = re.compile(r"\.test\.[cm]?[jt]sx?$")
# The two checks of a folder with no package.json, as the host's.
BARE = {"typecheck": "tsc --noEmit", "lint": "biome check ."}
# Seconds one command may take, its wait for this Mac included.
LONGEST = 1200
# The test runner's own words on its wait for this Mac, never a command's output.
HOST = "test-limit: "
MANY = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
# What a line expects: a count of tests, or a number printed, alone or after a file's name.
TALLY = re.compile(r"(\bat least )?`?\b(\d+) (pass|fail)\b`?( or more\b)?")
NUMBER = re.compile(r"(?:\b(two|three|four|five|six) lines\b[^`,]*)?(\bat least )?(?:`(\d+)`|\bcount of (\d+)\b)( or more\b)?")
PRINTED = re.compile(r"(?:(?!\S*//)\S+:)?(\d+)")
FAILED = re.compile(r"(?:bash|grep|ls|cat|jq|find|sed|wc): ")
# What a session writes for its report: each finding, one line.
FINDINGS = "findings.md"


def parts(row: str) -> tuple:
    """A Run line's command, its pieces joined, and what it says the command prints."""
    said, _, expects = row.strip().removeprefix("Run:").partition("→")
    return " && ".join(QUOTED.findall(said)), expects.strip()


def wrote(nn: str) -> dict:
    """Each file of the project session NN changed, and when it last changed, 0 for one deleted."""
    rec = registry.entries().get(nn) or {}
    # A seat handed over began with its first session.
    began = min([rec.get("claimed", ""), *(next((transcripts.stamp(d) for d in transcripts.records(p) if d.get("timestamp")), "~")
                                           for p in transcripts.handed(nn))])
    listed = subprocess.run(["git", "-C", registry.ROOT, "ls-files", "-co", "--exclude-standard", "-z"],
                            capture_output=True, text=True).stdout.split("\0")
    at = {f: os.path.getmtime(p) if os.path.isfile(p := os.path.join(registry.ROOT, f)) else 0.0 for f in listed if f}
    asked = {f for f, t in at.items() if not t or time.strftime(transcripts.STAMP, time.localtime(t)) >= began}
    return {f: at[f] for f in sorted(transcripts.writers(asked, nn, {nn: rec}))}


def own_changes(mine: dict):
    """For one test file, the newest change proven.py asks about, among MINE, the files wrote() gives."""
    # A machine's test reads its whole folder, where others always write: their own tests prove their changes.
    # No test reads another test's file. A file a command writes whole follows the code it reads.
    made = {x.get("file") for x in transcripts.noted(transcripts.WROTE)}
    code = {f: t for f, t in mine.items() if t and f.startswith("code/") and f not in made}
    return lambda test: lambda paths: max(((t, f) for f, t in code.items() if (f == test or ".test." not in f) and any(
        f == p or f.startswith(p.rstrip("/") + "/") for p in paths)), default=(0.0, ""))


def own_code(files: dict):
    """own_changes() for the close itself: every file of code/ among FILES counts, and for a check, "", a deleted one too."""
    def left(f: str) -> float:
        # A deleted file's time is that of the nearest folder still standing.
        while not os.path.isdir(at := os.path.join(registry.ROOT, os.path.dirname(f))):
            f = os.path.dirname(f)
        return os.path.getmtime(at)
    code = {f: (t, t or left(f)) for f, t in files.items() if f.startswith("code/")}
    return lambda test: lambda paths: max(((at, f) for f, (t, at) in code.items() if (
        f == test or t and ".test." not in f if test else True) and any(
        f == p or f.startswith(p.rstrip("/") + "/") for p in paths)), default=(0.0, "nothing of its own"))


def checks(files: list, tool) -> list:
    """Each type and style check the packages of FILES answer, as (its kind, its folder, its command)."""
    found = {}
    for f in files:
        # No package holds a layer's vendors, which its backend checks, nor the host, which checks itself.
        layer = "/".join(f.split("/")[:2])
        at = tool.package(f) or next((d for d in (f"{layer}/backend", layer) if os.path.isfile(
            os.path.join(registry.ROOT, d, "tsconfig.json"))), "")
        if not at or at in found:
            continue
        try:
            with open(os.path.join(registry.ROOT, at, "package.json")) as held:
                scripts = json.load(held).get("scripts", {})
            found[at] = [(kind, at, f"cd {at} && pnpm {kind}") for kind in tool.KINDS if kind in scripts]
        except FileNotFoundError:
            found[at] = [(kind, at, f"cd {at} && pnpm exec {BARE[kind]}") for kind in tool.KINDS]
    return [one for at in sorted(found) for one in found[at]]


def ungreen(nn: str, files: dict, tool) -> list:
    """What session NN's close still owes on the code among FILES, those it changed: each check, then each test file changed, no run proves."""
    code = {f: t for f, t in files.items() if f.startswith("code/")}
    if not code:
        return []
    runs, lanes, out = tool.kept_runs(), tool.lanes(), []
    passed = [t for t in runs if t["kind"] == "passed"]

    def why(verdict, test: str, name: str) -> str:
        ok, said = verdict(runs, own_code(code)(test))
        greens = [t["at"] for t in passed if name == t["name"] or name in t.get("ran", [])]
        if ok or not greens:
            return "" if ok else said
        # Green once, then changed by another session alone, even in a file both wrote, holds nobody else.
        start = datetime.datetime.fromtimestamp(max(greens), datetime.timezone.utc)
        since = transcripts.writers(set(code), nn, {nn: registry.entries().get(nn) or {}}, start)
        mine = own_code({f: code[f] for f in since})(test)
        return "" if verdict(passed, mine)[0] and not verdict(passed, tool.newest)[0] else said
    for kind, at, command in checks(list(code), tool):
        if said := why(lambda rs, changed: tool.check_verdict(kind, at, rs, lanes, changed), "",
                       page.tool("tests-page").check_name(kind, at)):
            out.append(f"{kind}, {at} · {said} · run `{command}`")
    for f in (f for f, t in code.items() if t and TEST.search(f)):
        if said := why(lambda rs, changed: tool.verdict(f, "", rs, lanes, changed), f, f):
            out.append(f"{f} · {said}")
    return out


def tested(nn: str) -> bool:
    """Whether a tester of its stage follows session NN's mission."""
    lead, k, planned = reader(nn)
    return planned and bool(needs.tester(plans.plan(lead), k))


def proven_whole(command: str, nn: str, tool, runs: dict) -> bool:
    """Whether runs kept already prove every piece of COMMAND."""
    at, proofs = ".", 0
    for piece in re.split(r"\s*(?:&&|;)\s*", command):
        proofs += bool(CHECK.match(piece) or TESTS.match(piece))
        if move := re.fullmatch(r"cd (\S+)", piece):
            # A folder named whole is read from the project's root, as each run kept names it.
            at = os.path.relpath(os.path.join(registry.ROOT, at, move[1]), registry.ROOT)
        elif check := CHECK.match(piece):
            if not tool.check_verdict(check[1], at, runs["all"], runs["lanes"])[0]:
                return False
        elif TESTS.match(piece) and "|" not in piece:
            try:
                words = shlex.split(piece)
            except ValueError:
                return False
            files = [os.path.normpath(os.path.join(at, w)) for w in words if TEST.search(w)]
            if not files or any(w.startswith("--test-name-pattern") for w in words) or not all(
                    tool.verdict(f, nn, runs["mine"], runs["lanes"], runs["changed"](f))[0] for f in files):
                return False
        elif not re.fullmatch(r"echo \w+|set [-+]a|\. \./\.env\.example", piece):
            return False
    return proofs > 0


def writes(command: str) -> bool:
    """Whether COMMAND may write."""
    bare = SILENCED.sub("", command)
    return bool(WRITES.search(bare)) or ">" in (bare if RUNS_WORDS.search(bare) else IN_QUOTES.sub("", bare))


def tallied(expects: str, lines: list) -> list:
    """Whether each count of tests EXPECTS names holds, on the total lines when there are any."""
    held = []
    for least, n, kind, more in TALLY.findall(expects):
        rows = [(x, int(m[1])) for x in lines if (m := re.search(rf"· (\d+) {kind}\b", x))]
        got = [c for x, c in rows if x.startswith("total ·")] or [c for _, c in rows]
        held.append(bool(got) and all(c >= int(n) if least or more else c == int(n) for c in got))
    if re.search(r"\bskipped 0\b", expects):
        held.append(not any(re.search(r"· [1-9]\d* skipped\b", x) for x in lines))
    return held


def counted(expects: str, lines: list, code: int) -> list:
    """Whether the numbers printed are those EXPECTS names, in order; None among them when more are printed."""
    wants = []
    for m in NUMBER.finditer(expects):
        n = int(m[3] or m[4])
        if wants and expects[:m.start()].endswith("or "):
            wants[-1][0].add(n)
        else:
            wants += [({n}, bool(m[2] or m[5]))] * MANY.get(m[1], 1)
    if not wants:
        return []
    got, held = [int(m[1]) for x in lines if (m := PRINTED.fullmatch(x))], []
    if any(least for _, least in wants):
        # grep exits 1 when it counts 0, so that exit is no red where the line expects a 0.
        held.append((code == 0 or any(0 in ns for ns, _ in wants)) and not any(FAILED.match(x) for x in lines))
    if len(wants) == 1:
        ns, least = wants[0]
        return held + [bool(got) and all(x >= min(ns) for x in got) if least else any(x in ns for x in got)]
    if len(got) > len(wants):
        return held + [None]
    return held + [len(got) == len(wants) and all(
        x >= min(ns) if least else x in ns for x, (ns, least) in zip(got, wants))]


def shows(words: str, lines: list) -> bool:
    """Whether a line is WORDS, holds them between its dots, or says several of them whole, with no "not" before."""
    said = re.compile(rf"(?<!\bnot )(?<!\bno )(?<!\w){re.escape(words)}(?!\w)")
    return any(x == words or words in x.split(" · ") or " " in words and said.search(x) for x in lines)


def judged(expects: str, out: str, code: int):
    """Whether OUT is what a Run line expects: True, False, or None when its words are the lead's to read."""
    lines = [x for row in out.splitlines() if (x := row.strip()) and not x.startswith(HOST)]
    held = []
    if re.match(r"nothing\b", expects):
        held.append(not lines)
    if tally := tallied(expects, lines):
        held += [code == 0 or "`0`" in expects, *tally]
    held += counted(expects, lines, code)
    if re.search(r"\bnumbers? above 0\b", expects):
        held.append(bool(lines) and all(x.isdigit() and int(x) > 0 for x in lines))
    if re.match(r"no line naming (?:an error|a stale file)\b", expects):
        # Types, lint and a spec check say it by their exit. An error named beside a clean exit is the lead's to read.
        named = any(re.search(r"\berrors?\b|\bout of date\b|\bstale\b", x) for x in lines)
        held.append(False if code else None if named else True)
    first = re.match(r"(its last line reads )?`([^`]+)`(?:,? or `([^`]+)`)?", expects)
    for either in ([[x for x in first.groups()[1:] if x]] if first else []) + [
            [x] for x in re.findall(r"\bthen `([^`]+)`", expects)]:
        # counted() and tallied() read a number.
        texts = [x for x in either if not re.fullmatch(r"\d+(?: pass| fail)?", x)]
        if texts:
            at = lines[-1:] if first and first[1] else lines
            held.append(any(shows(x, at) for x in texts) or (False if texts == either else None))
    if "one line for each" in expects and (words := re.findall(r'"([^"]+)"', expects)):
        held.append(bool(lines) and all(any(w in x for w in words) for x in lines))
    if re.match(r"its script and its results\b", expects):
        held.append(code == 0 and len(lines) > 1)
    if False in held:
        return False
    return True if held and None not in held else None


def ran(command: str) -> tuple:
    """COMMAND's output and its exit, from the project's root."""
    try:
        r = subprocess.run(["bash", "-c", command], cwd=registry.ROOT, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=LONGEST)
    except subprocess.TimeoutExpired:
        return f"It passed {LONGEST // 60} minutes.", 1
    return r.stdout, r.returncode


def line(row: str, nn: str, tool, runs: dict) -> tuple:
    """One Run line: "holds", "red" or "its lead's", why, and what its command printed, "" when it never ran here."""
    if re.sub(r"\\.", "", row.partition("→")[0]).count("`") % 2:
        return "its lead's", "a backtick inside its command cuts it", ""
    command, expects = parts(row)
    command = command.replace("<your session's number>", nn)
    if not command:
        return "its lead's", "it names no command", ""
    if proven_whole(command, nn, tool, runs):
        return "holds", "proven by runs kept", ""
    if writes(command):
        return "its lead's", "its command may write", ""
    out, code = ran(command)
    said = judged(expects, out, code)
    last = " / ".join(x.strip() for x in out.splitlines() if x.strip())[-200:] or "nothing"
    if said is None:
        return "its lead's", "no tool reads what it expects", last
    return "holds" if said else "red", "run again", last


def reader(nn: str) -> tuple:
    """Who reads session NN's report, its name there, and whether a plan holds it: (seat, name, planned)."""
    held = registry.entries()
    if owned := plans.owners(held).get(nn):
        return *owned, True
    return ties.launcher(nn, held), (held.get(nn) or {}).get("title", nn), False


def checklist(nn: str) -> str:
    """Session NN's finish lines: its mission's objectives file, else the one it wrote in its own folder."""
    return missions.found(nn)[1] or os.path.relpath(os.path.join(registry.folder(nn), missions.OBJECTIVES), registry.ROOT)


def refusal(nn: str) -> str:
    """Why session NN closes another way, or ""."""
    lead, k, planned = reader(nn)
    if not lead:
        return f"No session that launched {nn} runs, and no plan holds it: its finish comes to me, in its turn."
    # One I think through with its session closes on my word, whatever its plan's drive does.
    if planned and not drive.driving(drive.read(lead)) and not plans.with_me(plans.mission(lead, k)):
        return "No drive of this plan runs, so its missions stop on my word."
    if helpers := successor.launched(nn):
        return f"Its helpers still run: {', '.join(helpers)}. Check and stop each first."
    path = checklist(nn)
    rows = missions.objectives_text(path).split("\n")
    found = missions.objectives(rows)
    if not found:
        return f"{path} holds no objective."
    if left := [rows[i][6:] for i, mark, _ in found if mark != "x"]:
        return f"Not marked yet: {'; '.join(left)}"
    # A helper writes its own lines, so one with no command would close it on its word alone.
    bare = [] if planned else [rows[i][6:] for i, _, under in found if not any(r.strip().startswith("Run:") for r in under)]
    return f"No Run line proves: {'; '.join(bare)}" if bare else ""


def asked(nn: str) -> str:
    """The finish session NN's first message set, so its reader compares it with the lines NN wrote."""
    said = " ".join(missions.first_ask(nn).split())
    at = said.find("Done when:")
    return said[at:] if at >= 0 else "Its first message names no finish."


def findings(nn: str) -> list:
    """What session NN found, one line each."""
    try:
        with open(os.path.join(registry.folder(nn), FINDINGS)) as f:
            return [x for row in f if (x := row.strip().removeprefix("- ")) and not x.startswith("#")]
    except OSError:
        return []


def report(nn: str, lead: str, k: str, rows: list, read: list, files: dict, finish: str) -> str:
    """K's report, written in its reader LEAD's folder, opening on the FINISH it was asked, if any; its path."""
    out = [f"# {rows[0].removeprefix('# ').removesuffix(' · objectives')} · read to {time.strftime(transcripts.STAMP)}", "",
           f"mission-close.py wrote this, from session {nn}'s checklist.", "",
           *(["## Asked", "", finish, ""] if finish else []), "## Findings", "", *([f"- {x}" for x in findings(nn)] or ["None."]), "", "## Each line", ""]
    for i, _, under in missions.objectives(rows):
        out.append(f"- {rows[i][6:]}")
        proofs = [r[1:] for r in read if r[0] == i]
        out += [f"  {state[0].upper()}{state[1:]}, {why}" + (f": {said}" if said else ".") for state, why, said in proofs]
        if not proofs or not all(said for *_, said in proofs):
            out += [f"  Its session's mark: {r.strip()}" for r in under if r.strip().startswith("Shown:")]
    out += ["", "## Files changed", "", *([f"- {f}" + ("" if t else " · deleted") for f, t in files.items()] or ["None."])]
    path = os.path.join(drive.report(lead, k), drive.REPORT)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    registry.write_whole(path, "\n".join(out) + "\n")
    return path


def close(nn: str) -> int:
    """Proves session NN's finish lines, then writes its answer and its report; 0 once every line holds."""
    if why := refusal(nn):
        print(f"Nothing was closed. {why}")
        return 1
    lead, k, planned = reader(nn)
    tool, files = page.tool("proven"), wrote(nn)
    runs = {"all": tool.kept_runs(), "mine": tool.runs_of(nn), "lanes": tool.lanes(), "changed": own_changes(files)}
    rows, read = missions.objectives_text(checklist(nn)).split("\n"), []
    for i, _, under in missions.objectives(rows):
        for row in (r for r in under if r.strip().startswith("Run:")):
            state, why, said = line(row, nn, tool, runs)
            read.append((i, state, why, said))
            print(f"{state} · {why}" + (f", it printed: {said}" if state == "red" else "") + f" · {rows[i][6:]}", flush=True)
    # Read last: a line's own command may have just run one.
    owed = [] if tested(nn) else ungreen(nn, files, tool)
    for one in owed:
        print(f"not green · {one}")
    if owed or any(state == "red" for _, state, *_ in read):
        print("Nothing was closed. Fix each line red or not green, then run this again."
              + ("" if planned else f" One you cannot fix → end your turn on \"Wait: session {lead} answers <what blocks you>.\""))
        return 1
    # A mission written the old way had its session write its report: that one stands.
    path = os.path.join(registry.folder(nn), drive.REPORT)
    if not os.path.isfile(path):
        path = report(nn, lead, k, rows, read, files, "" if planned else asked(nn))
    who = "my team's lead" if planned else "my launcher"
    if any(state != "holds" for _, state, *_ in read):
        print(f"Nothing was closed. Session {lead} reads the lines marked its lead's. Your work is done: end your turn on "
              f"\"Wait: session {lead}, {who}, checks {k}. Its report: `{os.path.relpath(path, registry.ROOT)}`.\"")
        return 1
    answer = os.path.join(registry.folder(lead), "answers", f"{k}.md")
    os.makedirs(os.path.dirname(answer), exist_ok=True)
    registry.write_whole(answer, "\n".join([
        f"# Holds: its own proofs pass · read to {time.strftime('%Y-%m-%dT%H:%M:%S')}", "## Your moves",
        *(f"- {rows[i][6:]} {why[0].upper()}{why[1:]}." for i, _, why, _ in read)]) + "\n")
    drive.keep(lead, k, nn)
    print(f"Every line of {k} holds. Your work is kept for session {lead}, {who}. "
          "Call the Skill tool with `9-stop` now: your stop wakes that session, which reads your report.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="mission-close.py", description=__doc__, epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("number", metavar="NN", type=lambda n: f"{int(n):02d}")
    sys.exit(close(ap.parse_args().number))
