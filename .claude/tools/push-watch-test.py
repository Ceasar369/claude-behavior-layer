#!/usr/bin/env python3
"""Check tools/push-watch.py types each red to whoever must hear it, reads again, and says when to deploy."""

import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "push-watch.py")
spec = importlib.util.spec_from_file_location("watch", TOOL)
watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watch)

SHA = "1a2b3c4d" + "0" * 32
# What gh answers of a push's run, then of that run's jobs and log.
FAILED_RUN = [{"databaseId": 7, "status": "completed", "conclusion": "failure", "url": "https://github.invalid/7"}]
GREEN_RUN = [{"databaseId": 8, "status": "completed", "conclusion": "success", "url": "https://github.invalid/8"}]
JOBS = {"jobs": [{"name": "host", "steps": [{"name": "Tests", "conclusion": "failure"}]}]}
LOG = "host\tTests\t2026-11-26T21:00:00Z Error: a result file read empty\nhost\tTests\t##[error]exit 1\n"
# A second job, red on a file another running session wrote.
THEIR_FILE = "code/web-console/frontend/src/routes/undo-email.tsx"
THEIR_JOB = {"name": "web-console", "steps": [{"name": "Types", "conclusion": "failure"}]}
THEIR_LOG = ("web-console\tTypes\t2026-11-27T18:35:00Z node code/checks/activate.ts\n"
             "web-console\tTypes\t2026-11-27T18:35:00Z src/routes/undo-email.tsx(22,38): error TS2345: no\n"
             "web-console\tTypes\t##[error]exit 2\n")


class Watch(unittest.TestCase):
    """A project of its own, holding workflows, gh and the pane stood in for."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, ".github", "workflows"))
        self.typed, self.runs, self.blips = [], FAILED_RUN, 0
        self.jobs, self.log = JOBS, LOG
        # The project's files, who wrote each, and each session's pane.
        self.files, self.whose, self.sits = [], {}, {}

        # What else sits on the commit, beside its push's run.
        self.beside = []

        def gh(*args):
            if args[:2] == ("api", "graphql") and self.blips:
                self.blips -= 1
                return subprocess.CompletedProcess(args, 1, "", "error connecting to api.github.com")
            suites = self.beside + [
                {"status": r["status"].upper(), "conclusion": r["conclusion"].upper(),
                 "workflowRun": {"databaseId": r["databaseId"], "url": r["url"], "event": "push"}} for r in self.runs]
            out = {("run", "list"): [],  # GitHub's list by commit, which may miss a push
                   ("api", "graphql"): {"data": {"repository": {"object": {"checkSuites": {"nodes": suites}}}}},
                   ("run", "view"): self.jobs if "--json" in args else self.log}[args[:2]]
            return subprocess.CompletedProcess(args, 0, out if isinstance(out, str) else json.dumps(out), "")

        # Each session's tries, as hooks/8-ship.py's TRIES counts them.
        self.tries = {}
        test = self

        class Ship:
            MOST = 3

            @staticmethod
            def counted(nn, red):
                test.tries[nn] = test.tries.get(nn, 0) + 1 if red else 0
                return test.tries[nn]

            @staticmethod
            def red_files(nn, files):
                test.reds.setdefault(nn, set()).update(files)

        self.reds = {}

        for name, value in (("ROOT", self.root), ("WORKFLOWS", os.path.join(self.root, ".github", "workflows")),
                            ("LOG", os.path.join(self.root, "log")), ("gh", gh),
                            ("staging_open", lambda: False), ("EVERY", 0),
                            ("tracked", lambda: self.files), ("ship", lambda: Ship)):
            self.addCleanup(setattr, watch, name, getattr(watch, name))
            setattr(watch, name, value)
        for module, name, value in (
                (watch.panes, "say", lambda pane, line: self.typed.append((pane, line)) or True),
                (watch.panes, "pane_of", lambda nn: self.sits.get(nn, "")),
                (watch.transcripts, "writers",
                 lambda files, first: {f: nn for f, nn in self.whose.items() if f in files})):
            self.addCleanup(setattr, module, name, getattr(module, name))
            setattr(module, name, value)

    def kept(self) -> str:
        with open(watch.LOG) as f:
            return f.read()

    # Guards: a push GitHub fails, seen by nobody once the ship returns.
    # ----- a watch that is gone -----
    def push(self, ago: int = 120) -> None:
        """A push of the made-up session kept by 8-ship, `ago` seconds old, of a package changing no code."""
        at = watch.time.strftime("%Y-%m-%d %H:%M:%S", watch.time.localtime(watch.time.time() - ago))
        ships = os.path.join(self.root, "ships")
        with open(ships, "w") as f:
            f.write(f"{at} · pushed {SHA[:8]} · 9s · session 05 · pid 1\n")
        for name, value in (("SHIPS", ships), ("ERRORS", os.path.join(self.root, "errors")),
                            ("PROOFS", os.path.join(self.root, "proofs"))):
            self.addCleanup(setattr, watch, name, getattr(watch, name))
            setattr(watch, name, value)

    def fresh(self) -> None:
        """A new project, as setUp builds it."""
        self.doCleanups()
        self.setUp()

    # A watch once ended with no line, and four sessions waited three minutes on it.
    # Guards: 1100 watches again only a settled push whose watch is gone; its session is typed into, as it would
    # have been; a wait on it ends on GitHub's own verdict.
    def test_a_push_whose_watch_is_gone_is_watched_again_told_and_waited_on(self):
        started = []
        self.addCleanup(setattr, watch.subprocess, "Popen", watch.subprocess.Popen)
        self.addCleanup(setattr, watch, "full", watch.full)
        watch.full = lambda sha: SHA

        class Stop(BaseException):
            pass

        def nap(_):
            raise Stop

        for ago, expected in ((10, 0), (120, 1), (watch.BACK + 60, 0)):
            self.push(ago)
            started.clear()
            real, watch.subprocess.Popen = watch.subprocess.Popen, lambda cmd, **k: started.append(cmd)
            sleep, watch.time.sleep = watch.time.sleep, nap
            try:
                with self.assertRaises(Stop):
                    watch.mend()
            finally:
                watch.subprocess.Popen, watch.time.sleep = real, sleep
            self.assertEqual(len(started), expected, ago)
        # The pushing session hears the red a gone watch never told.
        self.push()
        self.sits = {"05": "PANE"}
        watch.wait(SHA)
        self.assertEqual([pane for pane, _ in self.typed], ["PANE"])
        self.assertIn("GitHub's checks failed", self.typed[0][1])
        # A wait on a green push whose watch is gone ends on GitHub's own verdict.
        self.fresh()
        self.push()
        self.runs, self.sits = GREEN_RUN, {"05": "PANE"}
        self.assertTrue(watch.gone(SHA))
        line = watch.wait(SHA)
        print(f"\nno watch runs for {SHA[:8]}; the wait ended on: {line}")
        self.assertIn(watch.PASSED, line)
        self.assertIn("session 05", line)
        self.assertFalse(watch.gone(SHA))

    # Guards: a watch that runs is waited for, and GitHub is not read beside it; a killed or failed watch frees
    # its lock, whatever killed it, and a failed one says why.
    def test_a_watch_reads_gone_only_once_its_process_is(self):
        self.push()
        with watch.lock(SHA) as mine:
            self.assertTrue(mine)
            self.assertFalse(watch.gone(SHA))
            self.assertFalse(watch.run_watch(SHA, "05", "PANE", False))
        self.assertEqual(self.typed, [])
        code = ("import fcntl, sys, time; f = open(sys.argv[1], 'a'); "
                "fcntl.flock(f, fcntl.LOCK_EX); print('held', flush=True); time.sleep(60)")
        path = os.path.join(self.root, SHA[:8] + watch.LOCK)
        p = subprocess.Popen(["/usr/bin/python3", "-c", code, path], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.stdout.close)
        p.stdout.readline()
        self.assertFalse(watch.gone(SHA))
        p.kill()
        p.wait()
        self.assertTrue(watch.gone(SHA))
        # A watch that fails says why, keeps no line, and reads gone.
        self.fresh()
        self.push()
        self.addCleanup(setattr, watch, "report", watch.report)
        watch.report = lambda *a: 1 / 0
        with self.assertRaises(ZeroDivisionError):
            watch.run_watch(SHA, "05", "PANE", False)
        self.assertIn("ZeroDivisionError", open(watch.ERRORS).read())
        self.assertTrue(watch.gone(SHA))

    # Guards: a red hidden behind one failed read: a watch ended "not read" on one lost connection, and
    # another waited on when the list by commit named no run. GitHub answering in no known shape is read again, never a crash.
    def test_a_red_is_typed_into_the_pushing_session_s_pane_read_again_until_the_wait_ends(self):
        self.assertEqual(watch.main([SHA, "11", "pane-9", "code"]), 0)
        self.assertEqual(len(self.typed), 1)
        pane, line = self.typed[0]
        self.assertEqual(pane, "pane-9")
        self.assertTrue(line.startswith("My push watcher reports on 1a2b3c4d, your push: "
                                        "GitHub's checks failed: https://github.invalid/7 "
                                        "- host, Tests: Error: a result file read empty "))
        self.assertIn(watch.ROUTE, line)
        self.assertNotIn("\n", line)
        self.assertIn("· 1a2b3c4d · session 11 · typed · GitHub's checks failed", self.kept())
        # An answer of no known shape is read again.
        real, odd = watch.gh, ["", "{}", '{"data": null}', '{"data": {"repository": null}}']
        self.runs = GREEN_RUN

        def gh(*args):
            if args[:2] == ("api", "graphql") and odd:
                return subprocess.CompletedProcess(args, 0, odd.pop(0), "")
            return real(*args)

        watch.gh = gh
        self.assertEqual(watch.checks(SHA), (watch.PASSED, [], {}))
        watch.gh, self.runs = real, FAILED_RUN
        # A failed read is read again until the wait ends.
        self.blips, self.typed = 2, []
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertIn("your push: GitHub's checks failed: https://github.invalid/7", self.typed[0][1])
        # Reads that never come back: the wait ends, then "not read" is typed.
        self.blips, self.typed = 10 ** 6, []
        self.addCleanup(setattr, watch, "WAIT", watch.WAIT)
        watch.WAIT, watch.EVERY = 0, 1
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(self.typed, [("pane-9", "My push watcher reports on 1a2b3c4d, your push: "
                                                 "GitHub's checks were not read: error connecting to api.github.com")])
        # A push GitHub's list misses is read from its commit. Beside its run: another app's suite, queued for
        # good, and a newer run no push started.
        self.blips, self.typed = 0, []
        self.beside = [{"status": "QUEUED", "conclusion": None, "workflowRun": None},
                       {"status": "COMPLETED", "conclusion": "SUCCESS", "workflowRun": {
                           "databaseId": 9, "url": "https://github.invalid/9", "event": "workflow_dispatch"}}]
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertIn("your push: GitHub's checks failed: https://github.invalid/7", self.typed[0][1])
        # No run on the commit: said so once the wait ends.
        self.typed, self.runs = [], []
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertIn("GitHub started no check on it within 0 minutes.", self.typed[0][1])

    # ----- a red job heard as it ends -----
    def looks(self, stages: list) -> None:
        """GitHub's answers, one look at a time; each read moves to the next stage, the last stays."""
        self.look = -1

        def gh(*args):
            if args[:2] == ("api", "graphql"):
                self.look = min(self.look + 1, len(stages) - 1)
                status, conclusion, _ = stages[self.look]
                suites = [{"status": status, "conclusion": conclusion, "workflowRun": {
                    "databaseId": 7, "url": "https://github.invalid/7", "event": "push"}}]
                out = {"data": {"repository": {"object": {"checkSuites": {"nodes": suites}}}}}
            elif "--json" in args:
                out = {"jobs": stages[max(self.look, 0)][2]}
            else:
                out = self.log
            return subprocess.CompletedProcess(args, 0, out if isinstance(out, str) else json.dumps(out), "")

        self.addCleanup(setattr, watch, "gh", watch.gh)
        watch.gh = gh

    # Guards: a red known at 04:41:47 and typed at 04:58:15, at the run's end, 988 seconds
    # later. The session hears each red job as it ends; a job failing twice is typed once.
    def test_each_red_job_is_typed_into_the_pushing_session_as_it_ends(self):
        def job(number, name, status, conclusion=None, steps=()):
            return {"databaseId": number, "name": name, "status": status, "conclusion": conclusion,
                    "url": f"https://github.invalid/7/job/{number}",
                    "steps": [{"name": s, "conclusion": c} for s, c in steps]}

        red = job(1, "host", "completed", "failure", [("Types", "failure"), ("Tests", "skipped")])
        self.looks([
            ("IN_PROGRESS", None, [job(1, "host", "in_progress"), job(2, "docs", "in_progress")]),
            ("IN_PROGRESS", None, [red, job(2, "docs", "in_progress")]),
            # The same job fails again, on a second attempt, and docs is never started.
            ("IN_PROGRESS", None, [red, {**red, "databaseId": 3}, job(2, "docs", "completed", "failure")]),
            ("COMPLETED", "FAILURE", [red, job(2, "docs", "completed", "failure")]),
        ])
        self.log = "host\tTypes\t2026-12-08T04:41:47Z src/a.ts(1,1): error TS2345: no\nhost\tTypes\t##[error]exit 2\n"
        watch.main([SHA, "11", "pane-9", "code"])
        lines = [line for pane, line in self.typed if pane == "pane-9"]
        self.assertEqual(len(lines), 2, lines)
        self.assertEqual(lines[0], "My push watcher reports on 1a2b3c4d, your push: a job failed as it ended: "
                                   f"host, Types: https://github.invalid/7/job/1 {watch.HEARD}")
        self.assertTrue(lines[1].startswith("My push watcher reports on 1a2b3c4d, your push: "
                                            "GitHub's checks failed: https://github.invalid/7 "), lines[1])
        # The one red was typed at once: the verdict keeps its state, and names no red again.
        self.assertNotIn("host, Types", lines[1])
        # The verdict alone is kept: a wait reads its push's one line.
        self.assertEqual(len(self.kept().splitlines()), 1)
        # A run GitHub refuses to start holds no red job.
        self.typed = []
        self.looks([("IN_PROGRESS", None, []), ("COMPLETED", "STARTUP_FAILURE", [])])
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(len(self.typed), 1)
        self.assertNotIn("a job failed as it ended", self.typed[0][1])
        # The same, timed at the watcher's own pace: the job ends just after a look, and is typed within a minute.
        watch.EVERY = Watch.real_every
        failed = {"databaseId": 1, "name": "host", "status": "completed", "conclusion": "failure",
                  "url": "https://github.invalid/7/job/1", "steps": [{"name": "Tests", "conclusion": "failure"}]}
        stages = [("IN_PROGRESS", None, [{**failed, "status": "in_progress", "conclusion": None, "steps": []}]),
                  ("IN_PROGRESS", None, [failed]), ("COMPLETED", "FAILURE", [failed])]
        self.looks(stages)
        ended, heard = [], []
        real = watch.gh

        def gh(*args):
            out = real(*args)
            if "--json" in args and self.look == 0 and not ended:
                ended.append(watch.time.monotonic())  # it ends right after this look
            return out

        def say(pane, line):
            if "a job failed as it ended" in line:
                heard.append(watch.time.monotonic())
            return True

        watch.gh, watch.panes.say = gh, say
        watch.main([SHA, "11", "pane-9", "code"])
        seconds = heard[0] - ended[0]
        print(f"\nseconds_to_typed_line: {seconds:.1f}")
        # A green run prints nothing: a file named here keeps the measure.
        if os.environ.get("PUSH_WATCH_TIMED"):
            with open(os.environ["PUSH_WATCH_TIMED"], "a") as f:
                f.write(f"seconds_to_typed_line: {seconds:.1f}\n")
        self.assertLessEqual(seconds, 60)

    # Guards: seven reds in one run were typed as eight messages. The first is typed at once, the rest at the run's end.
    def test_seven_reds_are_typed_as_two_messages(self):
        def job(number, status, conclusion=None):
            steps = [{"name": "Types", "conclusion": conclusion}] if conclusion else []
            return {"databaseId": number, "name": f"job{number}", "status": status, "conclusion": conclusion,
                    "url": f"https://github.invalid/7/job/{number}", "steps": steps}

        one = [job(1, "completed", "failure")] + [job(n, "in_progress") for n in range(2, 8)]
        every = [job(n, "completed", "failure") for n in range(1, 8)]
        self.looks([("IN_PROGRESS", None, one), ("IN_PROGRESS", None, every), ("COMPLETED", "FAILURE", every)])
        self.log = ""
        watch.main([SHA, "11", "pane-9", "code"])
        lines = [line for pane, line in self.typed if pane == "pane-9"]
        self.assertEqual(len(lines), 2, lines)
        self.assertIn("a job failed as it ended: job1, Types", lines[0])
        self.assertIn("GitHub's checks failed", lines[1])
        for n in range(2, 8):
            self.assertIn(f"- job{n}, Types", lines[1])
        # The red typed at once is not told again: the second message names every other red.
        self.assertNotIn("job1, Types", lines[1])
        self.assertEqual(len(self.kept().splitlines()), 1)

    # Guards: a red its writer never hears: a red on one session's unfinished file reached the pusher alone.
    # Guards: a red's fix pushed unproven on GitHub's shape, red again: one more loop.
    def test_a_red_keeps_its_files_for_the_box_under_the_session_that_fixes_it(self):
        mine = "code/checks/a.test.ts"
        self.jobs = {"jobs": [THEIR_JOB, *JOBS["jobs"]]}
        self.log = THEIR_LOG + LOG.replace("a result file read empty", f"{mine} timed out")
        self.files = [THEIR_FILE, mine]
        self.whose, self.sits = {THEIR_FILE: "21"}, {"21": "pane-21"}
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(self.reds, {"21": {THEIR_FILE}, "11": {mine}})

    # Guards: 276 files waited on before the next push, 24 of them holding a failure, and the first red job's left out.
    def test_the_files_to_pass_again_hold_a_failed_test_and_no_other(self):
        at = "2026-12-18T20:30:39Z "
        front, docs, host = "code/web-console/frontend", "code/docs", "code/checks"
        prefixed, named, crashed = f"{front}/src/log-out.test.ts", f"{front}/src/lists.test.ts", f"{docs}/search.test.ts"
        green, plain, helper = f"{docs}/green.test.ts", f"{host}/plain.test.ts", f"{host}/proof/two-copies.ts"
        self.files = [prefixed, named, crashed, green, plain, helper]

        def not_ok(job, name, file, prefix=""):
            return (f"{job}\tTests\t{at}{prefix}not ok 4 - {name}\n"
                    f"{job}\tTests\t{at}{prefix}  location: '/home/runner/work/x/x/{file}:4:3'\n")

        def red(*names):
            return [{"name": n, "conclusion": "failure", "steps": [{"name": "Tests", "conclusion": "failure"}]}
                    for n in names]

        def files_again(first, every):
            """Who must pass which files again: FIRST's job red while the run goes, then EVERY job at its end."""
            self.reds = {}
            self.looks(([("IN_PROGRESS", None, red(first))] if first else []) + [("COMPLETED", "FAILURE", red(*every))])
            watch.main([SHA, "11", "pane-9", "code"])
            return self.reds

        self.log = (
            not_ok("web-console", "log out leaves an empty page", prefixed, f"{front} test: ")
            + not_ok("web-console", "each list sorts through order.ts", named, f"{front} test: ")
            # A test file that dies names itself alone: no test of it ran.
            + f'docs, slice 1/2\tTests\t{at}  PLAN: {{"docs":{{"due":{{"{green}":1,"{crashed}":1}}}}}}\n'
            + not_ok("docs, slice 1/2", crashed, crashed)
            # A failed test sitting in no test file, and a job naming none: every file their logs print.
            + not_ok("host", "two copies agree", helper) + f"host\tTests\t{at}{plain} ran\n"
            + f"tokens\tTypes\t{at}{green}(1,1): error TS2345: no\n")
        # The first red job is typed as it ends: its files wait for the box too, the run's only red or not.
        self.assertEqual(files_again("web-console", ["web-console", "docs, slice 1/2"]),
                         {"11": {prefixed, named, crashed}})
        self.assertEqual(files_again("web-console", ["web-console"]), {"11": {prefixed, named}})
        self.assertEqual(files_again("", ["host", "tokens"]), {"11": {helper, plain, green}})
        # The writer of a passing file is told the red: it proves the failed one, which nobody wrote.
        self.whose, self.sits = {green: "21"}, {"21": "pane-21"}
        self.assertEqual(files_again("", ["docs, slice 1/2"]), {"21": {crashed}})
        # PUSH_WATCH_REPLAY names a run's kept log, inside its project: its files to pass again are printed.
        if replay := os.environ.get("PUSH_WATCH_REPLAY"):
            with open(replay) as f:
                self.log = f.read()
            self.files = subprocess.run(["git", "ls-files", "--full-name", ":/"], cwd=os.path.dirname(replay),
                                        capture_output=True, text=True, check=True).stdout.splitlines()
            self.whose = {}
            names = list(dict.fromkeys(line.split("\t", 1)[0] for line in self.log.splitlines()))
            again = sorted(files_again(names[0], names)["11"])
            print("\n" + "\n".join(again) + f"\nfiles to pass again: {len(again)}")

    def test_a_red_is_typed_into_the_session_that_wrote_its_file(self):
        self.jobs = {"jobs": [THEIR_JOB, *JOBS["jobs"]]}
        self.log = THEIR_LOG + LOG
        self.files = [THEIR_FILE, "code/checks/activate.ts"]
        self.whose, self.sits = {THEIR_FILE: "21"}, {"21": "pane-21"}
        watch.main([SHA, "11", "pane-9", "code"])
        theirs, mine = dict(self.typed)["pane-21"], dict(self.typed)["pane-9"]
        self.assertEqual(len(self.typed), 2)
        self.assertTrue(theirs.startswith(
            "My push watcher reports on 1a2b3c4d, session 11's push: "
            "GitHub's checks failed: https://github.invalid/7 "
            "- web-console, Types: src/routes/undo-email.tsx(22,38): error TS2345: no "
            f"Each is in a file you wrote: {THEIR_FILE}. "))
        self.assertNotIn("host, Tests", theirs)
        self.assertNotIn(watch.ROUTE, theirs)
        # The pushing session hears its own red, and who heard the other.
        self.assertIn("- host, Tests: Error: a result file read empty ", mine)
        self.assertNotIn("undo-email", mine)
        self.assertIn(watch.ROUTE, mine)
        self.assertTrue(mine.endswith("Session 21 wrote the other reds' files, and was told. "
                                      "Nothing deploys while GitHub reads red."), mine)
        # Its writer fixes it on my one push word: its try counts, and it hears so.
        self.assertIn("Then type /8-ship push: my push word covers it, try 2 of 3.", theirs)
        self.assertEqual(self.tries, {"21": 1})
        self.assertIn("· typed · GitHub's checks failed: https://github.invalid/7 · told 21", self.kept())
        # Every red another session's: the pushing session hears no red of its own.
        self.typed, self.jobs, self.log = [], {"jobs": [THEIR_JOB]}, THEIR_LOG
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(dict(self.typed)["pane-9"],
                         "My push watcher reports on 1a2b3c4d, your push: "
                         "GitHub's checks failed: https://github.invalid/7 "
                         "Session 21 wrote every red's file, and was told. "
                         "Nothing deploys while GitHub reads red.")
        # Its writer's pane is gone: the red falls back to the pushing session.
        self.typed, self.sits = [], {}
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual([pane for pane, _ in self.typed], ["pane-9"])
        self.assertIn("- web-console, Types: src/routes/undo-email.tsx(22,38)", self.typed[0][1])
        self.assertIn("my push word covers it", self.typed[0][1])
        self.assertEqual(self.tries["11"], 1)
        # Guards: one red on two sessions' files, heard by neither: it reached the pusher alone.
        self.typed = []
        looks = "code/web-console/frontend/looks/read-looks.ts"
        save = "code/web-console/frontend/src/routes/_app/settings/-company/company-save.ts"
        self.jobs = {"jobs": [{"name": "web-console", "steps": [{"name": "Lint", "conclusion": "failure"}]}]}
        self.log = ("web-console\tLint\t2026-11-27T22:14:00Z looks/read-looks.ts format\n"
                    "web-console\tLint\t2026-11-27T22:14:01Z src/routes/_app/settings/-company/company-save.ts format\n"
                    "web-console\tLint\t2026-11-27T22:14:01Z [ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL] lint\n"
                    "web-console\tLint\t##[error]exit 1\n")
        self.files = [looks, save]
        self.whose, self.sits = {looks: "21", save: "24"}, {"21": "pane-21", "24": "pane-24"}
        watch.main([SHA, "04", "pane-9", "code"])
        typed = dict(self.typed)
        self.assertEqual(sorted(typed), ["pane-21", "pane-24", "pane-9"])
        red = "- web-console, Lint: [ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL] lint"
        for pane, own, other in (("pane-21", looks, save), ("pane-24", save, looks)):
            self.assertTrue(typed[pane].startswith(
                "My push watcher reports on 1a2b3c4d, session 04's push: "
                f"GitHub's checks failed: https://github.invalid/7 {red} Each is in a file you wrote: {own}. "),
                typed[pane])
            self.assertNotIn(other, typed[pane])
        # The pushing session wrote neither: it hears who was told, and no red.
        self.assertEqual(typed["pane-9"], "My push watcher reports on 1a2b3c4d, your push: "
                                          "GitHub's checks failed: https://github.invalid/7 "
                                          "Sessions 21 and 24 wrote every red's file, and were told. "
                                          "Nothing deploys while GitHub reads red.")
        self.assertIn("· told 21 24", self.kept())
        # A file of its own in the same red: the pushing session hears the red too.
        self.typed, self.whose = [], {looks: "21", save: "04"}
        watch.main([SHA, "04", "pane-9", "code"])
        typed = dict(self.typed)
        self.assertEqual(sorted(typed), ["pane-21", "pane-9"])
        self.assertNotIn(save, typed["pane-21"])
        self.assertIn(red, typed["pane-9"])
        self.assertTrue(typed["pane-9"].endswith("Session 21 wrote the other reds' files, and was told. "
                                                 "Nothing deploys while GitHub reads red."))

    # Guards: GitHub's green left undeployed before the first launch opens, or the almanac left unpublished; a session
    # told to deploy without my word once the staging is open.
    def test_a_green_on_code_says_to_deploy_while_the_staging_reads_not_open(self):
        self.runs = GREEN_RUN
        self.tries = {"11": 2}
        watch.main([SHA, "11", "pane-9", "code"])
        # GitHub's green ends the fixes my one push word covered.
        self.assertEqual(self.tries, {"11": 0})
        self.assertEqual(self.typed, [("pane-9", "My push watcher reports on 1a2b3c4d, your push: "
                                                 f"{watch.PASSED} {watch.DEPLOY}")])
        self.typed.clear()
        watch.main([SHA, "11", "pane-9", "no-code"])
        self.assertEqual(self.typed, [("pane-9", "My push watcher reports on 1a2b3c4d, your push: "
                                                 f"{watch.PASSED}")])
        self.assertIn("· typed · GitHub's checks successfully passed.", self.kept())
        # The staging reads open as its target says.
        watch.staging_open = Watch.real_open  # the real one, which setUp stood in for
        self.assertTrue(watch.staging_open())  # no targets.ts: a deploy takes my word
        os.makedirs(os.path.join(self.root, "code", "checks"))
        for open_, said in (("false", False), ("true", True)):
            with open(os.path.join(self.root, watch.TARGETS), "w") as f:
                f.write(f"export const firstLaunch = {{ open: {open_} }};\n"
                        "export const isOpen = (t) => t.open !== false;\n")
            self.assertEqual(watch.staging_open(), said)

    # Guards: a night run's red read by nobody, its writer told last, a deploy going out over it.
    def test_a_red_night_run_names_its_file_and_test_tells_its_writer_once_and_a_fix_s_green_clears_it(self):
        test_file = "code/tokens/a.test.ts"
        self.files, self.whose, self.sits = [test_file], {test_file: "21"}, {"21": "pane-21"}
        self.addCleanup(setattr, watch.roads, "STATE", watch.roads.STATE)
        watch.roads.STATE = os.path.join(self.root, "roads")
        night_log = ("tokens\tTests\t2026-12-10T08:10:00Z not ok 2 - it adds\n"
                     f"tokens\tTests\t2026-12-10T08:10:00Z   location: '/home/runner/work/x/x/{test_file}:4:3'\n"
                     "tokens\tTests\t##[error]exit 1\n")
        whole = {"databaseId": 21, "createdAt": "2026-12-10T08:00:30Z", "status": "completed",
                 "conclusion": "failure", "headSha": SHA, "url": "https://github.invalid/21"}
        nightly = {"databaseId": 20, "createdAt": "2026-12-10T08:00:05Z", "status": "completed",
                   "conclusion": "success"}

        def gh(*args):
            if args[:2] == ("run", "list"):
                out = [nightly] if "nightly.yml" in args else [whole]
            elif args[:3] == ("run", "view", "20"):
                # GitHub's log prints the step's own script first, both its words in it.
                out = ("start\tWhole run\t2026-12-10T08:00:20Z \x1b[36;1m    echo \"Skipped: no code changed\"\x1b[0m\n"
                       "start\tWhole run\t2026-12-10T08:00:24Z Started: the whole run of every lane, on work at 1a2b3c4d.")
            else:
                out = night_log
            return subprocess.CompletedProcess(args, 0, out if isinstance(out, str) else json.dumps(out), "")

        real_gh = watch.gh
        watch.gh = gh
        self.assertEqual(watch.main(["night"]), 0)
        said = "code/tokens/a.test.ts · it adds"
        self.assertEqual(watch.roads.night()["state"], "red")
        self.assertEqual(watch.roads.night()["said"], said)
        self.assertEqual([pane for pane, _ in self.typed], ["pane-21"])
        self.assertIn(f"- {said} ", self.typed[0][1])
        # Read again: told once.
        watch.main(["night"])
        self.assertEqual(len(self.typed), 1)
        # A push whose green changed the red's file clears it; one that did not leaves it.
        watch.gh, self.runs, self.typed = real_gh, GREEN_RUN, []
        self.addCleanup(setattr, watch, "changed", watch.changed)
        watch.changed = lambda a, b: ["code/other.ts"]
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(watch.roads.night()["state"], "red")
        watch.changed = lambda a, b: [test_file]
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(watch.roads.night_line(), "Night run: green, fixed by 1a2b3c4d.")


Watch.real_open = staticmethod(watch.staging_open)
Watch.real_every = watch.EVERY

if __name__ == "__main__":
    unittest.main()
