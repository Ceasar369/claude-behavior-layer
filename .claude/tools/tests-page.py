#!/usr/bin/env python3
"""Tests tab — combine run logs and live processes, then draw each session's clocks."""
import calendar
import fnmatch
import functools
import json
import operator
import os
from os.path import basename, dirname, join
import re
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from operator import itemgetter
from statistics import median

sys.path.insert(0, join(dirname(dirname(os.path.abspath(__file__))), "lib"))
import live, page, ports, project, reader, serve, wake  # noqa: E402, E401
from shells import LSOF, TASK_ID, TASK_OUT  # noqa: E402
from page import esc, registry  # noqa: E402

ROOT = registry.ROOT
STATE = join(ROOT, ".claude", "state")
HOME_LOGS = "/tmp/whole-test-run"
LOGS = os.environ.get("WHOLE_TEST_RUN_LOGS", HOME_LOGS)
LIMIT_LOG = join(os.environ.get("TEST_LIMIT_DIR", "/var/tmp/test-limit"), "log")
TURN = os.environ.get("TOOL_TESTS_TURN", "/tmp/tool-tests.turn")
TOOL_LOG = os.path.splitext(TURN)[0] + ".log"
PROOFS = join(STATE, "proof", "runs")
SHIPS = join(STATE, "8-ship", "ships")
HOLDERS = join(STATE, "tests-page", "holders.json")
PUSHERS = join(STATE, "tests-page", "pushers.json")
DEPLOYS = join(STATE, "deploy")
PUSHES = join(ROOT, ".git", "logs", "refs", "remotes", "origin", project.BRANCH)
HOME = {key: globals()[key] for key in ("LIMIT_LOG", "TURN", "TOOL_LOG", "PROOFS", "SHIPS", "HOLDERS", "PUSHERS", "PUSHES")}
HELD_FOR = 7 * 86400
TIMES, GREENS, LATE_UNKNOWN, GAP = 2, 5, 600, 600
START = re.compile(r"^start · (.+) · (\d\d:\d\d:\d\d)$")
END = re.compile(r"^(green|red|stopped) *· (.+?) · (\d+)s(?: · (.*))?$")
WAIT = re.compile(r"^test-limit: .*? (waits (?:on|for) .+?)(?:: (.*))?\.?$")
OLD_LANE = {"lane 1": "on band 00's servers", "lane 2": "each with its own database"}
DEPLOY_PART = re.compile(r" (test:real|looks|build)$")
CANCELLED = {"testTimeoutFailure": "cancelled at its time limit", "cancelledByParent": "cancelled"}
LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) · (.*)$")
WHO = re.compile(r"(session \d\d|a session with no number, pid \d+|a run under no session, pid \d+), in (\S+)")
ENDS = re.compile(r"^ends · .+? · (exit \S+|SIG[A-Z0-9]+) · claude (\d*) · (.+?) · node (.*)$")
KEPT_END = re.compile(r"^kept · .+? · (exit \S+) · (\d+)s · claude (\d*) · pid (\d+) · (.+?) · node (.*)$")
CHECK_END = re.compile(r"^check · .+? · (\w+) · (exit \S+) · (\d+)s · claude (\d*) · pid (\d+) · (.+?) · run (.*)$")
CHECK_START = re.compile(r"^check starts · .+? · \w+ · pid (\d+)$")
CHECKS = {"typecheck": "Type check", "lint": "Lint", "static": "Static check"}
CUT = "cut off at its time limit"
TOOL_END = re.compile(r"^(\d+) · (green|red) · (\S+) · (\d+)s · claude (\d*) · pid (\d+)$")
TEST_FILE = re.compile(r"(\.test\.[cm]?[jt]sx?|-test\.py)$")
WALK = re.compile(r"(^|/)(walk\.mjs|walk-[^/]+/[^/]+\.mjs|[^/]+-walk/[^/]+\.mjs)$")
WALK_UNKNOWN = 30 * 60
NAMES = {"whole": "the whole test run", "deploy": "a laptop deploy's test gates"}
AROUND = ", around the limit"
OUTSIDE = ", outside its turn"
NOT_KEPT_KILLED = "killed before its end, result not kept"
SEEN, KEPT, STARTED = {}, 200, int(time.time())
DEPLOY_LINE = re.compile(r"^(?:\$ node \S*deploy\.ts .+|(?:PASS|FAIL) .+|Gate .+: [\d.]+ s|Release \S+ runs\."
                         r"|Error: .+|deploy exit \d+|A gate failed\..*)$")
SETUP = {"login answers", "no other deploy", "gate ports free", "server answers",
         "the lists match"}
DEPLOYED, READ_SO_FAR = {}, {}
WATCH = "push-watch.py"
PUSH = re.compile(r"^[0-9a-f]{40} ([0-9a-f]{40}) .*? (\d+) [+-]\d{4}\tupdate by push")
QUERY = ("query($owner:String!,$name:String!,$sha:GitObjectID!){repository(owner:$owner,name:$name){"
         "object(oid:$sha){... on Commit{history(first:30){nodes{oid checkSuites(first:10){nodes{status app{slug} "
         "checkRuns(first:100){nodes{name status conclusion startedAt completedAt}}}}}}}}}}")
SHIP = re.compile(r"^(starts|pushed \S+|refused) · (?:(\d+)s · )?session (\S+) · pid (\d+)(?: · (.+))?$")
SHIP_LIMIT = 600
GREEN, NO_COUNT = {"SUCCESS"}, {"SKIPPED", "NEUTRAL", "STALE"}
ASKED = 8  # seconds gh has to answer
GH = "/opt/homebrew/bin/gh"
REAL_STEP = "the real tests and looks"
REAL_LOG = "before-deploy.log"
SLOT_WAIT = "Two test copies run already: this one waits."
STEP_KIND = {"waiting": "waiting", "running": "running", "green": "passed", "red": "failed", "skipped": "skipped",
             "not ready": "notready"}
by_start = itemgetter("at")


# Trial sessions keep every log beside their runs, unless explicitly replaced.
def place(name: str) -> str:
    path = globals()[name]
    if LOGS == HOME_LOGS or path != HOME[name]:
        return path
    return join(dirname(LOGS), "proofs" if name == "PROOFS" else basename(path))
def processes(): return ports.PROCESSES.last() if ports.PROCESSES.running() else {}
def text(path: str, name: str = "") -> str:
    try:
        with open(join(path, name) if name else path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""
entries = registry.listing
# A command line reads the same each time, and the process list hands over the same few hundred on every look.
told_once = functools.lru_cache(maxsize=4096)
def records(key):
    try:
        return [r for r in json.loads(text(place(key)) or "[]") if isinstance(r, dict)]
    except (TypeError, ValueError):
        return []
def local(stamp, pattern="%Y-%m-%d %H:%M:%S"):
    return int(time.mktime(time.strptime(stamp, pattern)))
def middle(times): return median(times[-GREENS:]) if times else None

class Greens(dict):
    def add(self, key, seconds):
        self[key] = (super().get(key, []) + [seconds])[-GREENS:]
    def get(self, key): return middle(super().get(key, []))
    def usual(self): return {k: median(v) for k, v in self.items()}
# Each process steady()'s read asks after, on its own thread, and how it stood.
ASKS = threading.local()
def alive(pid):
    try:
        there = ports.there(int(pid))
    except (TypeError, ValueError):
        return False
    if (asked := getattr(ASKS, "pids", None)) is not None:
        asked[int(pid)] = stands(int(pid))
    return there
def stands(pid: int) -> tuple: return ports.there(pid), processes().get(pid, (0, ""))[1]
def proof_gone(s):
    pid = s.get("pid", "")
    if s.get("end"):
        return False
    if not alive(str(pid)):
        return True
    # A reused pid belongs to a later process. ps reports UTC.
    try:
        return bool(proc := processes().get(int(pid))) and utc(proc[1]) > int(s.get("began") or 0)
    except ValueError:
        return False
def by_pid(records):
    return {int(r["pid"]): key for key, r in records.items() if str(r.get("pid", "")).isdigit()}
def seats(): return by_pid(registry.entries())
def owner_of(above, seated): return next((seated[p] for p in above if p in seated), None)

def holders_kept(path) -> tuple:
    """Every claim kept, oldest first, and which session, number and process each names."""
    history = sorted(records("HOLDERS"), key=lambda h: h.get("since", 0))
    return history, {(h.get("nn"), h.get("sid"), h.get("pid")) for h in history}
def holders():
    history, known = registry.kept(place("HOLDERS"), holders_kept) or ([], set())
    live_records = registry.claude_records() if ports.PROCESSES.running() else {}
    added = []
    for nn, record in registry.entries().items():
        sid = str(record.get("session_id", ""))
        ids = (record.get("pid"), live_records.get(sid, {}).get("pid"))
        pids = sorted({int(p) for p in ids if sid and str(p).isdigit() and (nn, sid, int(p)) not in known})
        if pids:
            try:
                since = local(str(record.get("claimed"))[:19], "%Y-%m-%dT%H:%M:%S")
            except ValueError:
                since = 0
            added.extend(dict(nn=nn, sid=sid, pid=pid, since=since) for pid in pids)
    if added:
        cutoff = max(h.get("since", 0) for h in history + added) - HELD_FOR
        history = [h for h in history if h.get("since", 0) > cutoff] + added
        registry.write_whole(place("HOLDERS"), json.dumps(history) + "\n")
        history.sort(key=lambda h: h.get("since", 0))
    return history

# The claims owned() last judged by, every seat's session then, a mark each run judged by them wears, and
# each claim by its process, number and session.
CLAIMS: list = [None, None, None, None]
GOING = ("running", "waiting")
def owned(found):
    # A seat can change hands. Match the claim at the start, newest first.
    held = {nn: str(r.get("session_id", "")) for nn, r in registry.entries().items()}
    history = holders()
    if CLAIMS[0] is not history and CLAIMS[0] != history or CLAIMS[1] != held:
        book = defaultdict(list)
        for h in reversed(history):
            for field in ("pid", "nn", "sid"):
                book[field, h.get(field)].append(h)
        CLAIMS[:] = [history, held, object(), book]
    mark_, book = CLAIMS[2:]

    def starter(t):
        pid = t.get("claude")
        for p in [pid, *t.get("pids", ())]:
            if p and (h := next((r for r in book["pid", p] if r.get("since", 0) <= t["at"]), None)):
                return h
        if going(t) and pid and book["pid", pid]:
            return book["pid", pid][0]
        if t.get("sid") and book["sid", t["sid"]]:
            return book["sid", t["sid"]][0]
        seat = t.get("seat") or (not pid and t["owner"])
        if seat:
            h = next((r for r in book["nn", seat] if r.get("since", 0) <= t["at"]), None)
            if h and (not pid or h["pid"] == pid):
                return h
            return dict(nn=seat, sid="", pid=pid or 0, since=0)

    for t in found:
        # An ended run's starter stands while the claims do.
        if t.get("claims") is mark_ and t["kind"] not in GOING:
            continue
        t["claims"] = mark_
        by = t["by"] = starter(t)
        t["owner"] = by["nn"] if by and by["sid"] and held.get(by["nn"]) == by["sid"] else None
        t["nobody"] = by is None and not any(t.get(k) for k in ("claude", "pids", "stopped"))

def tag(t: dict, nn: str) -> str:
    if t.get("stopped"):
        return f"{t['stopped']}'s, stopped"
    by = t.get("by")
    if by:
        if t["owner"]:
            return "" if t["owner"] == nn else f"session {t['owner']}'s"
        return f"earlier session {by['nn']}'s" if by["nn"] == nn else f"session {by['nn']}'s, ended"
    if t.get("claude"):
        return "a session with no number" if alive(t["claude"]) else "an ended session's"
    return "an ended session's" if t.get("pids") else "you, in Terminal"
def test(name: str, kind: str, group: str, owner, at: int, **more) -> dict:
    return {"name": name, "kind": kind, "group": group, "owner": owner, "at": at, "seconds": None,
            "since": None, "asked": None, "usual": None, "why": "", "children": [], "nobody": False, **more}
def stamped_folders(root):
    return [join(root, n) for n in sorted(entries(root)) if re.fullmatch(r"\d{4}-\d\d-\d\d-\d\d-\d\d-\d\d", n)]
def runs(nn=""):
    found = stamped_folders(LOGS)
    record = registry.entries().get(nn) if nn else None
    owner = [nn, str(record.get("pid", ""))] if record else None
    return [f for f in found if text(f, "session").split() == owner] if nn else found
def began(folder): return local(basename(folder), "%Y-%m-%d-%H-%M-%S")
def failures(log):
    # A timeout can leave a "not ok" entry even when TAP reports zero failures.
    failures = []
    for name, detail in re.findall(r"^not ok \d+ - (.+)((?:\n [^\n]*)*)", text(log), re.M):
        reason = CANCELLED.get(m[1]) if (m := re.search(r"^\s+failureType: '(\w+)'", detail, re.M)) else ""
        failures.append(f"{name}, {reason}" if reason else name)
    return failures
def wholes(seated):
    out, last = [], Greens()
    for folder in runs():
        session = kept_session(folder)
        seat, claude = session["seat"], session["claude"]
        owner = seat if seated.get(claude) == seat else None
        day, starts, ended, waits = began(folder), {}, {}, False
        usual = last.usual()
        for line in text(folder, "run.log").splitlines():
            if m := START.match(line):
                start = local(f"{basename(folder)[:10]} {m[2]}")
                starts[m[1]] = start + (86400 if start < day - 60 else 0)
            elif m := END.match(line):
                ended[m[2]] = m[1], int(m[3]), m[4] or ""
                if m[1] == "green":
                    last.add(m[2], int(m[3]))
            elif WAIT.match(line):
                waits = True
        lanes = [("", [])]
        for line in text(folder, "lanes").splitlines():
            if name := (m[1] if (m := re.match(r"^lane: (.+)$", line)) else OLD_LANE.get(line)):
                lanes.append((name, []))
            elif line:
                lanes[-1][1].append(line)
        lanes = [(k, v) for k, v in lanes if k or v] or [("", list(starts | ended))]
        names = [name for _, names in lanes for name in names]
        group = "deploy" if names and all(map(DEPLOY_PART.search, names)) else "whole"
        code = text(folder, "exit").strip()
        gone = not code and not alive(text(folder, "pid").strip())
        done = bool(code or gone)
        reds = sum(state == "red" for state, _, _ in ended.values())
        kind = ("failed" if reds or gone or code != "0" else "passed") if done else (
            "waiting" if not starts and waits else "running")
        ends = [starts[n] + s for n, (_, s, _) in ended.items() if n in starts]

        def part(name):
            start = starts.get(name)
            state, seconds, path = ended.get(name, ("", None, ""))
            status = STEP_KIND.get(state, "skipped" if done else "running" if start is not None else "waiting")
            why = "stopped at the run's first red" if state == "stopped" else ""
            if status == "skipped" and not why:
                why = "started, never ended" if start is not None else "never started"
            return test(name, status, "", owner, 0, usual=usual.get(name), seconds=seconds, began=start,
                        since=start if status == "running" else None, why=why, children=failures(path) if state == "red" else [])

        out.append(test(NAMES[group], kind, group, owner, day, seat=seat, claude=claude, block="whole",
                        gone=gone, run=dict(folder=folder, began=day, names=names), end=max(ends, default=day) if done else None,
                        lanes=[(lane, list(map(part, members))) for lane, members in lanes]))
    return out

def standings():
    paths = (join(f, "standing.json") for f in stamped_folders(place("PROOFS")))
    return [dict(data, file=p) for p in paths if (data := registry.loaded(p)) and isinstance(data.get("steps"), list)]
def proof_step(raw: dict, owner, usual: dict) -> dict:
    kind, began = STEP_KIND.get(raw.get("state"), "waiting"), raw.get("began")
    why = (f"waits for {raw['waits']}" if raw.get("waits") else raw.get("said")
           or ("kept green" if raw.get("kept") else ""))
    t = test(str(raw.get("name", "")), kind, "proof", owner, began or 0,
             usual=None if raw.get("kept") else usual.get(raw.get("name")), why=why,
             since=began if kind == "running" else None,
             seconds=raw.get("seconds") if kind in ("passed", "failed") and not raw.get("kept") else None)
    t["lines"] = [proof_step(r, owner, {}) for r in raw.get("lines") or []]
    t["kept_parts"] = [k for k in raw.get("keptParts") or [] if isinstance(k, dict) and k.get("name")]
    return t
def proofs(seated, found):
    by_folder = {w["run"]["folder"]: w for w in found}
    taken, out, usual = set(), [], Greens()
    for s in standings():
        above, raw, end = s.get("above", []), s["steps"], s.get("end")
        owner, gone = owner_of(above, seated), proof_gone(s)
        steps = [proof_step(r, owner, usual) for r in raw]
        files, rows = [s["file"]], []
        for r, step in zip(raw, steps):
            folder = r.get("folder")
            if folder in by_folder:
                taken.add(folder)
                step["whole"] = by_folder[folder]
            if gone and folder and os.path.exists(path := join(folder, "run.log")):
                files.append(path)
            if gone and going(step):
                step.update(kind="skipped", since=None, why="never ended" if step["kind"] == "running" else "never started")
            rows.extend(step["lines"] or flat([step.get("whole", step)]))
            if r.get("state") == "green" and not r.get("kept") and r.get("seconds") is not None:
                usual.add(r["name"], r["seconds"])
        ended = s.get("ended") or (int(max(map(os.path.getmtime, files))) if gone else None)
        kind = STEP_KIND.get(end, "failed" if gone else "running")
        making = any(r.get("name") == REAL_STEP and r.get("state") == "running" and not r.get("folder") for r in raw)
        slot = making and kind == "running" and (text(dirname(s["file"]), REAL_LOG).rstrip().splitlines() or [""])[-1] == SLOT_WAIT
        measure = any(r.get("name") in ("the secrets scan", "the whole test run") or r.get("lines") for r in raw)
        out.append(test("the proof", "waiting" if slot else kind, "proof", owner, int(s.get("began") or 0),
                        why="waits for a test copy slot: two run already" if slot else "", making=making, measure=measure,
                        pids=[p for p in above if isinstance(p, int)], block="proof", steps=steps, lanes=[("", rows)],
                        gone=gone, said=end or "", end=ended))
    return out, [w for f, w in by_folder.items() if f not in taken]

# Test-limit, kept runs and individual tool tests.
# Thousands of lines, one more every few seconds while tests run: each is read, then judged, once.
LIMIT_READ: dict = {}
def limit_lines() -> list:
    """The limit's log, line by line: one list, longer as the log grows, a new one once it is written over."""
    state, fresh = appended(place("LIMIT_LOG"), LIMIT_READ)
    lines = state.setdefault("out", [])
    lines.extend((local(m[1]), m[2], *(WHO.findall(m[2]) or [("", ".")])[-1])
                 for line in fresh if (m := LINE.match(line)))
    return lines
def named(words, folder, deploy):
    if any(w.endswith("whole-test-run.ts") for w in words):
        return None
    files = [relative(folder, w) for w in words if TEST_FILE.search(w) and "*" not in w]
    if deploy:
        return "deploy", f"{folder} gate"
    if files:
        return "files", ", ".join(files)
    walk = next((w for w in words if WALK.search(w)), None)
    return ("walks", relative(folder, walk)) if walk else ("programs", folder)
def relative(folder, name): return os.path.normpath(join(folder, name))
def check_name(kind, at): return f"{CHECKS.get(kind, kind)}, {at if at != '.' else 'at the root'}"
WILD = re.compile(r"[*?]|[!@]\(")
@functools.lru_cache(maxsize=1024)
def wildcard(glob_: str):
    out, i = "", 0
    def word(s):
        return re.escape(s).replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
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
    out = []
    for one in ran:
        wild = WILD.search(one)
        if not wild:
            out.append(one)
            continue
        base = dirname(one[:wild.start()])
        want = wildcard(one)
        for folder, inner, names in os.walk(join(ROOT, base)):
            inner[:] = [d for d in inner if d != "node_modules"]
            rel = os.path.relpath(folder, ROOT)
            out += [f for n in sorted(names) if want.match(f := os.path.normpath(join(rel, n)))]
    return out
def elsewhere(root: str) -> bool:
    here = real(root or ROOT)
    return here != real(ROOT) and "project-deploy-" not in here
@functools.lru_cache(maxsize=4096)
def real(path): return os.path.realpath(path)
# How far ended_limit() judged limit_lines()'s list: what is still open there, and each end found.
JUDGED: dict = {"lines": None}
def ended_limit(lines, seated, live_names):
    if JUDGED["lines"] is not lines:
        JUDGED.update(lines=lines, at=0, first=None, starts={}, cuts={}, out=[])
    starts, cuts, out = JUDGED["starts"], JUDGED["cuts"], JUDGED["out"]
    # Before the first recorded end, no run kept its verdict.
    first = JUDGED["first"]

    def origin(name, claude=""):
        seat = name[8:] if name.startswith("session ") else ""
        bare = name.rsplit(" ", 1)[-1] if name.startswith("a session with no number, pid ") else 0
        return dict(seat=seat, claude=int(claude or bare), nobody=not seat)
    def died(name):
        at, folder, i = starts[name]
        if first is None or i <= first:
            return []
        who = origin(name)
        owner = who["seat"] if who["seat"] in seated.values() else None
        return [test(f"a run in {folder}", "failed", "files" if folder == "." else "programs",
                     owner, at, why="ended with no verdict: its process is gone", **who)]

    since, JUDGED["at"] = JUDGED["at"], len(lines)
    for i, (at, line, name, folder) in enumerate(lines[since:], since):
        if first is None and line.startswith("ends · "):
            first = JUDGED["first"] = i
        if line.startswith("starts"):
            if name in starts:
                out.extend(died(name))
            starts[name] = at, folder, i
            continue
        if m := re.match(r"^cuts · .+? · pid (\d+) · ", line):
            cuts[name] = m[1]
            continue
        check, extra = "", {}
        if m := ENDS.match(line):
            how, claude, root, args = m.groups()
            start = starts.pop(name, None)
            seconds = at - start[0] if start else None
            cut = cuts.pop(name, None) is not None
        elif m := KEPT_END.match(line) or CHECK_END.match(line):
            how, seconds, claude, pid, root, args = m.groups()[-6:]
            check = m[1] if m.re is CHECK_END else ""
            cut = cuts.get(name) == pid and cuts.pop(name)
            seconds, extra = int(seconds), dict(pid=int(pid), kept=at)
        else:
            continue
        deploy = "project-deploy-" in root
        if check:
            group, title = ("deploy", f"{folder} {check} gate") if deploy else ("checks", check_name(check, folder))
        else:
            words = args.split()
            if not (label := named(words, folder, deploy)):
                continue
            group, title = label
            extra.update(ran=[relative(folder, w) for w in words if TEST_FILE.search(w)],
                         narrowed=any(w.startswith("--test-name-pattern") or w == "--test-only" for w in words))
            if "kept" in extra:
                extra["runner"] = group == "programs" and any(w.endswith("src/run/test.ts") for w in words)
        if elsewhere(root):
            title, extra["elsewhere"] = f"a run in {root.rstrip('/')}", True
        ok = how == "exit 0"
        reason = CUT if cut else f"stopped by {how}" if how.startswith("SIG") else how
        out.append(test(title, "passed" if ok else "failed", group, seated.get(int(claude or 0)), at - (seconds or 0),
                        seconds=seconds, why="" if ok else reason, **origin(name, claude), **extra))
    # One still open is judged again each time: its end may yet be written.
    gone_ = [t for name in starts if name not in live_names
             and not ((pid := re.search(r", pid (\d+)$", name)) and alive(pid[1])) for t in died(name)]
    return out + gone_

# owned() gives each its owner, so a run stands as read until the log moves.
def ended_tools(): return registry.kept(place("TOOL_LOG"), tool_ends) or []
def tool_ends(path):
    return [test(name, STEP_KIND[state], "tools", None, int(start), seconds=int(seconds),
                 pid=int(pid), nobody=not claude, claude=int(claude or 0))
            for line in text(path).splitlines() if (m := TOOL_END.match(line))
            for start, state, name, seconds, claude, pid in [m.groups()]]
def claude_above(procs: dict, up: list) -> int:
    return next((p for p in up if p in procs and first(procs[p][3]) == "claude"), 0)
@told_once
def what(command):
    words, program = command.split(), first(command).lower()
    if program.startswith("node"):
        if any(w.endswith("test-limit.ts") for w in words[:2]) and words[2:3] in (["kept"], ["check"]):
            return words[2]
        for suffix, kind in (("test-limit.ts", "limit"), ("src/run/test.ts", "kept"), ("whole-test-run.ts", "whole")):
            if any(w.endswith(suffix) for w in words):
                return kind
        return "node" if "--test" in words else ""
    if program.startswith("python"):
        if "run" in words and any(w.endswith("tool-tests.py") for w in words):
            return "tools"
        if next((w for w in words[1:] if not w.startswith("-")), "").endswith("-test.py"):
            return "outside"
    return ""
TIMING = "Page timing"
@told_once
def turn_of(command):
    words = command.split()
    return " ".join(words[2:]) if first(command) == "node" and words[1:2] and words[1].endswith("/heavy-turn.ts") else ""
@told_once
def check_of(command):
    words = command.split()
    if not first(command).lower().startswith("python"):
        return ""
    for word, verb in zip(words[1:], [*words[2:], ""]):
        name = basename(word).removesuffix(".py")
        if word.endswith(".py") and (verb == "check" or name.endswith("-check")):
            return TIMING if name == "page-speed" else f"{name.removesuffix('-check').replace('-', ' ').capitalize()} check"
    return ""
@told_once
def first(command): return basename((command.split() or [""])[0])
def utc(lstart: str) -> int:
    return calendar.timegm(time.strptime(" ".join(lstart.split()), "%a %b %d %H:%M:%S %Y"))
def live_tests(procs, seated, lines, done):
    out, names, copies = [], set(), []
    kinds = {pid: what(p[3]) for pid, p in procs.items()}
    lost, kids = outlived(procs), defaultdict(list)
    queued = {pid for pid, _ in page.in_line.line()}
    for pid, p in procs.items():
        kids[p[0]].append(pid)

    def below(pid):
        todo = kids[pid].copy()
        while todo:
            child = todo.pop()
            yield child
            todo.extend(kids[child])
    # When a run's turn came: its first program's start, none while its own place stands in the line. The log names a
    # session, never which of its runs, so it never tells this.
    def began(pid, under):
        return None if pid in queued else min((utc(procs[k][1]) for k in under), default=None)
    def runs(pid, script):
        cmd = procs[pid][3]
        return first(cmd).lower().startswith("node") and any(w.endswith(script) for w in cmd.split()[1:4])

    for pid, (_, lstart, _, command) in sorted(procs.items()):
        kind = kinds[pid]
        if not (kind or pid in lost or "test-copy.ts" in command):
            continue
        up, words = ancestors(procs, pid), command.split()
        owner, claude = owner_of(up, seated), claude_above(procs, up)
        parents = [p for p in up if p in procs]
        if runs(pid, "checks/test-copy.ts") and not any(runs(p, "checks/proof.ts") for p in parents):
            if not any(kinds[k] in ("whole", "limit") for k in below(pid)):
                copies.append(test("a test copy", "running", "copy", owner, utc(lstart), since=utc(lstart), claude=claude))
        if pid in lost:
            if not any(p in lost for p in up):
                files = [w for w in words if TEST_FILE.search(w)]
                out.append(test(", ".join(files) or " ".join(words), "running", "files" if files else "programs",
                                None, utc(lstart), since=utc(lstart), pid=pid, stopped=lost[pid]))
            continue
        if not kind or kind == "whole":
            continue
        name = (f"session {owner}" if owner else f"a session with no number, pid {claude}" if claude
                else f"a run under no session, pid {pid}")
        if kind == "limit":
            names.add(name)
        if any(kinds[p] for p in parents):
            continue
        at = utc(lstart)
        if kind == "limit":
            rest = words[next(i for i, w in enumerate(words) if w.endswith("test-limit.ts")) + 1:]
            said = [(a, w, f) for a, w, n, f in lines if n == name]
            folder = said[-1][2] if said else "."
            deploy = any(re.search(r"deploy(-to|\.ts)\b", procs[p][3]) for p in parents)
            args = rest[2:] if rest[:1] in (["browser"], ["whole"]) else rest[1:]
            if not (label := named(args, folder, deploy)):
                continue
            if since := began(pid, [k for k in below(pid) if first(procs[k][3]).startswith("node")]):
                out.append(test(label[1], "running", label[0], owner, at, claude=claude, since=since))
            else:
                why = waited(said[-1][1], name) if said else "waits to start"
                out.append(test(label[1], "waiting", label[0], owner, at, claude=claude, asked=at, why=why))
        elif kind == "tools":
            turn = next((k for k in below(pid) if turn_of(procs[k][3])), 0)
            child = next((procs[k] for k in below(pid) if k != turn and (args := procs[k][3].split())
                          and TEST_FILE.search(args[-1])), None)
            if child:
                name = os.path.relpath(child[3].split()[-1], ROOT)
                out.append(test(name, "running", "tools", owner, utc(child[1]), since=utc(child[1]), claude=claude))
                continue
            ended = {t["name"] for t in done if t.get("pid") == pid}
            picked = page.tool("tool-tests").pick(words[words.index("run") + 1:])[0]
            if turn in queued:
                asks = turn_of(procs[turn][3])
                if test_ := next((p for p in picked if basename(p) == asks), ""):
                    out.append(test(test_, "waiting", "tools", owner, at, asked=at, claude=claude,
                                    why=line_words(lines, f"{asks} of {name}")))
            elif name := next((p for p in picked if p not in ended), ""):
                holder = text(place("TURN")).strip()
                out.append(test(name, "waiting", "tools", owner, at, asked=at, claude=claude,
                                why=f"waits behind {holder}" if holder else "waits its turn"))
        else:
            if kind == "check":
                folder = next((f for _, w, _, f in reversed(lines) if (m := CHECK_START.match(w)) and m[1] == str(pid)), ".")
                group, title = "checks", check_name(words[3] if len(words) > 3 else "", folder)
            else:
                files = [w for w in words if TEST_FILE.search(w) and (kind != "kept" or "*" not in w)]
                group = "tools" if kind == "outside" else "files" if files else "programs"
                title = (os.path.relpath(files[0], ROOT) if kind == "outside" and os.path.isabs(files[0])
                         else ", ".join(files) or " ".join(words)) + {"node": AROUND, "outside": OUTSIDE}.get(kind, "")
            since = began(pid, kids[pid]) if kind in ("kept", "check") else at
            if not since:
                newest = next((w for _, w, n, _ in reversed(lines) if n == name), "")
                out.append(test(title, "waiting", group, owner, at, asked=at, claude=claude, why=waited(newest, name)))
                continue
            out.append(test(title, "running", group, owner, at, since=since, pid=pid, lstart=lstart, around=kind, claude=claude))
    return out + copies + live_checks(procs, seated, lines, kinds, queued), names

def live_checks(procs, seated, lines, kinds, queued):
    out, turns = [], {p[0]: pid for pid, p in procs.items() if turn_of(p[3])}
    for pid, (_, lstart, _, command) in sorted(procs.items()):
        title, turn = check_of(command), turns.get(pid)
        # A page timing takes two turns: between them it still runs.
        if not title or not (turn or title == TIMING):
            continue
        up, at = ancestors(procs, pid), utc(lstart)
        if any(kinds.get(p) for p in up):
            continue
        owner, claude = owner_of(up, seated), claude_above(procs, up)
        if turn in queued:
            name = f"session {owner}" if owner else f"a session with no number, pid {claude}" if claude else "no session"
            out.append(test(title, "waiting", "turns", owner, at, asked=at, claude=claude,
                            why=line_words(lines, f"{turn_of(procs[turn][3])} of {name}")))
        else:
            out.append(test(title, "running", "turns", owner, at, since=at, claude=claude))
    return out
def line_words(lines, who):
    newest = next((w for _, w, _, _ in reversed(lines) if f" · {who} · " in f"{w} · "), "")
    return waited(newest, who)

def outlived(procs):
    folder, out = join(dirname(place("LIMIT_LOG")), "watched"), {}
    for name in entries(folder):
        writer = name.removesuffix(".json")
        if writer.isdigit() and int(writer) not in procs:
            record = registry.kept(join(folder, name), registry.loaded) or {}
            for one in record.get("processes") or ():
                if isinstance(one, dict) and (process := procs.get(one.get("pid"))) and isinstance(one.get("start"), (int, float)):
                    if abs(utc(process[1]) - one["start"]) <= 2:
                        out[one["pid"]] = record.get("session") or "a session"
    return out
def around(procs: dict, now: list, kept: list = ()) -> list:
    SEEN.update({(t["pid"], t["lstart"]): t for t in now if "lstart" in t})
    for key in sorted(SEEN, key=lambda k: SEEN[k]["at"])[:-KEPT]:
        del SEEN[key]
    ended = defaultdict(int)
    for t in kept:
        ended[t["pid"]] = max(ended[t["pid"]], t["kept"])
    why = {"node": "ended around the limit, result not kept", "outside": "ended outside its turn, result not kept"}
    return [test(bare(t), "unknown", t["group"], t["owner"], t["at"],
                 why=why.get(t["around"], NOT_KEPT_KILLED), claude=t.get("claude", 0))
            for (pid, start), t in SEEN.items() if procs.get(pid, (0, ""))[1] != start and ended[pid] < t["at"]]
def bare(t): return t["name"].removesuffix(AROUND).removesuffix(OUTSIDE)
READS = re.compile(r"memory free (\d+)% \(needs (\d+) or more\)|swap-outs (\d+)/s \(needs (\d+) or fewer\)"
                   r"|load ([\d.]+) \(needs ([\d.]+) or less\)")
def waited(words: str, name: str) -> str:
    said = words.replace(f" · {name}", " ").replace(f"{name} ", "")
    reading = said.partition(" · memory free")[2]
    said = re.sub(r"^waits · ", "", said).split(" · memory free")[0]
    said = " ".join(re.sub(r", in \S+", "", said).split()).rstrip(".")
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
    return " · ".join(["waits for free memory" if said == "waits on memory" else said, *short])
def ancestors(procs: dict, pid: int) -> list:
    up, p = [], procs.get(pid, (0,))[0]
    while p > 1 and len(up) < 64:
        up.append(p)
        p = procs.get(p, (0,))[0]
    return up

# Deploy logs and shell transcripts grow between draws. Retain only complete lines.
ENDED_ON = 64
def ended_on(path, at) -> bytes:
    """The last bytes before `at` in a file."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, at - ENDED_ON))
            return f.read(min(at, ENDED_ON))
    except OSError:
        return b""
def appended(path, cache, tail=0):
    try:
        st = os.stat(path)
    except OSError:
        return {}, ()
    size, state = st.st_size, cache.get(path)
    # A log swapped, cut or written over is read from its start again.
    if state is None or state["ino"] != st.st_ino or size < state["at"] or size > state["at"] and ended_on(path, state["at"]) != state["end"]:
        state = cache[path] = dict(at=max(0, size - tail) if tail else 0, tasks={}, ino=st.st_ino, end=b"")
        state["end"] = ended_on(path, state["at"])
    def lines():
        if size <= state["at"]:
            return
        with open(path, "rb") as f:
            f.seek(state["at"])
            while state["at"] < size:
                chunk = f.read(1 << 20) + f.readline()
                complete = chunk.rfind(b"\n") + 1
                state["at"] += complete
                state["end"] = (state["end"] + chunk[:complete])[-ENDED_ON:]
                yield from chunk[:complete].decode("utf-8", "replace").splitlines()
                if not complete or complete < len(chunk):
                    break
    return state, lines()

@told_once
def deploy_folder(command: str) -> str:
    words = command.split()
    if "--keep" in words[:-1] and node_runs(command, "deploy.ts"):
        return relative(ROOT, words[words.index("--keep") + 1])
    return ""
def node_runs(command, script):
    return first(command).lower().startswith("node") and any(w.endswith(script) for w in command.split())
DOOR_NAME = "the deploy's door"
DOOR_WAITS = re.compile(r"^(?:GitHub's checks still run on \S+|A proof runs now): the deploy waits")
def deploy_files(): return wake.shared("deploy files", lambda: list(deploys_kept()))
def deploys_kept():
    for name in sorted(entries(DEPLOYS)):
        folder = join(DEPLOYS, name)
        yield folder, *(registry.kept(folder, deploy_logs) or ([], []))
def deploy_logs(folder: str) -> tuple:
    names = registry.named(folder)
    runs = sorted((int(m[1]), join(folder, f)) for f in names if (m := re.match(r"^run-(\d+)\.log$", f)))
    return runs, [join(folder, f) for f in names if re.match(r"^door(?:-\d+)?\.log$", f)]

def seen_deploys(procs, seated, folders):
    active = {folder: (pid, p[1]) for pid, p in procs.items() if (folder := deploy_folder(p[3]))}
    now = set()
    for folder, runs, _ in folders:
        if runs and folder in active:
            path = runs[-1][1]
            now.add(path)
            if path not in DEPLOYED:
                pid, start = active[folder]
                owner = keep_session(folder, procs, ancestors(procs, pid), seated)
                DEPLOYED[path] = dict(owner=owner, at=utc(start))
    return now
def keep_session(folder: str, procs: dict, up: list, seated: dict):
    owner, claude = owner_of(up, seated), claude_above(procs, up)
    if (owner or claude) and not text(folder, "session").strip():
        registry.write_whole(join(folder, "session"), f"{owner or '--'} {claude}\n")
    return owner
def kept_session(folder: str) -> dict:
    seat, _, pid = (registry.kept(join(folder, "session"), text) or "").strip().partition(" ")
    return {"seat": seat if seat.isdigit() else "", "claude": int(pid) if pid.isdigit() else 0}
def born(path): return int(registry.born(path))
def deploys(procs, seated):
    folders = deploy_files()
    active = seen_deploys(procs, seated, folders)
    pid = next((pid for pid, p in procs.items() if "--deploy" in p[3].split() and node_runs(p[3], "proof.ts")), None)
    out, doors = [], []
    for folder, runs, paths in folders:
        door = max(paths, key=os.path.getmtime, default="")
        separate = door and all(registry.born(p) <= os.path.getmtime(door) for _, p in runs)
        count = len(runs) + bool(separate)
        for number, path in runs:
            out.append(deploy_run(path, number, count, path in active))
        if not separate or not (lines := text(door).splitlines()):
            continue
        refusal = next((m[1] for x in lines if (m := re.match(r"^The deploy is refused: (.+?)\.?$", x))), "")
        if refusal:
            why = f"refused at its door: {refusal}"
        elif pid and folder == folders[-1][0]:
            keep_session(folder, procs, ancestors(procs, pid), seated)
            waits = any(map(DOOR_WAITS.match, lines))
            why = ("waits at its door for GitHub's checks" if waits and "GitHub" in lines[-1] else
                   "waits at its door for a proof's end" if waits else "at its door")
        else:
            continue
        at = max([born(door)] + [int(os.path.getmtime(p)) for _, p in runs])
        doors.append(test(DOOR_NAME, "failed" if refusal else "running", "server", None, at, why=why,
                          block="deploy", rows=[], exit=1 if refusal else None, tried=count, of=count,
                          end=int(os.path.getmtime(door)) if refusal else None, **kept_session(folder)))
    return out + doors

def deploy_run(path, number, count, active):
    state, fresh = appended(path, READ_SO_FAR)
    lines = state.setdefault("out", [])
    lines.extend(filter(DEPLOY_LINE.match, fresh))
    seen, kept = DEPLOYED.get(path, {}), kept_session(dirname(path))
    asked = (number, count, active, seen, kept, state.get("at"), os.path.getmtime(path))
    if state.get("asked") != asked:
        state.update(asked=asked, run=deploy_read(path, number, count, active, lines, seen, kept))
    return state["run"]

def deploy_read(path, number, count, active, lines, seen, kept):
    owner, at = seen.get("owner") or kept["seat"] or None, seen.get("at") or born(path)
    target, code, error, weighed = None, None, "", False
    rows, gates = [], []
    def row(name, kind="passed", **fields):
        rows.append(dict(name=name, kind=kind, why=fields.get("why", ""), seconds=fields.get("seconds")))
    for line in lines:
        if m := re.match(r"^\$ node \S*deploy\.ts (\S+)", line):
            target = target or m[1]
        elif m := re.match(r"^(PASS|FAIL) ([^:]+)(?:: (.*))?$", line):
            row(m[2], "passed" if m[1] == "PASS" else "notready" if m[2] in SETUP else "failed", why=m[3] or "")
        elif m := re.match(r"^Gate (.+): ([\d.]+) s$", line):
            row("gate " + m[1], seconds=float(m[2]))
            gates.append(rows[-1])
        elif line.startswith("Release "):
            row(line)
        elif line.startswith("Error: "):
            error = error or line[7:]
        elif line.startswith("A gate failed."):
            weighed = True
        elif line.startswith("deploy exit "):
            code = int(line.split()[-1])
    if weighed and gates:
        gates[-1]["kind"] = "failed"
    reds = ", ".join(f"{r['name']} failed" for r in rows if r["kind"] == "failed")
    unready = next((r for r in rows if r["kind"] == "notready"), None)
    kind, why = "passed", ""
    if code is None and active:
        kind = "running"
        released = any(r["name"].startswith("Release ") for r in rows)
        row("the checks after its release" if released else "its release" if gates else
            "the next check, or the gates" if rows else "its checks", kind)
    elif code != 0:
        if unready and not reds:
            kind = "notready"
            why = f"not ready: {unready['name']}" + (f", {unready['why']}" if unready["why"] else "")
        else:
            kind, why = "failed", reds or error or (f"deploy exit {code}" if code else "")
    target = target or "my server"
    return test(f"the deploy to {target}", kind, "server", owner, at, block="deploy", rows=rows, exit=code,
                end=None if kind == "running" else int(os.path.getmtime(path)), target=target, why=why,
                tried=number, of=count, **kept)

WRAPPER = re.compile(r"\beval '((?:[^']|'\\'')*)'")
NOT_SHELLS = ("caffeinate", "rg", "ripgrep")
SHELLS_SEEN, TASKS_READ = {}, {}
NOTICE_TAIL, TASKS_TAIL = 2_000_000, 64_000_000
BOOTED = 60  # seconds another company's AI takes to start its own programs
# The wait hooks/unwatched.py arms: no tool call started it, so no transcript names it.
REWAKE = re.compile(r"(\.claude/tools/transcript\.py wait\b.*?) --rewake\b")
def shell_command(command: str) -> str:
    if m := REWAKE.search(command):
        return f"python3 {m.group(1)}"
    m = WRAPPER.search(command.replace("\\012", "\n"))
    return m.group(1).replace("'\\''", "'").strip() if m else command.strip()
@told_once
def is_shell(command: str) -> bool:
    program = first(command)
    return REWAKE.search(command) is not None or program not in NOT_SHELLS and ("@playwright/mcp" in command or
           (program in ("bash", "zsh", "sh") and "eval '" in command))
def plain_folder(folder: str) -> str:
    return " ".join(folder.removeprefix("code/").replace("-", " ").split("/")).strip()
def blocks(line):
    try:
        data = json.loads(line).get("message", {}).get("content", [])
    except (ValueError, AttributeError):
        return []
    return [b for b in data if isinstance(b, dict)] if isinstance(data, list) else []
def described(cmd: str, sid: str) -> str:
    path = next((r.get("transcript", "") for r in registry.entries().values()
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
        for b in blocks(line):
            said = b.get("input") or {}
            if str(said.get("command", "")).strip() == cmd and said.get("description"):
                return str(said["description"])
    return ""
def shell_name(cmd: str, cwd: str, sid: str = "") -> str:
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
        return f"Shell script, {basename(m.group(1))}"
    if m := re.search(r"(\S+(?:\.test\.[cm]?[jt]sx?|-test\.py))", cmd):
        return f"Tests, {basename(m.group(1))}"
    if m := re.search(r"([\w-]+\.py)\b", cmd):
        return f"Script, {m.group(1)}"
    return f"Command, {first(cmd) or 'shell'}"
def opened(pids: list) -> dict:
    try:
        r = subprocess.run([LSOF, "-a", "-p", ",".join(map(str, pids)), "-d", "1,cwd", "-Fpfn"],
                           capture_output=True, text=True, timeout=ASKED)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    out = {}
    for pid, block in re.findall(r"^p(\d+)\n((?:[fn].*\n)*)", r.stdout, re.M):
        names = dict(re.findall(r"^f(.+)\nn(.*)", block, re.M))
        if names:
            out[int(pid)] = names.get("1", ""), names.get("cwd", "")
    return out
def outsiders() -> dict:
    """Each running session of another company's AI, by process, and when its own programs had all started."""
    live_ = registry.claude_records()
    return {int(r.get("pid") or 0): live_[r["session_id"]].get("startedAt", 0) / 1000 + BOOTED
            for r in registry.entries().values() if r.get("ai") and r.get("session_id") in live_}

def read_shells() -> list:
    procs, seated, others = processes(), seats(), outsiders()
    claudes = {pid for pid, p in procs.items() if first(p[3]) == "claude"}
    # Another company's AI marks no command of its own: what it starts once booted is one.
    fresh = [pid for pid, p in procs.items() if (pid, p[1]) not in SHELLS_SEEN
             and (p[0] in claudes and is_shell(p[3]) or p[0] in others and utc(p[1]) > others[p[0]])]
    files_ = opened(fresh) if fresh else {}
    sids = by_pid(registry.claude_records()) if fresh else {}
    for pid in fresh:
        parent, lstart, _, command = procs[pid]
        output, cwd = files_.get(pid, ("", ""))
        task, cmd = TASK_OUT.search(output), shell_command(command)
        sid = basename(dirname(dirname(output))) if task else sids.get(parent, "")
        SHELLS_SEEN[(pid, lstart)] = {
            "pid": pid, "claude": parent, "seat": seated.get(parent, ""), "what": shell_name(cmd, cwd, sid),
            "cmd": cmd, "at": utc(lstart), "task": task.group(1) if task else "", "sid": sid,
            "stopped": False, "untold": parent in others or bool(REWAKE.search(command))}
    for (pid, lstart), s in list(SHELLS_SEEN.items()):
        if procs.get(pid, (0, ""))[1] == lstart:
            s["stopped"] = procs[pid][0] not in claudes and procs[pid][0] not in others
        else:
            del SHELLS_SEEN[(pid, lstart)]
    # Only a session one of these shells runs under is read: hundreds of ended ones keep their transcripts.
    tasks, book, wanted = {}, holders(), {s["sid"] for s in SHELLS_SEEN.values()}
    for nn, r in registry.entries().items():
        here, own = str(r.get("transcript", "")), str(r.get("session_id", ""))
        paths = {own: here} | {h["sid"]: join(dirname(here), f"{h['sid']}.jsonl")
                               for h in book if h.get("nn") == nn and h.get("sid") not in ("", own)}
        for sid, path in sorted(paths.items()):
            if sid not in wanted:
                continue
            tasks[sid] = {}
            for helper, source in [("", path), *helpers(path)]:
                kept, fresh = appended(source, TASKS_READ, TASKS_TAIL)
                if not kept:
                    continue
                for line in fresh:
                    if TASK_ID.search(line):
                        kept["tasks"].update({m.group(1): "" for b in blocks(line) if b.get("type") == "tool_result"
                                              and (m := TASK_ID.search(json.dumps(b.get("content"))))})
                tasks[sid].update(dict.fromkeys(kept["tasks"], helper))
    out = []
    for s in SHELLS_SEEN.values():
        helper = tasks.get(s["sid"], {}).get(s["task"])
        out.append(dict(s, background=s["untold"] or bool(s["task"]) and helper is not None,
                        what=f"{s['what']} · {helper}" if helper else s["what"]))
    return out
def helpers(path: str) -> list:
    folder = join(path.removesuffix(".jsonl"), "subagents")
    for said in sorted(join(folder, n) for n in entries(folder) if n.startswith("agent-") and n.endswith(".jsonl")):
        meta = registry.kept(said.removesuffix(".jsonl") + ".meta.json", registry.loaded) or {}
        kind, title = str(meta.get("agentType") or "").strip(), str(meta.get("description") or "").strip()
        yield ", ".join(filter(None, (f"{kind} helper".strip().capitalize(), title))), said
SHELLS = reader.Reader(read_shells, every=3, blank=[])
def latest(reader, default):
    if ports.PROCESSES.running():
        reader.start()
    return reader.last() or default
# What this tab draws, as a command under a shell names it: that shell shows here, never in the Info panel.
DRAWN = re.compile(r"\b(?:test-copy|proof|whole-test-run)\.ts\b|\b8-ship\.py\b|push-watch\.py\b")
def shells_of(nn: str) -> list:
    """Each shell session NN holds that runs no test, proof, push or deploy: its Info panel draws them."""
    return [r for r in wake.shared("shells", lambda: steady("shells", every_shell))
            if r["owner"] == nn or (r.get("by") and r["by"]["nn"] == nn)]
def every_shell() -> list:
    procs = processes()
    tested = {p for pid, (_, _, _, command) in procs.items() if what(command) or DRAWN.search(command) or deploy_folder(command)
              for p in (pid, *ancestors(procs, pid))}
    out = [dict(s, owner=None, kind="running",
                stopped=(f"session {s['seat']}" if s["seat"] else "a session") if s["stopped"] else "")
           for s in shown_live(latest(SHELLS, []), procs) if s["pid"] not in tested]
    owned(out)
    return out
# What shells_shown() last answered, beside the shells and the processes it was read from.
SHOWN_OF: list = [None, None, []]
def shells_shown() -> list:
    """Each shell a page can show now: a short command, started and ended inside a turn, moves none."""
    got, procs = SHELLS.got, processes()
    if SHOWN_OF[0] is not got or SHOWN_OF[1] is not procs:
        SHOWN_OF[:] = [got, procs, [(s["pid"], s["at"], s["what"], s["stopped"], s["seat"])
                                    for s in shown_live(got or [], procs)]]
    return SHOWN_OF[2]
BROWSER = re.compile(r"ms-playwright|chrome-headless-shell|headless_shell")
def shown_live(live_: list, procs: dict) -> list:
    out, opened_ = [], [(p, ancestors(procs, pid)) for pid, p in procs.items() if BROWSER.search(p[3])]
    for s in live_:
        if "@playwright/mcp" in s["cmd"]:
            began = min((utc(p[1]) for p, up in opened_ if s["pid"] in up), default=0)
            out += [{**s, "at": began}] if began else []
        elif s.get("background"):
            out.append(s)
    return out

# A push can outlive its watch. Keep local and GitHub timings separate.
def ship_lines(log):
    for line in log.splitlines():
        if (m := LINE.match(line)) and (s := SHIP.match(m[2])):
            yield local(m[1]), *s.groups()
def shipped(): return registry.kept(place("SHIPS"), ships_read) or ({}, None, {})
def ships_read(path):
    pending, newest, times = {}, {}, []
    for at, how, seconds, nn, pid, reason in ship_lines(text(path)):
        seconds = int(seconds or 0)
        newest[nn] = how, at, seconds, reason
        if how == "starts":
            pending[pid] = at, nn
        else:
            pending.pop(pid, None)
            if how.startswith("pushed") and seconds:
                times.append(seconds)
    return pending, middle(times), newest
def ships(seated):
    pending, usual, newest = shipped()
    out = [test("a push", "running", "push", nn if nn in seated.values() else None, at,
                since=at, usual=usual, seat=nn if nn.isdigit() else "")
           for pid, (at, nn) in pending.items() if alive(pid) and time.time() - at < SHIP_LIMIT]
    return out + [test("a push", "failed", "push", None, at - seconds, seconds=seconds,
                       why=f"refused: {reason}" if reason else "refused", seat=nn if nn.isdigit() else "")
                  for nn, (how, at, seconds, reason) in newest.items() if how == "refused"]

@told_once
def watch_of(command: str) -> tuple:
    if WATCH not in command or not first(command).lower().startswith("python"):
        return "", ""
    words = [w.strip("\"'") for w in command.split()]
    at = next((i for i, w in enumerate(words) if w.endswith(WATCH)), None)
    return ("", "") if at is None or len(words) < at + 3 else (words[at + 1], words[at + 2])
def watches(procs: dict, seated: dict) -> dict:
    out, held = {}, set(seated.values())
    for _, lstart, _, command in procs.values():
        sha, nn = watch_of(command)
        if nn in held and utc(lstart) >= out.get(nn, ("", 0))[1]:
            out[nn] = (sha, utc(lstart))
    return out
def graphql(sha: str):
    try:
        r = subprocess.run([GH, "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}",
                            "-F", f"sha={sha}", "-f", f"query={QUERY}"],
                           cwd=ROOT, capture_output=True, text=True, timeout=ASKED)
        return json.loads(r.stdout)["data"]["repository"]["object"]["history"]["nodes"] if r.returncode == 0 \
            else None
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        return None
def instant(stamp): return calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))
def checked(sha: str, nn: str, at: int) -> dict:
    nodes = graphql(sha)
    if nodes is None:
        return {"sha": sha, "said": "GitHub does not answer", "at": at, "red": 0, "running": 0}
    runs_ = [[r for s in n["checkSuites"]["nodes"] for r in s["checkRuns"]["nodes"]] for n in nodes]
    usual = Greens()
    current = nodes and nodes[0]["oid"] == sha
    mine = runs_[0] if current else []
    for checks in reversed(runs_[1:]):
        for r in filter(timed_green, checks):
            usual.add(r["name"], instant(r["completedAt"]) - instant(r["startedAt"]))
    checks = []
    for r in mine:
        start = instant(r["startedAt"]) if r["startedAt"] else None
        result, name = r["conclusion"], r["name"]
        kind = ("running" if start else "waiting") if r["status"] != "COMPLETED" else (
            "passed" if result in GREEN else "skipped" if result in NO_COUNT else "failed")
        checks.append(test(name, kind, "github", nn, start or at, began=start, since=start if kind == "running" else None,
                           seconds=instant(r["completedAt"]) - start if start and r["completedAt"] else None,
                           usual=None if kind == "skipped" else usual.get(name),
                           why=result.lower().replace("_", " ") if kind == "failed" else ""))
    # Between jobs only the Actions suite knows more checks are coming.
    busy = bool(current and any(s.get("status") != "COMPLETED" for s in nodes[0]["checkSuites"]["nodes"]
                                if (s.get("app") or {}).get("slug") == "github-actions"))
    if mine and sha not in PUSH_USUAL and (not busy or {r["name"] for r in mine} - first_wave()):
        PUSH_USUAL[sha] = usual_push(runs_[1:], mine)
    greens = [(instant(r["completedAt"]), GITHUB_GREEN + r["name"]) for group in runs_ for r in group
              if r["conclusion"] in GREEN and r["completedAt"]]
    counts = Counter(c["kind"] for c in checks)
    return dict(sha=sha, said="", at=at, checks=checks, greens=greens, usual=PUSH_USUAL.get(sha),
                red=counts["failed"], green=counts["passed"], running=max(int(busy), sum(map(going, checks))))

PUSH_USUAL: dict = {}
WORKFLOWS = join(ROOT, ".github", "workflows")
def first_wave() -> set:
    names = set()
    for file in entries(WORKFLOWS):
        if file.endswith((".yml", ".yaml")):
            jobs = ("\n" + text(WORKFLOWS, file)).partition("\njobs:\n")[2]
            blocks = re.split(r"^  ([\w-]+):[ \t]*$", jobs, flags=re.M)
            for key, block in zip(blocks[1::2], blocks[2::2]):
                if not re.search(r"^    needs:", block, re.M):
                    name = re.search(r"^    name:[ \t]*(.+?)[ \t]*$", block, re.M)
                    names.add(name[1].strip("\"'") if name else key)
    return names
def timed_green(r): return r["conclusion"] in GREEN and r["startedAt"] and r["completedAt"]
def usual_push(older: list, now: list) -> int:
    names = {r["name"] for r in now if r["conclusion"] not in NO_COUNT}
    times = []
    for checks in older:
        counted = [r for r in checks if r["conclusion"] not in NO_COUNT]
        if counted and names <= {r["name"] for r in counted} and all(map(timed_green, counted)):
            times.append(max(instant(r["completedAt"]) for r in counted)
                         - min(instant(r["startedAt"]) for r in counted))
            if len(times) == GREENS:
                break
    return middle(times)
ENDED_PUSHES: dict = {}
def github():
    out = {nn: checked(sha, nn, since) for nn, (sha, since) in sorted(watches(processes(), seats()).items())}
    found = next(filter(None, map(PUSH.match, reversed(text(place("PUSHES")).splitlines()))), None)
    if found:
        sha, at = found[1], int(found[2])
        mine_ = next((p for p in out.values() if p["sha"] == sha), None)
        out[""] = ENDED_PUSHES.get(sha) or mine_ or checked(sha, None, at)
        if not out[""]["said"] and not out[""]["running"] and out[""]["checks"]:
            ENDED_PUSHES[sha] = out[""]
    return out
ASKS_EVERY = 10
GITHUB = reader.Reader(github, every=ASKS_EVERY, blank={})
def pushes(): return latest(GITHUB, {})
def checks_over(sha: str, nn: str) -> bool:
    got = pushes().get(nn) if ports.PROCESSES.running() else None
    return bool(got and got["sha"] == sha and not got["said"] and got["checks"] and not got["running"])
@told_once
def is_push(command):
    return node_runs(command, "push-checked.ts") or (first(command) == "git" and command.split()[1:2] == ["push"])
def leaving() -> tuple:
    now = [(pid, p) for pid, p in near().items() if is_push(p[3])]
    if not now:
        return ()
    procs = processes()
    book, seated, stamp = records("PUSHERS"), seats(), int(time.time())
    for pid, p in now:
        up, at = ancestors(procs, pid), utc(p[1])
        kept = next((e for e in book if e.get("pid") == pid and e.get("at") == at), None)
        if kept is None:
            kept = {"pid": pid, "at": at, "claude": claude_above(procs, up),
                    "seat": owner_of(up, seated) or ""}
            book.append(kept)
        kept["seen"] = stamp
    registry.write_whole(place("PUSHERS"), json.dumps([e for e in book if e["seen"] > stamp - HELD_FOR]) + "\n")
    return tuple(sorted(pid for pid, _ in now))
def pushed_by(push: dict, nn: str) -> str:
    seat = next((nn for _, how, _, nn, _, _ in reversed(list(ship_lines(text(place("SHIPS")))))
                 if how == "pushed " + push["sha"][:8]), "")
    if seat and not seat.isdigit():
        return "a session with no number"
    if seat:
        t = test("a push", "passed", "push", None, push["at"], seat=seat)
    else:
        seen_ = [e for e in records("PUSHERS") if e.get("at", 0) <= push["at"] <= e.get("seen", 0) + 10]
        if not seen_:
            return "sender unknown"
        e = max(seen_, key=by_start)
        t = test("a push", "passed", "push", None, e["at"], claude=e.get("claude") or 0, seat=e.get("seat", ""))
    owned([t])
    return tag(t, nn)

# Draws and the stall alarm gather on threads of their own, and what is judged once is judged by one at a time.
GATHERING = threading.Lock()
def every() -> list:
    with GATHERING:
        return gathered()
# Each name's runs as usual_each() last timed them, beside their newest greens.
TIMED: dict = {}
def usual_each(ended: list) -> Greens:
    """Each ended run given what its name usually took before it; a name with no new run keeps its answers."""
    usual, named_ = Greens(), defaultdict(list)
    for t in ended:
        named_[t["name"]].append(t)
    for name in TIMED.keys() - named_.keys():
        del TIMED[name]
    for name, mine in named_.items():
        was, greens = TIMED.get(name, ((), None))
        if len(was) != len(mine) or not all(map(operator.is_, was, mine)):
            own = Greens()
            for t in mine:
                t["usual"] = own.get(name)
                if t["seconds"] is not None and t["kind"] == "passed":
                    own.add(name, t["seconds"])
            greens = dict.get(own, name)
            TIMED[name] = (mine, greens)
        if greens:
            usual[name] = greens
    return usual
def gathered() -> list:
    seated, procs, lines = seats(), processes(), limit_lines()
    done = ended_tools()
    now, names = live_tests(procs, seated, lines, done)
    limited = ended_limit(lines, seated, names)
    ended = sorted(limited + done + around(procs, now, [t for t in limited if "kept" in t]), key=by_start)
    usual = usual_each(ended)
    for t in now:
        name = bare(t)
        under = [n for n in usual if n.endswith(f"/{name}")]
        t["usual"] = usual.get(name) or (usual.get(under[0]) if len(under) == 1 else None)
    now.extend(ships(seated))
    proved, alone = proofs(seated, wholes(seated))
    found = alone_proofs(alone) + proved + deploys(procs, seated) + ended + now
    owned(found)
    return found
# A rerun of previous failures and the remaining tests can share one discarded proof.
def alone_proofs(alone):
    out, last = [], None
    for w in sorted(alone, key=by_start):
        if w["group"] != "deploy":
            out.append(w)
        elif last and last["claude"] == w["claude"] and last["end"] is not None and 0 <= w["at"] - last["end"] <= 120:
            last.update(end=w["end"], kind="failed" if last["kind"] == "failed" else w["kind"])
        else:
            last = dict(w, orphan=True, why="its record no longer kept")
            out.append(last)
    return out
def flat(tests: list) -> list:
    return [p for t in tests for _, rows in t.get("lanes", [("", [t])]) for p in rows]
def human(seconds) -> str:
    s = max(0, round(seconds or 0))
    return f"{s} s" if s < 90 else f"{round(s / 60)} min"
def clock(epoch): return time.strftime("%H:%M", time.localtime(epoch))
def when(epoch): return f'<span data-day="{epoch}">{clock(epoch)}</span>'
def day(epoch): return time.strftime("%Y-%m-%d", time.localtime(epoch))
PROGRAMS = {"host": "Our own tools"}
KINDS = {"test": "", "test:real": "real tests", "looks": "looks", "build": "build"}
def part_name(name):
    if not (m := re.fullmatch(r"code/(\S+?) (\S+)", name)):
        return PROGRAMS.get(name, name)
    path, kind = m.groups()
    program, _, inside = path.partition("/")
    words = [PROGRAMS.get(path, program.replace("-", " ").capitalize())]
    if inside and path not in PROGRAMS:
        words.append("screens" if inside == "frontend" else inside.replace("/", " "))
    return ", ".join(filter(None, [*words, KINDS.get(kind, kind.replace("test:", ""))]))
LANE_NAMES = {"on band 00's servers": "Docs pages", "each with its own database": "Every code piece"}
def what_of(t: dict) -> str:
    block, group, name = t.get("block"), t["group"], bare(t)
    said = t["name"][len(name):]
    if block == "proof":
        named_ = "Measurement" if t.get("measure") else "Proof"
        return f"{named_}, making a test copy" if t.get("making") and going(t) else named_
    if block == "whole":
        return "Proof" if t.get("orphan") else "Real tests and looks" if t["group"] == "deploy" else "Whole test run"
    if block == "deploy":
        return f"Deploy, try {t['tried']}" if t.get("of", 1) > 1 else "Deploy"
    if name.startswith("a run in "):
        return "Run in " + name.removeprefix("a run in ")
    if t.get("runner"):
        return "Backend runner, by itself"
    if t["group"] == "files":
        files = name.split(", ")
        return (f"Test file, {basename(files[0])}" if len(files) == 1 else f"{len(files)} test files") + said
    if t["group"] == "walks":
        nn = t["owner"] or (m.group(1) if (m := re.search(r"sessions/(\d\d)/", name)) else "")
        return f"Walk · session {nn}" if nn else "Walk"
    if group == "programs":
        return f"Program tests, {basename(name)}" if name not in (".", "") else "Tests at the root"
    return {"copy": "Making a test copy", "push": "Push, scan and lint", "tools": f"Tool test file, {basename(name)}{said}",
            "deploy": f"Deploy gate, {name.removesuffix(' gate')}"}.get(group, name)

THIS_MAC, TEST_COPY, GITHUB_ = "This Mac", "Test copy", "GitHub"
def where_of(t):
    if t.get("block") == "deploy":
        return "Laptop stand-in" if t.get("target") == "laptop" else "My server"
    gate = TEST_COPY if t.get("block") == "whole" else "Deploy copy"
    return {"copy": TEST_COPY, "deploy": gate, "github": GITHUB_}.get(t["group"], THIS_MAC)
def small(t): return "block" not in t
def standing(t):
    failed = t.get("gone") and t.get("block") == "whole" or any(p["kind"] == "failed" for p in pieces_of(t))
    return "failed" if failed else t["kind"]
def going(t): return t["kind"] in GOING
def ended_at(t: dict):
    if going(t):
        return None
    return t["end"] if t.get("end") is not None else t["at"] + int(t["seconds"] or 0)
def usuals(found: list) -> dict:
    last = Greens()
    for t in sorted(found, key=by_start):
        if "block" not in t:
            continue
        key = (t["block"], t["group"], bool(t.get("measure")))
        t["usual"] = None if t["name"] == DOOR_NAME else last.get(key)
        if t["kind"] == "passed" and standing(t) == "passed" and (end := ended_at(t)) is not None:
            last.add(key, end - t["at"])
    return last.usual()
def late_at(start, usual): return start + (TIMES * usual if usual else LATE_UNKNOWN)
def late_runs(now: float) -> list:
    found = every()
    usuals(found)
    return [(t["owner"], what_of(t), t["since"] or t["at"], t["usual"]) for t in found
            if "block" in t and going(t) and t["owner"] and now >= late_at(t["since"] or t["at"], t["usual"])]
def slow_runs(now: float, limit: int) -> list:
    found, walks = every(), Greens()
    for t in sorted(found, key=by_start):
        if t["group"] == "walks" and t["kind"] == "passed" and t["seconds"]:
            walks.add(t["name"], t["seconds"])
    out = []
    for t in found:
        if small(t) and t["kind"] == "running" and t["owner"] and t["group"] != "turns":
            since, walk = t["since"] or t["at"], t["group"] == "walks"
            own = (walks.get(t["name"]) or WALK_UNKNOWN) if walk else limit
            if now - since >= own + walk:
                out.append((t["owner"], what_of(t), since, own))
    return out
def usual_now(names=()):
    found = every()
    last, small_ = usuals(found), Greens()
    for t in sorted(found, key=by_start):
        if small(t) and t["kind"] == "passed" and t["seconds"] is not None:
            small_.add(t["name"], t["seconds"])
    said = [("Proof", last.get(("proof", "proof", False))),
            ("Measurement", last.get(("proof", "proof", True))),
            ("Push, scan and lint", shipped()[1]),
            ("Deploy", last.get(("deploy", "server", False))),
            *((name, small_.get(os.path.normpath(name))) for name in names)]
    return [(what, usually(seconds)) for what, seconds in said]

# Keep the six table cells in order. usual.py reads the running rows.
MARK_COLOUR = {"failed": "red", "running": "blue", "passed": "green", "waiting": "dim", "unknown": "dim",
               "skipped": "grey", "notready": "gold"}
def mark(kind: str, colour: str = "") -> str:
    return (f'<span class="tp-mark {kind}" style="--c:var(--{colour or MARK_COLOUR[kind]})">'
            f'{"✕" if kind == "failed" else "<i></i>"}</span>')
def so_far(start: int, end) -> str:
    return human(end - start) if end is not None else f'<span data-since="{start}">{human(0)}</span>'
def no_verdict(t):
    return t.get("gone") or (t.get("block") == "deploy" and t.get("exit") is None and not going(t))
def whose(t, nn): return tagged(esc(what_of(t)), tag(t, nn))
def tagged(name: str, who: str) -> str:
    return (f'<span class="tp-what">{name}<span class="tp-comma">, </span><span class="tp-who">{esc(who)}'
            f'</span></span>' if who else name)
def usually(seconds): return human(seconds) if seconds else "unknown"
def row(kind, title, where, start, end, usual="", sign=""):
    cells = (mark(kind), title, where, when(start), so_far(start, end) + sign, usual)
    return "<tr><td>" + "</td><td>".join(cells) + "</td></tr>"

def place_row(t: dict, nn: str) -> str:
    show = t.get("orphan") or (t["kind"] != "passed" and t.get("block") != "whole")
    why = "no verdict: its process is gone" if no_verdict(t) else t["why"] if show else ""
    title = whose(t, nn) + (" · " + esc(why) if why else "")
    sign = " " + late_mark(late_at(t["since"] or t["at"], t["usual"])) if small(t) and t["kind"] == "running" else ""
    return row(standing(t), title, where_of(t), t["at"], ended_at(t), usually(t["usual"]), sign)
def fold(head, body):
    return f'<details class="tp-earlier"><summary><span>{head}</span></summary>{body}</details>'
def waiting_fold(waiting, nn):
    if not waiting:
        return ""
    reasons = dict.fromkeys((tag(t, nn), t["why"].removeprefix("waits ")) for t in waiting)
    said = " · ".join((who + ": " if who else "") + why for who, why in reasons)
    # The limit only names a session's latest wait, not which run it belongs to.
    def key(t):
        return t["owner"], t.get("claude")
    count = Counter(map(key, waiting))
    rows = [place_row(t if count[key(t)] == 1 else dict(t, why=""), nn) for t in sorted(waiting, key=by_start)]
    n = len(rows)
    return fold(f'{mark("waiting")}{n} {"run waits" if n == 1 else "runs wait"} · {esc(said)}', table(rows))
def push_name(push): return f"Push checks, {push['sha'][:7]}"
def push_of(nn: str):
    if got := pushes().get(nn):
        return got
    watched = wake.shared("watches", lambda: watches(processes(), seats())).get(nn)
    return watched and {"sha": watched[0], "said": "", "at": watched[1], "red": 0, "running": 1,
                        "checks": [], "usual": None}
def push_going(push): return bool(push) and not push.get("said") and not push_ended(push)
def counted_checks(push): return [c for c in push.get("checks", []) if c["kind"] != "skipped"]
def push_ended(push):
    return not push.get("said") and not push["running"] and bool(counted_checks(push))
def push_end(checks, default):
    return max((c["began"] + c["seconds"] for c in checks if c["seconds"] is not None and c["began"]), default=default)
def push_row(push, title):
    start, end = push["at"], None
    kind = "failed" if push["red"] else "running"
    if push.get("said"):
        kind = "unknown"
        title += f' · {esc(push["said"])}, asked again every {ASKS_EVERY} s'
    elif push_ended(push):
        kind = "failed" if push["red"] else "passed"
        end = push_end(counted_checks(push), start)
        if said := push_said(push, text(place("SHIPS"))):
            title += " · " + esc(said)
    return row(kind, title, GITHUB_, start, end, usually(push.get("usual")))
def push_said(push: dict, ships: str) -> str:
    starts, refused = {}, Counter()
    for at, how, _, nn, _, why in ship_lines(ships):
        if how.startswith("pushed "):
            if push["sha"].startswith(how[7:]):
                word, reds = starts.get(nn, at), refused[nn]
                break
            starts.pop(nn, None)
            refused[nn] = 0
        elif how == "starts":
            starts.setdefault(nn, at)
        elif how == "refused" and "read red" in (why or ""):
            refused[nn] += 1
    else:
        return ""
    counted = [c for c in counted_checks(push) if c.get("seconds") is not None]
    billed = sum(-(-c["seconds"] // 60) for c in counted)
    end = push_end(counted, word)
    return (f"{billed} GitHub minutes · {round((end - word) / 60)} minutes from the push word · "
            f"{reds} red{'' if reds == 1 else 's'} caught on this Mac")
def push_red(push: dict) -> str:
    said = ", ".join(f"{c['name']} {c['why'] or 'failed'}" for c in push.get("checks", []) if c["kind"] == "failed")
    return notice("failed", f"{push_name(push)} · {GITHUB_}", said) if said else ""
def notice(kind, name, reason):
    css = "tp-ready" if kind == "notready" else "tp-red"
    return f'<div class="{css}">{mark(kind)}<b>{esc(name)}:</b> {esc(reason)}</div>'
def table(rows: list) -> str:
    heads = ("<thead><tr><th></th><th>What</th><th>Where</th><th>Started</th>"
             "<th>So far</th><th>Usually</th></tr></thead>")
    return f'<table class="tp-where">{heads}<tbody>{"".join(rows)}</tbody></table>'
def pieces_of(t): return flat([t]) if t.get("block") in ("proof", "whole") else []
def red_words(t):
    return "".join(notice("failed", part_name(p["name"]), why) for p in pieces_of(t) if p["kind"] == "failed"
                   for why in p["children"] or [p["why"] or "red"])
def ready_words(t):
    return "".join(notice("notready", step_row(s, t), s["why"] or "not ready")
                   for s in t.get("steps", []) if s["kind"] == "notready")
def gone_words(t):
    return notice("unknown", what_of(t), "no verdict: its process is gone") if no_verdict(t) else ""
def step_words(t: dict) -> str:
    return "".join(f'<div class="tp-today">{esc(step_row(s, t))} · {TEST_COPY} · {esc(s["why"])}</div>'
                   for s in t.get("steps", []) if re.search(r"^\d+ of \d+ parts? kept green", s["why"] or ""))
def piece(p: dict, *, slow_: str = "") -> dict:
    began = p.get("began") or p.get("since")
    if began is None and (p.get("block") == "deploy" or p["kind"] in ("passed", "failed")):
        began = p["at"] or None
    duration = None if p["kind"] == "running" else p["seconds"]
    end = began + duration if began is not None and duration is not None else None
    kept = p["kind"] == "passed" and p["why"] == "kept green"
    return {"name": part_name(p["name"]), "kind": p["kind"], "from": None if kept else began,
            "to": None if kept else end, "usual": p.get("usual"), "slow": slow_, "kept": kept}
def durations(folder, file):
    for row in text(folder, file).splitlines():
        path, _, ms = row.rpartition("\t")
        if ms.isdigit():
            yield path, int(ms)
def lane_rows(w, merged=""):
    run, files, rows = w["run"], {}, []
    def slow(p):
        if p["kind"] != "passed" or not p["usual"] or (p["seconds"] or 0) < TIMES * p["usual"]:
            return ""
        index = run["names"].index(p["name"]) + 1
        ratios = ((ms / files[f], basename(f)) for f, ms in durations(run["folder"], f"{index:03d}.times") if files.get(f))
        return max((r for r in ratios if r[0] >= TIMES), key=itemgetter(0), default=(0, "▲"))[1]
    for folder in runs():
        if began(folder) >= run["began"]:
            break
        for name in entries(folder):
            if name.endswith(".times"):
                files.update(durations(folder, name))
    for lane, members in w["lanes"]:
        name = LANE_NAMES.get(lane, lane[:1].upper() + lane[1:] or "Every code piece")
        if members:
            rows.append((name, [piece(p, slow_=slow(p)) for p in members]))
    return [(merged, [p for _, ps in rows for p in ps])] if merged else rows
def step_row(s: dict, proof: dict) -> str:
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
    if t.get("block") == "whole":
        return lane_rows(t)
    steps, rows = t["steps"], []
    if t.get("measure"):
        split = next((i for i, s in enumerate(steps) if "whole test run" in s["name"].lower()), len(steps))
        if split:
            rows.append(("Safety checks", [dict(piece(s), name=step_row(s, t)) for s in steps[:split]]))
            steps = steps[split:]
    for s in steps:
        named, where = step_row(s, t), TEST_COPY if REAL_STEP in s["name"].lower() else ""
        kept = [dict(piece(test(k["name"], "passed", "", None, 0, why="kept green")), kept_from=k.get("from"))
                for k in s.get("kept_parts", [])]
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
    at = [late_at(p["from"], p["usual"]) for p in pieces
          if p["kind"] == "running" and (p["usual"] or p.get("alone")) and p["from"] is not None]
    return late_mark(min(at)) if at else ""
def late_mark(at): return f'<span class="tp-slow tp-late" data-late="{at}" hidden></span>'
def signals(pieces, detail=False):
    p = pieces[0]
    if detail and p.get("kept"):
        return "kept green" + (f", from {when(p['kept_from'])}" if p.get("kept_from") else "")
    if detail and p["from"] is None:
        return ""
    red = '<b class="tp-x">✕</b>' if any(x["kind"] == "failed" for x in pieces) else ""
    extra = " " + esc(p["slow"]) if detail and p["slow"] not in ("", "▲") else ""
    slow = f'<span class="tp-slow">▲{extra}</span>' if any(x["slow"] for x in pieces) else late(pieces)
    return red + (so_far(p["from"], p["to"]) if detail else "") + slow
def alone_words(p: dict) -> str:
    usual = f' · usually {human(p["usual"])}' if p["usual"] else ""
    return f'{p.get("where") or THIS_MAC} · ' + so_far(p["from"], p["to"]) + usual + late([p])
def bar(p: dict) -> str:
    if p.get("kept"):
        return ""
    attrs = "".join(f' data-{k}="{v}"' for k, v in (("from", p["from"]), ("to", p["to"]), ("usual", p["usual"]))
                    if v is not None)
    return (f'<span class="tp-bar {p["kind"]}" style="--c:var(--{MARK_COLOUR[p["kind"]]})"{attrs}'
            f' title="{esc(p["name"])}"></span>')
def track(pieces: list, words: str) -> str:
    return (f'<span class="tp-track">{"".join(bar(p) for p in pieces)}'
            f'{f"<span class=tp-words>{words}</span>" if words else ""}</span>')
def lit(pieces): return " lit" if any(p["kind"] == "running" for p in pieces) else ""
def clock_of(rows: list, usual, going_: bool, began=None) -> str:
    started = [p["from"] for _, pieces, *_ in rows for p in pieces if p["from"] is not None]
    if not started:
        return ""
    started += [began] if began else []
    out = []
    for name, pieces, *where in rows:
        if pieces[0].get("alone"):
            out.append(f'<div class="tp-row tp-alone{lit(pieces)}"><span class="tp-row-name">{name}'
                       f'<span class="tp-said">{alone_words(pieces[0])}</span></span>{track(pieces, "")}</div>')
            continue
        at = f'<span class="tp-at"> · {where[0]}</span>' if where and where[0] else ""
        head = f'<span class="tp-row-name{lit(pieces)}">{esc(name)}{at}</span>'
        parts_ = "".join(f'<div class="tp-row tp-part{lit([p])}"><span class="tp-row-name">{esc(p["name"])}'
                         f'</span>{track([p], signals([p], True))}</div>' for p in pieces)
        out.append(f'<details class="tp-lane"><summary class="tp-row">{head}{track(pieces, signals(pieces))}'
                   f'</summary>{parts_}</details>')
    attrs = f' data-began="{min(started)}"' + (f' data-usual="{usual}"' if usual else "")
    attrs += ' data-going=""' if going_ else ""
    ones = " tp-ones" if all(pieces[0].get("alone") for _, pieces, *_ in rows) else ""
    return (f'<div class="tp-time{ones}"{attrs}>{"".join(out)}<div class="tp-row tp-axis"><span class="tp-row-name">minutes in</span>'
            f'<span class="tp-track"></span></div></div>')
def alone_clock(runs_: list, nn: str) -> str:
    rows = [(whose(t, nn), [dict(piece(t), name=what_of(t), alone=True, where=where_of(t))])
            for t in sorted(runs_, key=by_start)]
    began = min(t["at"] for t in runs_)
    usual = max((t["at"] + t["usual"] - began for t in runs_ if t["usual"]), default=None)
    return clock_of(rows, usual, True)
def push_clock(push: dict) -> str:
    fallback = test("GitHub's checks", "running", "github", None, push["at"], since=push["at"], usual=push.get("usual"))
    pieces = list(map(piece, counted_checks(push) or [fallback]))
    return clock_of([("GitHub's checks", pieces)], push.get("usual"), True, began=push["at"])
def parts_of(t):
    pieces = [t] if small(t) else pieces_of(t)
    return [] if t.get("elsewhere") else [(p["name"], p["kind"]) for p in pieces]
def globs(part: str) -> list:
    folder, _, script = part.partition(" ")
    path = join(ROOT, folder, "package.json")
    return wake.shared(path, lambda: registry.kept(path, scripts_globs) or {}).get(script, [])
def scripts_globs(path: str) -> dict:
    """Each script of one package.json that names files by a pattern, and those patterns."""
    scripts, folder = (registry.loaded(path) or {}).get("scripts", {}), os.path.relpath(dirname(path), ROOT)
    return {name: [os.path.normpath(join(folder, g)) for g in re.findall(r'"([^"]*\*[^"]*)"', command)]
            for name, command in scripts.items()} if isinstance(scripts, dict) else {}
GITHUB_GREEN = "github: "
def covers(passed: str, red: str) -> bool:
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
def still_red(earlier: list, everything: list) -> list:
    # Only a name's newest pass can answer a red, and each name is held against that red once.
    newest = {}
    for at, n in [(t["at"], n) for t in everything if not t.get("narrowed")
                  for n, k in parts_of(t) if k == "passed"] + (pushes().get("") or {}).get("greens", []):
        newest[n] = max(at, newest.get(n, at))
    passes = [(at, n) for n, at in newest.items()]
    @functools.cache
    def ran() -> dict:
        """When each file, or pattern of files, last ran and passed."""
        last = {}
        for t in everything:
            if t["kind"] == "passed" and t.get("ran") and not t["narrowed"] and not t.get("elsewhere"):
                for f in t["ran"]:
                    last[f] = max(t["at"], last.get(f, t["at"]))
        return last
    @functools.cache
    def patterns() -> list: return [(at, wildcard(f)) for f, at in ran().items() if WILD.search(f)]
    def passed_each(t: dict) -> bool:
        had = opened_files(t.get("ran") or [])
        return bool(had) and all(not WILD.search(f) and ran().get(f, t["at"]) > t["at"]
                                 or any(at > t["at"] and w.match(f) for at, w in patterns()) for f in had)
    out = []
    for t in sorted(earlier, key=lambda t: -t["at"]):
        if not (failed := [n for n, k in parts_of(t) if k == "failed"]):
            continue
        by_name = [(at, p) for at, p in passes if p.startswith(GITHUB_GREEN)] \
            if any(WILD.search(f) for f in t.get("ran") or []) else passes
        for n in failed:
            if all(n != x[1] for x in out) \
                    and not any(at > t["at"] and covers(p, n) for at, p in by_name) and not passed_each(t):
                out.append((t, n))
    return out
def before(own: list, live_: list, found: list, ended: list, nn: str, reds_too: list = (), said: str = "") -> str:
    newest = max([*map(by_start, own), *(at for at, _ in ended)], default=0)
    today_ = day(newest)
    past = [t for t in own if t not in live_ and not going(t)]
    rest = [t for t in past if day(t["at"]) == today_]
    reds = still_red(past + list(reds_too), found)
    if not rest and not ended and not reds and not said:
        return ""
    lines, other, owners = [], [], {}
    for t, name in reds:
        who = tag(t, nn)
        parts = [what_of(t) if small(t) else part_name(name), CUT if t.get("why") == CUT else "", who]
        title = esc(" · ".join(filter(None, parts)))
        if who:
            owners[esc(who)] = None
        target = other if who else lines
        target.append(f'<div class="tp-still">{mark("failed")}<b>Still red since {when(t["at"])} · {title}</b></div>')
    if other:
        head = f'{mark("failed")}{len(other)} red{"s" * (len(other) != 1)} still standing · {" · ".join(owners)}'
        lines.append(fold(head, "".join(other)))
    restarted = (f'<div class="tp-today">{mark("unknown")}1100 restarted at {when(STARTED)}: '
                 f'a run that keeps no line and ended before then is not shown</div>'
                 if day(STARTED) == today_ and any(t["at"] < STARTED for t in rest) else "")
    big = [t for t in rest if not small(t)]
    checks = [t for t in rest if t["group"] == "checks"]
    tiny = [t for t in rest if small(t) and t["group"] != "checks"]
    newest_of = {(t["group"], t["name"]): t for t in sorted(tiny, key=by_start)}
    shown = [t for t in newest_of.values() if standing(t) in ("failed", "unknown")]
    rows = [row for _, row in sorted([*((t["at"], place_row(t, nn)) for t in big + checks + shown), *ended],
                                     key=lambda r: -r[0])]
    newest = newest or max((t["at"] for t, _ in reds), default=0)
    head = f'<span data-day="{newest}" data-word="">Earlier today</span>'
    for n, unit in ((len(big + checks) + len(ended), "run"), (len(tiny), "small run")):
        head += f" · {n} {unit}{'s' * (n != 1)}" if n else ""
    head += f" · {len(reds)} still red" if reds else ""
    inside = "".join(lines) + said + (table(rows) if rows else "") + restarted
    return f'<div class="tp-before">{fold(head, inside)}</div>'
STYLE = "<style>\n" + page.shared("tests.css") + "</style>\n"
def clocks(charts: list) -> str:
    out = "".join(f'<div class="tp-chart-name">{name}'
                  f'{f"<span class=tp-at> · {where}</span>" if where else ""}</div>{clock}'
                  for name, clock, where in charts if clock)
    return f'<div class="tp-clocks">{out}</div>' if out else ""
def deploy_checks(rows: list) -> str:
    return " ".join(mark(r["kind"]) + esc(
        r["name"] + (f" {human(r['seconds'])}" if r["seconds"] is not None else "")
        + (f" · {r['why']}" if r["why"] and r["kind"] != "passed" else "")) for r in rows)
def deploy_words(t: dict) -> str:
    return f'<div class="tp-step">{mark("running")}<b>Deploy, {where_of(t)}:</b> {deploy_checks(t["rows"])}</div>'
def deploy_red(t: dict) -> str:
    if t["kind"] not in ("failed", "notready"):
        return ""
    reason = notice(t["kind"], f"Deploy, {where_of(t)}", t["why"] or f"deploy exit {t['exit']}")
    return reason + (f'<div class="tp-step">{deploy_checks(t["rows"])}</div>' if t["rows"] else "")
def body_for(nn, found):
    own = sorted((t for t in found if t["owner"] == nn and t.get("block") != "deploy"), key=by_start)
    others = sorted((t for t in found if t["owner"] != nn and going(t)), key=by_start)
    past = [t for t in found if not going(t) and t["owner"] is None and not t["nobody"] and t.get("block") != "deploy"]
    earlier = [t for t in past if t.get("by") and t["by"]["nn"] == nn]
    cutoff = max(map(by_start, found), default=0) - 86400
    stale = [t for t in past if t["at"] >= cutoff and not (t.get("by") and t["by"]["nn"] == nn)]
    deploys = [t for t in found if t.get("block") == "deploy"]
    watched, latest = push_of(nn), pushes().get("")
    if watched and latest and watched["sha"] == latest["sha"]:
        latest = None
    if not any((own, others, earlier, stale, watched, latest, deploys)):
        return page.blank("No test run on this Mac.")

    terminal = sorted((t for t in found if t["nobody"] and not going(t) and t.get("block") != "deploy"), key=by_start)
    live_runs = sorted(filter(going, own), key=by_start, reverse=True)
    done = [] if live_runs else sorted(own or terminal, key=by_start, reverse=True)[:1]
    now = [t for t in own + others if t["kind"] == "running" and t.get("block") != "deploy"]
    waiting = [t for t in own + others if t["kind"] == "waiting"]
    pinned = [t for t in own if t["group"] == "push" and t["kind"] == "failed"]
    active = [t for t in deploys if going(t)]
    visible = now + [t for t in waiting if t.get("block") == "proof"] + pinned + active
    top = [(t["at"], place_row(t, nn)) for t in visible]
    charts = [(whose(t, nn), clock_of(clock_rows(t), t["usual"], going(t)), where_of(t))
              for t in live_runs + done + others if t.get("block") in ("proof", "whole")]
    words = "".join(red_words(t) for t in live_runs if standing(t) == "failed") + "".join(map(ready_words, live_runs))
    said = "".join(red_words(t) for t in done if standing(t) == "failed")
    said += "".join(gone_words(t) + ready_words(t) + step_words(t) for t in done)
    ended = []
    for push in (watched, latest):
        if not push:
            continue
        name = tagged(esc(push_name(push)), "" if push is watched else pushed_by(push, nn))
        entry = push["at"], push_row(push, name)
        if push_ended(push):
            ended.append(entry)
            said += push_red(push)
        else:
            top.append(entry)
            words += push_red(push)
            if not push.get("said"):
                charts.append((name, push_clock(push), GITHUB_))
    if deploys:
        newest = max(deploys, key=itemgetter("at", "tried"))
        if not going(newest):
            ended.append((newest["at"], place_row(newest, nn)))
            said += deploy_red(newest)
        elif newest["tried"] > 1 and (last := max((t for t in deploys if not going(t)), key=by_start, default=None)):
            ended.append((last["at"], place_row(last, nn)))
        words += "".join(deploy_words(t) for t in active if t["name"] != DOOR_NAME)
        if active:
            charts.append(("Running now", alone_clock(active, nn), ""))
    rows = [r for _, r in sorted(top, key=itemgetter(0))]
    history = before(own + terminal + earlier, now + pinned, found, ended, nn, stale, said)
    return ('<div class="tp">' + (table(rows) if rows else page.blank("Nothing runs now."))
            + waiting_fold(list(filter(small, waiting)), nn) + words + clocks(charts)
            + "".join(map(step_words, live_runs)) + history + "</div>")

def drawn(nn):
    found = steady("tests", every)
    usuals(found)
    body = body_for(nn, found)
    owner = (registry.entries().get(nn) or {}).get("session_id", "")
    return page.render(f"{nn}-tests", [("", live.watch(owner) + STYLE + body
                                        + f'<script src="{live.src("tests.js")}"></script>\n')], refresh=0)
@told_once
def matters(command: str) -> bool:
    return bool(what(command) or turn_of(command) or check_of(command) or deploy_folder(command) or is_push(command)
                or watch_of(command)[0] or DRAWN.search(command) or BROWSER.search(command) or "proof.ts" in command)
# The process list in hand, and near()'s answer about it.
NEAR: list = [None, {}]
def near() -> dict:
    """Each process this tab reads, with every one over it and under it."""
    procs = processes()
    if NEAR[0] is not procs or not ports.PROCESSES.running():
        kids, mine = defaultdict(list), [pid for pid, p in procs.items() if matters(p[3])]
        for pid, p in procs.items():
            kids[p[0]].append(pid)
        found, todo = set(), mine.copy()
        while todo:
            if (pid := todo.pop()) not in found:
                found.add(pid)
                todo.extend(kids[pid])
        found.update(p for pid in mine for p in ancestors(procs, pid) if p in procs)
        NEAR[:] = [procs, {pid: p for pid, p in procs.items() if pid in found}]
    return NEAR[1]
STEADY: dict = {}
def steady(name: str, read):
    """What `read` answers, read again once anything it reads moved, or after live.CHECK seconds."""
    if not ports.PROCESSES.running():
        return read()
    now, kept = (wake.shared("resting on", resting_on), name == "shells" and SHELLS.got), STEADY.get(name)
    if (kept is None or kept[0] != now or not 0 <= time.time() - kept[1] < live.CHECK
            or any(stands(pid) != was for pid, was in kept[2].items())):
        ASKS.pids = {}
        try:
            got = read()
            kept = STEADY[name] = (now, time.time(), ASKS.pids, got)
        finally:
            ASKS.pids = None
    return kept[3]
def resting_on() -> tuple:
    """Everything every() and every_shell() read: processes, records, the line and files."""
    procs = processes()
    files_ = [*heard(), place("HOLDERS")]
    # A run going writes inside its folder, which moves no folder's mark.
    for folder in runs():
        if not (registry.kept(join(folder, "exit"), text) or "").strip():
            files_ += [join(folder, n) for n in ("run.log", "lanes", "exit", "pid", "session")]
    files_ += [join(f, REAL_LOG) for f in stamped_folders(place("PROOFS"))[-2:]]
    # Only a deploy just made, or one running, still writes inside its folder.
    kept, mine = deploy_files(), near()
    running_ = {f for p in mine.values() if (f := deploy_folder(p[3]))}
    for folder, logs, doors in [d for i, d in enumerate(kept) if i >= len(kept) - 3 or d[0] in running_]:
        files_ += [join(folder, "session"), *(path for _, path in logs), *doors]
    return (mine, kept, outlived(procs),[k for k in SEEN if procs.get(k[0], (0, ""))[1] == k[1]], registry.entries(),
            {sid: r.get("pid") for sid, r in registry.claude_records().items()}, page.in_line.line(),
            [(f, live.mark(f)) for f in files_])
# Each seat's tests among the gather they were sorted from.
BY_SEAT: list = [None, {}]
def tests_of(nn: str) -> list:
    tests = wake.shared("tests", lambda: steady("tests", every))
    if BY_SEAT[0] is not tests:
        seats_ = defaultdict(list)
        for t in tests:
            seats_[t["owner"]].append(t)
        BY_SEAT[:] = [tests, seats_]
    return BY_SEAT[1].get(nn, [])
def tab(nn):
    # Only the latest run of each kind in the newest batch drives the tab.
    batch, end = {}, 0
    for t in sorted(tests_of(nn), key=by_start):
        if t["at"] > end + GAP:
            batch.clear()
        batch[t["group"], t["name"]] = t["kind"]
        end = max(end, float("inf") if going(t) else ended_at(t))
    states = set(batch.values())
    pushing = push_going(push_of(nn))
    if pushing or states.intersection(("running", "waiting")):
        line = "running" if "running" in states or pushing else "waits"
        newest = runs(nn) if batch else []
        return line, newest[-1] if newest else place("LIMIT_LOG" if batch else "PUSHES")
    return None
def heard():
    proof = place("PROOFS")
    files = [LOGS, *runs(), proof]
    for folder in stamped_folders(proof):
        files.extend([folder, join(folder, "standing.json")])
    files.extend([place("LIMIT_LOG"), place("TOOL_LOG"), place("TURN"), DEPLOYS])
    for folder, logs, _ in reversed(deploy_files()):
        if logs:
            files.extend([folder, *(path for _, path in logs)])
            break
    return files + [place("PUSHES"), place("SHIPS")]
def files(nn):
    return heard() + [join(f, n) for f in runs(nn)[-1:] for n in ("run.log", "lanes", "exit", "pid", "session")]
def gone() -> tuple:
    return (tuple(f for f in runs() if not text(f, "exit").strip() and not alive(text(f, "pid").strip()))
            + tuple(s["file"] for s in standings() if proof_gone(s)))
def running() -> tuple:
    procs, mine = processes(), near()
    watched = {pid: what(p[3]) for pid, p in mine.items()}
    if any(k in ("node", "kept", "outside") and (pid, procs[pid][1]) not in SEEN for pid, k in watched.items()):
        around(procs, live_tests(procs, seats(), [], [])[0])
    deploy = {pid for pid, p in mine.items() if deploy_folder(p[3])}
    if deploy:
        seen_deploys(procs, seats(), deploy_files())
    # Whatever a process here started is here too: near().
    parents = {p[0] for p in mine.values()}
    return tuple(sorted((pid, pid in parents) for pid, k in watched.items()
                        if k or pid in deploy or turn_of(procs[pid][3]) or check_of(procs[pid][3]) == TIMING))
LIVE = live.Page(serve.address("tests", r"(\d{2})"), drawn, files=files, looks=(gone, running, pushes, leaving))
