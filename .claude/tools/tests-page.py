#!/usr/bin/env python3
"""tests-page.py — a session's Tests tab, at /p/tests/NN: every test run on this Mac, live.

It draws as the locked prototypes tests-tab-plain g7 v1 and
tests-tab-states g3 v1. Top to bottom: the day's proofs in one line,
their minutes, greens, and minutes run past a first red; what runs, and
where, as a white table, page rule 65: the session's runs still going,
else its newest, every other session's run still going, its push and the
newest push on record, on GitHub, the newest deploy, each with its mark,
its start, so far and usually, page rule 59, "unknown" when no usual time
is kept; every red's own words, each red part and each failing test of
it; a run with no verdict, said so; a step not ready, in the proof's
words, never red; each red push's failed checks, a red deploy's error, a
running deploy's checks so far; then each open run on its own clock. A
measurement shows its safety checks, each lane one row, its parts under
it, opened on a press, band 00 starting, consoles and screens; a push's
proof shows each step its own row, its real tests on their test copy, a
part kept green from an earlier proof drawing no bar. Rows overlapping in
time run together; the row running now is lit, page rule 60. Beside a
row's bar sit only signs, ✕ and ▲, page rule 64; an opened part says its
time, and a slow part its slow file. Everything else the table shows
running, but a run of one test, draws a bar too, all in one box with the
clocks: each push GitHub checks, on its own clock, its checks one lane;
then every deploy on one clock, a row each, its place, its time so far
and its usual time under its name. A run of one test has its row alone.
A running bar's ▲, or a running row's, shows once it runs past twice its
usual time. Runs of one test waiting fold into one line under the table.
Below, every older red no later run passed again, file by file, of any
day, another's folded into one line; then every earlier run of today,
folded under Earlier today: each big run, each small run red or with no
result kept, the rest as one count of what still fails, page rule 55,
then whether 1100 restarted.

Under the table and its words, the session's shells running now, each
its plain name, its command whole under it, its start and time so far: a
background shell, a command of its turn, its hidden browser, one left
running by an earlier session of its seat, said stopped. A background
shell that ended joins Earlier today, how it ended beside it; one of
this session's own that crashed reads red up top until a shell of its
name starts again. A session with shells and no test still has its tab.

Every name is the tab's fixed one, what_of()'s, and every place one of
six words, where_of()'s, page rule 67: This Mac, Test copy, Deploy copy,
GitHub, My server, Laptop stand-in. Each clock's name says its place
after it, dim. Nothing runs past the tab's edge, page rule 68: a table
wider than the tab shades each side hiding more, and a bar's words that
fit on neither side of it sit under it, tests.js's.

A run that is not the tab's own says whose after its name, as a tag in
the page's colours turned over, page rule 66, tag()'s: another
session's; an earlier session of this seat, which this tab still shows;
another seat's ended session, whose red still standing shows on every
tab; a session with no number; or mine, in Terminal, which shows on
every tab. None reads as no one's. The tab's own run wears none.

A run's session is the one that started it, kept from its start, never
guessed from what runs now: owned() reads it from the Claude pid or the
seat the run kept, against HOLDERS, every session that held a seat, and
when it claimed. A number claimed again claims none of its runs: they
stay its earlier session's.

Each kind of run is read where it is already written:
  the whole test run, and a laptop deploy's `--before-deploy` run: its
      folder, as the project's whole test run writes it: run.log, lanes,
      session, exit, pid, and each part's NNN.log, where a file cancelled
      at its time limit is a `not ok` line under `# fail 0`;
  a run through code/checks/test-limit.ts, a quick check of test files, a
      program's test group, or a deploy's gate: the limit's log, one line
      as each waits, starts and ends;
  a kept run, a backend's runner src/run/test.ts started by itself, or
      the limit's `kept`: the limit's log too, one `kept` line as it ends,
      its seconds and its own pid on it;
  a tool's test file, through .claude/tools/tool-tests.py: its log beside
      its turn, one line as each ends;
  a deploy to my server: each run's log in its folder of
      .claude/state/deploy/, as the deploy skill keeps it: one row per
      check, PASS or FAIL, one per gate, then its end, `Release … runs.`
      or its first error, and its exit, the skill's own last line; and
      its door's words, door.log or a later try's door-N.log, while it
      waits there or once refused;
  a push on its way out, its scan, lint and push: SHIPS, hooks/8-ship.py's
      line as it starts and as it lands or is refused. One that landed
      draws nowhere: its line only sets the next one's usual time. One
      refused stays until its session's next push starts;
  a run in a scratch folder outside the project: its limit line, drawn
      under its folder's name, never a red of the project's;
  each of them while it runs or waits, a run started with plain
      `node --test`, around the limit, and a tool's test file started by
      itself, outside its turn: 1100's process list, ports.PROCESSES.
A run keeps its Claude pid: its process's nearest ancestor named claude
while it runs, its line's once it ended. A limit run whose start has no
end, its process gone, ended with no verdict: its lock went with it. A
whole run whose proof's record is no longer kept draws as that proof.

A run around the limit or outside its turn leaves no line, so its ending
is never known. Once its process is gone, it stays listed as ended so,
result not kept, from SEEN: what this 1100 saw run. A kept run is in SEEN
too while it runs: its line, by its pid, takes its place once it ends;
with none, its process killed, its result reads not kept. A deploy's log names no
session: its session is the one DEPLOYED saw run it, as this 1100 saw
it, its seat and Claude pid kept in its folder's `session` file, which a
restart of 1100 reads back. A test copy being made shows from its own process: in its proof's
row, or as a row of its own with no proof above it. Three blind spots
stay, and nothing guesses past them: a run shorter than one look, three
seconds, is never seen at all; a restart of 1100 forgets every other
thing it saw; and a deploy that ran whole while 1100 was down keeps no
session. A session that claimed a seat and ended while 1100 was down is
in no HOLDERS: its runs read an ended session's.

Every time is read from the run itself: a part's start and end from its
run's run.log, a step's from the proof's standing, a test file's from
its limit or tool line. A usual time is its kind's last green run's: a
red run can end at once, its servers down, and say nothing of how long
it takes. Slow: past twice its usual. A slow part's slow file is the one
past twice its own time in the run before, by each part's <n>.times.

The push's watch, tools/push-watch.py, keeps nothing of its wait, so
GITHUB asks GitHub itself, through gh, on its own thread, every 10
seconds at most, never on a draw: each push a watch waits on, under the
session its words name, and the newest push the remote branch's reflog
names, until its checks end. A push's usual
time is the newest earlier commit's whose every check passed, measured
once: when GitHub has named a check past the first it starts on every
push, first_wave()'s. Before then the push shows none, and after it
never moves: a push changing no code once lent its 16 seconds to the
first seconds of one that takes 10 minutes.

No draw reads the clock: each instant goes as its epoch, and the page's
own script, .claude/pages/scripts/tests.js, ticks each time so far and
lays each bar on the clock. 1100 loads the script by page.TAB_KINDS; home
asks tab().

Imported, never run.
"""

import calendar
import fnmatch
import functools
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import live  # noqa: E402
import page  # noqa: E402
import ports  # noqa: E402
import project  # noqa: E402
import reader  # noqa: E402
import serve  # noqa: E402
import wake  # noqa: E402

ROOT = page.registry.ROOT
# Every whole run's folder, as whole-test-run.ts names its place.
HOME_LOGS = "/tmp/whole-test-run"
LOGS = os.environ.get("WHOLE_TEST_RUN_LOGS", HOME_LOGS)
# The limit's log, test-limit.ts's; the turn tool-tests.py takes, and its log beside it.
LIMIT_LOG = os.path.join(os.environ.get("TEST_LIMIT_DIR", "/tmp/test-limit"), "log")
TURN = os.environ.get("TOOL_TESTS_TURN", "/tmp/tool-tests.turn")
TOOL_LOG = os.path.splitext(TURN)[0] + ".log"
# Every proof's run folder, as code/checks/proof.ts keeps it, each with its standing.json.
PROOFS = os.path.join(ROOT, ".claude", "state", "proof", "runs")
HOME = {"LIMIT_LOG": LIMIT_LOG, "TOOL_LOG": TOOL_LOG, "TURN": TURN, "PROOFS": PROOFS}
# Slow: this many times its usual.
TIMES = 2
# A run with no usual time kept reads late this many seconds in.
LATE_UNKNOWN = 10 * 60
# A batch ends after this many idle seconds: ten minutes with no test of its session running.
GAP = 600

# A run's folder: its start, on this Mac's clock.
STAMP = re.compile(r"\d{4}-\d\d-\d\d-\d\d-\d\d-\d\d")
START = re.compile(r"^start · (.+) · (\d\d:\d\d:\d\d)$")
END = re.compile(r"^(green|red|stopped) *· (.+?) · (\d+)s(?: · (.*))?$")
VERDICT = re.compile(r"^\d+ parts, in \d+ minutes, as .+\.$")
WAIT = re.compile(r"^test-limit: .*? (waits (?:on|for) .+?)(?:: (.*))?\.?$")
# A lane's line in a run's lanes file, its name as whole-test-run.ts's
# LANE_NAMES writes it. A run kept before then names its lanes by number.
LANE = re.compile(r"^lane: (.+)$")
OLD_LANE = {"lane 1": "on band 00's servers", "lane 2": "each with its own database"}
# A part a deploy waits for: its run, --before-deploy, holds these alone.
DEPLOY_PART = re.compile(r" (test:real|looks|build)$")
# A node test file's top-level failure, in a part's log, and what it says.
NOT_OK = re.compile(r"^not ok \d+ - (.+)$")
DURATION = re.compile(r"^\s+duration_ms: ([\d.]+)")
FAILURE = re.compile(r"^\s+failureType: '(\w+)'")
CANCELLED = {"testTimeoutFailure": "cancelled at its time limit", "cancelledByParent": "cancelled"}

# The limit's log: each line's time, then its words. Its run's own words,
# as the limit names it, end the line or sit before its reading.
LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) · (.*)$")
WHO = re.compile(r"(session \d\d|a session with no number, pid \d+|a run under no session, pid \d+), in (\S+)")
ENDS = re.compile(r"^ends · .+? · (exit \S+|SIG[A-Z0-9]+) · claude (\d*) · (.+?) · node (.*)$")
# A kept run's one line, as it ends: its exit, its seconds, its seat's Claude pid, its own pid.
KEPT_END = re.compile(r"^kept · .+? · (exit \S+) · (\d+)s · claude (\d*) · pid (\d+) · (.+?) · node (.*)$")
# The limit's cut of a process of a run, logged before its run's end: past
# its own --test-timeout and margin, or still running as its run ended.
CUTS = re.compile(r"^cuts · .+? · pid (\d+) · ")
CUT = "cut off at its time limit"
# A tool test file's end, tool-tests.py's line.
TOOL_END = re.compile(r"^(\d+) · (green|red) · (\S+) · (\d+)s · claude (\d*) · pid (\d+)$")
TEST_FILE = re.compile(r"(\.test\.[cm]?[jt]sx?|-test\.py)$")

# A whole run's card name, by its kind.
NAMES = {"whole": "the whole test run", "deploy": "a laptop deploy's test gates"}
AROUND = ", around the limit"
NOT_KEPT = "ended around the limit, result not kept"
# A tool's test file started by itself, never through tool-tests.py.
OUTSIDE = ", outside its turn"
NOT_KEPT_OUTSIDE = "ended outside its turn, result not kept"
# A kept run killed past its own end: its line never came.
NOT_KEPT_KILLED = "killed before its end, result not kept"
# Each run around the limit this 1100 saw, by its pid and its start, as ps
# says it, to the test it drew. The newest this many are kept.
SEEN: dict = {}
KEPT = 200
# When this 1100 started, as its epoch: what SEEN held before then went with
# the 1100 before it. Read once, as it loads, never on a draw.
STARTED = int(time.time())

# A deploy to my server: each run's log, as the deploy skill keeps it, in
# its folder here. Its lines this tab reads: its command, each check, each
# gate, its release, its first error, and its exit, the skill's own last line.
DEPLOYS = os.path.join(ROOT, ".claude", "state", "deploy")
RUN_LOG = re.compile(r"^run-(\d+)\.log$")
DEPLOY_LINE = re.compile(r"^(?:\$ node \S*deploy\.ts .+|(?:PASS|FAIL) .+|Gate .+: [\d.]+ s|Release \S+ runs\."
                         r"|Error: .+|deploy exit \d+|A gate failed\..*)$")
COMMAND = re.compile(r"^\$ node \S*deploy\.ts (\S+)")
CHECK = re.compile(r"^(PASS|FAIL) ([^:]+)(?:: (.*))?$")
# The checks that read this Mac's and my server's setup, never the code: the
# deploy skill's Step 2. One failing reads not ready, never red.
SETUP = {"login answers", "no other deploy", "gate ports free", "server answers",
         "the lists match"}
GATE = re.compile(r"^Gate (.+): ([\d.]+) s$")
# What this 1100 saw of each deploy while it ran, by its log: its session,
# its start and its pid. A restart of 1100 forgets it.
DEPLOYED: dict = {}
# Each deploy log's lines this tab reads, and how far it read: a log runs
# to 44,000 lines, and grows while its deploy runs.
READ_SO_FAR: dict = {}

# A push a watch waits on: its tool, whose words name the commit and the
# session, and the remote branch's reflog, which names each push and its instant.
WATCH = "push-watch.py"
PUSHES = os.path.join(ROOT, ".git", "logs", "refs", "remotes", "origin", project.BRANCH)
HOME["PUSHES"] = PUSHES
PUSH = re.compile(r"^[0-9a-f]{40} ([0-9a-f]{40}) .*? (\d+) [+-]\d{4}\tupdate by push")
# GitHub's checks of one commit, and of the commits before it, in one ask.
QUERY = ("query($owner:String!,$name:String!,$sha:GitObjectID!){repository(owner:$owner,name:$name){"
         "object(oid:$sha){... on Commit{history(first:30){nodes{oid checkSuites(first:10){nodes{status app{slug} "
         "checkRuns(first:100){nodes{name status conclusion startedAt completedAt}}}}}}}}}}")
# Each push's own seconds on this Mac, its scan, lint and push, as
# hooks/8-ship.py keeps them: one line as it starts, one as it ends.
SHIPS = os.path.join(ROOT, ".claude", "state", "8-ship", "ships")
HOME["SHIPS"] = SHIPS
SHIP = re.compile(r"^(starts|pushed \S+|refused) · (?:(\d+)s · )?session (\S+) · pid (\d+)(?: · (.+))?$")
# A push's start with no end is drawn this many seconds at most: its pid may be another's by then.
SHIP_LIMIT = 600
GREEN, NO_COUNT = {"SUCCESS"}, {"SKIPPED", "NEUTRAL", "STALE"}
ASKED = 8  # seconds gh has to answer
# gh, by its own path: 1100 runs with no Homebrew on its PATH.
GH = "/opt/homebrew/bin/gh"


def place(name: str) -> str:
    """One of this Mac's logs, or, while the whole runs sit in a made-up
    place, its stand-in beside them: a made-up world reads none of this
    Mac's runs, nor its proofs."""
    path = globals()[name]
    if LOGS == HOME_LOGS or path != HOME[name]:
        return path
    return os.path.join(os.path.dirname(LOGS), "proofs" if name == "PROOFS" else os.path.basename(path))


def processes() -> dict:
    """Every process, as 1100 last read the list: none read by a tool run alone."""
    return ports.PROCESSES.last() if ports.PROCESSES.running() else {}


def text(path: str, name: str = "") -> str:
    try:
        with open(os.path.join(path, name) if name else path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def alive(pid: str) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError):
        return False


def proof_gone(s: dict) -> bool:
    """A proof with no end whose process is gone, or whose pid a process started after it took."""
    pid = str(s.get("pid", ""))
    if s.get("end"):
        return False
    if not alive(pid):
        return True
    seen_ = processes().get(int(pid))
    try:
        return bool(seen_) and time.mktime(time.strptime(" ".join(seen_[1].split()), "%a %b %d %H:%M:%S %Y")) \
            > int(s.get("began") or 0)
    except ValueError:
        return False


def seats() -> dict:
    """Each held session's record pid, to its number."""
    return {int(r["pid"]): nn for nn, r in page.registry.entries().items() if str(r.get("pid", "")).isdigit()}


# ---- who started each run, kept once its session ends (page rule 66) ----
#
# Every run keeps, from its start, the Claude process that started it: its
# line's `claude` pid, its folder's `session`, its proof's `above`. A seat's
# record is overwritten by its next claim, so HOLDERS keeps each session
# that held a seat: its number, its id, its pid, and its claim. A run's
# session is the one its pid belonged to when it started, never guessed
# from what runs now. Kept a week.
HOLDERS = os.path.join(ROOT, ".claude", "state", "tests-page", "holders.json")
HOME["HOLDERS"] = HOLDERS
HELD_FOR = 7 * 86400


def claim_of(record: dict) -> int:
    """A record's claim, as its epoch, or 0."""
    try:
        return int(time.mktime(time.strptime(str(record.get("claimed", ""))[:19], "%Y-%m-%dT%H:%M:%S")))
    except ValueError:
        return 0


def holders() -> list:
    """Every session that held a seat, by its claim, oldest first: HOLDERS,
    with each record held now added the first time it is seen, under its
    saved pid and its live one."""
    path = place("HOLDERS")
    try:
        book = [h for h in json.loads(text(path) or "[]") if isinstance(h, dict)]
    except ValueError:
        book = []
    known = {(h.get("nn"), h.get("sid"), h.get("pid")) for h in book}
    live_ = page.registry.claude_records() if ports.PROCESSES.running() else {}
    added = []
    for nn, r in page.registry.entries().items():
        sid = str(r.get("session_id", ""))
        pids = {int(r["pid"])} if str(r.get("pid", "")).isdigit() else set()
        pids |= {int(live_[sid]["pid"])} if sid in live_ and str(live_[sid].get("pid", "")).isdigit() else set()
        added += [{"nn": nn, "sid": sid, "pid": pid, "since": claim_of(r)} for pid in sorted(pids)
                  if sid and (nn, sid, pid) not in known]
    if added:
        newest = max(h["since"] for h in book + added)
        book = [h for h in book if h.get("since", 0) > newest - HELD_FOR] + added
        page.registry.write_whole(path, json.dumps(book) + "\n")
    return sorted(book, key=lambda h: h.get("since", 0))


def holder(book: list, at: int, *, pid: int = 0, nn: str = "") -> dict:
    """The session that held `pid`, or seat `nn`, when a run started at
    `at`: the newest claim at or before it. None when none did."""
    found = [h for h in book if (not pid or h.get("pid") == pid) and (not nn or h.get("nn") == nn)
             and h.get("since", 0) <= at]
    return found[-1] if found else None


def started_by(t: dict, book: list, held: dict) -> dict:
    """The session that started a run, from what the run kept at its
    start: its Claude pid, its proof's ancestors, else its seat's number.
    A seat's number with no claim known before the run is an earlier
    session of that seat. None for a run no numbered session started."""
    for pid in ([t["claude"]] if t.get("claude") else []) + list(t.get("pids") or []):
        if found := holder(book, t["at"], pid=pid):
            return found
    # Still running under its Claude process: that process's session now,
    # though it started it in the seconds before its claim.
    if t["kind"] in ("running", "waiting") and t.get("claude"):
        if found := holder(book, 2 ** 62, pid=t["claude"]):
            return found
    # A shell read from its session's transcript names that session's id.
    if t.get("sid") and (found := next((h for h in reversed(book) if h.get("sid") == t["sid"]), None)):
        return found
    seat = t.get("seat") or (t["owner"] if t["owner"] and not t.get("claude") else "")
    if not seat:
        return None
    found = holder(book, t["at"], nn=seat)
    if found and (not t.get("claude") or found["pid"] == t["claude"]):
        return found
    return {"nn": seat, "sid": "", "pid": t.get("claude") or 0, "since": 0}


def owned(found: list) -> None:
    """Each run's session, `by`, as started_by() reads it; its `owner`, its
    seat's number while that session still holds it; `nobody` for one no
    session started, which I ran in Terminal."""
    book = holders()
    held = {nn: str(r.get("session_id", "")) for nn, r in page.registry.entries().items()}
    for t in found:
        by = started_by(t, book, held)
        t["by"] = by
        t["owner"] = by["nn"] if by and by["sid"] and held.get(by["nn"]) == by["sid"] else None
        t["nobody"] = by is None and not t.get("claude") and not t.get("pids") and not t.get("stopped")


def tag(t: dict, nn: str) -> str:
    """Whose a run is, as tab NN says it: "" for its own; another
    session's; an earlier session of this seat; an ended session's; a
    session with no number; or mine, in Terminal. Never no one's."""
    if t.get("stopped"):
        return f"{t['stopped']}'s, stopped"
    by = t.get("by")
    if by:
        if t["owner"] == nn:
            return ""
        if t["owner"]:
            return f"session {t['owner']}'s"
        return f"earlier session {by['nn']}'s" if by["nn"] == nn else f"session {by['nn']}'s, ended"
    if t.get("claude"):
        return "a session with no number" if alive(t["claude"]) else "an ended session's"
    return "an ended session's" if t.get("pids") else "you, in Terminal"


def test(name: str, kind: str, group: str, owner, at: int, **more) -> dict:
    """One test at its newest state: failed, running, passed or waiting."""
    return {"name": name, "kind": kind, "group": group, "owner": owner, "at": at, "seconds": None,
            "since": None, "asked": None, "usual": None, "why": "", "children": [], "nobody": False, **more}


# ---- the whole test run, from its folder ----

def runs(nn: str = "") -> list:
    """Every whole run's folder, oldest first: session NN's alone when named."""
    try:
        names = sorted(n for n in os.listdir(LOGS) if STAMP.fullmatch(n))
    except OSError:
        return []
    found = [os.path.join(LOGS, n) for n in names]
    if not nn:
        return found
    # Session NN, as its record stands: its number and its record's pid, so
    # a number used again claims none of the runs before it.
    mine = page.registry.entries().get(nn)
    owner = [nn, str(mine.get("pid", ""))] if mine else None
    return [f for f in found if owner and text(f, "session").split() == owner]


def began(folder: str) -> int:
    """A run's folder made, as its epoch: the run's start, or its wait's."""
    return int(time.mktime(time.strptime(os.path.basename(folder), "%Y-%m-%d-%H-%M-%S")))


def read(folder: str) -> dict:
    """One run, as its folder says it: its lanes, each part's start and
    end, its waits, its verdict, and whether it ended or is gone."""
    lines = text(folder, "run.log").splitlines()
    lanes, at = [], None
    for line in text(folder, "lanes").splitlines():
        if name := (m.group(1) if (m := LANE.match(line)) else OLD_LANE.get(line)):
            at = name
            lanes.append((name, []))
        elif line:
            if at is None:
                lanes.append(("", []))
                at = ""
            lanes[-1][1].append(line)
    since, ended, waits = {}, {}, []
    day = began(folder)
    for line in lines:
        if m := START.match(line):
            # A start's clock time, on its folder's day, or the next once past midnight.
            start = int(time.mktime(time.strptime(f"{os.path.basename(folder)[:10]} {m.group(2)}",
                                                  "%Y-%m-%d %H:%M:%S")))
            since[m.group(1)] = start + (86400 if start < day - 60 else 0)
        elif m := END.match(line):
            ended[m.group(2)] = (m.group(1), int(m.group(3)), m.group(4) or "")
        elif m := WAIT.match(line):
            waits.append(m)
    exit = text(folder, "exit").strip()
    return {"folder": folder, "lines": lines, "lanes": lanes, "since": since, "ended": ended,
            "waits": waits, "exit": exit, "verdict": next((x for x in lines if VERDICT.match(x)), ""),
            "gone": not exit and not alive(text(folder, "pid").strip()), "began": day}


def parts(run: dict) -> list:
    """Every part of a run, as (lane, name): its lanes file's, else its log's."""
    if run["lanes"]:
        return [(lane, name) for lane, names in run["lanes"] for name in names]
    return [("", name) for name in dict.fromkeys([*run["since"], *run["ended"]])]


def shaped(run: dict) -> str:
    """Which shape a run draws in: ended, waiting or running."""
    if run["exit"] or run["gone"]:
        return "ended"
    return "waiting" if not run["since"] and run["waits"] else "running"


def kind_of_run(run: dict) -> str:
    """A laptop deploy's run, its parts a deploy's alone, or the whole test run."""
    names = [n for _, n in parts(run)]
    return "deploy" if names and all(DEPLOY_PART.search(n) for n in names) else "whole"


def failures(log: str) -> list:
    """Each test file or test a part's log says failed, as a failed test:
    a file cut off at its time limit reads `# fail 0`, yet failed."""
    out, cur = [], None
    for line in text(log).splitlines():
        if m := NOT_OK.match(line):
            cur = test(m.group(1), "failed", "", None, 0, why="failed")
            out.append(cur)
        elif cur is not None and line.startswith(" "):
            if m := DURATION.match(line):
                cur["seconds"] = round(float(m.group(1)) / 1000)
            elif m := FAILURE.match(line):
                cur["why"] = CANCELLED.get(m.group(1), "failed")
        else:
            cur = None
    return out


def whole(folder: str, owner, last: dict) -> dict:
    """One whole run as one test of its branch: its parts, each a test,
    under its lanes, each part's usual time its last green run's in `last`."""
    run = read(folder)
    shape = shaped(run)
    lanes = []
    for lane, names in (run["lanes"] or [("", [n for _, n in parts(run)])]):
        rows = []
        for name in names:
            t = test(name, "waiting", "", owner, 0, usual=last.get(name), began=run["since"].get(name))
            if name in run["ended"]:
                state, seconds, rest = run["ended"][name]
                t.update(kind={"green": "passed", "red": "failed"}.get(state, "waiting"), seconds=seconds)
                if state == "stopped":
                    t["why"] = "stopped at the run's first red"
                if state == "red":
                    t["children"] = failures(rest)
            elif name in run["since"] and shape == "running":
                t.update(kind="running", since=run["since"][name])
            elif name in run["since"]:
                t["why"] = "started, never ended"
            # Once the run ended, a part it never ran waits on nothing.
            if shape == "ended" and t["kind"] == "waiting":
                t.update(kind="skipped", why=t["why"] or "never started")
            rows.append(t)
        lanes.append((lane, rows))
    reds = sum(1 for state, _, _ in run["ended"].values() if state == "red")
    kind = ("waiting" if shape == "waiting" else "running" if shape == "running"
            else "failed" if reds or run["gone"] or run["exit"] not in ("", "0") else "passed")
    # Its end: its last part's, once it ended.
    ends = [run["since"][n] + s for n, (_, s, _) in run["ended"].items() if n in run["since"]]
    return {**test(NAMES[kind_of_run(run)], kind, kind_of_run(run), owner, run["began"]),
            "block": "whole", "run": run, "shape": shape, "lanes": lanes, "reds": reds,
            "end": max(ends, default=run["began"]) if shape == "ended" else None}


def wholes(seated: dict) -> list:
    """Every whole run a session holds, its number on it, oldest first:
    each part's usual time is its last green run's before it."""
    out, last = [], {}
    for folder in runs():
        number, _, pid = text(folder, "session").strip().partition(" ")
        owner = seated.get(int(pid)) if pid.isdigit() else None
        # Its session, as its folder kept it from its start: owned() reads whose it is.
        out.append({**whole(folder, owner if owner == number else None, dict(last)),
                    "claude": int(pid) if pid.isdigit() else 0, "seat": number})
        for line in text(folder, "run.log").splitlines():
            if (m := END.match(line)) and m.group(1) == "green":
                last[m.group(2)] = int(m.group(3))
    return out


# ---- the proof, from its standing ----

def standings() -> list:
    """Every proof's standing, oldest first, as code/checks/proof.ts writes it
    in its run's folder: a proof before it wrote one has none."""
    out = []
    try:
        names = sorted(n for n in os.listdir(place("PROOFS")) if STAMP.fullmatch(n))
    except OSError:
        return []
    for name in names:
        file = os.path.join(place("PROOFS"), name, "standing.json")
        try:
            said = json.loads(text(file) or "null")
        except ValueError:
            continue
        if isinstance(said, dict) and isinstance(said.get("steps"), list):
            out.append({**said, "file": file})
    return out


def proofs(seated: dict, found: list) -> tuple:
    """Every proof, each a test of its own, its session the nearest of its
    ancestors a session's record names; each whole run it ran nested in
    its step, out of `found`. (The proofs, the whole runs left.) A step's
    usual time is its last green run's, in the proofs before it; a step
    kept green from the last proof never sets one."""
    by_folder = {w["run"]["folder"]: w for w in found if w.get("block") == "whole"}
    taken, out, usual = set(), [], {}
    for s in standings():
        owner = next((seated[p] for p in s.get("above", []) if p in seated), None)
        end = s.get("end")
        gone = proof_gone(s)
        steps = []
        for raw in s["steps"]:
            step = proof_step(raw, owner, usual)
            if (folder := raw.get("folder")) in by_folder:
                taken.add(folder)
                step["whole"] = by_folder[folder]
            if gone and step["kind"] in ("running", "waiting"):
                step.update(kind="skipped", since=None,
                            why="never ended" if step["kind"] == "running" else "never started")
            steps.append(step)
        for raw in s["steps"]:
            if raw.get("state") == "green" and not raw.get("kept") and raw.get("seconds") is not None:
                usual[raw["name"]] = raw["seconds"]
        kind = ("passed" if end == "green" else "notready" if end == "not ready" else
                "failed" if end == "red" or gone else "running")
        # What its counts count: each Lint line, each part of a whole run it ran, each other step.
        rows = []
        for st in steps:
            rows += st["lines"] or (flat([st["whole"]]) if st.get("whole") else [st])
        # A proof gone with no end ended when its files last moved: its
        # standing, or the run.log of a whole run it ran, written later.
        ended = s.get("ended") or (max(int(os.path.getmtime(p)) for p in [
            s["file"], *(os.path.join(r["folder"], "run.log") for r in s["steps"]
                         if r.get("folder") and os.path.exists(os.path.join(r["folder"], "run.log")))])
            if gone else None)
        # Its real tests' step runs with no run folder yet: its test copy is being made.
        making = any(r.get("name") == REAL_STEP and r.get("state") == "running" and not r.get("folder")
                     for r in s["steps"])
        # Making it, it may wait for a slot: test-copy.ts says so in its step's log, as its last line.
        slot = making and kind == "running" and not gone and (text(
            os.path.dirname(s["file"]), REAL_LOG).rstrip().splitlines() or [""])[-1] == SLOT_WAIT
        out.append({**test("the proof", "waiting" if slot else kind, "proof", owner, int(s.get("began") or 0),
                           nobody=owner is None, why="waits for a test copy slot: two run already" if slot else ""),
                    "making": making, "measure": measured(s["steps"]),
                    "pids": [p for p in s.get("above", []) if isinstance(p, int)],
                    "block": "proof", "steps": steps, "lanes": [("", rows)], "gone": gone, "said": end or "",
                    "end": ended})
    return out, [w for w in found if w.get("block") != "whole" or w["run"]["folder"] not in taken]


def measured(steps: list) -> bool:
    """Whether a proof is a measurement, run on my word with --measure: its
    secrets scan, Lint lines and whole test run, which a push's proof and a
    deploy's door never run. proof.ts writes no mode, only its steps."""
    return any(str(s.get("name", "")) in ("the secrets scan", "the whole test run") or s.get("lines")
               for s in steps)


# A step's state, as the proof writes it. "not ready" names setup trouble, never a red.
STEP_KIND = {"waiting": "waiting", "running": "running", "green": "passed", "red": "failed", "skipped": "skipped",
             "not ready": "notready"}


def proof_step(raw: dict, owner, usual: dict) -> dict:
    """One step of a proof, or one of its Lint lines, as a test: what it said,
    or what it waits on, its time, and a kept green's word."""
    kind = STEP_KIND.get(raw.get("state"), "waiting")
    began = raw.get("began")
    why = (f"waits for {raw['waits']}" if raw.get("waits") else raw.get("said")
           or ("kept green" if raw.get("kept") else ""))
    t = test(str(raw.get("name", "")), kind, "proof", owner, began or 0,
             usual=None if raw.get("kept") else usual.get(raw.get("name")), why=why,
             since=began if kind == "running" else None,
             seconds=raw.get("seconds") if kind in ("passed", "failed") and not raw.get("kept") else None)
    t["lines"] = [proof_step(r, owner, {}) for r in raw.get("lines") or []]
    # Each part it kept green, proof.ts's keptParts: its name, and when its green was earned.
    t["kept_parts"] = [k for k in raw.get("keptParts") or [] if isinstance(k, dict) and k.get("name")]
    return t


# ---- a run through the limit, a tool's test file, and one around the limit ----

def limit_lines() -> list:
    """The limit's log, each line as (epoch, its words, its run's name, its folder)."""
    out = []
    for line in text(place("LIMIT_LOG")).splitlines():
        if not (m := LINE.match(line)):
            continue
        who = WHO.findall(m.group(2))
        name, at = who[-1] if who else ("", ".")
        out.append((int(time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))), m.group(2), name, at))
    return out


def named(words: list, at: str, root: str = "") -> tuple:
    """What a limit or kept run is, from its node arguments: (its branch, its
    name), or None for the whole test run, which its folder draws. Its files
    are named from the project's root: two programs each hold a
    src/base/busy.test.ts, and each keeps its own usual time."""
    if any(w.endswith("whole-test-run.ts") for w in words):
        return None
    files = [os.path.normpath(os.path.join(at, w)) for w in words if TEST_FILE.search(w) and "*" not in w]
    if "project-deploy-" in root:
        return "deploy", f"{at} gate"
    return ("files", ", ".join(files)) if files else ("programs", at)


def ran_files(words: list, at: str) -> dict:
    """What a limit or kept run was given, from its node arguments: `ran`,
    each test file and wildcard, from the project's root, and whether a
    name pattern `narrowed` it to some of their tests."""
    return {"ran": [os.path.normpath(os.path.join(at, w)) for w in words if TEST_FILE.search(w)],
            "narrowed": any(w.startswith("--test-name-pattern") or w == "--test-only" for w in words)}


WILD = re.compile(r"[*?]|[!@]\(")


@functools.lru_cache(maxsize=1024)
def wildcard(glob_: str):
    """A run's wildcard as the shell-like runner reads it, `**`, `*`, `?`,
    `@(a|b)` and `!(a|b)` alike, as a pattern over a whole path."""
    out, i = "", 0
    word = lambda s: re.escape(s).replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
    while i < len(glob_):
        if glob_[i] in "!@" and glob_[i + 1:i + 2] == "(" and (end := glob_.find(")", i)) > 0:
            names = "|".join(word(n) for n in glob_[i + 2:end].split("|"))
            rest = glob_[end + 1:].partition("/")[0]
            out += (f"(?:{names})" if glob_[i] == "@" else f"(?!(?:{names}){word(rest)}(?:/|$))[^/]*")
            i = end + 1
        elif glob_.startswith("**/", i):
            out, i = out + "(?:[^/]+/)*", i + 3
        else:
            out, i = out + word(glob_[i]), i + 1
    return re.compile(out + r"\Z")


def opened_files(ran: list) -> list:
    """Each test file a run was given, its wildcards opened on disk."""
    out = []
    for one in ran:
        wild = WILD.search(one)
        if not wild:
            out.append(one)
            continue
        base = os.path.dirname(one[:wild.start()])
        want = wildcard(one)
        for folder, inner, names in os.walk(os.path.join(ROOT, base)):
            inner[:] = [d for d in inner if d != "node_modules"]
            rel = os.path.relpath(folder, ROOT)
            out += [f for n in sorted(names) if want.match(f := os.path.normpath(os.path.join(rel, n)))]
    return out


def elsewhere(root: str) -> bool:
    """Whether a run's project folder is neither this project nor a deploy's
    own copy of it: a trial in a scratch folder, whose red is no red of the
    project's files, and never drawn."""
    here = os.path.realpath(root or ROOT)
    return here != os.path.realpath(ROOT) and "project-deploy-" not in here


def who_of(name: str, seated_by_nn: dict) -> str:
    """A limit run's session number, from its name in the log, while that number is held."""
    m = re.fullmatch(r"session (\d\d)", name)
    return m.group(1) if m and m.group(1) in seated_by_nn else None


def ended_limit(lines: list, seated: dict, live_names: set) -> list:
    """Each limit run that ended, by its `ends` line, and each whose start
    has none, its process gone. The log before its first `ends` line kept
    no end at all, so its starts say nothing of one."""
    first = next((i for i, (_, words, _, _) in enumerate(lines) if words.startswith("ends · ")), len(lines))
    by_nn = {nn: pid for pid, nn in seated.items()}
    open_, out = {}, []
    # Each run the limit cut a process of, by its name, to the pid that logged it.
    cut: dict = {}

    def kept_who(name: str, claude: str = "") -> dict:
        """What the limit's line kept of who started its run: its seat, its Claude pid."""
        seat = re.fullmatch(r"session (\d\d)", name)
        bare = re.fullmatch(r"a session with no number, pid (\d+)", name)
        return {"seat": seat.group(1) if seat else "",
                "claude": int(claude) if claude else int(bare.group(1)) if bare else 0}

    def died(at: int, name: str, folder: str) -> None:
        out.append(test(f"a run in {folder}", "failed", "files" if folder == "." else "programs",
                        who_of(name, by_nn), at, why="ended with no verdict: its process is gone",
                        nobody=not name.startswith("session "), **kept_who(name)))

    def scratch(t: dict, root: str) -> dict:
        """A run in a folder outside the project, a trial's: named by its
        folder, and never a red of the project's files."""
        return t | {"name": f"a run in {root.rstrip('/')}", "elsewhere": True}

    for i, (at, words, name, folder) in enumerate(lines):
        if words.startswith("starts"):
            if name in open_ and open_[name][2] > first:
                died(open_[name][0], name, open_[name][1])
            open_[name] = (at, folder, i)
        elif m := CUTS.match(words):
            cut[name] = m.group(1)
        elif m := ENDS.match(words):
            how, claude, root, args = m.groups()
            start = open_.pop(name, None)
            was_cut = cut.pop(name, None) is not None
            what = named(args.split(), folder, root)
            if what is None:
                continue
            owner = seated.get(int(claude)) if claude else None
            t = test(what[1], "passed" if how == "exit 0" else "failed", what[0], owner,
                     start[0] if start else at, seconds=at - start[0] if start else None,
                     nobody=not name.startswith("session "), **kept_who(name, claude))
            t |= ran_files(args.split(), folder)
            if t["kind"] == "failed":
                t["why"] = CUT if was_cut else f"stopped by {how}" if how.startswith("SIG") else how
            out.append(scratch(t, root) if elsewhere(root) else t)
        elif m := KEPT_END.match(words):
            how, seconds, claude, pid, root, args = m.groups()
            was_cut = cut.get(name) == pid and cut.pop(name)
            what = named(args.split(), folder, root)
            if what is None:
                continue
            t = test(what[1], "passed" if how == "exit 0" else "failed", what[0],
                     seated.get(int(claude)) if claude else None, at - int(seconds), seconds=int(seconds),
                     pid=int(pid), kept=at, nobody=not name.startswith("session "), **kept_who(name, claude),
                     runner=what[0] == "programs" and any(w.endswith("src/run/test.ts") for w in args.split()))
            t |= ran_files(args.split(), folder)
            if t["kind"] == "failed":
                t["why"] = CUT if was_cut else how
            out.append(scratch(t, root) if elsewhere(root) else t)
    for name, (at, folder, i) in open_.items():
        # A run the limit named by its own pid lives while that pid does: a
        # test copy's run, under a proof, is drawn by its proof, never here.
        own = re.search(r", pid (\d+)$", name)
        if i > first and name not in live_names and not (own and alive(own.group(1))):
            died(at, name, folder)
    return out


def ended_tools(seated: dict) -> list:
    """Each tool test file that ended, by tool-tests.py's line."""
    out = []
    for line in text(place("TOOL_LOG")).splitlines():
        if m := TOOL_END.match(line):
            start, state, name, seconds, claude, pid = m.groups()
            out.append(test(name, "passed" if state == "green" else "failed", "tools",
                            seated.get(int(claude)) if claude else None, int(start), seconds=int(seconds),
                            pid=int(pid), nobody=not claude, claude=int(claude) if claude else 0))
    return out


# The proof's step that makes a test copy, then runs the real tests and looks on it.
REAL_STEP = "the real tests and looks"
# That step's log in its proof's folder, and code/checks/test-copy.ts's line while it waits for a slot.
REAL_LOG = "before-deploy.log"
SLOT_WAIT = "Two test copies run already: this one waits."


def copies(procs: dict, seated: dict) -> list:
    """Each test copy being made now with no proof above it, on my word:
    its own process, until its tests start and their run draws it. A
    proof's copy shows in its proof's row."""
    def runs(pid: int, script: str) -> bool:
        words = procs[pid][3].split()
        return first(procs[pid][3]).lower().startswith("node") and any(w.endswith(script) for w in words[1:4])

    out = []
    for pid, (_, lstart, _, _command) in procs.items():
        if not runs(pid, "host/test-copy.ts"):
            continue
        up = [p for p in ancestors(procs, pid) if p in procs]
        if any(runs(p, "host/proof.ts") for p in up):
            continue
        if any(pid in ancestors(procs, kid) and what(procs[kid][3]) in ("whole", "limit") for kid in procs):
            continue
        owner = next((seated[p] for p in up if p in seated), None)
        out.append(test("a test copy", "running", "copy", owner, utc(lstart), since=utc(lstart),
                        nobody=owner is None, claude=claude_above(procs, up)))
    return out


def claude_above(procs: dict, up: list) -> int:
    """The Claude process a run runs under, its nearest ancestor named claude, or 0."""
    return next((p for p in up if p in procs and first(procs[p][3]) == "claude"), 0)


def what(command: str) -> str:
    """Which runner a process is, by its command, or "". A runner is its
    own program, node or Python: a shell whose words start one is not."""
    words, program = command.split(), first(command).lower()
    if program.startswith("node") and any(w.endswith("test-limit.ts") for w in words[:2]) and "kept" in words[2:3]:
        return "kept"
    # The limit is read before src/run/test.ts: a backend run it holds names both.
    if program.startswith("node") and any(w.endswith("test-limit.ts") for w in words):
        return "limit"
    if program.startswith("node") and any(w.endswith("src/run/test.ts") for w in words):
        return "kept"
    if program.startswith("node") and any(w.endswith("whole-test-run.ts") for w in words):
        return "whole"
    if program.startswith("python") and any(w.endswith("tool-tests.py") for w in words) and "run" in words:
        return "tools"
    if program.startswith("node") and "--test" in words:
        return "node"
    if program.startswith("python") and next((w for w in words[1:] if not w.startswith("-")), "").endswith("-test.py"):
        return "outside"
    return ""


def first(command: str) -> str:
    """A command's program, by its file's name."""
    return os.path.basename((command.split() or [""])[0])


def utc(lstart: str) -> int:
    """ps's start, read in UTC, as its epoch."""
    return calendar.timegm(time.strptime(" ".join(lstart.split()), "%a %b %d %H:%M:%S %Y"))


def live_tests(procs: dict, seated: dict, lines: list, done: list) -> tuple:
    """Every test running or waiting now, from the process list: (the
    tests, the limit's names for its live runs). A process under another
    runner is that runner's."""
    out, names = [], set()
    kids: dict = {}
    for pid, (parent, *_rest) in procs.items():
        kids.setdefault(parent, []).append(pid)

    def below(pid: int) -> list:
        out_, todo = [], list(kids.get(pid, []))
        while todo:
            p = todo.pop()
            out_.append(p)
            todo += kids.get(p, [])
        return out_

    lost = outlived(procs)
    for pid, (_, lstart, _, command) in sorted(procs.items()):
        kind = what(command)
        up = ancestors(procs, pid)
        if pid in lost:
            # A run its watch no longer holds draws as its stopped session's, from its top process.
            if not any(p in lost for p in up):
                words = command.split()
                files = [w for w in words if TEST_FILE.search(w)]
                out.append(test(", ".join(files) or " ".join(words), "running", "files" if files else "programs",
                                None, utc(lstart), since=utc(lstart), pid=pid, stopped=lost[pid]))
            continue
        if not kind or kind == "whole" or any(what(procs[p][3]) for p in up if p in procs):
            continue
        owner = next((seated[p] for p in up if p in seated), None)
        claude = claude_above(procs, up)
        at = utc(lstart)
        words = command.split()
        if kind in ("node", "kept", "outside"):
            # Each is kept in SEEN: a kept run's line takes its place as it ends.
            files = [w for w in words if TEST_FILE.search(w) and (kind != "kept" or "*" not in w)]
            said = {"node": AROUND, "kept": "", "outside": OUTSIDE}[kind]
            name = (os.path.relpath(files[0], ROOT) if kind == "outside" and os.path.isabs(files[0])
                    else ", ".join(files) or " ".join(words))
            out.append(test(f"{name}{said}", "running", "tools" if kind == "outside" else
                            "files" if files else "programs", owner, at, since=at, pid=pid, lstart=lstart,
                            around=kind, claude=claude))
        elif kind == "limit":
            rest = words[next(i for i, w in enumerate(words) if w.endswith("test-limit.ts")) + 1:]
            rest = rest[1:] if rest[:1] in (["browser"], ["whole"]) else rest
            name = (f"session {owner}" if owner else f"a session with no number, pid {claude}" if claude
                    else f"a run under no session, pid {pid}")
            names.add(name)
            said = [(w, f) for _, w, n, f in lines if n == name]
            folder = said[-1][1] if said else "."
            deploy = any(re.search(r"deploy(-to|\.ts)\b", procs[p][3]) for p in up if p in procs)
            kind_name = named(rest[1:], folder, "project-deploy-" if deploy else "")
            if kind_name is None:
                continue
            running = any(first(procs[k][3]).startswith("node") for k in below(pid) if k in procs)
            t = test(kind_name[1], "running" if running else "waiting", kind_name[0], owner, at, claude=claude)
            if running:
                t["since"] = next((a for a, w, n, _ in reversed(lines) if n == name and w.startswith("starts")
                                   and a >= at - 1), at)
            else:
                t["asked"] = at
                t["why"] = waited(said[-1][0], name) if said else "waits to start"
            out.append(t)
        else:
            test_kid = next((k for k in below(pid) if k in procs and procs[k][3].split()
                             and TEST_FILE.search(procs[k][3].split()[-1])), None)
            if test_kid is not None:
                name = os.path.relpath(procs[test_kid][3].split()[-1], ROOT)
                out.append(test(name, "running", "tools", owner, utc(procs[test_kid][1]),
                                since=utc(procs[test_kid][1]), claude=claude))
                continue
            ended = {t["name"] for t in done if t.get("pid") == pid}
            picked = page.tool("tool-tests").pick(words[words.index("run") + 1:])[0]
            name = next((p for p in picked if p not in ended), "")
            if name:
                turn = text(place("TURN")).strip()
                out.append(test(name, "waiting", "tools", owner, at, asked=at, claude=claude,
                                why=f"waits behind {turn}" if turn else "waits its turn"))
    for t in out:
        t["nobody"] = t["owner"] is None and not t.get("stopped")
    return out, names


def outlived(procs: dict) -> dict:
    """Each live process of a run whose watch is gone, to the session its
    record names: code/checks/test-limit.ts keeps a record per run, by the
    pid of the limit or kept run watching it. A pid given to a new process
    since is no longer its run's."""
    folder = os.path.join(os.path.dirname(place("LIMIT_LOG")), "watched")
    try:
        files = os.listdir(folder)
    except OSError:
        return {}
    out = {}
    for file in files:
        writer = file.removesuffix(".json")
        if not writer.isdigit() or int(writer) in procs:
            continue
        try:
            with open(os.path.join(folder, file)) as f:
                record = json.load(f)
            for one in record["processes"]:
                live = procs.get(one["pid"])
                if live and abs(utc(live[1]) - one["start"]) <= 2:
                    out[one["pid"]] = record.get("session") or "a session"
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return out


def around(procs: dict, now: list, kept: list = ()) -> list:
    """Each run this 1100 saw that keeps no line and is gone now, as ended,
    result not kept: around the limit, outside its turn, or a kept run
    whose line never came. A pid given to a new process is its run's end.
    A kept run's line, by its pid, ending after its start, stands for it."""
    for t in now:
        if "lstart" in t:
            SEEN[(t["pid"], t["lstart"])] = t
    for key in sorted(SEEN, key=lambda k: SEEN[k]["at"])[:-KEPT]:
        del SEEN[key]
    ended = {}
    for t in kept:
        ended.setdefault(t["pid"], []).append(t["kept"])
    why = {"node": (AROUND, NOT_KEPT), "kept": ("", NOT_KEPT_KILLED), "outside": (OUTSIDE, NOT_KEPT_OUTSIDE)}
    return [test(t["name"].removesuffix(why[t.get("around", "node")][0]), "unknown", t["group"], t["owner"],
                 t["at"], why=why[t.get("around", "node")][1], nobody=t["nobody"], claude=t.get("claude", 0))
            for (pid, lstart), t in SEEN.items() if procs.get(pid, (0, ""))[1] != lstart
            and not any(end >= t["at"] for end in ended.get(pid, []))]


# The limit's reading, test-limit.ts's: each measure, its value and what it needs.
READS = re.compile(r"memory free (\d+)% \(needs (\d+) or more\)|swap-outs (\d+)/s \(needs (\d+) or fewer\)"
                   r"|load ([\d.]+) \(needs ([\d.]+) or less\)")


def waited(words: str, name: str) -> str:
    """A limit run's wait, in its own log line's words. A wait on the Mac's
    load says each reading short of its need, in plain words: 31% free,
    needs 40%."""
    said = words.replace(f" · {name}", " ").replace(f"{name} ", "")
    reading = said.partition(" · memory free")[2]
    said = re.sub(r"^waits · ", "", said).split(" · memory free")[0]
    said = " ".join(re.sub(r", in \S+", "", said).split()).rstrip(".")
    # The limit's line of a turn says its own "waits" before its session's.
    said = re.sub(r"^waits (?=waits )", "", said)
    if slot := re.match(r"takes hidden-browser slot \d", said):
        return slot.group().replace("takes", "holds") + ", not started yet"
    if not said.startswith("waits"):
        return "waits to start"
    short = []
    for m in READS.finditer("memory free" + reading if reading else ""):
        free, needs, swaps, most, load, top = m.groups()
        if free and int(free) < int(needs):
            short.append(f"{free}% free, needs {needs}%")
        elif swaps and int(swaps) > int(most):
            short.append(f"{swaps} swap-outs a second, needs {most} or fewer")
        elif load and float(load) > float(top):
            short.append(f"load {load}, needs {top} or less")
    if said == "waits on memory":
        said = "waits for free memory"
    return " · ".join([said, *short])


def ancestors(procs: dict, pid: int) -> list:
    """A process's parent, its parent's, and so on up."""
    up, p = [], procs.get(pid, (0,))[0]
    while p > 1 and len(up) < 64:
        up.append(p)
        p = procs.get(p, (0,))[0]
    return up


# ---- a deploy to my server ----

def deploy_logs() -> list:
    """Every deploy run's log, oldest first: its folder's start, then its run's number."""
    out = []
    try:
        folders = sorted(os.listdir(DEPLOYS))
    except OSError:
        return []
    for name in folders:
        try:
            found = [(int(m.group(1)), f) for f in os.listdir(os.path.join(DEPLOYS, name)) if (m := RUN_LOG.match(f))]
        except OSError:
            continue
        out += [os.path.join(DEPLOYS, name, f) for _, f in sorted(found)]
    return out


def lines_of(path: str) -> list:
    """A deploy log's lines this tab reads, each read once: a draw reads
    only what the log gained since the last."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return []
    at, kept = READ_SO_FAR.get(path, (0, []))
    if size < at:
        at, kept = 0, []
    if size > at:
        with open(path, "rb") as f:
            f.seek(at)
            chunk = f.read(size - at)
        ready = chunk[:chunk.rfind(b"\n") + 1]
        kept = kept + [line for line in ready.decode("utf-8", "replace").splitlines() if DEPLOY_LINE.match(line)]
        READ_SO_FAR[path] = (at + len(ready), kept)
    return kept


def deploy_folder(command: str) -> str:
    """The folder a running deploy keeps its logs in, by its own process's
    words, or "": deploy.ts under node, never pnpm's node that starts it."""
    words = command.split()
    if not (first(command).lower().startswith("node") and any(w.endswith("deploy.ts") for w in words)
            and "--keep" in words[:-1]):
        return ""
    return os.path.normpath(os.path.join(ROOT, words[words.index("--keep") + 1]))


# The file a deploy's folder keeps its session's number in.
SESSION = "session"


def seen_deploys(procs: dict, seated: dict) -> set:
    """Each deploy log whose run is live now, each kept in DEPLOYED with
    its session, its start and its pid: its folder's newest run."""
    now = set()
    for pid, (_, lstart, _, command) in procs.items():
        if not (folder := deploy_folder(command)):
            continue
        logs = [p for p in deploy_logs() if os.path.dirname(p) == folder]
        if not logs:
            continue
        now.add(logs[-1])
        if logs[-1] not in DEPLOYED:
            up = ancestors(procs, pid)
            DEPLOYED[logs[-1]] = {"owner": next((seated[p] for p in up if p in seated), None), "at": utc(lstart)}
            keep_session(folder, procs, up, seated)
    return now


# A deploy's door, proof.ts's door(): the deploy skill keeps its words in
# the deploy's folder. It waits there for GitHub's checks or a proof's end,
# or refuses the deploy. A folder's first try keeps door.log, each later
# try door-N.log, beside the run-N.log it lets go.
DOOR = re.compile(r"^door(?:-\d+)?\.log$")
DOOR_NAME = "the deploy's door"
DOOR_WAITS = re.compile(r"^(?:GitHub's checks still run on \S+|A proof runs now): the deploy waits")
DOOR_REFUSED = re.compile(r"^The deploy is refused: (.+?)\.?$")


def made(path: str) -> float:
    """A file's making, to the fraction: two tries of one deploy can share a second."""
    st = os.stat(path)
    return getattr(st, "st_birthtime", st.st_mtime)


def tries(folder: str) -> tuple:
    """A deploy folder's tries, as (its run logs, the door log no run
    followed, or ""). A run made after its door last spoke is the one
    that door let go; a door that spoke after every run is a try of its
    own, waiting or refused."""
    try:
        names = os.listdir(folder)
    except OSError:
        return [], ""
    runs = [os.path.join(folder, f) for f in names if RUN_LOG.match(f)]
    door = max((os.path.join(folder, f) for f in names if DOOR.match(f)), key=os.path.getmtime, default="")
    return runs, door if door and all(made(r) <= os.path.getmtime(door) for r in runs) else ""


def is_door(command: str) -> bool:
    """Whether a process is a deploy's door: proof.ts --deploy, under node."""
    words = command.split()
    return (first(command).lower().startswith("node") and any(w.endswith("proof.ts") for w in words)
            and "--deploy" in words)


def doors(procs: dict, seated: dict) -> list:
    """Each deploy stopped at its door, with no run of that try: waiting
    there while its door's proof.ts --deploy runs, or refused there. A
    door that let its deploy go is that deploy's run, deploys()'s."""
    try:
        folders = sorted(os.listdir(DEPLOYS))
    except OSError:
        return []
    door = next(((pid, p) for pid, p in procs.items() if is_door(p[3])), None)
    out = []
    for name in folders:
        folder = os.path.join(DEPLOYS, name)
        runs, path = tries(folder)
        lines = text(path).splitlines() if path else []
        if not lines:
            continue
        refusal = next((m.group(1) for x in lines if (m := DOOR_REFUSED.match(x))), "")
        live_ = door is not None and name == folders[-1] and not refusal
        if live_:
            keep_session(folder, procs, ancestors(procs, door[0]), seated)
        if not (live_ or refusal):
            continue
        waits = any(DOOR_WAITS.match(x) for x in lines)
        why = (f"refused at its door: {refusal}" if refusal else
               "waits at its door for GitHub's checks" if waits and "GitHub" in lines[-1] else
               "waits at its door for a proof's end" if waits else "at its door")
        # A try starts no sooner than the run before it ended: a door.log
        # written over keeps its first making.
        born_ = max([born(path)] + [int(os.path.getmtime(r)) for r in runs])
        out.append(test(DOOR_NAME, "waiting" if live_ else "failed", "server", None, born_,
                        block="deploy", lanes=[("", [])], rows=[], exit=None if live_ else 1, error="", why=why,
                        end=None if live_ else int(os.path.getmtime(path)), target="",
                        asked=born_, tried=len(runs) + 1, of=len(runs) + 1, **kept_session(folder)))
    return out


def keep_session(folder: str, procs: dict, up: list, seated: dict) -> None:
    """A deploy's session, kept beside its logs as a whole run keeps its
    own, `NN pid`: its seat's number and its Claude pid. A restart of 1100
    forgets DEPLOYED; owned() reads whose it is from this."""
    owner = next((seated[p] for p in up if p in seated), "")
    claude = claude_above(procs, up)
    if (owner or claude) and not text(folder, SESSION).strip():
        page.registry.write_whole(os.path.join(folder, SESSION), f"{owner or '--'} {claude}\n")


def kept_session(folder: str) -> dict:
    """What a deploy's folder kept of its session: its seat, its Claude pid.
    One kept before its pid was kept names its seat alone."""
    seat, _, pid = text(folder, SESSION).strip().partition(" ")
    return {"seat": seat if seat.isdigit() else "", "claude": int(pid) if pid.isdigit() else 0}


def born(path: str) -> int:
    """A file's making, as its epoch: a deploy log's is its run's start."""
    st = os.stat(path)
    return int(getattr(st, "st_birthtime", st.st_mtime))


def next_step(rows: list) -> str:
    """What a running deploy does now, from the last lines its log printed.
    Its gates print their lines once all of them end."""
    names = [r["name"] for r in rows]
    if not names:
        return "its checks"
    if any(n.startswith("Release ") for n in names):
        return "the checks after its release"
    if any(n.startswith("gate ") for n in names):
        return "its release"
    return "the next check, or the gates"


def deploys(procs: dict, seated: dict) -> list:
    """Every deploy run, as its log says it: one row per check and per
    gate, in its log's order, then its end. Its session is the one this
    1100 saw run it."""
    live_now = seen_deploys(procs, seated)
    out = []
    for path in deploy_logs():
        lines = lines_of(path)
        seen = DEPLOYED.get(path) or {}
        kept = kept_session(os.path.dirname(path))
        owner = seen.get("owner") or kept["seat"] or None
        at = seen.get("at") or born(path)
        exit_ = next((int(x.split()[-1]) for x in reversed(lines) if x.startswith("deploy exit ")), None)
        running = exit_ is None and path in live_now
        target = next((m.group(1) for x in lines if (m := COMMAND.match(x))), "my server")
        rows, error, weighed = [], "", False
        for x in lines:
            if m := CHECK.match(x):
                failed = "notready" if m.group(2) in SETUP else "failed"
                rows.append(test(m.group(2), "passed" if m.group(1) == "PASS" else failed, "", owner, at,
                                 why=m.group(3) or ""))
            elif m := GATE.match(x):
                rows.append(test(f"gate {m.group(1)}", "passed", "", owner, at, seconds=float(m.group(2))))
            elif x.startswith("Release "):
                rows.append(test(x, "passed", "", owner, at))
            elif x.startswith("Error: ") and not error:
                error = x.removeprefix("Error: ")
            elif x.startswith("A gate failed."):
                weighed = True
        gates = [r for r in rows if r["name"].startswith("gate ")]
        if weighed and gates:
            gates[-1]["kind"] = "failed"
        released = any(r["name"].startswith("Release ") for r in rows)
        # Stopped by setup alone, before any code was tried: not ready, never red.
        unready = not any(r["kind"] == "failed" for r in rows) and next(
            (r for r in rows if r["kind"] == "notready"), None)
        # Its end, after its checks, gates and release: what runs next, or its error.
        if running:
            rows.append(test(next_step(rows), "running", "", owner, at, end=True))
        elif exit_ and unready:
            rows.append(test(f"not ready: {unready['name']}", "notready", "", owner, at,
                             why=unready["why"], end=True))
        elif exit_ and not released:
            rows.append(test(error or f"deploy exit {exit_}", "failed", "", owner, at,
                             why=f"deploy exit {exit_}" if error else "", end=True))
        kind = ("running" if running else "passed" if exit_ == 0 else "notready" if unready else "failed")
        # Why it ended so, in its log's words: what was not ready, each
        # check that failed by name, or its first error.
        reds = ", ".join(f"{r['name']} failed" for r in rows if r["kind"] == "failed" and not r.get("end"))
        why = (f"not ready: {unready['name']}" + (f", {unready['why']}" if unready["why"] else "") if
               kind == "notready" else (reds or error or (f"deploy exit {exit_}" if exit_ else ""))
               if kind == "failed" else "")
        runs, door = tries(os.path.dirname(path))
        out.append(test(f"the deploy to {target}", kind, "server", owner, at, block="deploy", lanes=[("", rows)],
                        why=why,
                        rows=rows, exit=exit_, error=error, end=None if running else int(os.path.getmtime(path)),
                        nobody=owner is None, target=target,
                        tried=int(RUN_LOG.match(os.path.basename(path)).group(1)), of=len(runs) + bool(door), **kept))
    return out


# ---- each session's shells ----
#
# A session's shells are the commands its Claude process runs under it: a
# background shell, each command it runs in its turn, and its hidden
# browser. Claude Code wraps each command in `bash -c … eval '<command>'`;
# a background one writes to its task's file, tasks/<id>.output. Claude
# Code's own file search and keep-awake are no shells of the session's,
# and never shown. A background shell that ended is read from its
# session's transcript, which keeps it: its Bash call, run_in_background,
# its words and command; its result, naming its task; its notice,
# `<task-id>`, its status and `(exit code N)`. Nothing else keeps it, so
# a restart of 1100 loses none.
WRAPPER = re.compile(r"\beval '((?:[^']|'\\'')*)'")
TASK_OUT = re.compile(r"/tasks/([\w-]+)\.output$")
NOT_SHELLS = ("caffeinate", "rg", "ripgrep")
# Each shell running now, by its pid and its start, as ps says it, as this 1100 first saw it.
SHELLS_SEEN: dict = {}
LSOF = "/usr/sbin/lsof"
# How far back a transcript is read for a shell's words, and for the shells that ended.
NOTICE_TAIL = 2_000_000
ENDED_TAIL = 64_000_000
# A background shell that ended shows this long before its transcript's newest line.
ENDED_FOR = 86400
# A Bash call's result naming its task: started in the background, or moved there past its time limit.
TASK_ID = re.compile(r"(?:Command running in background with ID: |moved to the background \(ID: )(\w+)")
# Its exit code reads both ways Claude Code writes it: "completed (exit code 0)", "failed with exit code 1".
NOTICE = re.compile(r"<task-id>(\w+)</task-id>.*?<status>(\w+)</status>(?:.*?exit code (\d+))?")
STAMP_AT = re.compile(r'"timestamp":\s*"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)')
# Each transcript's ended shells, by its path, with its size when read: read again only once it grows.
ENDED_SHELLS: dict = {}


def shell_command(command: str) -> str:
    """What a shell runs, in its own words: a wrapper's eval'd command, or the command itself."""
    m = WRAPPER.search(command.replace("\\012", "\n"))
    return m.group(1).replace("'\\''", "'").strip() if m else command.strip()


def is_shell(command: str) -> bool:
    """Whether a process under a Claude process is one of its shells."""
    program = first(command)
    if program in NOT_SHELLS:
        return False
    return "@playwright/mcp" in command or (program in ("bash", "zsh", "sh") and "eval '" in command)


def plain_folder(folder: str) -> str:
    """A folder as I read it: code/admin-console/backend is admin console backend."""
    return " ".join(folder.removeprefix("code/").replace("-", " ").split("/")).strip()


def described(cmd: str, sid: str) -> str:
    """The words its session gave a command as it ran it, the Bash call's
    description in its transcript, or ""."""
    path = next((r.get("transcript", "") for r in page.registry.entries().values()
                 if r.get("session_id") == sid), "")
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - NOTICE_TAIL))
            data = f.read().decode("utf-8", "replace")
    except OSError:
        return ""
    for line in reversed(data.splitlines()):
        if '"tool_use"' not in line or '"command"' not in line:
            continue
        try:
            blocks = json.loads(line).get("message", {}).get("content", [])
        except ValueError:
            continue
        for b in blocks if isinstance(blocks, list) else []:
            said = (b.get("input") or {}) if isinstance(b, dict) else {}
            if str(said.get("command", "")).strip() == cmd and said.get("description"):
                return str(said["description"])
    return ""


def shell_name(cmd: str, cwd: str, sid: str = "") -> str:
    """A shell's plain name: the words its session gave it, else by what it
    runs. Its command shows under it, whole."""
    if said := described(cmd, sid):
        return said
    rel = os.path.relpath(cwd, ROOT) if cwd.startswith(ROOT + "/") else ""
    cmd = re.sub(r"^(?:cd \S+ *(?:&&|;) *)+", "", cmd)
    if "@playwright/mcp" in cmd:
        return "Hidden browser, Playwright"
    if m := re.search(r"transcript\.py wait((?: \d\d)+)", cmd):
        seats_ = m.group(1).split()
        return f"Waits for session{'s' * (len(seats_) > 1)} {' and '.join(seats_)} to speak"
    if re.search(r"transcript\.py wait\b.* --all\b", cmd):
        return "Waits for its helpers to finish"
    if "transcript.py wait" in cmd:
        return "Waits for the sessions it follows to speak"
    if "src/server.ts" in cmd:
        return "Server" + (f", {plain_folder(rel)}" if rel else "")
    if re.search(r"\bvite\b", cmd):
        port = re.search(r"--port[ =](\d+)", cmd)
        return "Server, " + (f"{plain_folder(rel)} " if rel else "") + "screens" + (f", port {port.group(1)}" if port else "")
    if m := re.search(r"\b(?:bash|sh|zsh)\s+(\S+\.sh)\b", cmd):
        return f"Shell script, {os.path.basename(m.group(1))}"
    if m := re.search(r"(\S+(?:\.test\.[cm]?[jt]sx?|-test\.py))", cmd):
        return f"Tests, {os.path.basename(m.group(1))}"
    return f"Command, {first(cmd) or 'shell'}"


def opened(pids: list) -> dict:
    """Each process's standard output and folder, as lsof says them: {pid: (its output, its cwd)}."""
    try:
        r = subprocess.run([LSOF, "-a", "-p", ",".join(map(str, pids)), "-d", "1,cwd", "-Fpfn"],
                           capture_output=True, text=True, timeout=ASKED)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    out: dict = {}
    pid, fd = 0, ""
    for line in r.stdout.splitlines():
        if line[:1] == "p":
            pid = int(line[1:])
        elif line[:1] == "f":
            fd = line[1:]
        elif line[:1] == "n" and pid:
            was = out.get(pid, ("", ""))
            out[pid] = (line[1:], was[1]) if fd == "1" else (was[0], line[1:])
    return out


# A notice's status, as I read it: a shell stopped by its session ended so.
HOW = {"completed": "ended", "failed": "crashed", "killed": "stopped"}


def stamped(line: str) -> int:
    """A transcript line's time, as its epoch, or 0."""
    m = STAMP_AT.search(line)
    return calendar.timegm(time.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")) if m else 0


def ended_shells(path: str) -> list:
    """Each background shell a transcript says ended, the day before its
    newest line: its words, command, task, start, end, how and exit. Each
    read takes only the lines written since the last, its first the tail."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return []
    kept = ENDED_SHELLS.get(path)
    if kept is None or size < kept["at"]:
        kept = ENDED_SHELLS[path] = {"at": max(0, size - ENDED_TAIL), "calls": {}, "tasks": {}, "out": [],
                                     "newest": 0}
    if size > kept["at"]:
        with open(path, "rb") as f:
            f.seek(kept["at"])
            chunk = f.read(size - kept["at"])
        whole = chunk[:chunk.rfind(b"\n") + 1]
        kept["at"] += len(whole)
        read_ended(whole.decode("utf-8", "replace").splitlines(), kept)
    return [s for s in kept["out"] if s["end"] >= kept["newest"] - ENDED_FOR]


def read_ended(lines: list, kept: dict) -> None:
    """Each line's part in a background shell's life: its call, its task, its notice."""
    calls, tasks, out = kept["calls"], kept["tasks"], kept["out"]
    for line in lines:
        kept["newest"] = stamped(line) or kept["newest"]
        # Every Bash call is kept by its id: one its time limit moves to the background is known only later.
        if ('"tool_use"' in line and '"Bash"' in line) or TASK_ID.search(line):
            try:
                blocks = json.loads(line).get("message", {}).get("content", [])
            except ValueError:
                continue
            for b in blocks if isinstance(blocks, list) else []:
                said = (b.get("input") or {}) if isinstance(b, dict) else {}
                if b.get("type") == "tool_use" and b.get("name") == "Bash" and said.get("command"):
                    # Its first record alone: Claude Code writes the call again later, with no time.
                    calls.setdefault(b.get("id"), (str(said.get("command", "")).strip(),
                                                   str(said.get("description", "")), stamped(line)))
                elif b.get("type") == "tool_result" and (m := TASK_ID.search(json.dumps(b.get("content")))):
                    tasks[m.group(1)] = b.get("tool_use_id")
        elif "<task-notification>" in line and (m := NOTICE.search(line)):
            task, status, code = m.groups()
            # A notice is written as it is queued, then again as it is taken: its first says its end.
            if (call := calls.get(tasks.get(task))) is None or any(s["task"] == task for s in out):
                continue
            cmd, words, at = call
            out.append({"what": words or shell_name(cmd, ""), "cmd": cmd, "task": task, "at": at,
                        "end": stamped(line), "how": HOW.get(status, "ended"),
                        "exit": int(code) if code is not None else None})
    # Only the day before its newest line is shown: the rest goes.
    out[:] = [s for s in out if s["end"] >= kept["newest"] - ENDED_FOR]


def read_shells() -> dict:
    """Every shell of every session now, and each background shell that
    ended, as its session's transcript says: {"live": [...], "ended":
    [...]}, each with its session's Claude pid or seat, its name, its
    command, its start, and once ended, its end and how. A shell whose
    Claude process ended runs on as its stopped session's."""
    procs = processes()
    claudes = {pid for pid, p in procs.items() if first(p[3]) == "claude"}
    seated = seats()
    fresh = [pid for pid, p in procs.items() if p[0] in claudes and (pid, p[1]) not in SHELLS_SEEN
             and is_shell(p[3])]
    files_ = opened(fresh) if fresh else {}
    # Each Claude process's session id, as Claude Code publishes it: where its transcript is.
    sids = {int(r["pid"]): sid for sid, r in page.registry.claude_records().items()
            if str(r.get("pid", "")).isdigit()} if fresh else {}
    for pid in fresh:
        parent, lstart, _, command = procs[pid]
        output, cwd = files_.get(pid, ("", ""))
        task = TASK_OUT.search(output)
        cmd = shell_command(command)
        sid = os.path.basename(os.path.dirname(os.path.dirname(output))) if task else sids.get(parent, "")
        SHELLS_SEEN[(pid, lstart)] = {
            "pid": pid, "claude": parent, "seat": seated.get(parent, ""), "what": shell_name(cmd, cwd, sid),
            "cmd": cmd, "at": utc(lstart), "task": task.group(1) if task else "", "sid": sid,
            "end": None, "how": "", "exit": None, "stopped": False}
    for (pid, lstart), s in list(SHELLS_SEEN.items()):
        if procs.get(pid, (0, ""))[1] == lstart:
            s["stopped"] = procs[pid][0] not in claudes
        else:
            del SHELLS_SEEN[(pid, lstart)]
    # Each seat's transcript, and its earlier sessions' beside it: what ended.
    ended = []
    held = page.registry.entries()
    book = holders()
    for nn, r in held.items():
        here, own = str(r.get("transcript", "")), str(r.get("session_id", ""))
        paths = {own: here} | {h["sid"]: os.path.join(os.path.dirname(here), f"{h['sid']}.jsonl")
                               for h in book if h.get("nn") == nn and h.get("sid") not in ("", own)}
        for sid, path in sorted(paths.items()):
            ended += [s | {"claude": 0, "seat": nn, "sid": sid, "pid": 0, "stopped": False}
                      for s in ended_shells(path)]
    return {"live": [dict(s) for s in SHELLS_SEEN.values()], "ended": ended}


SHELLS = reader.Reader(read_shells, every=3)


def shells() -> dict:
    """SHELLS' last answer: inside 1100, read on its own thread, lsof and
    all; a tool run alone sees no process, so reads none."""
    if ports.PROCESSES.running():
        SHELLS.start()
    return SHELLS.last() or {"live": [], "ended": []}


def shells_of(nn: str) -> dict:
    """Session NN's shells, as its tab shows them: those its Claude process
    runs now, those left running by an earlier session of its seat, said
    stopped, and its background shells that ended, each as owned() reads
    whose it is."""
    return {key: [r for r in rows if r["owner"] == nn or (r.get("by") and r["by"]["nn"] == nn)]
            for key, rows in wake.shared("shells", every_shell).items()}


def every_shell() -> dict:
    """Every session's shells, as shells_of() draws each one's: {"live":
    [...], "ended": [...]}."""
    found = shells()
    procs = processes()
    out = {}
    for key in ("live", "ended"):
        out[key] = [test(s["what"], "running" if key == "live" else {"crashed": "failed", "stopped": "skipped"}.get(
                         s["how"], "passed"),
                         "shell", None, s["at"], **{k: v for k, v in s.items() if k not in ("at", "stopped")},
                         stopped=(f"session {s['seat']}" if s["seat"] else "a session") if s["stopped"] else "")
                    for s in (shown_live(found[key], procs) if key == "live" else found[key])]
        owned(out[key])
    return out


# A browser Playwright opened, by its process's words: its own download folder, or its headless program.
BROWSER = re.compile(r"ms-playwright|chrome-headless-shell|headless_shell")


def shown_live(live_: list, procs: dict) -> list:
    """The running shells a tab draws. A session's Playwright tool starts
    with its session and holds no browser until it opens one: it shows
    only while one runs under it, timed from that browser's start. A shell
    that is a run's own command draws no row: its run says it."""
    out = []
    for s in live_:
        below = [p for pid, p in procs.items() if s["pid"] in ancestors(procs, pid)]
        if "@playwright/mcp" in s["cmd"]:
            began = min((utc(p[1]) for p in below if BROWSER.search(p[3])), default=0)
            out += [{**s, "at": began}] if began else []
        elif not any(what(p[3]) or deploy_folder(p[3]) or is_door(p[3]) for p in below):
            out.append(s)
    return out


def shell_rows(rows: list, nn: str) -> str:
    """A session's shells running now, folded shut under everything else,
    as Earlier today folds: each its plain name, its command under it,
    whole, its start and its time so far."""
    if not rows:
        return ""
    body = "".join(f'<tr><td>{mark("running")}</td><td>{tagged(page.esc(r["what"]), tag(r, nn))}'
                   f'<span class="tp-cmd">{page.esc(r["cmd"])}</span></td>'
                   f'<td>{when(r["at"])}</td><td>{so_far(r["at"], None)}</td></tr>'
                   for r in sorted(rows, key=lambda r: r["at"]))
    return (f'<details class="tp-earlier tp-shfold"><summary><span><b>Shells</b> · {len(rows)} running · '
            f'{THIS_MAC}</span></summary>'
            f'<table class="tp-where tp-shells"><thead><tr><th></th><th>What</th><th>Started</th><th>So far</th>'
            f'</tr></thead><tbody>{body}</tbody></table></details>')


def ended_shell_row(r: dict, nn: str) -> str:
    """A background shell that ended, under Earlier today: how it ended, and its time."""
    how = f"{r['how']}, exit {r['exit']}" if r["exit"] is not None else f"{r['how']} by its session" \
        if r["how"] == "stopped" else "ended, how not kept"
    return (f"<tr><td>{mark(r['kind'] if r['exit'] is not None or r['how'] == 'stopped' else 'unknown')}</td>"
            f"<td>{tagged(page.esc(r['what']), tag(r, nn))} · {page.esc(how)}</td><td>{THIS_MAC}</td>"
            f"<td>{when(r['at'])}</td><td>{so_far(r['at'], r['end'])}</td><td></td></tr>")


def crashed(rows: list, live_: list, nn: str) -> str:
    """Up top, each shell of session NN's own that crashed, until a shell
    of the same name starts again. An earlier session's crash sits under
    Earlier today alone: its session is gone, and no shell of its names it."""
    return "".join(f'<div class="tp-red">{mark("failed")}<b>{page.esc(r["what"])}:</b> crashed, exit {r["exit"]}, '
                   f'at {when(r["end"])}</div>' for r in rows if r["how"] == "crashed" and r["owner"] == nn
                   and not any(s["what"] == r["what"] and s["at"] > r["at"] for s in live_ + rows))


# ---- a push on its way out, then as GitHub checks it ----

def shipped() -> tuple:
    """SHIPS, as (each start with no end, by its hook's pid, to its epoch
    and its session; a push's usual seconds, the last one's that landed,
    or None)."""
    open_, usual = {}, None
    for line in text(place("SHIPS")).splitlines():
        if not (m := LINE.match(line)) or not (s := SHIP.match(m.group(2))):
            continue
        how, seconds, nn, pid, _reason = s.groups()
        if how == "starts":
            open_[pid] = (int(time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))), nn)
            continue
        open_.pop(pid, None)
        if how.startswith("pushed"):
            usual = int(seconds or 0) or usual
    return open_, usual


def ships(seated: dict) -> list:
    """Each push on its way out now, its scan, lint and push, as one test:
    a start in SHIPS with no end, its hook still alive."""
    held = set(seated.values())
    open_, usual = shipped()
    return [test("a push", "running", "push", nn if nn in held else None, at, since=at, usual=usual,
                 nobody=nn not in held, seat=nn if nn.isdigit() else "")
            for pid, (at, nn) in open_.items() if alive(pid) and time.time() - at < SHIP_LIMIT] + refused()


def refused() -> list:
    """Each session's push refused on its way out, its scan or lint red or
    its push failing: SHIPS' newest line of that session, until its next
    push starts, with the reason its line keeps. One kept before the hook
    kept reasons reads refused alone."""
    newest: dict = {}
    for line in text(place("SHIPS")).splitlines():
        if (m := LINE.match(line)) and (s := SHIP.match(m.group(2))):
            newest[s.group(3)] = (s.group(1), int(time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))),
                                  int(s.group(2) or 0), s.group(5) or "")
    return [test("a push", "failed", "push", None, at - seconds, seconds=seconds,
                 why=f"refused: {reason}" if reason else "refused", seat=nn if nn.isdigit() else "")
            for nn, (how, at, seconds, reason) in newest.items() if how == "refused"]


def watch_of(command: str) -> tuple:
    """The commit and the session a push's watch waits for, by its words,
    `push-watch.py <commit> <NN> …`, or two "" for any other process. This
    Mac's Python names itself Python, capitalised."""
    if WATCH not in command or not first(command).lower().startswith("python"):
        return "", ""
    words = [w.strip("\"'") for w in command.split()]
    at = next((i for i, w in enumerate(words) if w.endswith(WATCH)), None)
    return ("", "") if at is None or len(words) < at + 3 else (words[at + 1], words[at + 2])


def watches(procs: dict, seated: dict) -> dict:
    """Each held session whose push a watch waits on now, to its commit and
    the watch's start, as its epoch: the newest watch a session has."""
    out: dict = {}
    held = set(seated.values())
    for _, (_, lstart, _, command) in procs.items():
        sha, nn = watch_of(command)
        if nn in held and utc(lstart) >= out.get(nn, ("", 0))[1]:
            out[nn] = (sha, utc(lstart))
    return out


def graphql(sha: str):
    """GitHub's checks of `sha` and of the commits before it, as gh answers
    them, or None when gh does not answer."""
    try:
        r = subprocess.run([GH, "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}",
                            "-F", f"sha={sha}", "-f", f"query={QUERY}"],
                           cwd=ROOT, capture_output=True, text=True, timeout=ASKED)
        return json.loads(r.stdout)["data"]["repository"]["object"]["history"]["nodes"] if r.returncode == 0 \
            else None
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        return None


def instant(stamp: str) -> int:
    """GitHub's instant, 2026-11-24T23:06:35Z, as its epoch."""
    return calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))


def checked(sha: str, nn: str, at: int) -> dict:
    """One push's checks, each a test: its counts, and every check, its
    usual time its last green run's in the commits before it. `at` is when
    its ship started."""
    nodes = graphql(sha)
    if nodes is None:
        return {"sha": sha, "said": "GitHub does not answer", "at": at, "red": 0, "running": 0}
    runs_ = [[r for s in n["checkSuites"]["nodes"] for r in s["checkRuns"]["nodes"]] for n in nodes]
    usual: dict = {}
    for r in (r for older in runs_[1:] for r in older):
        if r["conclusion"] in GREEN and r["name"] not in usual and r["startedAt"] and r["completedAt"]:
            usual[r["name"]] = instant(r["completedAt"]) - instant(r["startedAt"])
    counts, checks = {"green": 0, "red": 0, "running": 0}, []
    for r in (runs_[0] if nodes and nodes[0]["oid"] == sha else []):
        start = instant(r["startedAt"]) if r["startedAt"] else None
        if r["status"] != "COMPLETED":
            counts["running"] += 1
            t = test(r["name"], "running" if start else "waiting", "github", nn, start or at,
                     since=start, usual=usual.get(r["name"]), began=start)
        elif r["conclusion"] in GREEN:
            counts["green"] += 1
            t = test(r["name"], "passed", "github", nn, start or at, usual=usual.get(r["name"]), began=start)
        elif r["conclusion"] in NO_COUNT:
            t = test(r["name"], "skipped", "github", nn, start or at, began=start)
        else:
            counts["red"] += 1
            t = test(r["name"], "failed", "github", nn, start or at, why=r["conclusion"].lower().replace("_", " "),
                     usual=usual.get(r["name"]), began=start)
        if start and r["completedAt"]:
            t["seconds"] = instant(r["completedAt"]) - start
        checks.append(t)
    # Between one job's end and the next job's start, no check runs, yet the
    # run goes on: GitHub Actions' suite still open counts as one check
    # running. Other apps' suites sit queued for good, and count for nothing.
    if nodes and nodes[0]["oid"] == sha and not counts["running"] \
            and any(s.get("status") != "COMPLETED" for s in nodes[0]["checkSuites"]["nodes"]
                    if (s.get("app") or {}).get("slug") == "github-actions"):
        counts["running"] = 1
    # Each check that passed, on this push or one before it, with its end:
    # a later green clears an older red of its part, still_red()'s.
    greens = [(instant(r["completedAt"]), GITHUB_GREEN + r["name"]) for checks_ in runs_ for r in checks_
              if r["conclusion"] in GREEN and r["completedAt"]]
    # Its usual time is measured once, when GitHub has named which checks
    # it runs, and kept: before then it has none, and it never moves after.
    mine_ = runs_[0] if nodes and nodes[0]["oid"] == sha else []
    done = bool(mine_) and all(s.get("status") == "COMPLETED" for s in nodes[0]["checkSuites"]["nodes"]
                               if (s.get("app") or {}).get("slug") == "github-actions")
    if sha not in PUSH_USUAL and (done or any(r["name"] not in first_wave() for r in mine_)):
        PUSH_USUAL[sha] = usual_push(runs_[1:], mine_)
    return {"sha": sha, "said": "", "at": at, **counts, "checks": checks, "greens": greens,
            "usual": PUSH_USUAL.get(sha)}


# Each push's usual time, by its commit, once measured: checked() never measures one twice.
PUSH_USUAL: dict = {}
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")


def first_wave() -> set:
    """The checks GitHub starts the moment a push lands: each workflow job
    that needs no other, by the name its check wears. A push runs these
    whatever it changed, so they say nothing of which checks it runs: one
    of them picks the rest."""
    names = set()
    try:
        files = [f for f in sorted(os.listdir(WORKFLOWS)) if f.endswith((".yml", ".yaml"))]
    except OSError:
        return names
    for file in files:
        jobs = ("\n" + text(WORKFLOWS, file)).partition("\njobs:\n")[2]
        blocks = re.split(r"^  ([\w-]+):[ \t]*$", jobs, flags=re.M)
        for key, block in zip(blocks[1::2], blocks[2::2]):
            if not re.search(r"^    needs:", block, re.M):
                named_ = re.search(r"^    name:[ \t]*(.+?)[ \t]*$", block, re.M)
                names.add(named_.group(1).strip("\"'") if named_ else key)
    return names


def usual_push(older: list, now: list) -> int:
    """A push's usual time: the newest earlier commit that ran every check
    this one runs, each passed, its first start to its last end. None when
    none did."""
    names = {r["name"] for r in now if r["conclusion"] not in NO_COUNT}
    for checks in older:
        counted = [r for r in checks if r["conclusion"] not in NO_COUNT]
        if counted and names <= {r["name"] for r in counted} and all(r["conclusion"] in GREEN and r["startedAt"] and r["completedAt"] for r in counted):
            return (max(instant(r["completedAt"]) for r in counted)
                    - min(instant(r["startedAt"]) for r in counted))
    return None


def newest_push() -> tuple:
    """The newest push the remote branch's reflog names: (its commit, its instant), or ("", 0)."""
    found = [m for line in text(place("PUSHES")).splitlines() if (m := PUSH.match(line))]
    return (found[-1].group(1), int(found[-1].group(2))) if found else ("", 0)


# Each push whose checks all ended, as GitHub last answered: never asked again.
ENDED_PUSHES: dict = {}


def github() -> dict:
    """Each session whose push GitHub checks now, to its checks, and under
    "" the newest push on record. GITHUB's read, on its own thread: one ask
    of gh a session a read, and one for the newest push until its checks end."""
    out = {}
    for nn, (sha, since) in sorted(watches(processes(), seats()).items()):
        out[nn] = checked(sha, nn, since)
    sha, at = newest_push()
    if sha:
        mine_ = next((p for p in out.values() if p["sha"] == sha), None)
        out[""] = ENDED_PUSHES.get(sha) or mine_ or checked(sha, None, at)
        if not out[""]["said"] and not out[""]["running"] and out[""]["checks"]:
            ENDED_PUSHES[sha] = out[""]
    return out


GITHUB = reader.Reader(github, every=10)


def pushes() -> dict:
    """GITHUB's last answer. Inside 1100, its thread starts with the first
    ask; a tool run alone sees no process, so asks gh nothing."""
    if ports.PROCESSES.running():
        GITHUB.start()
    return GITHUB.last() or {}


def checks_over(sha: str, nn: str) -> bool:
    """Whether GitHub's checks on a watched push all ended, by GITHUB's last
    answer: its watch may hear it late. A tool run alone asks nothing, and
    believes the watch."""
    got = pushes().get(nn) if ports.PROCESSES.running() else None
    return bool(got and got["sha"] == sha and not got["said"] and got["checks"] and not got["running"])


# ---- every test, as the tab draws it ----

def every() -> list:
    """Every test on this Mac at its newest state: each proof, each whole
    run no proof holds, each limit run and kept run, each tool test file,
    each run that keeps no line."""
    seated = seats()
    procs = processes()
    lines = limit_lines()
    done = ended_tools(seated)
    now, names = live_tests(procs, seated, lines, done)
    now += copies(procs, seated)
    limited = ended_limit(lines, seated, names)
    ended = sorted(limited + done + around(procs, now, [t for t in limited if "kept" in t]), key=lambda t: t["at"])
    usual: dict = {}
    for t in ended:
        t["usual"] = usual.get(t["name"])
        if t["seconds"] is not None and t["kind"] == "passed":
            usual[t["name"]] = t["seconds"]
    for t in now:
        name = t["name"].removesuffix(AROUND).removesuffix(OUTSIDE)
        # A process names its files from its own folder, which ps never
        # says: one ended run's name ending in them is its usual's.
        under = [n for n in usual if n.endswith(f"/{name}")]
        t["usual"] = usual.get(name) or (usual[under[0]] if len(under) == 1 else None)
    now += ships(seated)
    proved, alone = proofs(seated, wholes(seated))
    found = alone_proofs(alone) + proved + deploys(procs, seated) + doors(procs, seated) + ended + now
    owned(found)
    return found


# A proof's real tests rerun its old reds first, then the rest: two whole
# runs, the second starting this soon after the first ends.
GROUPS_APART = 120


def alone_proofs(alone: list) -> list:
    """Each whole run whose proof's record is no longer kept, proof.ts's
    KEPT_RUNS: its real tests and looks, drawn as that proof, its two
    groups as one, its session still the one its folder kept."""
    out, last = [], None
    for w in sorted(alone, key=lambda w: w["at"]):
        if w["group"] != "deploy":
            out.append(w)
            continue
        if last and last["claude"] == w["claude"] and last["end"] is not None \
                and 0 <= w["at"] - last["end"] <= GROUPS_APART:
            last.update(end=w["end"], kind="failed" if "failed" in (last["kind"], w["kind"]) else w["kind"],
                        reds=last["reds"] + w["reds"])
            continue
        last = w | {"orphan": True, "why": "its record no longer kept"}
        out.append(last)
    return out


def mine(tests: list, nn: str) -> list:
    """Session NN's own tests, each run its own, a rerun too; every other
    session's while it runs or waits; and each run I ran in Terminal, ended too."""
    own = [t for t in tests if t["owner"] == nn]
    others = [t for t in tests if t["owner"] != nn and (t["kind"] in ("running", "waiting") or t["nobody"])]
    return sorted([*own, *others], key=lambda t: t["at"])


def earlier_seat(tests: list, nn: str) -> list:
    """Each ended run of an earlier session of seat NN: its tab shows it, tagged."""
    return [t for t in tests if t.get("by") and t["by"]["nn"] == nn and t["owner"] != nn and not going(t)]


def ended_elsewhere(tests: list, nn: str) -> list:
    """Each ended run of a session that no longer holds its seat, any seat
    but NN's: only its red still standing shows here, tagged."""
    return [t for t in tests if t["owner"] is None and not t["nobody"] and not going(t)
            and not (t.get("by") and t["by"]["nn"] == nn)]


def end_of(t: dict):
    """When a test ended, as its epoch, or None while it runs or waits."""
    if t["kind"] in ("running", "waiting"):
        return None
    return t["end"] if t.get("end") is not None else t["at"] + int(t["seconds"] or 0)


def batches(own: list) -> list:
    """Session NN's own tests as batches, newest first: a test starting at
    most ten idle minutes after the batch's last end joins it."""
    out: list = []
    for t in sorted(own, key=lambda t: t["at"]):
        b = out[-1] if out else None
        if b and (b["end"] is None or t["at"] <= b["end"] + GAP):
            ends = end_of(t)
            b["end"] = None if ends is None or b["end"] is None else max(b["end"], ends)
            b["tests"].append(t)
        else:
            out.append({"start": t["at"], "end": end_of(t), "tests": [t], "others": []})
    return out[::-1]


def flat(tests: list) -> list:
    """Every test the counts count: a whole run's parts, not the run."""
    return [p for t in tests for _, rows in t.get("lanes", [("", [t])]) for p in rows]


# ---- the tab, as the locked prototype tests-tab-plain g7 v1 draws it ----
#
# Today's line; what runs, and where, as a white table; a red's own words;
# the open run on one clock, one row per lane, a lane opened on a press;
# an older red still red; then every earlier run of the day, folded.

def human(seconds) -> str:
    """Seconds as a reader says them: 45 s under 90 seconds, else 6 min."""
    s = max(0, round(seconds or 0))
    return f"{s} s" if s < 90 else f"{round(s / 60)} min"


def clock(epoch: int) -> str:
    return time.strftime("%H:%M", time.localtime(epoch))


def when(epoch: int) -> str:
    """A start as I read it: its clock time, its epoch beside it. The
    page's script says its day before it when it is not today's: no draw
    reads the clock."""
    return f'<span data-day="{epoch}">{clock(epoch)}</span>'


def day(epoch: int) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(epoch))


# A part's program, in plain words, and what of it runs.
PROGRAMS = {"host": "Our own tools"}
KINDS = {"test": "", "test:real": "real tests", "looks": "looks", "build": "build"}


def part_name(name: str) -> str:
    """A part as I read it: code/main-machine/backend test is
    Main machine, backend; host is Our own tools."""
    if name in PROGRAMS:
        return PROGRAMS[name]
    m = re.fullmatch(r"code/(\S+?) (\S+)", name)
    if not m:
        return name
    path, kind = m.groups()
    program, _, inside = path.partition("/")
    if path in PROGRAMS:
        words = [PROGRAMS[path]]
    else:
        words = [program.replace("-", " ").capitalize()]
        if inside:
            words.append({"frontend": "screens"}.get(inside, inside.replace("/", " ")))
    said = KINDS.get(kind, kind.replace("test:", ""))
    return ", ".join([*words, *([said] if said else [])])


# A whole run's lane, as I read it: what its tests check.
LANE_NAMES = {"on band 00's servers": "Docs pages", "each with its own database": "Every code piece"}


def what_of(t: dict) -> str:
    """What a run is, in the tab's fixed names, page rule 67: its name never
    says where it runs, its Where does. A run around the limit or outside
    its turn says so after its name."""
    block, name = t.get("block"), t["name"].removesuffix(AROUND).removesuffix(OUTSIDE)
    said = AROUND if t["name"].endswith(AROUND) else OUTSIDE if t["name"].endswith(OUTSIDE) else ""
    if block == "proof":
        named_ = "Measurement" if t.get("measure") else "Proof"
        return f"{named_}, making a test copy" if t.get("making") and going(t) else named_
    if t["group"] == "copy":
        return "Making a test copy"
    if t["group"] == "push":
        return "Push, scan and lint"
    if block == "whole":
        return "Proof" if t.get("orphan") else "Real tests and looks" if t["group"] == "deploy" else "Whole test run"
    if block == "deploy":
        # One deploy tried again names each try: its red first try reads apart from its second.
        return f"Deploy, try {t['tried']}" if t.get("of", 1) > 1 else "Deploy"
    if name.startswith("a run in "):
        return "Run in " + name.removeprefix("a run in ")
    if t.get("runner"):
        return "Backend runner, by itself"
    if t["group"] == "files":
        files = name.split(", ")
        return (f"Test file, {os.path.basename(files[0])}" if len(files) == 1 else f"{len(files)} test files") + said
    if t["group"] == "programs":
        return f"Program tests, {os.path.basename(name)}" if name not in (".", "") else "Tests at the root"
    if t["group"] == "tools":
        return f"Tool test file, {os.path.basename(name)}{said}"
    if t["group"] == "deploy":
        return f"Deploy gate, {name.removesuffix(' gate')}"
    return name


# Where a thing runs, page rule 67: one fixed word per place, the same on every page.
THIS_MAC, TEST_COPY, DEPLOY_COPY, GITHUB_, MY_SERVER, LAPTOP = (
    "This Mac", "Test copy", "Deploy copy", "GitHub", "My server", "Laptop stand-in")


def where_of(t: dict) -> str:
    """Where a run runs: a test copy's, a deploy's gates in its own copy of
    the commit, a deploy's target, else this Mac."""
    if t["group"] == "copy" or (t.get("block") == "whole" and t["group"] == "deploy"):
        return TEST_COPY
    if t["group"] == "deploy":
        return DEPLOY_COPY
    if t.get("block") == "deploy":
        return LAPTOP if t.get("target") == "laptop" else MY_SERVER
    if t["group"] == "github":
        return GITHUB_
    return THIS_MAC


def small(t: dict) -> bool:
    """A run of one test: a test file, a program's tests, a tool test file."""
    return "block" not in t


def standing(t: dict) -> str:
    """A run's mark: a failure first, whatever still runs."""
    if t.get("block") == "whole":
        if t["run"]["gone"] or any(r["kind"] == "failed" for _, rows in t["lanes"] for r in rows):
            return "failed"
    if t.get("block") == "proof" and any(r["kind"] == "failed" for r in flat([t])):
        return "failed"
    return t["kind"]


def going(t: dict) -> bool:
    return t["kind"] in ("running", "waiting")


def ended_at(t: dict):
    """A run's end, as its epoch, or None while it goes."""
    if going(t):
        return None
    if t.get("end") is not None:
        return t["end"]
    return t["at"] + int(t["seconds"] or 0) if t["seconds"] is not None else t["at"]


def usuals(found: list) -> dict:
    """Each proof's, whole run's and deploy's usual time: its kind's last
    green run before it, start to end, as each run's own files say them.
    Returns what a run of each kind starting now would show, by (its
    block, its group, whether a measurement): a measurement runs every
    step, a push's proof two."""
    last: dict = {}
    for t in sorted(found, key=lambda t: t["at"]):
        if "block" not in t:
            continue
        key = (t["block"], t["group"], bool(t.get("measure")))
        # A door's wait is no deploy: it keeps no usual time of a deploy's.
        t["usual"] = None if t["name"] == DOOR_NAME else last.get(key)
        if t["kind"] == "passed" and standing(t) == "passed" and (end := ended_at(t)) is not None:
            last[key] = end - t["at"]
    return last


def late_at(start: int, usual) -> int:
    """When a run begun at `start` reads late: twice its usual time in, or
    LATE_UNKNOWN in with none kept."""
    return start + (TIMES * usual if usual else LATE_UNKNOWN)


def late_runs(now: float) -> list:
    """Each proof, whole run and deploy a session runs or waits on, late
    now, as (its seat, what it is, its start, its usual time or None):
    lib/standstill.py's bell tells its session."""
    found = every()
    usuals(found)
    return [(t["owner"], what_of(t), t["since"] or t["at"], t["usual"]) for t in found
            if "block" in t and going(t) and t["owner"] and now >= late_at(t["since"] or t["at"], t["usual"])]


def slow_runs(now: float, limit: int) -> list:
    """Each test a session runs, a test file or a program's tests, past
    `limit` seconds, as (its seat, what it is, its start). One waiting for
    room is none. lib/standstill.py's bell reads them."""
    return [(t["owner"], what_of(t), t["since"] or t["at"]) for t in every()
            if small(t) and t["kind"] == "running" and t["owner"] and now - (t["since"] or t["at"]) >= limit]


def usual_now(names: list = ()) -> list:
    """What a run starting now shows as Usually, as (what it is, its time
    as the tab says it, or "unknown"): a push's proof, a measurement, a
    push's own scan and lint, a deploy, then each test file or tool test file in `names`,
    named from the project's root. tools/usual.py prints it, so a time a
    session tells me is the tab's own. GitHub's checks have none before
    their push is out: their usual time is that of the checks it runs."""
    found = every()
    last = usuals(found)
    small_ = {}
    for t in sorted((t for t in found if small(t) and t["kind"] == "passed" and t["seconds"] is not None),
                    key=lambda t: t["at"]):
        small_[t["name"]] = t["seconds"]
    said = [("Proof", last.get(("proof", "proof", False))),
            ("Measurement", last.get(("proof", "proof", True))),
            ("Push, scan and lint", shipped()[1]),
            ("Deploy", last.get(("deploy", "server", False))),
            *((name, small_.get(os.path.normpath(name))) for name in names)]
    return [(what, human(seconds) if seconds else "unknown") for what, seconds in said]


MARK_COLOUR = {"failed": "red", "running": "blue", "passed": "green", "waiting": "dim", "unknown": "dim",
               "skipped": "grey", "notready": "gold"}


def mark(kind: str) -> str:
    """A run's or a piece's mark: a cross, a dot, or a hollow ring."""
    return (f'<span class="tp-mark {kind}" style="--c:var(--{MARK_COLOUR[kind]})">'
            f'{"✕" if kind == "failed" else "<i></i>"}</span>')


def so_far(start: int, end) -> str:
    """How long a run took, or, while it goes, a span the page's script ticks."""
    return human(end - start) if end is not None else f'<span data-since="{start}">{human(0)}</span>'


def no_verdict(t: dict) -> bool:
    """A proof, whole run or deploy whose process went with no end in its files."""
    return bool(t.get("gone") or t.get("run", {}).get("gone")
                or (t.get("block") == "deploy" and t.get("exit") is None and not going(t)))


def whose(t: dict, nn: str) -> str:
    """A run's name, drawn, and whose it is when it is not tab NN's own,
    tag()'s, as a tag that reads apart at a glance. The tag is written
    after the name, and the page's style draws it first, its comma hidden:
    a long name never pushes it off a phone's edge. The tab's own run is
    its name alone."""
    return tagged(page.esc(what_of(t)), tag(t, nn))


def tagged(name: str, who: str) -> str:
    """A name, drawn, with whose it is when it is another's."""
    return (f'<span class="tp-what">{name}<span class="tp-comma">, </span><span class="tp-who">{page.esc(who)}'
            f'</span></span>' if who else name)


def usually(seconds) -> str:
    """A run's usual time, or "unknown" when none is kept."""
    return human(seconds) if seconds else "unknown"


def place_row(t: dict, nn: str) -> str:
    """One row of the table: its mark, what, where, its start, so far, usually."""
    end = ended_at(t)
    # A run says why it waits, how it ended with no result, or how it failed.
    why = (f" · {t['why']}" if t["why"] and (t.get("orphan") or t["kind"] != "passed"
                                             and (small(t) or t.get("block") in ("deploy", "proof"))) else "")
    if no_verdict(t):
        why = " · no verdict: its process is gone"
    # A running test's ▲, page.py's rule 64's sign, sits beside its time: no bar draws it.
    sign = late([{"kind": "running", "from": t["since"] or t["at"], "usual": t["usual"], "alone": True}]) \
        if small(t) and t["kind"] == "running" else ""
    return (f"<tr><td>{mark(standing(t))}</td><td>{whose(t, nn)}{page.esc(why)}</td>"
            f"<td>{where_of(t)}</td><td>{when(t['at'])}</td>"
            f"<td>{so_far(t['at'], end)}{' ' + sign if sign else ''}</td><td>{usually(t['usual'])}</td></tr>")


def waiting_fold(waiting: list, nn: str) -> str:
    """Each run of one test waiting, as one line saying why, folded under
    the top table: pressed, each run's own row. A row says why its run
    waits only when its session has one waiting: the limit's log names a
    session's newest line, never which of its runs it is of."""
    if not waiting:
        return ""
    why = lambda t: re.sub(r"^waits ", "", t["why"])
    told = {}
    for t in waiting:
        told.setdefault((tag(t, nn), why(t)), None)
    reasons = " · ".join((f"{who}: " if who else "") + said for who, said in told)
    count: dict = {}
    for t in waiting:
        count[t["owner"], t.get("claude")] = count.get((t["owner"], t.get("claude")), 0) + 1
    rows = [place_row(t if count[t["owner"], t.get("claude")] == 1 else {**t, "why": ""}, nn)
            for t in sorted(waiting, key=lambda t: t["at"])]
    n = len(waiting)
    return (f'<details class="tp-earlier"><summary><span>{mark("waiting")}{n} run{"s" * (n != 1)} '
            f'wait{"s" * (n == 1)} · {page.esc(reasons)}</span></summary>{table(rows)}</details>')


# GitHub's reader asks again this often, GITHUB's every.
ASKS_EVERY = 10


def push_name(push: dict) -> str:
    """A push, named by its commit: two pushes on GitHub at once read apart."""
    return f"Push checks, {push['sha'][:7]}"


def push_of(nn: str):
    """Session NN's push, as GitHub checks it, or None. Before GitHub's
    first answer, its watch alone shows it, running."""
    if got := pushes().get(nn):
        return got
    watched = wake.shared("watches", lambda: watches(processes(), seats())).get(nn)
    return watched and {"sha": watched[0], "said": "", "at": watched[1], "red": 0, "running": 1,
                        "checks": [], "usual": None}


def push_going(push) -> bool:
    """Whether GitHub checks a push now. One it has started no check on yet
    goes; one it does not answer is not known to."""
    return bool(push) and not push.get("said") and not push_ended(push)


def push_ended(push: dict) -> bool:
    """Whether GitHub's checks of a push all ended. One GitHub does not
    answer may still run, so it never has."""
    return not push.get("said") and not push["running"] and bool(
        [c for c in push["checks"] if c["kind"] != "skipped"])


def push_row(push: dict, who: str) -> str:
    """A push, as GitHub checks it, timed from the moment it left: a push
    GitHub has not started a check on yet still runs, and one GitHub does
    not answer runs on, its mark unknown."""
    counted = [c for c in push.get("checks", []) if c["kind"] != "skipped"]
    start = push["at"]
    what = tagged(page.esc(push_name(push)), who)
    if push.get("said"):
        return (f"<tr><td>{mark('unknown')}</td><td>{what} · {page.esc(push['said'])}, asked again every "
                f"{ASKS_EVERY} s</td><td>{GITHUB_}</td><td>{when(start)}</td><td>{so_far(start, None)}</td>"
                f"<td>{usually(push.get('usual'))}</td></tr>")
    ends = [c["began"] + c["seconds"] for c in counted if c["seconds"] is not None and c["began"]]
    kind = "failed" if push["red"] else "passed" if push_ended(push) else "running"
    end = max(ends, default=start) if push_ended(push) else None
    return (f"<tr><td>{mark(kind)}</td><td>{what}</td><td>{GITHUB_}</td><td>{when(start)}</td>"
            f"<td>{so_far(start, end)}</td><td>{usually(push.get('usual'))}</td></tr>")


def push_red(push: dict) -> str:
    """A red push's own words: each check that failed, by name."""
    reds = [c for c in push.get("checks", []) if c["kind"] == "failed"]
    if not reds:
        return ""
    said = ", ".join(f"{c['name']} {c['why'] or 'failed'}" for c in reds)
    return (f'<div class="tp-red">{mark("failed")}<b>{page.esc(push_name(push))} · {GITHUB_}:</b> '
            f'{page.esc(said)}</div>')


def table(rows: list) -> str:
    return ('<table class="tp-where"><thead><tr><th></th><th>What</th><th>Where</th><th>Started</th>'
            f'<th>So far</th><th>Usually</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


def today(own: list) -> str:
    """One line: the day's proofs, their minutes, their greens, and the
    minutes run past a first red. The day is the newest run's."""
    if not own:
        return ""
    on = day(max(t["at"] for t in own))
    proofs_ = [t for t in own if t.get("block") == "proof" and day(t["at"]) == on and not going(t)]
    if not proofs_:
        return ""
    minutes = sum(ended_at(t) - t["at"] for t in proofs_) / 60
    greens = sum(standing(t) == "passed" for t in proofs_)
    past = sum(max(0, ended_at(t) - first_red(t)) for t in proofs_ if first_red(t) is not None) / 60
    gold = ' class="tp-gold"' if past >= 1 else ""
    return (f'<div class="tp-today"><b>Today</b> · {len(proofs_)} proof{"s" * (len(proofs_) != 1)} · '
            f'{round(minutes)} min of testing · {greens} green<span{gold}> · {round(past)} min run past a '
            f'first red</span></div>')


def pieces_of(t: dict) -> list:
    """Every piece of a run that ends red, each with its end: a proof's
    steps and Lint lines and each part of a whole run it ran, or a whole
    run's parts."""
    if t.get("block") == "whole":
        return [r for _, rows in t["lanes"] for r in rows]
    out = []
    for s in t.get("steps", []):
        out += s["lines"] or ([r for _, rows in s["whole"]["lanes"] for r in rows] if s.get("whole") else [s])
    return out


def first_red(t: dict):
    """When a run first knew a red, as its epoch, or None."""
    ends = [(p.get("began") or p["at"]) + (p["seconds"] or 0) for p in pieces_of(t)
            if p["kind"] == "failed" and (p.get("began") or p["at"])]
    return min(ends, default=None)


def red_words(t: dict) -> str:
    """A red run's own words: every red part, each failing test of it on a
    line of its own, a file cut at its time limit said so."""
    out = []
    for p in (p for p in pieces_of(t) if p["kind"] == "failed"):
        said = [c["name"] + ("" if c["why"] in ("", "failed") else f", {c['why']}") for c in p.get("children") or []]
        for words in said or [p["why"] or "red"]:
            out.append(f'<div class="tp-red">{mark("failed")}<b>{page.esc(part_name(p["name"]))}:</b> '
                       f'{page.esc(words)}</div>')
    return "".join(out)


def ready_words(t: dict) -> str:
    """A step not ready: what it waits on, in the proof's own words. Never red."""
    waits = [s for s in t.get("steps", []) if s["kind"] == "notready"]
    return "".join(f'<div class="tp-ready">{mark("notready")}<b>{page.esc(step_row(s, t))}:</b> '
                   f'{page.esc(s["why"] or "not ready")}</div>' for s in waits)


def gone_words(t: dict) -> str:
    """Above the clock, a run with no verdict says so: its process went with no end in its files."""
    return (f'<div class="tp-red">{mark("unknown")}<b>{page.esc(what_of(t))}:</b> no verdict: its process is gone'
            f'</div>' if no_verdict(t) else "")


def step_words(t: dict) -> str:
    """A step's own words, where no red or not-ready line says them: a
    push's real tests saying how many parts it kept green."""
    return "".join(f'<div class="tp-today">{page.esc(step_row(s, t))} · {TEST_COPY} · {page.esc(s["why"])}</div>'
                   for s in t.get("steps", []) if KEPT_SAID.search(s["why"] or ""))


# A step's words when it kept parts green from an earlier proof, proof.ts's.
KEPT_SAID = re.compile(r"^\d+ of \d+ parts? kept green")


def piece(p: dict, *, slow_: str = "") -> dict:
    """One bar: its start and end as epochs, or none yet, its usual, its kind."""
    began = p.get("began") or p.get("since")
    if began is None and p["kind"] in ("passed", "failed") and p["at"]:
        began = p["at"]
    end = began + p["seconds"] if began is not None and p["seconds"] is not None else None
    if p["kind"] == "running":
        end = None
    # A part kept green from an earlier proof ran nowhere now: it draws no bar, only its words.
    kept = p["kind"] == "passed" and p["why"] == "kept green"
    return {"name": part_name(p["name"]), "kind": p["kind"], "from": None if kept else began,
            "to": None if kept else end, "usual": p.get("usual"), "slow": slow_, "kept": kept}


def slow_of(p: dict, run: dict, at: int, usual_files: dict) -> str:
    """A part past twice its usual time: "▲", or its slow file, the one at
    twice its own usual, from the part's <n>.times beside its log. A part
    not slow says nothing."""
    if p["kind"] != "passed" or not p["usual"] or (p["seconds"] or 0) < TIMES * p["usual"]:
        return ""
    worst, name = 0.0, ""
    for row in text(run["folder"], f"{at:03d}.times").splitlines():
        path, _, ms = row.rpartition("\t")
        if not ms.isdigit():
            continue
        before = usual_files.get(path)
        times = int(ms) / before if before else 0
        if times >= TIMES and times > worst:
            worst, name = times, os.path.basename(path)
    return name or "▲"


def file_times(before: int) -> dict:
    """Each test file's milliseconds in the newest whole run before `before`
    that ran it: its usual."""
    out: dict = {}
    for folder in runs():
        if began(folder) >= before:
            break
        for name in os.listdir(folder):
            if name.endswith(".times"):
                for row in text(folder, name).splitlines():
                    path, _, ms = row.rpartition("\t")
                    if ms.isdigit():
                        out[path] = int(ms)
    return out


def lane_rows(w: dict, merged: str = "") -> list:
    """A whole run's lanes as rows: each lane one row, its parts under it.
    `merged` names one row holding every lane's parts."""
    run = w["run"]
    order = [name for _, name in parts(run)]
    files = file_times(run["began"])
    rows = []
    for lane, members in w["lanes"]:
        pieces = [piece(p, slow_=slow_of(p, run, order.index(p["name"]) + 1, files)) for p in members]
        rows.append((LANE_NAMES.get(lane, lane[:1].upper() + lane[1:] or "Every code piece"), pieces))
    if merged:
        return [(merged, [x for _, ps in rows for x in ps])]
    return [r for r in rows if r[1]]


def step_row(s: dict, proof: dict) -> str:
    """A proof's step, by what it checks: a measurement's real tests and
    looks are its consoles and screens, a push's are its one real step."""
    name = s["name"].lower()
    if "band 00" in name:
        return "Test app starting"
    if "real tests" in name or "looks" in name:
        return "Consoles and screens" if proof.get("measure") else "Real tests and looks"
    if "whole test run" in name:
        return "Every code piece"
    named_ = s["name"].removeprefix("the ")
    return named_[:1].upper() + named_[1:]


def clock_rows(t: dict) -> list:
    """The open run on one clock: (its row's name, its pieces, where it
    runs when not this Mac), in order. A measurement's steps before its
    whole test run are its safety checks; a push's proof shows each step
    as its own row, its real tests on their test copy."""
    if t.get("block") == "whole":
        return lane_rows(t)
    steps = t["steps"]
    first_whole = next((i for i, s in enumerate(steps) if "whole test run" in s["name"].lower()), len(steps))
    if not t.get("measure"):
        first_whole = 0
    rows = []
    checks = [piece(s) | {"name": step_row(s, t)} for s in steps[:first_whole]]
    if checks:
        rows.append(("Safety checks", checks))
    for s in steps[first_whole:]:
        named = step_row(s, t)
        where = TEST_COPY if REAL_STEP in s["name"].lower() else ""
        # Each part it kept green from an earlier proof: no bar, its words alone.
        kept = [{"name": part_name(k["name"]), "kind": "passed", "from": None, "to": None, "usual": None,
                 "slow": "", "kept": True, "kept_from": k.get("from")} for k in s.get("kept_parts", [])]
        if s.get("whole"):
            lanes = lane_rows(s["whole"], merged="" if named == "Every code piece" else named)
            rows += [(name_, pieces + (kept if i == len(lanes) - 1 else []), where)
                     for i, (name_, pieces) in enumerate(lanes)]
        elif kept:
            rows.append((named, kept, where))
        else:
            part = "Making a test copy" if s["kind"] == "running" and where else named
            rows.append((named, [piece(s) | {"name": part}], where))
    return rows


def late(pieces: list) -> str:
    """A running piece's ▲, hidden until it runs late, late_at()'s: the
    page's script shows it at its data-late, the earliest here. A run of
    one bar with no usual time kept still reads late; a part of a run never does."""
    at = [late_at(p["from"], p["usual"]) for p in pieces
          if p["kind"] == "running" and (p["usual"] or p.get("alone")) and p["from"] is not None]
    return f'<span class="tp-slow tp-late" data-late="{min(at)}" hidden></span>' if at else ""


def signals(pieces: list) -> str:
    """Beside a row's bar, signs alone: a red's ✕, a slow part's ▲."""
    red = '<b class="tp-x">✕</b>' if any(p["kind"] == "failed" for p in pieces) else ""
    slow = '<span class="tp-slow">▲</span>' if any(p["slow"] for p in pieces) else late(pieces)
    return red + slow


def part_words(p: dict) -> str:
    """Beside an opened part: its time, and its slow file; a part kept green
    says so. A part not started says nothing."""
    if p.get("kept"):
        return "kept green" + (f", from {when(p['kept_from'])}" if p.get("kept_from") else "")
    if p["from"] is None:
        return ""
    time_ = so_far(p["from"], p["to"])
    red = '<b class="tp-x">✕</b>' if p["kind"] == "failed" else ""
    file = "" if p["slow"] in ("", "▲") else f' {page.esc(p["slow"])}'
    slow = f'<span class="tp-slow">▲{file}</span>' if p["slow"] else late([p])
    return red + time_ + slow


def alone_words(p: dict) -> str:
    """Under a run of one bar's name: where it runs, its time so far, its
    usual time when one is kept, and its ▲."""
    usual = f' · usually {human(p["usual"])}' if p["usual"] else ""
    return f'{p.get("where") or THIS_MAC} · ' + so_far(p["from"], p["to"]) + usual + late([p])


def bar(p: dict) -> str:
    """One bar, as the page's script lays it on the clock. A part kept green draws none."""
    if p.get("kept"):
        return ""
    attrs = "".join(f' data-{k}="{v}"' for k, v in (("from", p["from"]), ("to", p["to"]), ("usual", p["usual"]))
                    if v is not None)
    return (f'<span class="tp-bar {p["kind"]}" style="--c:var(--{MARK_COLOUR[p["kind"]]})"{attrs}'
            f' title="{page.esc(p["name"])}"></span>')


def track(pieces: list, words: str) -> str:
    return (f'<span class="tp-track">{"".join(bar(p) for p in pieces)}'
            f'{f"<span class=tp-words>{words}</span>" if words else ""}</span>')


def lit(pieces: list) -> str:
    return " lit" if any(p["kind"] == "running" for p in pieces) else ""


def timeline(t: dict) -> str:
    """The open run on one clock: each row its bars, opened on a press to
    each piece's own time. Rows overlapping in time run together; the row
    running now is lit. The clock starts when its first piece starts: a
    run's wait for its turn is drawn nowhere on it, only in the table. A
    run with no piece started yet draws no clock."""
    return clock_of(clock_rows(t), t["usual"], going(t))


def clock_of(rows: list, usual, going_: bool, began=None) -> str:
    """Rows on one clock: (a row's name, its pieces). A row is a lane,
    opened on a press to its parts; a row whose piece says `alone` is one
    bar, its time under its name. The clock starts at `began`, or at its
    first piece's start when that is earlier or none is given."""
    started = [p["from"] for _, pieces, *_ in rows for p in pieces if p["from"] is not None]
    if not started:
        return ""
    started += [began] if began else []
    out = []
    for name, pieces, *where in rows:
        if pieces[0].get("alone"):
            # Its name comes drawn, its session's tag in it.
            out.append(f'<div class="tp-row tp-alone{lit(pieces)}"><span class="tp-row-name">{name}'
                       f'<span class="tp-said">{alone_words(pieces[0])}</span></span>{track(pieces, "")}</div>')
            continue
        at = f'<span class="tp-at"> · {where[0]}</span>' if where and where[0] else ""
        head = f'<span class="tp-row-name{lit(pieces)}">{page.esc(name)}{at}</span>'
        parts_ = "".join(f'<div class="tp-row tp-part{lit([p])}"><span class="tp-row-name">{page.esc(p["name"])}'
                         f'</span>{track([p], part_words(p))}</div>' for p in pieces)
        out.append(f'<details class="tp-lane"><summary class="tp-row">{head}{track(pieces, signals(pieces))}'
                   f'</summary>{parts_}</details>')
    attrs = f' data-began="{min(started)}"' + (f' data-usual="{usual}"' if usual else "")
    attrs += ' data-going=""' if going_ else ""
    ones = " tp-ones" if all(pieces[0].get("alone") for _, pieces, *_ in rows) else ""
    return (f'<div class="tp-time{ones}"{attrs}>{"".join(out)}<div class="tp-row tp-axis"><span class="tp-row-name">minutes in</span>'
            f'<span class="tp-track"></span></div></div>')


def alone_clock(runs_: list, nn: str) -> str:
    """Every deploy going now, on one clock, a row each. Its row is named
    as its table row is."""
    rows = []
    for t in sorted(runs_, key=lambda t: t["at"]):
        rows.append((whose(t, nn), [{"name": what_of(t), "kind": "running", "from": t["since"] or t["at"],
                                          "to": None, "usual": t["usual"], "slow": "", "alone": True,
                                          "where": where_of(t)}]))
    began = min((p["from"] for _, ps in rows for p in ps), default=0)
    # The clock runs to the last usual end among its rows.
    usual = max((p["from"] + p["usual"] - began for _, ps in rows for p in ps if p["usual"]), default=None)
    return clock_of(rows, usual, True)


def push_clock(push: dict) -> str:
    """A push as GitHub checks it, on one clock from the moment it left:
    one lane, GitHub's checks, each check its part. Before GitHub names a
    check, one bar runs from the push's start."""
    counted = [c for c in push.get("checks", []) if c["kind"] != "skipped"]
    pieces = [piece(c) for c in counted] or [{"name": "GitHub's checks", "kind": "running", "from": push["at"],
                                              "to": None, "usual": push.get("usual"), "slow": ""}]
    return clock_of([("GitHub's checks", pieces)], push.get("usual"), True, began=push["at"])


def parts_of(t: dict) -> list:
    """A run's parts, by name, with how each ended: a whole run's, a proof's,
    or itself. A run in a scratch folder has none of the project's."""
    if t.get("elsewhere"):
        return []
    if small(t):
        return [(t["name"], t["kind"])]
    return [(p["name"], p["kind"]) for p in pieces_of(t)]


def globs(part: str) -> list:
    """The test files a part runs, as its package's script names them, each
    from the project's root: `code/x/backend test:real` → its quoted globs,
    `code/x/backend/real/*.test.ts`. None for a part that names no script."""
    folder, _, script = part.partition(" ")
    try:
        with open(os.path.join(ROOT, folder, "package.json")) as f:
            command = json.load(f).get("scripts", {}).get(script, "")
    except (OSError, ValueError):
        return []
    return [os.path.normpath(os.path.join(folder, g)) for g in re.findall(r'"([^"]*\*[^"]*)"', command)]


# What opens a green's name when GitHub's check passed it, not a run on this Mac.
GITHUB_GREEN = "github: "


def covers(passed: str, red: str) -> bool:
    """Whether a part that passed ran the red: the same name; a part
    whose script's files hold every test file the red ran; a part of the
    folder a red names alone, a program's run with no test file named; or
    GitHub's check of the red's layer, named as one folder of its path,
    as shop-console is of code/shop-console/frontend."""
    if passed == red:
        return True
    files = red.split(", ")
    if passed.startswith(GITHUB_GREEN):
        return all(passed.removeprefix(GITHUB_GREEN) in re.split(r"[/ ]", f) for f in files)
    if not any(TEST_FILE.search(f) for f in files) and passed.startswith(red + " "):
        return True
    matched = globs(passed)
    return bool(matched) and all(TEST_FILE.search(f) and any(fnmatch.fnmatch(f, g) for g in matched)
                                 for f in files)


def greens() -> list:
    """Each check GitHub passed on the newest push or one before it, as
    (its end, its name behind GITHUB_GREEN)."""
    return (pushes().get("") or {}).get("greens", [])


def still_red(earlier: list, everything: list) -> list:
    """Each older red part no later green covered, newest first. A green
    is any run started after the red that passed its part, whoever
    started it, on this Mac or under a push's proof, or a check GitHub
    passed after it. A red of test files also goes once each file it ran,
    its wildcards opened, passed in a run started after it, whatever else
    that run held; a run narrowed to some of a file's tests is none."""
    passes = [(t["at"], n) for t in everything if not t.get("narrowed")
              for n, k in parts_of(t) if k == "passed"] + greens()
    ran = [(t["at"], {f for f in t["ran"] if not WILD.search(f)}, [wildcard(f) for f in t["ran"] if WILD.search(f)])
           for t in everything if t["kind"] == "passed" and t.get("ran") and not t["narrowed"]
           and not t.get("elsewhere")]

    def passed_each(t: dict) -> bool:
        later = [(files, wild) for at, files, wild in ran if at > t["at"]]
        had = opened_files(t.get("ran") or [])
        return bool(had) and all(any(f in files or any(w.match(f) for w in wild) for files, wild in later)
                                 for f in had)

    out = []
    for t in sorted(earlier, key=lambda t: -t["at"]):
        # A run's name leaves its wildcards out: a pass of the same name, on
        # this Mac, may have run none of them.
        by_name = [(at, p) for at, p in passes if p.startswith(GITHUB_GREEN)] \
            if any(WILD.search(f) for f in t.get("ran") or []) else passes
        for n, k in parts_of(t):
            if k == "failed" and all(n != x[1] for x in out) \
                    and not any(at > t["at"] and covers(p, n) for at, p in by_name) and not passed_each(t):
                out.append((t, n))
    return out


def before(own: list, live_: list, found: list, ended: list, nn: str, reds_too: list = (),
           shells_: list = (), waits: int = 0) -> str:
    """Below what runs now: every older red no run of `found` passed
    since, whatever its day, `reds_too`'s too; another's fold into one
    line, each tagged; then every run of the newest run's day that ended,
    folded: each big run, each small run that failed or kept no result,
    the rest as one count; `ended`, the rows of each push and deploy that
    ended; and `shells_`, each background shell that ended, `waits` of
    them only waiting. Its head names that day as the page's script reads
    it: today, yesterday, or its date; its last line says 1100 restarted."""
    newest = max([t["at"] for t in own] + [at for at, _ in [*ended, *shells_]], default=0)
    today_ = day(newest)
    past = [t for t in own if t not in live_ and not going(t)]
    rest = [t for t in past if day(t["at"]) == today_]
    reds = still_red(past + list(reds_too), found)
    if not rest and not ended and not reds and not shells_:
        return ""
    # A run the limit cut says so: its time limit, never its tests, ended it.
    still = lambda t, n: (f'<div class="tp-still">{mark("failed")}<b>Still red since {when(t["at"])} · '
                          f'{page.esc(part_name(n) if not small(t) else what_of(t))}'
                          f'{" · " + CUT if t.get("why") == CUT else ""}'
                          f'{" · " + page.esc(tag(t, nn)) if tag(t, nn) else ""}</b></div>')
    # The tab's own reds show; another's fold into one line, saying whose.
    others = [(t, n) for t, n in reds if tag(t, nn)]
    lines_ = "".join(still(t, n) for t, n in reds if not tag(t, nn))
    if others:
        owners = " · ".join(dict.fromkeys(page.esc(tag(t, nn)) for t, _ in others))
        lines_ += (f'<details class="tp-earlier"><summary><span>{mark("failed")}{len(others)} '
                   f'red{"s" * (len(others) != 1)} still standing · {owners}</span></summary>'
                   f'{"".join(still(t, n) for t, n in others)}</details>')
    # 1100 restarted on the day shown, after a run of it: a run keeping no
    # line that ended before then is gone, so the fold's last line says so.
    restarted = (f'<div class="tp-today">{mark("unknown")}1100 restarted at {when(STARTED)}: '
                 f'a run that keeps no line and ended before then is not shown</div>'
                 if day(STARTED) == today_ and any(t["at"] < STARTED for t in rest) else "")
    big = [t for t in rest if not small(t)]
    tiny = [t for t in rest if small(t)]
    # A small run red or with no result kept takes its own row, at its
    # newest run: one rerun green since is in the count alone.
    newest_of = {(t["group"], t["name"]): t for t in sorted(tiny, key=lambda t: t["at"])}
    shown = [t for t in newest_of.values() if standing(t) in ("failed", "unknown")]
    rows = [row for _, row in sorted([*((t["at"], place_row(t, nn)) for t in big + shown), *ended, *shells_],
                                     key=lambda r: -r[0])]
    count = ""
    if tiny:
        # A red that passed since is left out: the count is what still fails.
        red = len({id(t) for t, _ in reds} & {id(t) for t in tiny})
        count = f" · {len(tiny)} small run{'s' * (len(tiny) != 1)}" + (f", {red} red" if red else "")
    n = len(rows) - len(shown) - len(shells_)
    # A shell that only waits on other sessions is listed, never counted.
    ran_ = len(shells_) - waits
    earlier = f'<span data-day="{newest}" data-word="">Earlier today</span>'
    head = (earlier + (f" · {n} run{'s' * (n != 1)}" if n else "")
            + (f" · {ran_} shell{'s' * (ran_ != 1)}" if ran_ else "") + count)
    inside = (table(rows) if rows else "") + restarted
    # Its head in one span: on a phone the summary lays its children in a row.
    fold = (f'<details class="tp-earlier"><summary><span>{head}</span></summary>{inside}</details>'
            if rest or ended or shells_ else "")
    return f'<div class="tp-before">{lines_}{fold}</div>'


STYLE = "<style>\n" + page.shared("tests.css") + "</style>\n"


def chosen(own: list) -> list:
    """The open runs: each own run still going, newest first, else the newest."""
    live_ = sorted((t for t in own if going(t)), key=lambda t: -t["at"])
    return live_ or sorted(own, key=lambda t: -t["at"])[:1]


def chart(t: dict, nn: str) -> tuple:
    """A proof's or whole run's clock, as (its name, the clock, where it runs)."""
    return whose(t, nn), timeline(t), where_of(t)


def clocks(charts: list) -> str:
    """Every clock, in one box: each (its name, the clock, where it runs),
    its name always on a line of its own above it (page rule 62), then
    where, dim. Running now names no place: each of its rows says its own."""
    out = "".join(f'<div class="tp-chart-name">{name}'
                  f'{f"<span class=tp-at> · {where}</span>" if where else ""}</div>{clock}'
                  for name, clock, where in charts if clock)
    return f'<div class="tp-clocks">{out}</div>' if out else ""


def deploy_checks(rows: list) -> str:
    """Each check and gate of a deploy, in its log's order, its mark before
    its name: a gate with its seconds, a failed one with why."""
    return " ".join(mark(r["kind"]) + page.esc(
        r["name"] + (f" {human(r['seconds'])}" if r["seconds"] is not None else "")
        + (f" · {r['why']}" if r["why"] and r["kind"] != "passed" else "")) for r in rows)


def deploy_words(t: dict) -> str:
    """A deploy's own words, as it runs: each check its log passed so far, then what it does now."""
    return f'<div class="tp-step">{mark("running")}<b>Deploy, {where_of(t)}:</b> {deploy_checks(t["rows"])}</div>'


def deploy_red(t: dict) -> str:
    """A red or not-ready deploy's own words: the check that failed, its
    error, or what was not ready; then each check it ran, the failed one among them."""
    if t["kind"] not in ("failed", "notready"):
        return ""
    cls = "tp-red" if t["kind"] == "failed" else "tp-ready"
    ran = [r for r in t["rows"] if not r.get("end")]
    return (f'<div class="{cls}">{mark(t["kind"])}<b>Deploy, {where_of(t)}:</b> '
            f'{page.esc(t["why"] or "deploy exit " + str(t["exit"]))}</div>'
            + (f'<div class="tp-step">{deploy_checks(ran)}</div>' if ran else ""))


def pusher(sha: str) -> str:
    """The seat whose push left with `sha`, as hooks/8-ship.py kept it, or ""."""
    for line in reversed(text(place("SHIPS")).splitlines()):
        if (m := LINE.match(line)) and (s := SHIP.match(m.group(2))) and s.group(1) == f"pushed {sha[:8]}":
            return s.group(3)
    return ""


def pushed_by(push: dict, nn: str) -> str:
    """Whose a push is, as tab NN says it, tag()'s, from the seat its
    push's line kept, `--` for a session with no number. One no /8-ship
    pushed, I pushed in Terminal."""
    seat = pusher(push["sha"])
    if not seat.isdigit():
        return "a session with no number" if seat else "you, in Terminal"
    t = test("a push", "passed", "push", None, push["at"], seat=seat)
    owned([t])
    return tag(t, nn)


def drawn(nn: str) -> str:
    """Every test on this Mac, as session NN's tab draws it, or one line when none ran."""
    found = every()
    usuals(found)
    tests = mine(found, nn)
    own = [t for t in tests if t["owner"] == nn and t.get("block") != "deploy"]
    others = [t for t in tests if t["owner"] != nn and going(t)]
    # An earlier session of this seat: its runs, tagged. Any other ended
    # session: its reds still standing, from the newest run's day or the one before.
    earlier = [t for t in earlier_seat(found, nn) if t.get("block") != "deploy"]
    newest_at = max((t["at"] for t in found), default=0)
    stale = [t for t in ended_elsewhere(found, nn) if t.get("block") != "deploy" and t["at"] >= newest_at - 86400]
    # The push this session's watch waits on, then the newest on record, when another.
    my_push, newest_push = push_of(nn), pushes().get("")
    if my_push and newest_push and newest_push["sha"] == my_push["sha"]:
        newest_push = None
    # Two tries begun in one second: the later try is the newest.
    newest_deploy = max((t for t in found if t.get("block") == "deploy"),
                        key=lambda t: (t["at"], t.get("tried", 1)), default=None)
    sh = shells_of(nn)
    if not own and not others and not earlier and not stale and not my_push and not newest_push \
            and not newest_deploy and not sh["live"] and not sh["ended"]:
        body = page.blank("No test run on this Mac.")
    else:
        # A run I ran in Terminal shows on every tab: while it goes, as another's; once ended, among the earlier.
        nobody = [t for t in tests if t["nobody"] and not going(t) and t.get("block") != "deploy"]
        open_ = chosen(own) or chosen(nobody)
        # The top table: what runs right now, by its start. Each run of one
        # test waiting folds into one line under it, waiting_fold()'s. A
        # whole run waiting its turn draws no row: it is no run yet. A push
        # refused on its way out stays until its next push. What ended goes
        # under Earlier today.
        deploys_ = [t for t in found if t.get("block") == "deploy"]
        now = [t for t in own + others if t["kind"] == "running" and t.get("block") != "deploy"]
        waiting = [t for t in own + others if t["kind"] == "waiting" and (small(t) or t.get("block") == "proof")]
        pinned = [t for t in own if t["group"] == "push" and t["kind"] == "failed"]
        top = [(t["at"], place_row(t, nn)) for t in now + [t for t in waiting if not small(t)] + pinned]
        top += [(t["at"], place_row(t, nn)) for t in deploys_ if going(t)]
        ended, pushed, words = [], [], ""
        for push, mine_ in ((my_push, True), (newest_push, False)):
            if push:
                who = "" if mine_ else pushed_by(push, nn)
                # A push GitHub does not answer stays up top: its checks may still run.
                (ended if push_ended(push) else top).append((push["at"], push_row(push, who)))
                name = tagged(page.esc(push_name(push)), who)
                pushed += [] if push_ended(push) or push.get("said") else [(name, push_clock(push), GITHUB_)]
                words += push_red(push)
        if newest_deploy and not going(newest_deploy):
            ended.append((newest_deploy["at"], place_row(newest_deploy, nn)))
            words += deploy_red(newest_deploy)
        elif newest_deploy and newest_deploy.get("tried", 1) > 1:
            # A later try going: the try before it sits under Earlier
            # today, its red words off the top, which the live try holds.
            last = max((t for t in deploys_ if not going(t)), key=lambda t: t["at"], default=None)
            ended += [(last["at"], place_row(last, nn))] if last else []
        words += "".join(deploy_words(t) for t in deploys_ if t["kind"] == "running")
        rows = [row for _, row in sorted(top, key=lambda r: r[0])]
        # A clock for each open run of this session's, every other still
        # going, each push GitHub checks, then each deploy, on one clock.
        # A run of one test has its row alone, its ▲ beside its time.
        charts = [*[t for t in open_ if t.get("block") in ("proof", "whole")],
                  *[t for t in others if t.get("block") in ("proof", "whole")]]
        # A deploy waiting at its door draws its bar too: its wait is what I watch.
        alone = [t for t in deploys_ if going(t)]
        quiet = "Nothing runs now." if not sh["live"] else "No test of its own runs now."
        body = ('<div class="tp">' + today(own) + (table(rows) if rows else page.blank(quiet))
                + waiting_fold([t for t in waiting if small(t)], nn)
                + crashed(sh["ended"], sh["live"], nn)
                + "".join(red_words(t) for t in open_ if standing(t) == "failed")
                + "".join(gone_words(t) + ready_words(t) for t in open_) + words
                + clocks([*(chart(t, nn) for t in charts), *pushed, ("Running now", alone_clock(alone, nn), "")])
                + "".join(step_words(t) for t in open_)
                + before(own + nobody + earlier, now + pinned, found, ended, nn, stale,
                         [(r["at"], ended_shell_row(r, nn)) for r in sh["ended"]],
                         sum("transcript.py wait" in r["cmd"] for r in sh["ended"]))
                + shell_rows(sh["live"], nn) + "</div>")
    owner = (page.registry.entries().get(nn) or {}).get("session_id", "")
    return page.render(f"{nn}-tests", [("", live.watch(owner) + STYLE + body
                                        + f'<script src="{live.src("tests.js")}"></script>\n')], refresh=0)


def tab(nn: str):
    """Session NN's Tests tab, as (its line, the file it was born with), or
    None while it holds no test of its own. Its line is its newest batch's
    state, each test at its newest run there: running, as it also reads
    while GitHub checks its push; waits; then every red of its own still
    standing, of any batch; a result not kept, or GitHub not answering its
    push; or passed. With no test of its own, its push's checks, else its
    shells running, whose tab shows them. A failure a later green covered,
    still_red()'s, is stale and counts for none."""
    # Home draws every session's tab at once: each reads the same tests.
    everything = wake.shared("tests", every)
    all_own = [t for t in mine(everything, nn) if t["owner"] == nn]
    found = batches(all_own)
    push = push_of(nn)
    if not found and not push:
        live_ = shells_of(nn)["live"]
        return (f"{len(live_)} shell{'s' * (len(live_) != 1)} running", place("HOLDERS")) if live_ else None
    if not found:
        line = (push["said"] or ("running" if push_going(push) else
                                 f"{push['red']} failed" if push["red"] else "passed"))
        return line, place("PUSHES")
    # Each test at its newest run in the batch: a red rerun green since fails nothing.
    own = list({(t["group"], t["name"]): t for t in found[0]["tests"]}.values())
    # A red a later green covered is stale: it counts for nothing, and lights no dot.
    failed = len(still_red([t for t in all_own if not going(t)], everything))
    line = ("running" if push_going(push) or any(t["kind"] == "running" for t in own) else
            "waits" if any(t["kind"] == "waiting" for t in own) else f"{failed} failed" if failed else
            "result not kept" if any(t["kind"] == "unknown" for t in own) else
            push["said"] if push and push.get("said") else "passed")
    newest = runs(nn)
    return line, newest[-1] if newest else place("LIMIT_LOG")


def files(nn: str) -> list:
    """The runs' folder, every run's folder, session NN's newest run's
    files, where each proof stands, the limit's log, the tool test files'
    turn and log, and the pushes' reflog."""
    found, mine_ = runs(), runs(nn)[-1:]
    return [LOGS, *found, *(os.path.join(f, n) for f in mine_ for n in ("run.log", "lanes", "exit", "pid", "session")),
            *proving(), place("LIMIT_LOG"), place("TOOL_LOG"), place("TURN"), *deploying(), place("PUSHES"),
            place("SHIPS")]


def proving() -> list:
    """Where a proof comes, and where each one stands: its runs' folder, each run's folder and its standing.json."""
    folder = place("PROOFS")
    try:
        names = sorted(n for n in os.listdir(folder) if STAMP.fullmatch(n))
    except OSError:
        names = []
    return [folder, *(p for n in names for p in (os.path.join(folder, n), os.path.join(folder, n, "standing.json")))]


def deploying() -> list:
    """Where a deploy comes: the deploys' folder, its newest folder, and that folder's run logs."""
    logs = deploy_logs()
    newest = os.path.dirname(logs[-1]) if logs else ""
    return [DEPLOYS, *([newest] if newest else []), *(p for p in logs if os.path.dirname(p) == newest)]


def heard() -> list:
    """What home hears: where a run comes, each run's folder, where each
    proof stands, the limit's log, the tool test files' turn and log, where
    a deploy comes, and the pushes' reflog."""
    return [LOGS, *runs(), *proving(), place("LIMIT_LOG"), place("TOOL_LOG"), place("TURN"), *deploying(), place("PUSHES"),
            place("SHIPS")]


def gone() -> tuple:
    """Each run and each proof with no end whose process is gone: no file says so."""
    return (tuple(f for f in runs() if not text(f, "exit").strip() and not alive(text(f, "pid").strip()))
            + tuple(s["file"] for s in standings() if proof_gone(s)))


def running() -> tuple:
    """Every test and deploy process now, and whether it has started its
    run: no file says so. A run SEEN keeps, not yet seen, is kept there
    here too, and a deploy in DEPLOYED, asked on every beat, whatever
    page is open."""
    procs = processes()
    if any(what(p[3]) in ("node", "kept", "outside") and (pid, p[1]) not in SEEN for pid, p in procs.items()):
        around(procs, live_tests(procs, seats(), [], [])[0])
    if any(deploy_folder(p[3]) for p in procs.values()):
        seen_deploys(procs, seats())
    return tuple(sorted((pid, any(p[0] == pid for p in procs.values())) for pid, p in procs.items()
                        if what(p[3]) or deploy_folder(p[3])))


# The page's contract, lib/live.py's: its address, its draw, its files, and
# the looks no file carries.
LIVE = live.Page(serve.address("tests", r"(\d{2})"), drawn, files=files, looks=(gone, running, pushes))
