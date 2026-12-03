#!/usr/bin/env python3
"""Check tools/push-watch.py types GitHub's red into the pane of the session that wrote its file, or of
the pushing session, reads a failed read again, says to deploy a green while the staging is not open,
and reads the staging open as its target says."""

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
THEIR_FILE = "code/shop-console/frontend/src/routes/undo-email.tsx"
THEIR_JOB = {"name": "shop-console", "steps": [{"name": "Types", "conclusion": "failure"}]}
THEIR_LOG = ("shop-console\tTypes\t2026-11-27T18:35:00Z node code/checks/activate.ts\n"
             "shop-console\tTypes\t2026-11-27T18:35:00Z src/routes/undo-email.tsx(22,38): error TS2345: no\n"
             "shop-console\tTypes\t##[error]exit 2\n")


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

        for name, value in (("ROOT", self.root), ("WORKFLOWS", os.path.join(self.root, ".github", "workflows")),
                            ("LOG", os.path.join(self.root, "log")), ("gh", gh),
                            ("staging_open", lambda: False), ("EVERY", 0),
                            ("tracked", lambda: self.files)):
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
        """A push of session 05 kept by 8-ship, `ago` seconds old, of a package changing no code."""
        at = watch.time.strftime("%Y-%m-%d %H:%M:%S", watch.time.localtime(watch.time.time() - ago))
        ships = os.path.join(self.root, "ships")
        with open(ships, "w") as f:
            f.write(f"{at} · pushed {SHA[:8]} · 9s · session 05 · pid 1\n")
        for name, value in (("SHIPS", ships), ("ERRORS", os.path.join(self.root, "errors")),
                            ("PROOFS", os.path.join(self.root, "proofs"))):
            self.addCleanup(setattr, watch, name, getattr(watch, name))
            setattr(watch, name, value)

    # On 3 December e1f2a3b4's watch was gone, and four sessions waited three minutes on it.
    def test_a_wait_on_a_push_whose_watcher_is_gone_ends_on_githubs_own_verdict(self):
        self.push()
        self.runs, self.sits = GREEN_RUN, {"05": "PANE"}
        self.assertTrue(watch.gone(SHA))
        line = watch.wait(SHA)
        print(f"\nno watch runs for {SHA[:8]}; the wait ended on: {line}")
        self.assertIn(watch.PASSED, line)
        self.assertIn("session 05", line)
        self.assertFalse(watch.gone(SHA))

    # Guards: the session the gone watch was for is typed into, as it would have been.
    def test_the_pushing_session_hears_the_red_a_gone_watch_never_told(self):
        self.push()
        self.sits = {"05": "PANE"}
        watch.wait(SHA)
        self.assertEqual([pane for pane, _ in self.typed], ["PANE"])
        self.assertIn("GitHub's checks failed", self.typed[0][1])

    # Guards: a watch that runs is waited for, and GitHub is not read beside it.
    def test_a_watch_that_runs_is_not_gone(self):
        self.push()
        with watch.lock(SHA) as mine:
            self.assertTrue(mine)
            self.assertFalse(watch.gone(SHA))
            self.assertFalse(watch.run_watch(SHA, "05", "PANE", False))
        self.assertEqual(self.typed, [])

    # Guards: a killed watch frees its lock, whatever killed it.
    def test_a_killed_watch_reads_gone(self):
        self.push()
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

    # Guards: GitHub answering in no known shape is read again, never a crash with no line.
    def test_an_answer_of_no_known_shape_is_read_again(self):
        real, odd = watch.gh, ["", "{}", '{"data": null}', '{"data": {"repository": null}}']
        self.runs = GREEN_RUN

        def gh(*args):
            if args[:2] == ("api", "graphql") and odd:
                return subprocess.CompletedProcess(args, 0, odd.pop(0), "")
            return real(*args)

        watch.gh = gh
        self.addCleanup(setattr, watch, "gh", real)
        self.assertEqual(watch.checks(SHA), (watch.PASSED, []))

    # Guards: a watch that fails says why, keeps no line, and reads gone.
    def test_a_failed_watch_says_why_and_reads_gone(self):
        self.push()
        self.addCleanup(setattr, watch, "report", watch.report)
        watch.report = lambda *a: 1 / 0
        with self.assertRaises(ZeroDivisionError):
            watch.run_watch(SHA, "05", "PANE", False)
        self.assertIn("ZeroDivisionError", open(watch.ERRORS).read())
        self.assertTrue(watch.gone(SHA))

    # Guards: 1100 watches again only a settled push whose watch is gone.
    def test_1100_starts_a_gone_watch_again_once_settled(self):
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

    def test_a_red_is_typed_into_the_pushing_session_s_pane(self):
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

    # Guards: a red its writer never hears. On 27 November, b2c3d4e5's red on
    # session 21's unfinished file reached session 02 alone, which pushed.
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
            "- shop-console, Types: src/routes/undo-email.tsx(22,38): error TS2345: no "
            f"Each is in a file you wrote: {THEIR_FILE}. "))
        self.assertNotIn("host, Tests", theirs)
        self.assertNotIn(watch.ROUTE, theirs)
        # The pushing session hears its own red, and who heard the other.
        self.assertIn("- host, Tests: Error: a result file read empty ", mine)
        self.assertNotIn("undo-email", mine)
        self.assertIn(watch.ROUTE, mine)
        self.assertTrue(mine.endswith("Session 21 wrote the other reds' files, and was told."))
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
        self.assertIn("- shop-console, Types: src/routes/undo-email.tsx(22,38)", self.typed[0][1])
        self.assertIn(watch.ROUTE, self.typed[0][1])

    # Guards: one red on two sessions' files, heard by neither. On 27 November, c3d4e5f6's
    # Lint named files of sessions 21 and 24, and reached session 04 alone, which pushed.
    def test_a_red_on_two_sessions_files_is_typed_into_each_with_its_own(self):
        looks = "code/shop-console/frontend/looks/read-looks.ts"
        save = "code/shop-console/frontend/src/routes/_app/settings/-company/company-save.ts"
        self.jobs = {"jobs": [{"name": "shop-console", "steps": [{"name": "Lint", "conclusion": "failure"}]}]}
        self.log = ("shop-console\tLint\t2026-11-27T22:14:00Z looks/read-looks.ts format\n"
                    "shop-console\tLint\t2026-11-27T22:14:01Z src/routes/_app/settings/-company/company-save.ts format\n"
                    "shop-console\tLint\t2026-11-27T22:14:01Z [ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL] lint\n"
                    "shop-console\tLint\t##[error]exit 1\n")
        self.files = [looks, save]
        self.whose, self.sits = {looks: "21", save: "24"}, {"21": "pane-21", "24": "pane-24"}
        watch.main([SHA, "04", "pane-9", "code"])
        typed = dict(self.typed)
        self.assertEqual(sorted(typed), ["pane-21", "pane-24", "pane-9"])
        red = "- shop-console, Lint: [ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL] lint"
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
        self.assertTrue(typed["pane-9"].endswith("Session 21 wrote the other reds' files, and was told."))

    # Guards: a red GitHub's list never shows. On 2 December, a1b2c3d4 failed at 12:00,
    # and the list by commit named no run of it, so its watch waited on.
    def test_a_push_githubs_list_misses_is_read_from_its_commit(self):
        self.addCleanup(setattr, watch, "WAIT", watch.WAIT)
        watch.WAIT, watch.EVERY = 0, 1
        # Beside its run: another app's suite, queued for good, and a newer run no push started.
        self.beside = [{"status": "QUEUED", "conclusion": None, "workflowRun": None},
                       {"status": "COMPLETED", "conclusion": "SUCCESS", "workflowRun": {
                           "databaseId": 9, "url": "https://github.invalid/9", "event": "workflow_dispatch"}}]
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertIn("your push: GitHub's checks failed: https://github.invalid/7", self.typed[0][1])
        # No run on the commit: said so once the wait ends.
        self.typed, self.runs = [], []
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertIn("GitHub started no check on it within 0 minutes.", self.typed[0][1])

    # Guards: a red hidden behind one failed read. On 26 November, d4e5f6a7's
    # watch ended "not read" on one lost connection, though GitHub went on.
    def test_a_failed_read_is_read_again_until_the_wait_ends(self):
        self.blips = 2
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertIn("your push: GitHub's checks failed: https://github.invalid/7", self.typed[0][1])
        # Reads that never come back: the wait ends, then "not read" is typed.
        self.blips, self.typed = 10 ** 6, []
        self.addCleanup(setattr, watch, "WAIT", watch.WAIT)
        watch.WAIT, watch.EVERY = 0, 1
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(self.typed, [("pane-9", "My push watcher reports on 1a2b3c4d, your push: "
                                                 "GitHub's checks were not read: error connecting to api.github.com")])

    # Guards: GitHub's green left undeployed before the first launch opens.
    def test_a_green_on_code_says_to_deploy_while_the_staging_is_not_open(self):
        self.runs = GREEN_RUN
        watch.main([SHA, "11", "pane-9", "code"])
        self.assertEqual(self.typed, [("pane-9", "My push watcher reports on 1a2b3c4d, your push: "
                                                 f"{watch.PASSED} {watch.DEPLOY}")])
        self.typed.clear()
        watch.main([SHA, "11", "pane-9", "no-code"])
        self.assertEqual(self.typed, [])
        self.assertIn("· not typed · GitHub's checks successfully passed.", self.kept())

    # Guards: a session told to deploy without my word once the staging is open.
    def test_the_staging_reads_open_as_its_target_says(self):
        watch.staging_open = Watch.real_open  # the real one, which setUp stood in for
        self.assertTrue(watch.staging_open())  # no targets.ts: a deploy takes my word
        os.makedirs(os.path.join(self.root, "code", "checks"))
        for open_, said in (("false", False), ("true", True)):
            with open(os.path.join(self.root, watch.TARGETS), "w") as f:
                f.write(f"export const firstLaunch = {{ open: {open_} }};\n"
                        "export const isOpen = (t) => t.open !== false;\n")
            self.assertEqual(watch.staging_open(), said)


Watch.real_open = staticmethod(watch.staging_open)

if __name__ == "__main__":
    unittest.main()
