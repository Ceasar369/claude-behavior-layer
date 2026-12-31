#!/usr/bin/env python3
"""Reason: faults the Tests tab once showed. Check it on lib/trial.py's made-up sessions folder."""

import html
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import page  # noqa: E402
import reader  # noqa: E402
import trial  # noqa: E402

LANES = ("lane: on band 00's servers\ncode/app/docs test\nlane: each with its own database\n"
         "host\ncode/app/theme test\ncode/new test\n")
LAST = """Each part's output: /tmp/x/2026-11-23-19-00-00
start · host · 19:00:01
start · code/app/docs test · 19:00:01
green · host · 48s
start · code/app/theme test · 19:00:49
green · code/app/theme test · 2s
red   · code/app/docs test · 107s · /tmp/x/001.log
3 parts, in 2 minutes, as two lanes.
Red: code/app/docs test
"""
LIVE = """Each part's output: /tmp/x/2026-11-23-20-00-00
start · code/app/docs test · 20:00:05
start · host · 20:00:05
green · host · 47s
start · code/app/theme test · 20:00:52
red   · code/app/theme test · 3s · /tmp/x/003.log
start · code/new test · 20:00:55
"""
WAITING = """Each part's output: /tmp/x/2026-11-23-20-00-00
test-limit: session 21, in . waits on memory: memory free 34% (needs 40 or more) · swap-outs 0/s (needs 100 or fewer) · load 2.22 (needs 20 or less).
"""
READING = "memory free 48% (needs 40 or more) · swap-outs 0/s (needs 100 or fewer) · load 4.91 (needs 20 or less)"

# Each made-up session's record pid, as lib/trial.py writes it.
PID = {"05": 40005, "10": 40010, "11": 40011}
# ps's start, in UTC, for a made-up process.
PS_START = "Tue Nov 24 21:11:32 2026"

# A session's measurement, its standing.json as it stood at 17:43, its proof still running: kept word for word.
RECORD_51 = '{"pid":78181,"above":[78153,78150,8193,7835,7832,1181,1163],"began":1796423352,"steps":[{"name":"the secrets scan","state":"green","began":1796423356,"seconds":1,"said":"No secret-like line is found."},{"name":"the take-away check","state":"green","began":1796423357,"seconds":1,"said":"A deploy of these files needs my word: deploy and take away."},{"name":"GitHub\'s Lint lines","state":"green","lines":[{"name":"names · Names lint","state":"green","began":1796423358,"seconds":1},{"name":"main-machine · Lint","state":"green","began":1796423359,"seconds":4},{"name":"main-machine-slices · Lint","state":"green","began":1796423363,"seconds":5},{"name":"main-machine-slices · API file lint","state":"green","began":1796423368,"seconds":3},{"name":"admin-console · Lint","state":"green","began":1796423371,"seconds":3},{"name":"web-console · Lint","state":"green","began":1796423374,"seconds":4},{"name":"docs · Lint","state":"green","began":1796423378,"seconds":1},{"name":"tokens · Lint","state":"green","began":1796423379,"seconds":1},{"name":"host · Lint","state":"green","began":1796423380,"seconds":1},{"name":"library · Lint","state":"green","began":1796423381,"seconds":1}],"began":1796423358,"seconds":24},{"name":"the whole test run","state":"running","began":1796423382,"folder":"/tmp/whole-test-run/2026-12-04-17-29-42"},{"name":"the real tests and looks","state":"waiting"}]}'
# Each mark, as seen() writes it.
MARK = {"failed": "[x]", "running": "[run]", "passed": "[ok]", "waiting": "[wait]", "unknown": "[?]",
        "skipped": "[skip]", "notready": "[!]"}


def epoch(stamp: str) -> int:
    """A clock time on this Mac, as a date and a time of day, as its epoch."""
    return int(time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S")))


def seen(got: str) -> list:
    """The tab as I read it on my Mac, one line a row: cells joined by " | ", marks as words, bars as =its kind."""
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", got, flags=re.S)
    s = re.sub(r'<span class="?tp-at"?>([^<]*)</span>', r"\1", s)
    s = re.sub(r'<span class="tp-mark (\w+)"[^>]*>.*?</span>', lambda m: f" {MARK[m.group(1)]} ", s)
    s = re.sub(r'<span class="tp-bar (\w+)"[^>]*></span>', r" =\1 ", s)
    s = re.sub(r'<span data-since="\d+">[^<]*</span>', " (ticks) ", s)
    s = re.sub(r'(<span class="tp-row-name[^"]*">[^<]*)</span>', r"\1:</span>", s)
    s = re.sub(r"<(tr|div class=\"tp-|summary|details)", r"\n<\1", s)
    s = re.sub(r"<tr><td>(.*?)</td><td>", r"<tr>\1 ", s)
    s = re.sub(r"</t[dh]><t[dh]>", " | ", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return [" ".join(x.split()) for x in s.splitlines() if x.strip()]


class Drawn(unittest.TestCase):
    """A made-up Mac inside lib/trial.py's made-up sessions folder, its runs stand-in 05's unless named."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        self.tool = page.tool("tests-page")
        self.dir = tempfile.mkdtemp(prefix="tests-page-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.logs = os.path.join(self.dir, "runs")
        os.makedirs(self.logs)
        self.procs: dict = {}
        # Each made-up shell's standard output and folder, as lsof says them.
        self.opened: dict = {}
        for name, value in (("LOGS", self.logs), ("LIMIT_LOG", os.path.join(self.dir, "limit-log")),
                            ("TOOL_LOG", os.path.join(self.dir, "tool-tests.log")),
                            ("TURN", os.path.join(self.dir, "tool-tests.turn")),
                            ("processes", lambda: self.procs), ("SEEN", {}), ("SHELLS_SEEN", {}),
                            ("TASKS_READ", {}),
                            ("opened", lambda pids: {p: self.opened.get(p, ("", "")) for p in pids}),
                            ("PUSHES", os.path.join(self.dir, "pushes")),
                            ("PROOFS", os.path.join(self.dir, "proofs")),
                            ("GITHUB", reader.Reader(self.tool.github)), ("ENDED_PUSHES", {}),
                            ("graphql", lambda sha: self.github.get(sha))):
            p = patch.object(self.tool, name, value)
            p.start()
            self.addCleanup(p.stop)
        # The deploys' folder, and what this 1100 saw of each deploy.
        for name, value in (("DEPLOYS", os.path.join(self.dir, "deploys")), ("DEPLOYED", {})):
            p = patch.object(self.tool, name, value, create=True)
            p.start()
            self.addCleanup(p.stop)
        # GitHub's answer for each commit, as graphql() hands it on: none, gh not answering.
        self.github: dict = {}

    def run_of(self, stamp: str, log: str, *, lanes: str = "", exit: str = "", pid: int = 0,
               nn: str = "05", session: str = "") -> str:
        folder = os.path.join(self.logs, stamp)
        os.makedirs(folder)
        for name, said in (("session", session or f"{nn} {PID[nn]}\n"), ("run.log", log), ("lanes", lanes),
                           ("exit", exit), ("pid", str(pid or os.getpid()))):
            if said:
                with open(os.path.join(folder, name), "w") as f:
                    f.write(said)
        return folder

    def proof_of(self, stamp: str, steps: list, *, end: str = "", ended: int = 0, pid: int = 0,
                 nn: str = "05") -> str:
        """A proof's standing, as code/checks/proof.ts writes it: started under session NN's record pid."""
        folder = os.path.join(self.tool.PROOFS, stamp)
        os.makedirs(folder)
        said = {"pid": pid or os.getpid(), "above": [50100, PID[nn], 1], "began": epoch(stamp[:10] + " "
                                                                                           + stamp[11:].replace("-", ":")),
                "steps": steps, **({"end": end, "ended": ended} if end else {})}
        with open(os.path.join(folder, "standing.json"), "w") as f:
            json.dump(said, f)
        return folder

    def limit(self, *lines: str) -> None:
        with open(self.tool.LIMIT_LOG, "a") as f:
            f.write("".join(f"{line}\n" for line in lines))

    def tools(self, *lines: str) -> None:
        with open(self.tool.TOOL_LOG, "a") as f:
            f.write("".join(f"{line}\n" for line in lines))

    def process(self, pid: int, parent: int, command: str, start: str = PS_START) -> None:
        self.procs[pid] = (parent, start, "ttys005", command)

    def assertSeen(self, line: str, got: str) -> None:
        """One row of the tab reads `line`, whole."""
        self.assertIn(line, seen(got), "\n".join(seen(got)))

    def fresh(self) -> None:
        """A new made-up Mac, as setUp builds it."""
        self.doCleanups()
        self.setUp()

    def proof_steps(self, began: int, *, band: dict, real: dict, whole: dict) -> list:
        """A proof's steps, as proof.ts names them, band 00 begun ten minutes in."""
        return [{"name": "the take-away check", "state": "green", "began": began, "seconds": 1,
                 "said": "Nothing is taken away."},
                {"name": "GitHub's Lint lines", "state": "green", "began": began + 1, "seconds": 20,
                 "lines": [{"name": "main-machine · Lint", "state": "green", "began": began + 1, "seconds": 2},
                           {"name": "tokens · Lint", "state": "green", "began": began + 3, "seconds": 18}]},
                {"name": "the whole test run", "began": began + 21, **whole},
                {"name": "band 00", "began": began + 600, **band},
                {"name": "the real tests and looks", **real}]

    # ---- the open run on one clock ----

    # Guards: a run's wait for its turn drawn as 12 empty minutes on its chart; the tab drawing one of its own clocks,
    # drawn()'s [:1]; another session's running proof showing no bars; a stopped proof's row reading 27 s for 11
    # minutes, a cut proof's pid taken again by a shell keeping its row counting 521 minutes, and a running
    # measurement reading as gone.
    def test_each_run_going_draws_its_clock_and_reads_gone_only_once_its_process_is(self):
        # A run waited its turn from 13:25 to 13:37, and its chart showed 12 empty minutes before its first bar.
        log = WAITING + LIVE.split("\n", 1)[1].replace("20:00:", "20:12:")
        self.run_of("2026-11-23-20-00-00", log, lanes=LANES)
        got = self.tool.drawn("05")
        self.assertIn(f'<div class="tp-time" data-began="{epoch("2026-11-23 20:12:05")}" data-going="">', got)
        self.assertSeen("[x] Whole test run | This Mac | 20:00 | (ticks) | unknown", got)
        # Still waiting, nothing started: no row, and no clock. A wait for
        # its turn is no run yet. The run still going beside it keeps its own.
        self.run_of("2026-11-23-21-00-00", WAITING, lanes=LANES)
        got = self.tool.drawn("05")
        self.assertFalse([row for row in seen(got) if "| 21:00 |" in row], seen(got))
        self.assertEqual(got.count('class="tp-time"'), 1)
        self.assertIn(f'data-began="{epoch("2026-11-23 20:12:05")}"', got)
        # Each own run going draws its clock. A measurement ran on my word as its push's proof ran: its clock was missing.
        self.fresh()
        began = epoch("2026-11-23 20:31:00")
        self.proof_of("2026-11-23-20-31-00", self.proof_steps(
            began, whole={"state": "running"}, band={"state": "waiting"}, real={"state": "waiting"}))
        self.proof_of("2026-11-23-20-35-00", [
            {"name": "the take-away check", "state": "green", "began": began + 240, "seconds": 1},
            {"name": "the real tests and looks", "state": "running", "began": began + 241}])
        got = self.tool.drawn("05")
        self.assertSeen("[run] Measurement | This Mac | 20:31 | (ticks) | unknown", got)
        self.assertSeen("[run] Proof, making a test copy | This Mac | 20:35 | (ticks) | unknown", got)
        self.assertEqual(got.count('class="tp-time"'), 2)
        # A push's proof: each step its own row, its real tests on their test copy.
        self.assertSeen("Take-away check: =passed", got)
        self.assertSeen("Real tests and looks · Test copy: =running", got)
        self.assertSeen("Making a test copy: =running (ticks)", got)
        # A stopped proof ends when its whole run last wrote: its standing last moved at 13:45, stopped at 13:55, and its row read 27 s for 11 minutes.
        self.fresh()
        began = epoch("2026-11-23 20:00:00")
        whole = self.run_of("2026-11-23-20-00-30", LIVE, lanes=LANES, pid=999999)
        folder = self.proof_of("2026-11-23-20-00-00", self.proof_steps(
            began, whole={"state": "running", "folder": whole}, band={"state": "running"},
            real={"state": "waiting"}), pid=999999)
        os.utime(os.path.join(folder, "standing.json"), (began + 27, began + 27))
        os.utime(os.path.join(whole, "run.log"), (began + 660, began + 660))
        got = self.tool.drawn("05")
        self.assertSeen("[x] Measurement · no verdict: its process is gone | This Mac | 20:00 | 11 min | unknown", got)
        # Above its clock, a line says it too.
        self.assertSeen("[?] Measurement: no verdict: its process is gone", got)
        # A proof whose pid another process took is gone: a shell started later took a cut measurement's pid, and its row read as still running.
        self.fresh()
        began = epoch("2026-11-23 20:00:00")
        folder = self.proof_of("2026-11-23-20-00-00", self.proof_steps(
            began, whole={"state": "green", "seconds": 5}, band={"state": "running"}, real={"state": "waiting"}))
        os.utime(os.path.join(folder, "standing.json"), (began + 120, began + 120))
        self.process(os.getpid(), 1, "-zsh")
        got = self.tool.drawn("05")
        self.assertSeen("[x] Measurement · no verdict: its process is gone | This Mac | 20:00 | 2 min | unknown", got)
        self.assertIn(os.path.join(folder, "standing.json"), self.tool.gone())
        # A running proof whose process ps dates in UTC runs: started 17:29:11 on my clock, ps dates it 22:29:11 in UTC, which read on my clock is after it began.
        self.fresh()
        zone = os.environ.get("TZ")
        os.environ["TZ"] = "America/New_York"
        time.tzset()
        self.addCleanup(lambda: (os.environ.pop("TZ") if zone is None else os.environ.update(TZ=zone), time.tzset()))
        folder = os.path.join(self.tool.PROOFS, "2026-12-04-17-29-12")
        os.makedirs(folder)
        with open(os.path.join(folder, "standing.json"), "w") as f:
            f.write(RECORD_51)
        said = json.loads(RECORD_51)
        record = page.registry.entries()["05"]
        page.registry.write({**record, "pid": 8193})
        self.process(8193, 7835, "claude")
        self.process(78150, 8193, "/bin/bash -c pnpm -s proof --measure")
        self.process(78153, 78150, "node /x/bin/pnpm -s proof --measure")
        self.procs[said["pid"]] = (78153, "Fri Dec 4 22:29:11 2026", "??", "node code/checks/proof.ts --measure")
        # Its whole test run, which runs again inside the limit: the limit's
        # start, with no end yet, read as a run gone, "Still red · Run in .".
        whole = "node /x/code/checks/whole-test-run.ts --running-parts-end"
        self.procs[80088] = (said["pid"], "Fri Dec 4 22:29:42 2026", "??", whole)
        self.procs[80134] = (80088, "Fri Dec 4 22:29:42 2026", "??", f"node /x/code/checks/test-limit.ts whole {whole}")
        self.procs[80205] = (80134, "Fri Dec 4 22:29:44 2026", "??", whole)
        self.limit(f"2026-12-04 17:28:56 · starts · session 05, in code/a · {READING}",
                   "2026-12-04 17:28:58 · ends · session 05, in code/a · exit 0 · claude 8193 · /repo/ · "
                   "node --test code/a.test.ts",
                   f"2026-12-04 17:29:44 · starts · session 05, in . · {READING}")
        real = self.tool.alive
        p = patch.object(self.tool, "alive", lambda pid: str(pid).isdigit() and int(pid) in self.procs or real(pid))
        p.start()
        self.addCleanup(p.stop)
        self.assertFalse(self.tool.proof_gone(said))
        got = self.tool.drawn("05")
        self.assertSeen("[run] Measurement | This Mac | 17:29 | (ticks) | unknown", got)
        self.assertSeen("Every code piece: =running (ticks)", got)
        self.assertEqual("running", self.tool.tab("05")[0])
        self.assertNotIn(os.path.join(folder, "standing.json"), self.tool.gone())
        self.assertEqual([], [l for l in seen(got) if "Still red" in l or "gone" in l])
        # Another session's proof draws its bars while it runs: one sat in a tab's table with no bars under it.
        self.fresh()
        self.proof_of("2026-11-23-20-00-00", self.proof_steps(
            epoch("2026-11-23 20:00:00"), whole={"state": "green", "seconds": 60}, band={"state": "running"},
            real={"state": "waiting"}), nn="10")
        self.run_of("2026-11-23-19-00-00", LAST, lanes=LANES, exit="1")
        got = self.tool.drawn("05")
        self.assertSeen("[run] Measurement, session 10's | This Mac | 20:00 | (ticks) | unknown", got)
        self.assertSeen("Measurement, session 10's · This Mac", got)
        for row in ("Safety checks: =passed =passed", "Take-away check: =passed 1 s", "Test app starting: =running",
                    "Consoles and screens · Test copy: =waiting"):
            self.assertSeen(row, got)
        # Its own whole run, open above it, keeps its clock too.
        self.assertEqual(got.count('<div class="tp-time"'), 2)

    # ---- placed: a session's tab ----

    def pages(self) -> dict:
        return page.tool("workstation").model()["pages"]

    # Guards: earlier sessions' proofs showing on a session's tab as its own; 14 runs reading "no session's", their
    # sessions ended; a test file, its session gone, reading "no session's"; a push through push-checked.ts named
    # "you, in Terminal" on every tab.
    def test_every_run_keeps_who_started_it_and_never_shows_as_anothers(self):
        # A number used again claims no run of the process before it.
        before = self.run_of("2026-11-23-19-00-00", LAST, lanes=LANES, exit="1", session="05 39999\n")
        self.limit(f"2026-11-24 16:00:00 · starts · session 05, in . · {READING}",
                   "2026-11-24 16:00:04 · ends · session 05, in . · exit 0 · claude 39999 · /repo/ · "
                   "node --test code/a.test.ts")
        self.assertIsNone(self.tool.tab("05"))
        self.assertNotIn("tests:05", self.pages())
        # Nor a run from before its seat was claimed, under the same process.
        shutil.rmtree(before)
        os.remove(self.tool.LIMIT_LOG)
        self.limit(f"2026-11-01 08:40:00 · starts · session 05, in . · {READING}",
                   "2026-11-01 08:41:00 · ends · session 05, in . · exit 0 · claude 40005 · /repo/ · "
                   "node --test code/a.test.ts",
                   f"2026-11-01 08:50:00 · starts · session 05, in . · {READING}")
        self.tools("1793541540 · red · .claude/tools/drive-test.py · 2s · claude 40005 · pid 1")
        self.assertIsNone(self.tool.tab("05"))
        self.assertNotIn("tests:05", self.pages())
        # Earlier sessions' proofs showed on a session's tab, counted as its own.
        self.process(50001, PID["05"], "node --test code/checks/job-lines.test.ts")
        got = self.tool.drawn("05")
        self.assertNotIn("drive-test.py", got)
        self.assertNotIn("a.test.ts", got)
        # Every run keeps who started it. A session pushed and ended, and its seat was claimed again: its runs read
        # "no session's" on every tab, its owner guessed from the sessions running then.
        self.fresh()
        self.tool.holders()
        self.red("15:36:42", "code/web-console/frontend", "looks/read-looks.ts", nn="10")
        self.limit(f"2026-11-24 15:40:00 · starts · a run under no session, pid 7, in code/a · {READING}",
                   "2026-11-24 15:40:09 · ends · a run under no session, pid 7, in code/a · exit 0 · claude  · "
                   f"{self.tool.ROOT}/ · node --test x.test.ts")
        before = self.tool.drawn("10")
        self.assertSeen("[x] Still red since 15:36 · Program tests, frontend", before)
        # A session ends; a new session claims its seat.
        record = page.registry.entries()["10"]
        page.registry.write({**record, "session_id": "new-10", "pid": 40110, "claimed": "2026-11-24T18:00:00"})
        seat = self.tool.drawn("10")
        self.assertSeen("[x] Still red since 15:36 · Program tests, frontend · earlier session 10's", seat)
        self.assertSeen("[x] Program tests, frontend, earlier session 10's · exit 1 | This Mac | 15:36 | 0 s | unknown",
                        seat)
        self.assertIsNone(self.tool.tab("10"))
        # Another seat's tab names it ended; a run no session started is mine, in Terminal.
        other = self.tool.drawn("05")
        self.assertSeen("[x] Still red since 15:36 · Program tests, frontend · session 10's, ended", other)
        self.assertSeen("Earlier today · 1 small run · 1 still red", other)
        # Another's reds fold into one line, naming whose they are.
        self.assertSeen("[x] 1 red still standing · session 10's, ended", other)
        for got in (seat, other):
            self.assertNotIn("no session's", got)
        rows = [t for t in self.tool.every() if t["name"].endswith("x.test.ts")]
        self.assertEqual(self.tool.tag(rows[0], "05"), "you, in Terminal")
        # A run that outlived its session reads as that session's, stopped: its starter killed, its file spun on
        # under process 1 for 30 minutes, and read "no session's".
        self.fresh()
        watched = os.path.join(os.path.dirname(self.tool.LIMIT_LOG), "watched")
        os.makedirs(watched)
        with open(os.path.join(watched, "999998.json"), "w") as f:
            json.dump({"session": "session 22", "claude": 999997, "processes": [
                {"pid": 50001, "start": self.tool.utc(PS_START)}]}, f)
        self.process(50001, 1, "node --test-timeout=120000 code/web-console/frontend/-join.test.ts")
        got = self.tool.drawn("05")
        rows = [row for row in seen(got) if "-join.test.ts" in row]
        self.assertTrue(rows, seen(got))
        self.assertIn("[run] Test file, -join.test.ts, session 22's, stopped | This Mac |", rows[0])
        self.assertNotIn("no session's", got)
        # A pid given to a new process since is no longer its run's.
        self.procs[50001] = (1, "Tue Nov 24 22:00:00 2026", "ttys005", self.procs[50001][3])
        self.assertNotIn("session 22's, stopped", self.tool.drawn("05"))
        # A push names the session that sent it.
        self.fresh()
        sha = "213f0f7f" + "0" * 32
        at = epoch("2026-11-24 17:53:32")
        with open(self.tool.PUSHES, "w") as f:
            f.write(f"{'0' * 40} {sha} Me <me@x> {at} -0500\tupdate by push\n")
        self.github_checks(sha, True, False)
        self.process(PID["05"], 1, "claude")
        self.process(50400, PID["05"], "/bin/bash -c source /x/s.sh && eval 'node code/checks/push-checked.ts' < /dev/null")
        self.procs[50401] = (50400, time.strftime("%a %b %d %H:%M:%S %Y", time.gmtime(at - 14)), "??",
                             "node code/checks/push-checked.ts")
        # Home's look, two seconds before its push lands.
        with patch.object(self.tool.time, "time", lambda: at - 2):
            self.tool.leaving()
        self.procs.clear()
        self.assertTrue([r for r in seen(self.tool.drawn("10"))
                         if r.startswith("[run] Push checks, 213f0f7, session 05's | GitHub | ")])
        self.assertTrue([r for r in seen(self.tool.drawn("05")) if r.startswith("[run] Push checks, 213f0f7 | GitHub | ")])
        # A push no look saw leave names no one.
        later = "c" * 40
        with open(self.tool.PUSHES, "a") as f:
            f.write(f"{sha} {later} Me <me@x> {at + 600} -0500\tupdate by push\n")
        self.github_checks(later, False)
        rows = seen(self.tool.drawn("10"))
        self.assertTrue([r for r in rows if r.startswith("[run] Push checks, ccccccc, sender unknown | GitHub | ")], rows)
        self.assertNotIn("you, in Terminal", "\n".join(rows))

    # Guards: a push's Usually reading 16 s in its first seconds, then 10 min. My ruling: a usual time is the middle
    # of its kind's last five greens, never its last green alone; a run past twice its usual time reads late.
    def test_a_usual_time_is_the_middle_of_the_last_five_greens_never_jumps_and_marks_a_late_run(self):
        # Before GitHub named its checks, a push took the usual time of a push that changed no code.
        def check(name: str, conclusion, started: str, ended: str = "") -> dict:
            return {"name": name, "status": "COMPLETED" if conclusion else "IN_PROGRESS", "conclusion": conclusion,
                    "startedAt": f"2026-11-24T{started}Z", "completedAt": f"2026-11-24T{ended}Z" if ended else None}

        def commit(oid: str, checks: list, status: str = "COMPLETED") -> dict:
            return {"oid": oid, "checkSuites": {"nodes": [{"status": status, "app": {"slug": "github-actions"},
                                                           "checkRuns": {"nodes": checks}}]}}

        first = [("lanes", "21:00:00", "21:00:16"), ("secrets", "21:00:00", "21:00:12")]
        no_code = commit("b" * 40, [*(check(n, "SUCCESS", s, e) for n, s, e in first),
                                    check("web-console", "SKIPPED", "21:00:17", "21:00:17")])
        code = commit("c" * 40, [*(check(n, "SUCCESS", s, e) for n, s, e in first),
                                 check("web-console", "SUCCESS", "21:00:17", "21:10:00")])
        sha = "a" * 40
        with open(self.tool.PUSHES, "w") as f:
            f.write(f"{'0' * 40} {sha} Me <me@x> 1795815000 -0500\tupdate by push\n")
        for name, value in (("PUSH_USUAL", {}), ("first_wave", lambda: {"lanes", "secrets"})):
            p = patch.object(self.tool, name, value)
            p.start()
            self.addCleanup(p.stop)

        def usually(checks: list, status: str = "IN_PROGRESS") -> str:
            self.github[sha] = [commit(sha, checks, status), no_code, code]
            # No /8-ship line names it, and no look saw it leave: its sender is unknown.
            row = next(r for r in seen(self.tool.drawn("05")) if "Push checks, aaaaaaa, sender unknown | GitHub" in r)
            return row.rsplit("|", 1)[1].strip()

        # Its first second, then its first checks, the ones every push runs: no usual time yet.
        self.assertEqual(usually([]), "unknown")
        self.assertEqual(usually([check(n, None, "22:00:00") for n, _, _ in first]), "unknown")
        # GitHub names which checks it runs: its usual time, from the last push that ran them all.
        going = [*(check(n, "SUCCESS", "22:00:00", "22:00:15") for n, _, _ in first)]
        self.assertEqual(usually([*going, check("web-console", None, "22:00:17")]), "10 min")
        # The same to its end.
        self.assertEqual(usually([*going, check("web-console", "SUCCESS", "22:00:17", "22:09:00")], "COMPLETED"),
                         "10 min")
        # Six greens of one test file, a stuck one among them, then a red.
        self.fresh()
        for i, seconds in enumerate((90, 40, 42, 200, 41, 44)):
            start = f"2026-11-24 15:{i:02d}:00"
            end = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(epoch(start) + seconds))
            self.limit(f"{start} · starts · session 05, in code/a · {READING}",
                       f"{end} · ends · session 05, in code/a · exit 0 · claude {PID['05']} · "
                       f"{self.tool.ROOT}/ · node --test x.test.ts")
        self.red("16:00:00", "code/a", "x.test.ts")
        # Its last five: 40, 42, 200, 41 and 44 seconds. Their middle is 42.
        self.assertEqual(self.tool.usual_now(["code/a/x.test.ts"])[-1], ("code/a/x.test.ts", "42 s"))
        red = next(t for t in self.tool.every() if t["kind"] == "failed")
        self.assertEqual(red["usual"], 42)
        # An even count takes the two middle times' half.
        self.assertEqual(self.tool.middle([40, 44]), 42)
        self.assertIsNone(self.tool.middle([]))
        # A proof whose last green took 5 minutes reads late 10 minutes in.
        self.fresh()
        self.proof_of("2026-11-23-20-00-00", [{"name": "the take-away check", "state": "green",
                                               "began": epoch("2026-11-23 20:00:00"), "seconds": 300}],
                      end="green", ended=epoch("2026-11-23 20:05:00"))
        self.proof_of("2026-11-23-21-00-00", [{"name": "the take-away check", "state": "running",
                                               "began": epoch("2026-11-23 21:00:00")}])
        self.process(PID["05"], 1, "claude")
        self.assertEqual(self.tool.late_runs(epoch("2026-11-23 21:09:59")), [])
        self.assertEqual(self.tool.late_runs(epoch("2026-11-23 21:10:00")),
                         [("05", "Proof", epoch("2026-11-23 21:00:00"), 300)])

    def red(self, clock: str, folder: str, words: str, *, nn: str = "05", exit: str = "exit 1") -> None:
        """One limit run of session NN's in `folder`, started and ended at `clock` on a made-up day."""
        self.limit(f"2026-11-24 {clock} · starts · session {nn}, in {folder} · {READING}",
                   f"2026-11-24 {clock} · ends · session {nn}, in {folder} · {exit} · claude {PID[nn]} · "
                   f"{self.tool.ROOT}/ · node --test {words}")

    def github_checks(self, sha: str, *ended: bool) -> None:
        """GitHub's answer for commit `sha`: one check each, ended green or still running."""
        self.github[sha] = [{"oid": sha, "checkSuites": {"nodes": [{
            "status": "COMPLETED" if all(ended) else "IN_PROGRESS", "app": {"slug": "github-actions"},
            "checkRuns": {"nodes": [{
                "name": f"check {i}", "status": "COMPLETED" if done else "IN_PROGRESS",
                "conclusion": "SUCCESS" if done else None, "startedAt": "2026-11-24T21:06:56Z",
                "completedAt": "2026-11-24T21:09:58Z" if done else None} for i, done in enumerate(ended)]}}]}}]

    def watch(self, sha: str) -> None:
        """Stand-in 05's watch on its push of `sha`, running now."""
        self.process(PID["05"], 1, "claude")
        self.process(51000, 1, f"/x/Python /x/.claude/tools/push-watch.py {sha} 05 %1 code")

    # Guards: a session with 35 runs of its own reading "passed" while GitHub checked its push; the push's blue
    # covers a standing red, an unknown result and a test waiting its turn until it ends, and a push GitHub does
    # not answer covers nothing. A session with no test of its own reads its push the same way.
    def test_a_push_github_checks_reads_running_over_the_sessions_own_tests_until_it_ends(self):
        self.red("17:00:00", "code/admin-console/backend", "src/x.test.ts", exit="exit 0")
        self.assertIsNone(self.tool.tab("05"))
        sha = "a" * 40
        self.watch(sha)
        # One check ended, one still running: the blue dot.
        self.github_checks(sha, True, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertEqual(self.pages()["tests:05"]["going"], "running")
        # A push GitHub has started no check on yet runs too.
        self.github_checks(sha)
        self.assertEqual(self.tool.tab("05")[0], "running")
        # Every check ended green, its watch not gone yet: nothing runs, so no tab.
        self.github_checks(sha, True, True)
        self.assertIsNone(self.tool.tab("05"))
        self.assertNotIn("tests:05", self.pages())
        # Before GitHub's first answer, its watch alone says it runs.
        with patch.object(self.tool, "pushes", lambda: {}):
            self.assertEqual(self.tool.tab("05")[0], "running")
            del self.procs[51000]
            self.assertIsNone(self.tool.tab("05"))
        # It covers a red and an unknown result until it ends.
        self.fresh()
        sha = "a" * 40
        self.red("15:36:42", "code/web-console/frontend", "looks/read-looks.ts")
        self.watch(sha)
        self.github_checks(sha, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertFalse(self.pages()["tests:05"]["waits"])
        # GitHub does not answer: the red shows.
        self.github.clear()
        self.assertIn("Still red", self.tool.drawn("05"))
        # Its push ended: the red stands on its page, and shows no tab.
        self.github_checks(sha, True)
        self.assertIn("Still red", self.tool.drawn("05"))
        self.assertNotIn("tests:05", self.pages())
        # A later green clears the red. A run its process ended with no line kept is unknown.
        self.red("15:50:00", "code/web-console/frontend", "looks/read-looks.ts", exit="exit 0")
        self.process(50001, PID["05"], "node --test code/a.test.ts")
        self.tool.drawn("05")
        del self.procs[50001]
        self.assertIsNone(self.tool.tab("05"))
        self.github_checks(sha, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha, True)
        self.assertIsNone(self.tool.tab("05"))
        # GitHub not answering reads last, as today.
        self.github.clear()
        self.assertIsNone(self.tool.tab("05"))
        # It covers a test waiting its turn.
        self.fresh()
        sha = "a" * 40
        self.limit("2026-11-24 21:11:33 · waits on memory · session 05, in code/web-console/backend · "
                   "memory free 38% (needs 40 or more) · swap-outs 0/s (needs 100 or fewer) · load 3.86 (needs 20 or less)")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "/bin/bash -c bash /tmp/a1-runs.sh")
        self.process(50011, 50010, "node ../../checks/test-limit.ts node --env-file-if-exists=.env "
                                   "--test-reporter=tap src/run/test.ts src/base/our-secrets.test.ts")
        self.assertEqual(self.tool.tab("05")[0], "waits")
        self.watch(sha)
        self.github_checks(sha, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha, True)
        self.assertEqual(self.tool.tab("05")[0], "waits")
        # A push alone reads running until its checks end.
        self.fresh()
        sha = "a" * 40
        self.assertIsNone(self.tool.tab("05"))
        self.watch(sha)
        with patch.object(self.tool, "pushes", lambda: {}):
            self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha, True)
        self.assertIsNone(self.tool.tab("05"))

    def panel(self, nn: str = "05") -> list:
        """What session NN's Info panel says it waits on and runs, one row a line."""
        return re.findall(r"<div class=\"warm\"><span>(.*?)</span>(?:<small>(.*?)</small>)?(?:<b>(.*?)</b>)?</div>",
                          page.tool("transcript-page").waits(nn))

    # Guards: sessions' shells showing nowhere; and the Tests tab listing them, where I look for tests alone.
    def test_a_sessions_shells_show_in_its_info_panel_and_its_test_on_its_tests_tab_alone(self):
        sid = page.registry.entries()["05"]["session_id"]
        self.process(PID["05"], 1, "claude")
        self.process(50020, PID["05"], "/bin/bash -c source /x/shell-snapshots/s.sh && eval 'cd "
                                       "code/admin-console/backend && node --env-file-if-exists=.env src/server.ts' "
                                       "< /dev/null && pwd -P >| /tmp/claude-1-cwd")
        self.process(50021, PID["05"], "npm exec @playwright/mcp@0.0.82 --isolated --headless")
        self.process(50022, PID["05"], "caffeinate -i -t 300")
        self.opened[50020] = (f"/private/tmp/claude-501/p/{sid}/tasks/b1.output",
                              f"{self.tool.ROOT}/code/admin-console/backend")
        # The words stand-in 05 gave its server as it started it in the background, and its task.
        server = "cd code/admin-console/backend && node --env-file-if-exists=.env src/server.ts"
        transcript = page.registry.entries()["05"]["transcript"]
        with open(transcript, "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-11-23T20:30:00.000Z", "message": {
                "content": [{"type": "tool_use", "id": "toolu_b1", "name": "Bash", "input": {
                    "command": server, "description": "Start the admin console's backend",
                    "run_in_background": True}}]}}, separators=(",", ":")) + "\n")
            f.write(json.dumps({"type": "user", "timestamp": "2026-11-23T20:30:01.000Z", "message": {
                "content": [{"type": "tool_result", "tool_use_id": "toolu_b1",
                             "content": "Command running in background with ID: b1."}]}}) + "\n")
        started = self.tool.clock(self.tool.utc(self.procs[50020][1]))
        server_row = ("Shell", "Start the admin console&#x27;s backend", started)
        # Its Playwright tool holds no browser: no row. One once read "Hidden browser", 120 minutes, with none open.
        self.assertEqual(self.panel(), [server_row])
        # Its Tests tab says nothing of it, and 1100 draws no such tab for it.
        self.assertIn("No test run on this Mac.", self.tool.drawn("05"))
        self.assertIsNone(self.tool.tab("05"))
        # A browser opens under it: its row shows, timed from the browser's start.
        opened = "Tue Nov 24 21:30:00 2026"
        self.procs[50023] = (50021, opened, "ttys005", "/Users/me/Library/Caches/ms-playwright/chromium_headless_shell"
                                                       "-1208/chrome-headless-shell --headless")
        self.assertCountEqual(self.panel(), [server_row, ("Shell", "Hidden browser, Playwright",
                                                          self.tool.clock(self.tool.utc(opened)))])
        # With no words, its name says what it runs.
        self.assertEqual(self.tool.shell_name(server, f"{self.tool.ROOT}/code/admin-console/backend"),
                         "Server, admin console backend")
        # It starts a test in the background: the test shows on its Tests tab alone, its shell nowhere.
        self.background(50024, "bt", "node --test code/a.test.ts", "Run the theme test")
        self.process(50025, 50024, "node --test code/a.test.ts")
        rows = seen(self.tool.drawn("05"))
        self.assertTrue(any(r.startswith("[run] Test file, a.test.ts, around the limit | This Mac | ") for r in rows), rows)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertNotIn("theme test", str(self.panel()))
        self.assertNotIn("backend", "".join(rows))
        # It waits on sessions: one row names them, with since when, and its Tests tab names none.
        self.background(50026, "bw", "python3 .claude/tools/transcript.py wait 10 11", "Wait for both teams")
        waits = ("Waits on", "sessions 10 and 11", self.tool.clock(self.tool.utc(self.procs[50026][1])))
        self.assertIn(waits, self.panel())
        self.assertNotIn("Waiting for session", self.tool.drawn("05"))
        # All of it ended, the panel holds no row.
        for pid in range(50020, 50027):
            self.procs.pop(pid, None)
        self.assertEqual(self.panel(), [])

    # Guards: another company's AI, whose commands no transcript names until they end, showing nothing it runs.
    def test_an_outside_ais_command_shows_in_its_info_panel(self):
        held = {nn: dict(r) for nn, r in page.registry.entries().items()}
        held["05"]["ai"] = "codex-1"
        began = self.tool.utc("Tue Nov 24 21:00:00 2026")
        live = {held["05"]["session_id"]: {"pid": PID["05"], "status": "busy", "startedAt": began * 1000}}
        self.process(PID["05"], 1, "/opt/homebrew/bin/codex")
        # Its own programs start beside it; what it runs starts once it works.
        self.procs[50040] = (PID["05"], "Tue Nov 24 21:00:05 2026", "ttys005", "/x/cua_node/bin/node_repl")
        self.procs[50041] = (PID["05"], "Tue Nov 24 21:30:00 2026", "ttys005",
                             "/opt/homebrew/bin/python3 .claude/tools/prototype.py check 05 agenda")
        with patch.object(page.registry, "entries", return_value=held), \
                patch.object(page.registry, "claude_records", return_value=live):
            self.assertEqual(self.panel(), [("Shell", "Script, prototype.py",
                                             self.tool.clock(self.tool.utc("Tue Nov 24 21:30:00 2026")))])

    # Guards: a helper left a `cat` waiting on typed input, and nothing of its session showed it: the
    # shell's task sat in the helper's transcript alone.
    def test_a_helpers_background_shell_shows_in_its_sessions_info_panel(self):
        r = page.registry.entries()["05"]
        sid, helpers = r["session_id"], os.path.join(r["transcript"][:-len(".jsonl")], "subagents")
        os.makedirs(helpers)
        self.process(PID["05"], 1, "claude")
        left = "cd ~/.claude/projects; cat > /tmp/x_unused 2>/dev/null; python3 - <<EOF"
        self.process(50030, PID["05"], f"/bin/bash -c source /x/shell-snapshots/s.sh && eval '{left}' "
                                       "&& pwd -P >| /tmp/claude-1-cwd")
        self.opened[50030] = (f"/private/tmp/claude-501/p/{sid}/tasks/bh1.output", self.tool.ROOT)
        with open(os.path.join(helpers, "agent-a1.meta.json"), "w") as f:
            json.dump({"agentType": "Explore", "description": "Prototype usage history"}, f)
        with open(os.path.join(helpers, "agent-a1.jsonl"), "w") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-09T23:09:17.000Z", "message": {
                "content": [{"type": "tool_use", "id": "toolu_h1", "name": "Bash", "input": {"command": left}}]}},
                separators=(",", ":")) + "\n")
            f.write(json.dumps({"type": "user", "timestamp": "2026-12-09T23:10:17.000Z", "message": {
                "content": [{"type": "tool_result", "tool_use_id": "toolu_h1", "content":
                             "Command did not complete within its 60s timeout and was moved to the background "
                             "(ID: bh1)."}]}}) + "\n")
        self.assertEqual([row[:2] for row in self.panel()],
                         [("Shell", "Command, cat · Explore helper, Prototype usage history")])
        # Its helper stops it: no row.
        del self.procs[50030]
        self.assertEqual(self.panel(), [])

    # Guards: a run asked at 14:10 and started at 14:20 rung slow at 14:22, another run of its session having started.
    def test_a_run_rings_five_minutes_past_its_own_start_and_never_from_the_line(self):
        now = lambda clock: epoch(f"2026-11-24 {clock}")
        utc = lambda clock: time.strftime("%a %b %d %H:%M:%S %Y", time.gmtime(now(clock)))
        queue = os.path.join(self.dir, "queue")
        os.makedirs(queue)
        self.process(PID["05"], 1, "claude")
        # Three ways a run waits: a backend's own runner, a run kept outside the limit, a check. Then one through the limit.
        asked = {50010: "node src/run/test.ts src/a.test.ts", 50020: "node ../../checks/test-limit.ts kept node --test src/b.test.ts",
                 50030: "node ../../checks/test-limit.ts check typecheck tsc --noEmit",
                 50040: "node ../../checks/test-limit.ts node --test src/d.test.ts"}
        for pid, command in asked.items():
            self.process(pid, PID["05"], command, utc("14:10:00"))
            open(os.path.join(queue, f"1-1797635841933-{pid}"), "w").close()
        # A sibling of the same session starts: the session's newest line is no word on the four.
        self.process(50001, PID["05"], "node src/run/test.ts src/first.test.ts", utc("14:12:00"))
        self.process(50002, 50001, "node --test src/first.test.ts", utc("14:21:00"))
        self.limit(f"2026-11-24 14:21:00 · takes its turn · session 05, in code/a · {READING}")
        self.assertEqual(self.tool.slow_runs(now("14:22:00"), 300), [])
        self.assertEqual(len([r for r in self.tool.every() if r["kind"] == "waiting"]), 4)
        # One gets its turn at 14:20, its place gone, and works from there.
        for pid in asked:
            os.remove(os.path.join(queue, f"1-1797635841933-{pid}"))
            self.process(pid + 1, pid, "node --test src/x.test.ts", utc("14:20:00"))
        del self.procs[50001], self.procs[50002]
        self.assertEqual(self.tool.slow_runs(now("14:24:59"), 300), [])
        rung = self.tool.slow_runs(now("14:25:00"), 300)
        self.assertEqual([(nn, since) for nn, _, since, _ in rung], [("05", now("14:20:00"))] * 4)

    # Guards: a stale red lighting an idle session's dot, as mine to act on; an older red leaving the dot unmarked,
    # an unknown result read as a pass; a tab showing seven reds of ended sessions, six of them passed whole since,
    # under other lists of files, and "8 red" of its small runs each passed since.
    def test_a_red_stands_until_a_later_green_of_each_file_covers_it(self):
        # A run that ended shows no tab, red or with no result kept: a tab once stayed on every session.
        self.red("15:36:42", "code/web-console/frontend", "looks/read-looks.ts")
        self.red("17:00:00", "code/admin-console/backend", "src/x.test.ts", exit="exit 0")
        self.assertIn("Still red", self.tool.drawn("05"))
        self.assertNotIn("tests:05", self.pages())
        # A test file started with plain node --test ends with no line kept.
        self.process(PID["10"], 1, "claude")
        self.process(50001, PID["10"], "node --test code/a.test.ts")
        self.tool.drawn("10")
        del self.procs[50001]
        self.assertIsNone(self.tool.tab("10"))
        # A red a later green covered stands no longer: a screen tests' red once still lit a dot, though GitHub and a
        # proof had passed them since.
        self.fresh()
        self.red("15:36:42", "code/web-console/frontend", "looks/read-looks.ts")
        self.assertIn("Still red", self.tool.drawn("05"))
        self.assertNotIn("tests:05", self.pages())
        still = "[x] Still red since 15:36 · Program tests, frontend"
        self.assertSeen(still, self.tool.drawn("05"))
        # A red no later green covers stays, whatever else passes: another program's green is none of its.
        self.red("15:40:00", "code/admin-console/frontend", "looks/read-looks.ts", nn="10", exit="exit 0")
        self.assertIn("Still red", self.tool.drawn("05"))
        self.assertSeen(still, self.tool.drawn("05"))
        # GitHub's check of its layer, passed after it on a later push, clears it.
        with open(self.tool.PUSHES, "w") as f:
            f.write(f"{'0' * 40} {'a' * 40} Me <me@x> 1795815000 -0500\tupdate by push\n")
        self.github["a" * 40] = [{"oid": "a" * 40, "checkSuites": {"nodes": [{
            "status": "COMPLETED", "app": {"slug": "github-actions"}, "checkRuns": {"nodes": [{
                "name": "web-console", "status": "COMPLETED", "conclusion": "SUCCESS",
                "startedAt": "2026-11-24T21:06:56Z", "completedAt": "2026-11-24T21:09:58Z"}]}}]}}]
        self.assertIsNone(self.tool.tab("05"))
        self.assertNotIn("Still red", self.tool.drawn("05"))
        # With no word from GitHub, another session's later green of the same program clears it too.
        self.github.clear()
        self.tool.ENDED_PUSHES.clear()
        self.assertIn("Still red", self.tool.drawn("05"))
        self.red("15:50:00", "code/web-console/frontend", "looks/read-looks.ts", nn="10", exit="exit 0")
        self.assertIsNone(self.tool.tab("05"))
        self.assertNotIn("Still red", self.tool.drawn("05"))
        # A red goes once each file it ran passed later: a red once read "5 test files" when its wildcards ran 120.
        self.fresh()
        root = os.path.join(self.dir, "project")
        for f in ("a.test.ts", "b.test.ts", "search.test.ts"):
            os.makedirs(os.path.join(root, "code/x/src"), exist_ok=True)
            open(os.path.join(root, "code/x/src", f), "w").close()
        with patch.object(self.tool, "ROOT", root):
            self.red("15:00:00", "code/x", "src/*.test.ts src/a.test.ts")
            self.assertIn("Still red", self.tool.drawn("05"))
            # One file alone, or one narrowed to a test of it, clears nothing.
            self.red("15:10:00", "code/x", "src/a.test.ts", exit="exit 0")
            self.red("15:11:00", "code/x", "--test-name-pattern=one src/b.test.ts src/search.test.ts", exit="exit 0")
            self.assertIn("Still red", self.tool.drawn("05"))
            # Wildcards leaving one file out leave the red standing.
            self.red("15:20:00", "code/x", "src/!(search).test.ts", exit="exit 0")
            self.assertIn("Still red", self.tool.drawn("05"))
            self.red("15:30:00", "code/x", "src/search.test.ts", nn="10", exit="exit 0")
            self.assertIsNone(self.tool.tab("05"))
            self.assertNotIn("Still red", self.tool.drawn("05"))
            # A pass before the red says nothing of it.
            self.red("15:40:00", "code/x", "src/a.test.ts src/b.test.ts")
            self.assertIn("Still red", self.tool.drawn("05"))
        # Earlier today counts only what still fails.
        self.fresh()
        self.red("15:00:00", "code/a", "x.test.ts")
        self.red("15:10:00", "code/a", "x.test.ts", exit="exit 0")
        self.assertSeen("Earlier today · 2 small runs", self.tool.drawn("05"))
        self.red("15:20:00", "code/a", "y.test.ts")
        self.assertSeen("Earlier today · 3 small runs · 1 still red", self.tool.drawn("05"))

    def background(self, pid: int, task: str, command: str, words: str, *, at: str = "2026-11-24T21:00:00") -> None:
        """One of stand-in 05's shells, run in the background as Claude Code runs one."""
        # Its process, its task's output, its call and its task's id in its transcript.
        sid = page.registry.entries()["05"]["session_id"]
        self.process(pid, PID["05"], f"/bin/bash -c source /x/s.sh && eval '{command}' < /dev/null")
        self.opened[pid] = (f"/private/tmp/claude-501/p/{sid}/tasks/{task}.output", self.tool.ROOT)
        with open(page.registry.entries()["05"]["transcript"], "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": f"{at}.000Z", "message": {"content": [
                {"type": "tool_use", "id": f"toolu_{task}", "name": "Bash", "input": {
                    "command": command, "description": words, "run_in_background": True}}]}}) + "\n")
            f.write(json.dumps({"type": "user", "timestamp": f"{at}.500Z", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"toolu_{task}",
                 "content": f"Command running in background with ID: {task}."}]}}) + "\n")

    # Guards: a test file running 30 minutes, its usual 1 s, never ending; the almanac's static check, a type check
    # and a lint never showing on the tab; a backend test waiting on memory reading running; three runs each wearing
    # one newest line, and one test file drawing its row, then its bar again; one run of 59 files going on near half
    # an hour, and no line saying so; a refused push showing nowhere, and kept parts drawing a sliver; a second
    # deploy try waiting at its door while its tab read no test, under its first try's red, its deploy never
    # naming its failed check; a deploy waiting at its door under a white ring.
    def test_each_run_or_deploy_reads_what_holds_it_cut_waiting_slow_refused_or_failed(self):
        # A test file started at 17:00 spun until its session ended it at 17:32.
        root =f"{self.tool.ROOT}/"
        self.limit(f"2026-11-24 16:00:00 · starts · session 05, in code/a · {READING}",
                   "2026-11-24 16:02:11 · cuts · session 05, in code/a · pid 7 · its runner, no file left under it, "
                   "x.test.ts past its 120-second limit and 10-second margin, at 131s",
                   f"2026-11-24 16:02:11 · ends · session 05, in code/a · SIGKILL · claude {PID['05']} · {root} · "
                   "node --test --test-timeout=120000 x.test.ts",
                   "2026-11-24 16:10:05 · cuts · session 05, in code/b · pid 9 · y.test.ts still running as its run ended",
                   f"2026-11-24 16:10:05 · kept · session 05, in code/b · exit 1 · 121s · claude {PID['05']} · pid 9 · "
                   f"{root} · node --test --test-timeout=120000 y.test.ts")
        ended = self.tool.ended_limit(self.tool.limit_lines(), self.tool.seats(), set())
        self.assertEqual([t["name"] for t in ended], ["code/a/x.test.ts", "code/b/y.test.ts"])
        self.tool.owned(ended)
        for t in ended:
            row = seen(self.tool.place_row(t, "05"))[0]
            self.assertIn("[x] Test file, ", row)
            self.assertIn(".test.ts · cut off at its time limit | This Mac |", row)
        # Once ended, still red under the table, it says so too.
        self.assertSeen("[x] Still red since 16:08 · Test file, y.test.ts · cut off at its time limit",
                        self.tool.drawn("05"))
        # Each check shows running, then takes its own row once ended.
        self.fresh()
        root = f"{self.tool.ROOT}/"
        self.limit("2026-11-24 16:11:32 · check starts · session 05, in code/almanac · static · pid 50021")
        self.process(PID["05"], 1, "claude")
        self.process(50021, PID["05"], "node ../checks/test-limit.ts check static node tools/static-check.ts")
        self.process(50022, 50021, "node tools/static-check.ts")
        rows = seen(self.tool.drawn("05"))
        self.assertTrue([r for r in rows if r.startswith("[run] Static check, code/almanac | This Mac |")],
                        "\n".join(rows))
        self.procs.clear()
        self.limit(f"2026-11-24 16:11:52 · check · session 05, in code/almanac · static · exit 0 · 20s · "
                   f"claude {PID['05']} · pid 50021 · {root} · run node tools/static-check.ts",
                   "2026-11-24 16:12:30 · check starts · session 05, in code/tokens · typecheck · pid 50031",
                   f"2026-11-24 16:12:39 · check · session 05, in code/tokens · typecheck · exit 0 · 9s · "
                   f"claude {PID['05']} · pid 50031 · {root} · run tsc --noEmit",
                   "2026-11-24 16:13:00 · check starts · session 05, in code/tokens · lint · pid 50041",
                   f"2026-11-24 16:13:04 · check · session 05, in code/tokens · lint · exit 1 · 4s · "
                   f"claude {PID['05']} · pid 50041 · {root} · run sh -c biome check .")
        rows = seen(self.tool.drawn("05"))
        said = "\n".join(rows)
        # Each check ended takes its own row, a green one too: none folds into the count of small runs.
        for name in ("[ok] Static check, code/almanac | This Mac |", "[ok] Type check, code/tokens | This Mac |",
                     "[x] Lint, code/tokens · exit 1 | This Mac |"):
            self.assertTrue([r for r in rows if r.startswith(name)], f"{name}\n{said}")
        self.assertNotIn("small run", said)
        self.assertNotIn("result not kept", said)
        # A backend test waiting on memory reads waiting: under the limit it waited on memory from 20:07 to 20:10,
        # and its row read running.
        self.fresh()
        self.limit("2026-11-24 21:11:33 · waits on memory · session 05, in code/web-console/backend · "
                   "memory free 38% (needs 40 or more) · swap-outs 0/s (needs 100 or fewer) · load 3.86 (needs 20 or less)")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "/bin/bash -c bash /tmp/a1-runs.sh")
        self.process(50011, 50010, "node ../../checks/test-limit.ts node --env-file-if-exists=.env "
                                   "--test-reporter=tap src/run/test.ts src/base/our-secrets.test.ts")
        rows = [row for row in seen(self.tool.drawn("05")) if "our-secrets.test.ts" in row]
        self.assertTrue(rows, seen(self.tool.drawn("05")))
        self.assertIn("[wait]", rows[0])
        # Its reading short of its need, in plain words.
        self.assertIn("waits for free memory · 38% free, needs 40% | This Mac |", rows[0])
        # Waiting runs fold into one line, each wearing its own words: never "waits waits for its session's
        # other run to end".
        self.fresh()
        line ="waits · session 05, in code/a waits for its session's other run to end."
        self.assertEqual(self.tool.waited(line, "session 05"), "waits for its session's other run to end")
        self.assertEqual(self.tool.waited("takes hidden-browser slot 2 · session 05, in code/a", "session 05"),
                         "holds hidden-browser slot 2, not started yet")
        self.limit(f"2026-11-24 21:11:33 · {line}")
        self.process(PID["05"], 1, "claude")
        for i, name in enumerate(("x", "y")):
            self.process(50010 + i, PID["05"], f"node ../../checks/test-limit.ts node --test src/{name}.test.ts")
        rows = seen(self.tool.drawn("05"))
        self.assertIn("[wait] 2 runs wait · for its session's other run to end", rows)
        # Pressed, each run shows alone: neither wears the other's words.
        for name in ("x", "y"):
            self.assertTrue([r for r in rows if r.startswith(f"[wait] Test file, {name}.test.ts | This Mac | ")], rows)
        # A fix.py check gives its session the tab, for its tests and its page timing alike, waiting or in their turn.
        self.fresh()
        queue = os.path.join(self.dir, "queue")
        os.makedirs(queue)
        self.process(PID["05"], 1, "claude")
        self.process(50100, PID["05"], "python3 .claude/tools/fix.py check 05")
        self.process(50101, 50100, "python3 .claude/tools/page-speed.py check 05 /repo")
        self.process(50102, 50101, "node /repo/code/checks/heavy-turn.ts a hidden browser")
        self.limit("2026-11-24 21:11:33 · waits for the 2 runs ahead of it · a hidden browser of session 05")
        place = os.path.join(queue, "1797635841933-50102")
        open(place, "w").close()
        self.assertEqual((self.tool.tab("05") or [None])[0], "waits")
        rows = seen(self.tool.drawn("05"))
        self.assertIn("[wait] 1 run waits · for the 2 runs ahead of it", rows)
        self.assertTrue([r for r in rows if r.startswith("[wait] Page timing · waits for the 2 runs ahead of it | This Mac | ")], rows)
        os.remove(place)
        self.limit(f"2026-11-24 21:11:40 · takes its turn · a hidden browser of session 05 · {READING}")
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertTrue([r for r in seen(self.tool.drawn("05")) if r.startswith("[run] Page timing | This Mac | ")])
        # It keeps the tab between its two turns, and never rings as a slow test.
        del self.procs[50102]
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertEqual(self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300), [])
        # Any other tool's check shows while it holds a place or a turn, beside the page timing.
        self.process(50110, PID["05"], "python3 .claude/tools/prototype.py check 05 agenda g1")
        self.assertFalse([r for r in seen(self.tool.drawn("05")) if "Prototype check" in r])
        self.process(50111, 50110, "node /repo/code/checks/heavy-turn.ts a hidden browser")
        rows = seen(self.tool.drawn("05"))
        for name in ("Page timing", "Prototype check"):
            self.assertEqual(len([r for r in rows if r.startswith(f"[run] {name} | This Mac | ")]), 1, rows)
        # A browser turn that is no test, check or page timing gives no tab.
        for pid in (50100, 50101, 50110, 50111):
            del self.procs[pid]
        self.process(50120, PID["05"], "python3 .claude/tools/prototype-freeze.py agenda")
        self.process(50121, 50120, "node /repo/code/checks/heavy-turn.ts a hidden browser")
        self.assertIsNone(self.tool.tab("05"))
        # A tool's test file in the line waits: the program holding its place is no run of it.
        self.process(50130, PID["05"], "python3 .claude/tools/tool-tests.py run .claude/tools/tests-page-test.py")
        self.process(50131, 50130, "node /repo/code/checks/heavy-turn.ts tests-page-test.py")
        self.limit("2026-11-24 21:12:33 · waits for the run ahead of it · tests-page-test.py of session 05")
        open(os.path.join(queue, "1797635841999-50131"), "w").close()
        self.assertEqual(self.tool.tab("05")[0], "waits")
        rows = seen(self.tool.drawn("05"))
        self.assertTrue([r for r in rows if r.startswith(
            "[wait] Tool test file, tests-page-test.py · waits for the run ahead of it | This Mac | ")], rows)
        # A test file shows once, with its late sign in its row.
        self.fresh()
        self.limit(f"2026-11-24 21:11:33 · starts · session 05, in code/a · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../checks/test-limit.ts node --test src/x.test.ts")
        self.process(50011, 50010, "node --test src/x.test.ts")
        got = self.tool.drawn("05")
        rows = [r for r in seen(got) if "x.test.ts" in r]
        self.assertEqual(len(rows), 1, seen(got))
        self.assertTrue(rows[0].startswith("[run] Test file, x.test.ts | This Mac | "), rows)
        self.assertNotIn("Running now", got)
        self.assertIn("data-late=", got)
        # A test run past its limit reads slow, and one waiting never.
        self.fresh()
        self.limit(f"2026-11-24 21:11:33 · starts · session 05, in code/a · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../checks/test-limit.ts node --test src/x.test.ts")
        self.process(50011, 50010, "node --test src/x.test.ts")
        [(nn, what, since, _)] = self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300)
        self.assertEqual((nn, what), ("05", "Test file, x.test.ts"))
        self.assertEqual(self.tool.slow_runs(since + 299, 300), [])
        self.assertEqual(self.tool.slow_runs(since + 300, 300), [(nn, what, since, 300)])
        del self.procs[50011]
        self.assertEqual(self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300), [], "it waits for room")
        # A program's tests run through the limit with no test file still ring at the limit, as the tests at the root.
        self.fresh()
        self.limit(f"2026-11-24 21:11:33 · starts · session 05, in . · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../checks/test-limit.ts node --test")
        self.process(50011, 50010, "node --test")
        [(_, what, since, _)] = self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300)
        self.assertEqual(what, "Tests at the root")
        self.assertEqual(self.tool.slow_runs(since + 300, 300), [("05", what, since, 300)])
        # A walk is no test: it reads as a walk, rings only past its own usual time, and past 30 minutes with none kept.
        self.fresh()
        self.limit(f"2026-11-24 20:00:00 · starts · session 05, in . · {READING}",
                   f"2026-11-24 20:15:00 · ends · session 05, in . · exit 0 · claude 8193 · {self.tool.ROOT}/ · "
                   "node .claude/state/sessions/05/walk-ab/walk.mjs ce computer",
                   f"2026-11-24 21:11:33 · starts · session 05, in . · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../checks/test-limit.ts browser node .claude/state/sessions/05/walk-ab/walk.mjs ce")
        self.process(50011, 50010, "node .claude/state/sessions/05/walk-ab/walk.mjs ce")
        [(nn, what, since, own)] = self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300)
        self.assertEqual((nn, what, own), ("05", "Walk · session 05", 15 * 60))
        self.assertEqual(self.tool.slow_runs(since + 15 * 60, 300), [], "its usual time is 15 minutes")
        self.assertEqual(len(self.tool.slow_runs(since + 15 * 60 + 1, 300)), 1)
        self.fresh()
        self.limit(f"2026-11-24 21:11:33 · starts · session 05, in . · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../checks/test-limit.ts browser node .claude/state/sessions/05/walk-ab/walk.mjs ce")
        self.process(50011, 50010, "node .claude/state/sessions/05/walk-ab/walk.mjs ce")
        [(_, what, since, _)] = self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300)
        self.assertEqual(what, "Walk · session 05")
        self.assertEqual(self.tool.slow_runs(since + 29 * 60, 300), [], "no usual time kept: it waits 30 minutes")
        # A refused push says why, and each kept part shows: a push at 20:11 was refused, lint red on help.ts, and
        # its proof at 20:20 kept 3 of 6 parts green from 18:52.
        self.fresh()
        with open(self.tool.place("SHIPS"), "w") as f:
            f.write("2026-11-23 20:11:00 · starts · session 05 · pid 1\n"
                    "2026-11-23 20:11:40 · refused · 40s · session 05 · pid 1 · lint red on help.ts\n")
        began = epoch("2026-11-23 20:20:00")
        self.proof_of("2026-11-23-20-20-00", [
            {"name": "the take-away check", "state": "green", "began": began, "seconds": 1},
            {"name": "the real tests and looks", "state": "green", "began": began + 1, "seconds": 0, "kept": True,
             "said": "1 of 1 parts kept green", "keptParts": [
                 {"name": "code/admin-console/frontend looks", "from": epoch("2026-11-23 18:52:00")}]}],
            end="green", ended=began + 2)
        got = self.tool.drawn("05")
        self.assertSeen("[x] Push, scan and lint · refused: lint red on help.ts | This Mac | 20:11 | 40 s | unknown", got)
        # No bar: its words alone, beside its name.
        self.assertSeen("Admin console, screens, looks:kept green, from 18:52", got)
        self.assertSeen("Real tests and looks · Test copy · 1 of 1 parts kept green", got)
        # A deploy's second try waiting at its door shows over its first.
        self.fresh()
        folder =os.path.join(self.tool.DEPLOYS, "2026-11-28-1309")
        os.makedirs(folder)
        for name, said in (("session", f"05 {PID['05']}\n"),
                           ("door.log", "The deploy may go: the proof and GitHub's checks are green for b8c9d0e1.\n"),
                           ("run-1.log", "$ node code/checks/deploy.ts first-launch --ref b8c9d0e1\nPASS login answers\n"
                                         "FAIL secrets: gitleaks failed.\nA check failed. Nothing was deployed.\n"
                                         "deploy exit 1\n"),
                           ("door-2.log", "GitHub's checks still run on c9d0e1f2: the deploy waits.\n")):
            with open(os.path.join(folder, name), "w") as f:
                f.write(said)
            # Each file made after the last, as a deploy's tries are.
            time.sleep(0.02)
        self.process(PID["05"], 1, "claude")
        # The background shell a session ran its door in: the deploy's own command.
        self.process(50199, PID["05"], "/bin/bash -c source /x/shell-snapshots/s.sh && eval 'pnpm -s proof "
                                       "--deploy c9d0e1f2 > door-2.log' < /dev/null && pwd -P >| /tmp/claude-1-cwd")
        self.process(50200, 50199, "node code/checks/proof.ts --deploy c9d0e1f2")
        rows = seen(self.tool.drawn("05"))
        said = "\n".join(rows)
        # Its door works the whole wait: it reads running, and takes the table.
        self.assertTrue([r for r in rows if r.startswith(
            "[run] Deploy, try 2 · waits at its door for GitHub's checks | My server | ")], said)
        self.assertNotIn("Nothing runs now.", rows, said)
        # Its bar grows on the clock.
        self.assertIn("Deploy, try 2My server · (ticks) =running", rows, said)
        # The first try's red words leave the top; its row sits under Earlier today.
        self.assertFalse([r for r in rows if r.startswith("[x] Deploy, My server:")], said)
        self.assertTrue([r for r in rows if r.startswith("[x] Deploy, try 1 · secrets failed | My server | ")], said)
        # No usual time is kept for a door's wait: it reads late ten minutes in, and its bar's ▲ shows then.
        began = self.tool.born(os.path.join(folder, "door-2.log"))
        self.assertEqual(self.tool.late_runs(began + 599), [])
        self.assertEqual(self.tool.late_runs(began + 600), [("05", "Deploy, try 2", began, None)])
        self.assertIn(f'data-late="{began + 600}"', self.tool.drawn("05"))
        # A deploy at its door runs here alone, and its session's wait shows in its Info panel alone.
        self.fresh()
        folder =os.path.join(self.tool.DEPLOYS, "2026-12-04-1753")
        os.makedirs(folder)
        with open(os.path.join(folder, "door.log"), "w") as f:
            f.write("GitHub's checks still run on 213f0f7f: the deploy waits.\n")
        self.process(PID["05"], 1, "claude")
        self.background(50199, "bd", "pnpm -s proof --deploy 213f0f7f", "Deploy 213f0f7f through its door")
        self.process(50200, 50199, "node code/checks/proof.ts --deploy 213f0f7f")
        self.background(50201, "bw", "python3 .claude/tools/transcript.py wait --awake", "Wait for session 51 to speak")
        # A command of its turn: Claude Code counts no such shell.
        self.process(50203, PID["05"], "/bin/bash -c source /x/s.sh && eval 'cat x' < /dev/null")
        self.opened[50203] = ("/private/tmp/claude-501/p/x/tasks/bf.output", self.tool.ROOT)
        got = self.tool.drawn("05")
        rows = seen(got)
        said = "\n".join(rows)
        # Its process works all along: running, its words still saying what it waits on.
        self.assertTrue([r for r in rows if r.startswith(
            "[run] Deploy · waits at its door for GitHub's checks | My server | ")], said)
        self.assertEqual(got.count('<table class="tp-where'), 1, said)
        self.assertNotIn("<details", got)
        self.assertNotIn("Wait for session 51", got)
        self.assertNotIn("cat x", got)
        self.assertEqual([row[:2] for row in self.panel()], [("Shell", "Wait for session 51 to speak")])
        # Its dot on home: the deploy runs.
        self.assertEqual(self.tool.tab("05")[0], "running")
        # A deploy lists each check, and names the one that failed: one once read "1 check passed", then "deploy
        # exit 1", its failed secrets check never named.
        self.fresh()
        folder =os.path.join(self.tool.DEPLOYS, "2026-11-28-1309")
        os.makedirs(folder)
        log = os.path.join(folder, "run-1.log")
        with open(os.path.join(folder, "session"), "w") as f:
            f.write(f"05 {PID['05']}\n")
        with open(log, "w") as f:
            f.write("$ node code/checks/deploy.ts first-launch --ref b8c9d0e1\nPASS login answers\n"
                    "PASS no other deploy\n")
        self.process(PID["05"], 1, "claude")
        self.process(50300, PID["05"], f"node code/checks/deploy.ts first-launch --ref b8c9d0e1 --keep {folder}")
        self.assertSeen("[run] Deploy, My server: [ok] login answers [ok] no other deploy "
                        "[run] the next check, or the gates", self.tool.drawn("05"))
        with open(log, "a") as f:
            f.write("FAIL secrets: gitleaks failed.\nA check failed. Nothing was deployed.\ndeploy exit 1\n")
        del self.procs[50300]
        got = self.tool.drawn("05")
        self.assertSeen("[x] Deploy, My server: secrets failed", got)
        self.assertSeen("[ok] login answers [ok] no other deploy [x] secrets · gitleaks failed.", got)


class Kept(unittest.TestCase):
    """What a draw asks again and again, read once until it moves: a package's scripts, a folder's real path."""

    def setUp(self):
        self.tool = page.tool("tests-page")
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    # Guards: a fifth of 1100's draw time reading the same package.json for each red and each green, and each
    # run's row reading its folder's real path again, several times a draw
    def test_a_package_and_a_folders_real_path_are_read_once_until_they_move(self):
        folder = os.path.join(self.dir, "code", "x")
        os.makedirs(folder)
        package = os.path.join(folder, "package.json")
        with open(package, "w") as f:
            json.dump({"scripts": {"test": 'node --test "src/*.test.ts"'}}, f)
        real_open = open
        with patch.object(self.tool, "ROOT", self.dir), \
                patch("builtins.open", side_effect=real_open) as opened:
            for _ in range(5):
                self.assertEqual(self.tool.globs("code/x test"), ["code/x/src/*.test.ts"])
            self.assertEqual(sum(1 for c in opened.call_args_list if c.args[0] == package), 1)
            with real_open(package, "w") as f:
                json.dump({"scripts": {"test": 'node --test "real/*.test.ts"'}}, f)
            os.utime(package, ns=(time.time_ns() + 10**9, time.time_ns() + 10**9))
            self.assertEqual(self.tool.globs("code/x test"), ["code/x/real/*.test.ts"])
        with patch.object(os.path, "realpath", wraps=os.path.realpath) as resolved:
            for _ in range(5):
                self.assertTrue(self.tool.elsewhere(self.dir))
            self.assertLessEqual(resolved.call_count, 2)


class PushSaid(unittest.TestCase):
    # Guards: a push's cost seen nowhere: item 42's minutes, time and reds caught.
    def test_an_ended_push_says_its_github_minutes_its_time_from_the_push_word_and_the_reds_caught_here(self):
        tool = page.tool("tests-page")
        ships = ("2026-12-10 10:00:00 · starts · session 02 · pid 1\n"
                 "2026-12-10 10:05:00 · refused · 300s · session 01 · pid 2 · this Mac read red on bbbbbbbb\n"
                 "2026-12-10 10:10:00 · refused · 600s · session 02 · pid 1 · this Mac read red on aaaaaaaa\n"
                 "2026-12-10 10:20:00 · starts · session 02 · pid 3\n"
                 "2026-12-10 10:30:00 · pushed 1a2b3c4d · 600s · session 02 · pid 3\n")
        began = time.mktime(time.strptime("2026-12-10 10:31:00", "%Y-%m-%d %H:%M:%S"))
        push = {"sha": "1a2b3c4d" + "0" * 32, "checks": [
            {"kind": "passed", "began": began, "seconds": 61},
            {"kind": "passed", "began": began, "seconds": 30},
            {"kind": "skipped", "began": None, "seconds": None}]}
        self.assertEqual(tool.push_said(push, ships),
                         "3 GitHub minutes · 32 minutes from the push word · 1 red caught on this Mac")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
