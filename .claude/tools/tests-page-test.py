#!/usr/bin/env python3
"""Check the Tests tab against the faults it showed on 26 November, on lib/trial.py's made-up sessions folder.

  tests-page-test.py
"""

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
# Each mark, as seen() writes it.
MARK = {"failed": "[x]", "running": "[run]", "passed": "[ok]", "waiting": "[wait]", "unknown": "[?]",
        "skipped": "[skip]", "notready": "[!]"}


def epoch(stamp: str) -> int:
    """A clock time on this Mac, as 2026-11-23 20:00:05, as its epoch."""
    return int(time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S")))


def seen(got: str) -> list:
    """The tab as I read it on my Mac, one line a row: a table row's cells
    joined by " | ", each mark as a word, each bar as =its kind, and a
    time the page's script ticks as (ticks); a clock row as its name, then
    its bars and the signs beside them."""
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
    """A made-up Mac: its whole runs' place, its limit log, its tool test
    log and turn, its process list and its pushes' reflog, inside
    lib/trial.py's made-up sessions folder. Its runs are session 05's
    unless named."""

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
                            ("ENDED_SHELLS", {}),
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

    def process(self, pid: int, parent: int, command: str) -> None:
        self.procs[pid] = (parent, PS_START, "ttys005", command)

    def assertSeen(self, line: str, got: str) -> None:
        """One row of the tab reads `line`, whole."""
        self.assertIn(line, seen(got), "\n".join(seen(got)))


    # ---- the open run on one clock ----

    # Guards: the incident of 26 November: a run's wait for its turn drawn as 12 empty minutes on its chart.
    def test_a_wait_for_its_turn_is_never_drawn_on_the_clock(self):
        # Session 03's run of 26 November: it waited its turn from 13:25 to
        # 13:37, and its chart showed 12 empty minutes before its first bar.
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

    # Guards: g3's section 19, 27 November: the tab drew one of its own clocks, drawn()'s [:1].
    def test_each_own_run_going_draws_its_clock(self):
        # Session 11's measurement ran on my word as its push's proof ran:
        # the measurement's clock was missing.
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

    def proof_steps(self, began: int, *, band: dict, real: dict, whole: dict) -> list:
        """A proof's steps, as proof.ts names them: the take-away check a second,
        two Lint lines twenty, the whole test run, band 00 begun ten minutes in."""
        return [{"name": "the take-away check", "state": "green", "began": began, "seconds": 1,
                 "said": "Nothing is taken away."},
                {"name": "GitHub's Lint lines", "state": "green", "began": began + 1, "seconds": 20,
                 "lines": [{"name": "main-machine · Lint", "state": "green", "began": began + 1, "seconds": 2},
                           {"name": "tokens · Lint", "state": "green", "began": began + 3, "seconds": 18}]},
                {"name": "the whole test run", "began": began + 21, **whole},
                {"name": "band 00", "began": began + 600, **band},
                {"name": "the real tests and looks", **real}]

    # Guards: the incident of 26 November: a stopped proof's row read 27 s for 11 minutes.
    def test_a_stopped_proof_ends_when_its_whole_run_last_wrote(self):
        # Session 07's proof of 26 November, stopped at 13:55: its standing
        # last moved at 13:45, and its row read 27 s for 11 minutes.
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

    # Guards: the incident of 3 December: a cut proof's pid, taken again by a shell, kept its row counting 521 minutes.
    def test_a_proof_whose_pid_another_process_took_is_gone(self):
        # Session 31's measurement of 3 December, cut at 14:33: a shell
        # started at 22:46 took its pid, and its row read as still running.
        began = epoch("2026-11-23 20:00:00")
        folder = self.proof_of("2026-11-23-20-00-00", self.proof_steps(
            began, whole={"state": "green", "seconds": 5}, band={"state": "running"}, real={"state": "waiting"}))
        os.utime(os.path.join(folder, "standing.json"), (began + 120, began + 120))
        self.process(os.getpid(), 1, "-zsh")
        got = self.tool.drawn("05")
        self.assertSeen("[x] Measurement · no verdict: its process is gone | This Mac | 20:00 | 2 min | unknown", got)
        self.assertIn(os.path.join(folder, "standing.json"), self.tool.gone())

    # Guards: the incident of 26 November: another session's running proof showed no bars.
    def test_another_sessions_proof_draws_its_bars_while_it_runs(self):
        # Session 03's tab, 26 November at 13:50: session 07's proof sat in
        # its table, with no bars under it.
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

    # Guards: the incident of 26 November: earlier sessions' proofs showed on a session's tab as its own.
    def test_a_seats_earlier_session_never_shows_as_its_new_one(self):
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
        # Session 07, 26 November: earlier sessions' proofs showed on its tab, counted as its own.
        self.process(50001, PID["05"], "node --test code/checks/job-lines.test.ts")
        got = self.tool.drawn("05")
        self.assertNotIn("drive-test.py", got)
        self.assertNotIn("a.test.ts", got)

    # Guards: the incident of 27 November: a push's Usually read 16 s in its first seconds, then 10 min.
    def test_a_pushs_usual_time_never_jumps(self):
        # Push a7b8c9d0, 27 November at 17:05: before GitHub named its
        # checks, it took the usual time of a push that changed no code.
        def check(name: str, conclusion, started: str, ended: str = "") -> dict:
            return {"name": name, "status": "COMPLETED" if conclusion else "IN_PROGRESS", "conclusion": conclusion,
                    "startedAt": f"2026-11-24T{started}Z", "completedAt": f"2026-11-24T{ended}Z" if ended else None}

        def commit(oid: str, checks: list, status: str = "COMPLETED") -> dict:
            return {"oid": oid, "checkSuites": {"nodes": [{"status": status, "app": {"slug": "github-actions"},
                                                           "checkRuns": {"nodes": checks}}]}}

        first = [("lanes", "21:00:00", "21:00:16"), ("secrets", "21:00:00", "21:00:12")]
        no_code = commit("b" * 40, [*(check(n, "SUCCESS", s, e) for n, s, e in first),
                                    check("shop-console", "SKIPPED", "21:00:17", "21:00:17")])
        code = commit("c" * 40, [*(check(n, "SUCCESS", s, e) for n, s, e in first),
                                 check("shop-console", "SUCCESS", "21:00:17", "21:10:00")])
        sha = "a" * 40
        with open(self.tool.PUSHES, "w") as f:
            f.write(f"{'0' * 40} {sha} Me <me@x> 1795815000 -0500\tupdate by push\n")
        for name, value in (("PUSH_USUAL", {}), ("first_wave", lambda: {"lanes", "secrets"})):
            p = patch.object(self.tool, name, value)
            p.start()
            self.addCleanup(p.stop)

        def usually(checks: list, status: str = "IN_PROGRESS") -> str:
            self.github[sha] = [commit(sha, checks, status), no_code, code]
            # No /8-ship line names it: I pushed it in Terminal.
            row = next(r for r in seen(self.tool.drawn("05")) if "Push checks, aaaaaaa, you, in Terminal | GitHub" in r)
            return row.rsplit("|", 1)[1].strip()

        # Its first second, then its first checks, the ones every push runs: no usual time yet.
        self.assertEqual(usually([]), "unknown")
        self.assertEqual(usually([check(n, None, "22:00:00") for n, _, _ in first]), "unknown")
        # GitHub names which checks it runs: its usual time, from the last push that ran them all.
        going = [*(check(n, "SUCCESS", "22:00:00", "22:00:15") for n, _, _ in first)]
        self.assertEqual(usually([*going, check("shop-console", None, "22:00:17")]), "10 min")
        # The same to its end.
        self.assertEqual(usually([*going, check("shop-console", "SUCCESS", "22:00:17", "22:09:00")], "COMPLETED"),
                         "10 min")

    def red(self, clock: str, folder: str, words: str, *, nn: str = "05", exit: str = "exit 1") -> None:
        """One limit run of session NN's in `folder`, started and ended at `clock` on 24 November."""
        self.limit(f"2026-11-24 {clock} · starts · session {nn}, in {folder} · {READING}",
                   f"2026-11-24 {clock} · ends · session {nn}, in {folder} · {exit} · claude {PID[nn]} · "
                   f"{self.tool.ROOT}/ · node --test {words}")

    # Guards: g3's sections 7 and 14, 27 November: a refused push showed nowhere; kept parts drew a sliver.
    def test_a_refused_push_says_why_and_each_kept_part_shows(self):
        # Session 11's push at 20:11 was refused, lint red on help.ts, and
        # its push's proof at 20:20 kept 3 of 6 parts green from 18:52.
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

    # Guards: g3's section 31, 27 November: an older red left the dot unmarked, an unknown result read as a pass.
    def test_the_tests_dot_marks_an_older_red_and_an_unknown_result(self):
        # Its dot read its newest batch alone, and a result not kept wore no mark.
        self.red("15:36:42", "code/shop-console/frontend", "looks/read-looks.ts")
        self.red("17:00:00", "code/admin-console/backend", "src/x.test.ts", exit="exit 0")
        self.assertEqual(self.tool.tab("05")[0], "1 failed")
        self.assertTrue(self.pages()["tests:05"]["waits"])
        # Session 10's test file, started with plain node --test, ends with no line kept.
        self.process(PID["10"], 1, "claude")
        self.process(50001, PID["10"], "node --test code/a.test.ts")
        self.tool.drawn("10")
        del self.procs[50001]
        self.assertEqual(self.tool.tab("10")[0], "result not kept")
        self.assertEqual(self.pages()["tests:10"]["going"], "unknown")

    def github_checks(self, sha: str, *ended: bool) -> None:
        """GitHub's answer for commit `sha`: one check each, ended green or still running."""
        self.github[sha] = [{"oid": sha, "checkSuites": {"nodes": [{
            "status": "COMPLETED" if all(ended) else "IN_PROGRESS", "app": {"slug": "github-actions"},
            "checkRuns": {"nodes": [{
                "name": f"check {i}", "status": "COMPLETED" if done else "IN_PROGRESS",
                "conclusion": "SUCCESS" if done else None, "startedAt": "2026-11-24T21:06:56Z",
                "completedAt": "2026-11-24T21:09:58Z" if done else None} for i, done in enumerate(ended)]}}]}}]

    def watch(self, sha: str) -> None:
        """Session 05's watch on its push of `sha`, running now."""
        self.process(PID["05"], 1, "claude")
        self.process(51000, 1, f"/x/Python /x/.claude/tools/push-watch.py {sha} 05 %1 code")

    # Guards: 2 December: session 30, 35 runs of its own, read "passed" while GitHub checked its push f2a3b4c5.
    def test_a_push_github_checks_reads_running_over_the_sessions_own_tests(self):
        self.red("17:00:00", "code/admin-console/backend", "src/x.test.ts", exit="exit 0")
        self.assertEqual(self.tool.tab("05")[0], "passed")
        sha = "a" * 40
        self.watch(sha)
        # One check ended, one still running: the blue dot.
        self.github_checks(sha, True, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertEqual(self.pages()["tests:05"]["going"], "running")
        # A push GitHub has started no check on yet runs too.
        self.github_checks(sha)
        self.assertEqual(self.tool.tab("05")[0], "running")
        # Every check ended green, its watch not gone yet: its own tests' line again.
        self.github_checks(sha, True, True)
        self.assertEqual(self.tool.tab("05")[0], "passed")
        self.assertEqual(self.pages()["tests:05"]["going"], "")
        # Before GitHub's first answer, its watch alone says it runs.
        with patch.object(self.tool, "pushes", lambda: {}):
            self.assertEqual(self.tool.tab("05")[0], "running")
            del self.procs[51000]
            self.assertEqual(self.tool.tab("05")[0], "passed")

    # Guards: 2 December: the push's blue covers a standing red and an unknown result until it ends, and
    # a push GitHub does not answer covers nothing.
    def test_a_push_github_checks_covers_a_red_and_an_unknown_result_until_it_ends(self):
        sha = "a" * 40
        self.red("15:36:42", "code/shop-console/frontend", "looks/read-looks.ts")
        self.watch(sha)
        self.github_checks(sha, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.assertFalse(self.pages()["tests:05"]["waits"])
        # GitHub does not answer: the red shows.
        self.github.clear()
        self.assertEqual(self.tool.tab("05")[0], "1 failed")
        # Its push ended: the red is back, and waits on me.
        self.github_checks(sha, True)
        self.assertEqual(self.tool.tab("05")[0], "1 failed")
        self.assertTrue(self.pages()["tests:05"]["waits"])
        # A later green clears the red. A run its process ended with no line kept is unknown.
        self.red("15:50:00", "code/shop-console/frontend", "looks/read-looks.ts", exit="exit 0")
        self.process(50001, PID["05"], "node --test code/a.test.ts")
        self.tool.drawn("05")
        del self.procs[50001]
        self.assertEqual(self.tool.tab("05")[0], "result not kept")
        self.github_checks(sha, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha, True)
        self.assertEqual(self.tool.tab("05")[0], "result not kept")
        # GitHub not answering reads last, as today.
        self.github.clear()
        self.assertEqual(self.tool.tab("05")[0], "result not kept")

    def test_a_push_github_checks_covers_a_test_waiting_its_turn(self):
        sha = "a" * 40
        self.limit("2026-11-24 21:11:33 · waits on memory · session 05, in code/shop-console/backend · "
                   "memory free 38% (needs 40 or more) · swap-outs 0/s (needs 100 or fewer) · load 3.86 (needs 20 or less)")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "/bin/bash -c bash /tmp/a1-runs.sh")
        self.process(50011, 50010, "node ../../host/test-limit.ts node --env-file-if-exists=.env "
                                   "--test-reporter=tap src/run/test.ts src/base/our-secrets.test.ts")
        self.assertEqual(self.tool.tab("05")[0], "waits")
        self.watch(sha)
        self.github_checks(sha, False)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha, True)
        self.assertEqual(self.tool.tab("05")[0], "waits")

    # A session with no test of its own reads its push the same way.
    def test_a_push_alone_reads_running_until_its_checks_end(self):
        sha = "a" * 40
        self.assertIsNone(self.tool.tab("05"))
        self.watch(sha)
        with patch.object(self.tool, "pushes", lambda: {}):
            self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha)
        self.assertEqual(self.tool.tab("05")[0], "running")
        self.github_checks(sha, True)
        self.assertEqual(self.tool.tab("05")[0], "passed")

    # Guards: g3's sections 23, 26 and 27, 27 November: sessions 31's and 32's shells showed nowhere.
    def test_a_sessions_shells_show_running_then_ended(self):
        # Session 31, 27 November at 20:40: its two servers and its hidden
        # browser ran, and its Tests tab showed none of them.
        sid = page.registry.entries()["05"]["session_id"]
        self.process(PID["05"], 1, "claude")
        self.process(50020, PID["05"], "/bin/bash -c source /x/shell-snapshots/s.sh && eval 'cd "
                                       "code/admin-console/backend && node --env-file-if-exists=.env src/server.ts' "
                                       "< /dev/null && pwd -P >| /tmp/claude-1-cwd")
        self.process(50021, PID["05"], "npm exec @playwright/mcp@0.0.82 --isolated --headless")
        self.process(50022, PID["05"], "caffeinate -i -t 300")
        self.opened[50020] = (f"/private/tmp/claude-501/p/{sid}/tasks/b1.output",
                              f"{self.tool.ROOT}/code/admin-console/backend")
        # The words session 05 gave its server as it started it in the background, and its task.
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
        got = self.tool.drawn("05")
        self.assertSeen("No test of its own runs now.", got)
        # Its Playwright tool holds no browser: no row. On 28 November
        # session 18's read "Hidden browser", 120 minutes, with none open.
        self.assertSeen("Shells · 1 running · This Mac", got)
        self.assertNotIn("Hidden browser", got)
        self.assertEqual(self.tool.tab("05")[0], "1 shell running")
        # A browser opens under it: its row shows, timed from the browser's start.
        opened = "Tue Nov 24 21:30:00 2026"
        self.procs[50023] = (50021, opened, "ttys005", "/Users/me/Library/Caches/ms-playwright/chromium_headless_shell"
                                                       "-1208/chrome-headless-shell --headless")
        got = self.tool.drawn("05")
        self.assertSeen("Shells · 2 running · This Mac", got)
        # Shells sit folded shut, under everything else.
        self.assertIn('<details class="tp-earlier tp-shfold"><summary>', got)
        self.assertTrue(seen(got)[-4].startswith("Shells · 2 running"), seen(got))
        rows = [r for r in seen(got) if r.startswith("[run] ")]
        self.assertTrue(any(r.startswith(f"[run] Start the admin console's backend{server} | ") for r in rows), rows)
        self.assertTrue(any(r.startswith("[run] Hidden browser, Playwright") and
                            f"| {self.tool.clock(self.tool.utc(opened))} |" in r for r in rows), rows)
        # With no words, its name says what it runs.
        self.assertEqual(self.tool.shell_name(server, f"{self.tool.ROOT}/code/admin-console/backend"),
                         "Server, admin console backend")
        self.assertNotIn("caffeinate", got)
        # A session with shells and no test has its Tests tab.
        self.assertEqual(self.tool.tab("05")[0], "2 shells running")
        # Its server crashes: its session's transcript says how.
        with open(transcript, "a") as f:
            # Claude Code's own copy of the call, written later with no time.
            # On 28 November it reset session 18's ended shells to "Started 19:00".
            f.write(json.dumps({"type": "api-request-blob", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "toolu_b1", "name": "Bash", "input": {
                    "command": server, "description": "Start the admin console's backend"}}]}}) + "\n")
            f.write(json.dumps({"type": "user", "timestamp": "2026-11-23T20:51:00.000Z", "message": {
                "content": "<task-notification><task-id>b1</task-id><status>failed</status><summary>"
                           "Background command failed (exit code 1)</summary></task-notification>"}}) + "\n")
        del self.procs[50020]
        # 1100 restarts: what it saw goes, and the transcript still says it.
        self.tool.SHELLS_SEEN.clear()
        self.tool.ENDED_SHELLS.clear()
        got = self.tool.drawn("05")
        ended = self.tool.stamped('"timestamp":"2026-11-23T20:51:00')
        crashed = f"[x] Start the admin console's backend: crashed, exit 1, at {self.tool.clock(ended)}"
        self.assertSeen(crashed, got)
        began = self.tool.clock(self.tool.stamped('"timestamp":"2026-11-23T20:30:00'))
        self.assertTrue([r for r in seen(got) if r.startswith(
            f"[x] Start the admin console's backend · crashed, exit 1 | This Mac | {began} | ")], seen(got))
        self.assertSeen("Shells · 1 running · This Mac", got)
        rows = seen(got)
        earlier = next(i for i, r in enumerate(rows) if r.startswith("Earlier today"))
        self.assertGreater(rows.index("Shells · 1 running · This Mac"), earlier, rows)

    # Guards: g3's sections 11, 23 and 25, 27 November: 14 runs read "no session's", their sessions ended.
    def test_every_run_keeps_who_started_it(self):
        # Session 02 pushed at 19:19 and ended at 19:30, and seat 02 was
        # claimed again at 19:45: its runs read "no session's" on every tab,
        # its owner guessed from the sessions running then.
        self.tool.holders()
        self.red("15:36:42", "code/shop-console/frontend", "looks/read-looks.ts", nn="10")
        self.limit(f"2026-11-24 15:40:00 · starts · a run under no session, pid 7, in code/a · {READING}",
                   "2026-11-24 15:40:09 · ends · a run under no session, pid 7, in code/a · exit 0 · claude  · "
                   f"{self.tool.ROOT}/ · node --test x.test.ts")
        before = self.tool.drawn("10")
        self.assertSeen("[x] Still red since 15:36 · Program tests, frontend", before)
        # Session 10 ends; a new session claims seat 10.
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
        self.assertSeen("Earlier today · 1 small run", other)
        # Another's reds fold into one line, naming whose they are.
        self.assertSeen("[x] 1 red still standing · session 10's, ended", other)
        for got in (seat, other):
            self.assertNotIn("no session's", got)
        rows = [t for t in self.tool.every() if t["name"].endswith("x.test.ts")]
        self.assertEqual(self.tool.tag(rows[0], "05"), "you, in Terminal")

    # Guards: the incident of 27 November: a stale red lit an idle session's dot, as mine to act on.
    def test_a_red_a_later_green_covered_lights_no_dot(self):
        # Session 16, 27 November at 16:55: its screen tests' red of 15:36
        # still lit its dot, though GitHub and a proof had passed them since.
        self.red("15:36:42", "code/shop-console/frontend", "looks/read-looks.ts")
        self.assertEqual(self.tool.tab("05")[0], "1 failed")
        self.assertTrue(self.pages()["tests:05"]["waits"])
        still = "[x] Still red since 15:36 · Program tests, frontend"
        self.assertSeen(still, self.tool.drawn("05"))
        # A red no later green covers stays, whatever else passes: another program's green is none of its.
        self.red("15:40:00", "code/admin-console/frontend", "looks/read-looks.ts", nn="10", exit="exit 0")
        self.assertEqual(self.tool.tab("05")[0], "1 failed")
        self.assertSeen(still, self.tool.drawn("05"))
        # GitHub's check of its layer, passed after it on a later push, clears it and its dot.
        with open(self.tool.PUSHES, "w") as f:
            f.write(f"{'0' * 40} {'a' * 40} Me <me@x> 1795815000 -0500\tupdate by push\n")
        self.github["a" * 40] = [{"oid": "a" * 40, "checkSuites": {"nodes": [{
            "status": "COMPLETED", "app": {"slug": "github-actions"}, "checkRuns": {"nodes": [{
                "name": "shop-console", "status": "COMPLETED", "conclusion": "SUCCESS",
                "startedAt": "2026-11-24T21:06:56Z", "completedAt": "2026-11-24T21:09:58Z"}]}}]}}]
        self.assertEqual(self.tool.tab("05")[0], "passed")
        self.assertFalse(self.pages()["tests:05"]["waits"])
        self.assertNotIn("Still red", self.tool.drawn("05"))
        # With no word from GitHub, another session's later green of the same program clears it too.
        self.github.clear()
        self.tool.ENDED_PUSHES.clear()
        self.assertEqual(self.tool.tab("05")[0], "1 failed")
        self.red("15:50:00", "code/shop-console/frontend", "looks/read-looks.ts", nn="10", exit="exit 0")
        self.assertEqual(self.tool.tab("05")[0], "passed")
        self.assertFalse(self.pages()["tests:05"]["waits"])
        self.assertNotIn("Still red", self.tool.drawn("05"))

    # Guards: 2 December: session 30's tab showed seven reds of ended
    # sessions, six of them passed whole since, under other lists of files.
    def test_a_red_goes_once_each_file_it_ran_passed_later(self):
        # Session 32's red of 15:01 read "5 test files": its wildcards ran 120.
        root = os.path.join(self.dir, "project")
        for f in ("a.test.ts", "b.test.ts", "search.test.ts"):
            os.makedirs(os.path.join(root, "code/x/src"), exist_ok=True)
            open(os.path.join(root, "code/x/src", f), "w").close()
        with patch.object(self.tool, "ROOT", root):
            self.red("15:00:00", "code/x", "src/*.test.ts src/a.test.ts")
            self.assertEqual(self.tool.tab("05")[0], "1 failed")
            # One file alone, or one narrowed to a test of it, clears nothing.
            self.red("15:10:00", "code/x", "src/a.test.ts", exit="exit 0")
            self.red("15:11:00", "code/x", "--test-name-pattern=one src/b.test.ts src/search.test.ts", exit="exit 0")
            self.assertEqual(self.tool.tab("05")[0], "1 failed")
            # Wildcards leaving one file out leave the red standing.
            self.red("15:20:00", "code/x", "src/!(search).test.ts", exit="exit 0")
            self.assertEqual(self.tool.tab("05")[0], "1 failed")
            self.red("15:30:00", "code/x", "src/search.test.ts", nn="10", exit="exit 0")
            self.assertEqual(self.tool.tab("05")[0], "passed")
            self.assertNotIn("Still red", self.tool.drawn("05"))
            # A pass before the red says nothing of it.
            self.red("15:40:00", "code/x", "src/a.test.ts src/b.test.ts")
            self.assertEqual(self.tool.tab("05")[0], "1 failed")

    # Guards: 2 December: "8 red" of session 30's small runs each passed since, and 102 of its shells only waited.
    def test_earlier_today_counts_only_what_still_fails(self):
        self.red("15:00:00", "code/a", "x.test.ts")
        self.red("15:10:00", "code/a", "x.test.ts", exit="exit 0")
        self.assertSeen("Earlier today · 2 small runs", self.tool.drawn("05"))
        self.red("15:20:00", "code/a", "y.test.ts")
        self.assertSeen("Earlier today · 3 small runs, 1 red", self.tool.drawn("05"))
        waits = {"what": "Wait on every driven session", "cmd": "python3 .claude/tools/transcript.py wait --awake",
                 "kind": "passed", "how": "ended", "exit": 0, "at": epoch("2026-11-24 15:21:00"),
                 "end": epoch("2026-11-24 15:22:00"), "owner": "05", "by": {"nn": "05"}}
        ran = {**waits, "what": "Read a log", "cmd": "cat x"}
        with patch.object(self.tool, "shells_of", lambda nn: {"live": [], "ended": [waits, ran]}):
            self.assertSeen("Earlier today · 1 shell · 3 small runs, 1 red", self.tool.drawn("05"))

    # Guards: 2 December: the restart line sat under the reds, read as one more warning.
    def test_the_restart_line_sits_last_inside_earlier_today(self):
        self.red("15:00:00", "code/a", "x.test.ts")
        with patch.object(self.tool, "STARTED", epoch("2026-11-24 15:30:00")):
            rows = seen(self.tool.drawn("05"))
        said = next(i for i, r in enumerate(rows) if "1100 restarted at 15:30:" in r)
        head = next(i for i, r in enumerate(rows) if r.startswith("Earlier today"))
        self.assertGreater(said, head, rows)
        self.assertEqual(said, len(rows) - 1, rows)

    # Guards: 2 December: session 30's tab read two crossed shells, "crashed,
    # exit None", of the earlier session 30: each failed no test.
    def test_an_earlier_sessions_crash_leaves_the_top_and_keeps_its_exit(self):
        kept = {"calls": {"t1": ("cmd", "Re-run B1's objectives", 100)}, "tasks": {"b1": "t1"}, "out": [], "newest": 0}
        self.tool.read_ended([json.dumps({"timestamp": "2026-12-02T16:42:24.769Z", "content":
                              "<task-notification><task-id>b1</task-id><status>failed</status><summary>Background "
                              "command \"Re-run B1's objectives\" failed with exit code 1</summary>"
                              "</task-notification>"})], kept)
        self.assertEqual([(s["how"], s["exit"]) for s in kept["out"]], [("crashed", 1)])
        row = {"what": "Re-run B1's objectives", "how": "crashed", "exit": 1, "end": 100, "at": 90, "owner": "05"}
        self.assertIn("crashed, exit 1", self.tool.crashed([row], [], "05"))
        self.assertEqual(self.tool.crashed([{**row, "owner": None}], [], "05"), "")

    # Guards: the incident of 27 November: a test file ran 30 minutes, its usual 1 s, never ended.
    def test_a_run_cut_at_its_limit_reads_cut_off(self):
        # Session 22's -join.test.ts of 27 November: started at 17:00, it
        # spun until session 03 ended it at 17:32.
        root = f"{self.tool.ROOT}/"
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

    # Guards: the incident of 27 November: session 22's test file, its session gone, read "no session's".
    def test_a_run_that_outlived_its_session_reads_as_that_sessions_stopped(self):
        # Session 22's -join.test.ts of 27 November: its starter killed, its
        # file spun on under process 1 for 30 minutes, read "no session's".
        watched = os.path.join(os.path.dirname(self.tool.LIMIT_LOG), "watched")
        os.makedirs(watched)
        with open(os.path.join(watched, "999998.json"), "w") as f:
            json.dump({"session": "session 22", "claude": 999997, "processes": [
                {"pid": 50001, "start": self.tool.utc(PS_START)}]}, f)
        self.process(50001, 1, "node --test-timeout=120000 code/shop-console/frontend/-join.test.ts")
        got = self.tool.drawn("05")
        rows = [row for row in seen(got) if "-join.test.ts" in row]
        self.assertTrue(rows, seen(got))
        self.assertIn("[run] Test file, -join.test.ts, session 22's, stopped | This Mac |", rows[0])
        self.assertNotIn("no session's", got)
        # A pid given to a new process since is no longer its run's.
        self.procs[50001] = (1, "Tue Nov 24 22:00:00 2026", "ttys005", self.procs[50001][3])
        self.assertNotIn("session 22's, stopped", self.tool.drawn("05"))

    # Guards: the incident of 27 November: a backend test waiting on memory read running.
    def test_a_backend_test_waiting_on_memory_reads_waiting(self):
        # Session 30's our-secrets.test.ts of 27 November: under the limit,
        # it waited on memory from 20:07 to 20:10, and its row read running.
        self.limit("2026-11-24 21:11:33 · waits on memory · session 05, in code/shop-console/backend · "
                   "memory free 38% (needs 40 or more) · swap-outs 0/s (needs 100 or fewer) · load 3.86 (needs 20 or less)")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "/bin/bash -c bash /tmp/a1-runs.sh")
        self.process(50011, 50010, "node ../../host/test-limit.ts node --env-file-if-exists=.env "
                                   "--test-reporter=tap src/run/test.ts src/base/our-secrets.test.ts")
        rows = [row for row in seen(self.tool.drawn("05")) if "our-secrets.test.ts" in row]
        self.assertTrue(rows, seen(self.tool.drawn("05")))
        self.assertIn("[wait]", rows[0])
        # Its reading short of its need, in plain words.
        self.assertIn("waits for free memory · 38% free, needs 40% | This Mac |", rows[0])

    # Guards: 2 December: three of session 35's runs each wore its newest
    # line: "waits waits for its session's other run to end".
    def test_waiting_runs_fold_into_one_line(self):
        line = "waits · session 05, in code/a waits for its session's other run to end."
        self.assertEqual(self.tool.waited(line, "session 05"), "waits for its session's other run to end")
        self.assertEqual(self.tool.waited("takes hidden-browser slot 2 · session 05, in code/a", "session 05"),
                         "holds hidden-browser slot 2, not started yet")
        self.limit(f"2026-11-24 21:11:33 · {line}")
        self.process(PID["05"], 1, "claude")
        for i, name in enumerate(("x", "y")):
            self.process(50010 + i, PID["05"], f"node ../../host/test-limit.ts node --test src/{name}.test.ts")
        rows = seen(self.tool.drawn("05"))
        self.assertIn("[wait] 2 runs wait · for its session's other run to end", rows)
        # Pressed, each run shows alone: neither wears the other's words.
        for name in ("x", "y"):
            self.assertTrue([r for r in rows if r.startswith(f"[wait] Test file, {name}.test.ts | This Mac | ")], rows)

    # Guards: 2 December: one test file drew its row, then its bar again, under "Running now".
    def test_a_test_file_shows_once_with_its_late_sign_in_its_row(self):
        self.limit(f"2026-11-24 21:11:33 · starts · session 05, in code/a · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../host/test-limit.ts node --test src/x.test.ts")
        self.process(50011, 50010, "node --test src/x.test.ts")
        got = self.tool.drawn("05")
        rows = [r for r in seen(got) if "x.test.ts" in r]
        self.assertEqual(len(rows), 1, seen(got))
        self.assertTrue(rows[0].startswith("[run] Test file, x.test.ts | This Mac | "), rows)
        self.assertNotIn("Running now", got)
        self.assertIn("data-late=", got)

    # Guards: 28 November: session 18's second deploy try waited at its door
    # from 13:13, and its tab read no test, under its first try's red.
    def test_a_deploys_second_try_waiting_at_its_door_shows_over_its_first(self):
        folder = os.path.join(self.tool.DEPLOYS, "2026-11-28-1309")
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
        # The background shell session 18 ran its door in: the deploy's own command.
        self.process(50199, PID["05"], "/bin/bash -c source /x/shell-snapshots/s.sh && eval 'pnpm -s proof "
                                       "--deploy c9d0e1f2 > door-2.log' < /dev/null && pwd -P >| /tmp/claude-1-cwd")
        self.process(50200, 50199, "node code/checks/proof.ts --deploy c9d0e1f2")
        rows = seen(self.tool.drawn("05"))
        said = "\n".join(rows)
        # A shell that is a run's own command draws no row: the run says it.
        self.assertFalse([r for r in rows if r.startswith("Shells ·")], said)
        # The wait takes the table, in place of "No test of its own runs now."
        self.assertTrue([r for r in rows if r.startswith(
            "[wait] Deploy, try 2 · waits at its door for GitHub's checks | My server | ")], said)
        self.assertNotIn("No test of its own runs now.", rows, said)
        # Its bar grows on the clock.
        self.assertIn("Deploy, try 2My server · (ticks) =running", rows, said)
        # The first try's red words leave the top; its row sits under Earlier today.
        self.assertFalse([r for r in rows if r.startswith("[x] Deploy, My server:")], said)
        self.assertTrue([r for r in rows if r.startswith("[x] Deploy, try 1 · secrets failed | My server | ")], said)
        # No usual time is kept for a door's wait: it reads late ten minutes
        # in, as session 18's did from 13:23, and its bar's ▲ shows then.
        began = self.tool.born(os.path.join(folder, "door-2.log"))
        self.assertEqual(self.tool.late_runs(began + 599), [])
        self.assertEqual(self.tool.late_runs(began + 600), [("05", "Deploy, try 2", began, None)])
        self.assertIn(f'data-late="{began + 600}"', self.tool.drawn("05"))

    # Guards: 28 November: session 18's deploy read "1 check passed", then
    # "deploy exit 1", its failed secrets check never named.
    def test_a_deploy_lists_each_check_and_names_the_one_that_failed(self):
        folder = os.path.join(self.tool.DEPLOYS, "2026-11-28-1309")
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

    # A proof whose last green took 5 minutes reads late 10 minutes in.
    def test_a_run_past_twice_its_usual_time_reads_late(self):
        self.proof_of("2026-11-23-20-00-00", [{"name": "the take-away check", "state": "green",
                                               "began": epoch("2026-11-23 20:00:00"), "seconds": 300}],
                      end="green", ended=epoch("2026-11-23 20:05:00"))
        self.proof_of("2026-11-23-21-00-00", [{"name": "the take-away check", "state": "running",
                                               "began": epoch("2026-11-23 21:00:00")}])
        self.process(PID["05"], 1, "claude")
        self.assertEqual(self.tool.late_runs(epoch("2026-11-23 21:09:59")), [])
        self.assertEqual(self.tool.late_runs(epoch("2026-11-23 21:10:00")),
                         [("05", "Proof", epoch("2026-11-23 21:00:00"), 300)])

    # Guards: 3 December: one run of 59 files went on near half an hour, and no line said so.
    def test_a_test_run_past_its_limit_reads_slow_and_one_waiting_never(self):
        self.limit(f"2026-11-24 21:11:33 · starts · session 05, in code/a · {READING}")
        self.process(PID["05"], 1, "claude")
        self.process(50010, PID["05"], "node ../../host/test-limit.ts node --test src/x.test.ts")
        self.process(50011, 50010, "node --test src/x.test.ts")
        [(nn, what, since)] = self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300)
        self.assertEqual((nn, what), ("05", "Test file, x.test.ts"))
        self.assertEqual(self.tool.slow_runs(since + 299, 300), [])
        self.assertEqual(self.tool.slow_runs(since + 300, 300), [(nn, what, since)])
        del self.procs[50011]
        self.assertEqual(self.tool.slow_runs(epoch("2026-11-25 00:00:00"), 300), [], "it waits for room")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
