#!/usr/bin/env python3
"""Check 1100's restart gate: it refuses each fault it was grown for.

In a session, a restart whose gate is red leaves the server it would
replace as it was: 1100's own code, serving the made-up folder on that
session's port, 11NN. So does a file written that will not load. NN is
the first argument, else the session running it; outside any session the
two restart checks skip.

  sessions-dashboard-test.py [NN] [Test...]
  sessions-dashboard-test.py serve --port P    1100's code, serving lib/trial.py's made-up folder
  sessions-dashboard-test.py check             WatchTest's gate: its watched files load
  sessions-dashboard-test.py restart --port P  WatchTest's restart, through restart()
"""

import contextlib
import http.client
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("sessions_dashboard_test", os.path.join(HERE, "sessions-dashboard.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

import finish  # noqa: E402  lib/, on the path once the tool loads
import registry  # noqa: E402

# The session's number, as given or as running: the restart checks serve on its port.
NN = (next((a for a in sys.argv[1:] if re.fullmatch(r"\d{2}", a)), "")
      or registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "")
# Set to a folder, `serve` makes its made-up folder inside that one, which
# the test removes, so a server killed leaves nothing behind.
MADE_UP = "SESSIONS_DASHBOARD_TEST_MADE_UP"
# Set, the gate's own program, sessions-dashboard.py check, runs with
# GateTest's fault in memory: a transcript's task notice read against a
# table. SITE, put on PYTHONPATH from the test's folder, puts it there
# before the gate reads a line. One it cannot put in ends the gate red,
# saying so, which the check refuses as the wrong red.
FAULT = "SESSIONS_DASHBOARD_TEST_FAULT"
SITE = """import os, sys
if os.environ.get({fault!r}) and os.path.basename(sys.argv[0]) == "sessions-dashboard.py" and sys.argv[1:2] == ["check"]:
    try:
        sys.path.insert(0, {lib!r})
        import transcripts
        transcripts.USED = {{}}
    except BaseException as e:
        sys.exit(f"The fault could not be put in: {{e!r}}")
"""


class GateTest(unittest.TestCase):
    """The gate before every restart: it passes today's code, and refuses each fault it was grown for."""

    def twice_over(self, source: str) -> str:
        """What the gate's own read says of a made-up layer holding SOURCE: its refusal, or nothing."""
        with tempfile.TemporaryDirectory() as layer:
            os.mkdir(os.path.join(layer, "lib"))
            with open(os.path.join(layer, "lib", "made.py"), "w") as f:
                f.write(source)
            with patch.object(tool, "HERE", os.path.join(layer, "tools")):
                try:
                    tool.twice()
                except SyntaxError as e:
                    return str(e)
        return ""

    def refused(self) -> str:
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(Exception) as caught:
            tool.made_up()
        return str(caught.exception)

    # Guards: the restart gate no longer drawing a kind of page, so one that fails to draw reaches 1100 unrefused
    def test_the_made_up_folder_holds_every_kind_of_page_and_all_draw(self):
        drawn = tool.made_up()
        for kind in ("plan", "clarify", "explanation", "handover", "jury", "launch", "shots", "transcript", "walk"):
            self.assertTrue(any(path.startswith(f"made-up /p/{kind}/") for path in drawn), kind)
        self.assertIn("made-up /", drawn)

    # Guards: the restart gate no longer refusing a name bound twice
    def test_a_name_bound_twice_is_found_and_imports_and_keys_are_not(self):
        self.assertIn("binds USED twice, at lines 2 and 3",
                      self.twice_over("import re\nUSED = re.compile('x')\nUSED: dict = {}\n"))
        self.assertIn("binds a twice, at lines 1 and 2", self.twice_over("def a(): pass\ndef a(): pass\n"))
        self.assertEqual(self.twice_over("import urllib.error\nimport urllib.parse\nPATHS = {}\nPATHS['other'] = 1\n"), "")
        tool.twice()

    # Guards: the restart gate no longer refusing a draw that moves with the clock
    def test_a_draw_leaning_on_the_clock_is_refused(self):
        with patch.object(tool.views.plan_page, "quiet", side_effect=lambda m, held: int(time.time())):
            self.assertIn("draws differently once the clock moves", self.refused())

    # Guards: the 3 December restart refused because a real account had hit its weekly limit
    def test_a_real_account_past_its_limit_is_no_clock_moving(self):
        past = {"seven_day": {"used_percentage": 100, "resets_at": int(time.time()) + 4 * 86400}}
        with patch.object(finish, "limits", lambda account: past):
            self.assertIn("made-up /", tool.made_up())

    # Guards: the 25 November restart refused because a session wrote my agenda between the gate's two draws
    def test_the_made_up_agenda_draws_the_same_while_my_agenda_is_written(self):
        """On 25 November at 19:51:41 a session wrote my agenda between the
        gate's two draws of /agenda, and the restart was refused."""
        mine = tempfile.mkdtemp(prefix="agenda-")
        self.addCleanup(shutil.rmtree, mine, True)
        item = "# {}\n\nWaits on: nothing\nTopics: Behaviour\nPhase: 1\n\nWhat: A test item.\n"
        with open(os.path.join(mine, "a-first-item.md"), "w") as f:
            f.write(item.format("A first item"))
        world, read = tool.agenda.world, []

        def written():
            got = world()
            read.append(1)
            if len(read) == 1:
                with open(os.path.join(mine, "a-second-item.md"), "w") as f:
                    f.write(item.format("A second item"))
            return got

        with patch.object(tool.agenda, "FOLDER", mine), patch.object(tool.agenda, "world", written), \
                contextlib.redirect_stdout(io.StringIO()):
            drawn = tool.made_up()["made-up /agenda"]
        self.assertEqual(len(read), 2)
        self.assertIn("A first item", drawn)

    # Guards: the restart gate no longer refusing a draw that logs an error
    def test_a_draw_that_logs_an_error_is_refused(self):
        with patch.object(tool.transcript.transcripts, "USED", {}):
            self.assertIn("logged an error", self.refused())

    # Guards: the restart gate no longer refusing a page that takes a press it must refuse
    def test_a_press_that_is_not_refused_in_a_sentence_is_refused(self):
        for took in (lambda nn, form: "", lambda nn, form: {}["act"]):
            with patch.object(tool.views.jury.LIVE, "take", took):
                self.refused()

    # Guards: the restart gate no longer refusing a draw that starts a program
    def test_a_draw_that_starts_a_program_is_refused(self):
        was = tool.views.walk_list.LIVE.draw
        started = lambda nn: (subprocess.run(["/bin/ls"], capture_output=True), was(nn))[1]
        with patch.object(tool.views.walk_list.LIVE, "draw", started):
            self.assertIn("started a program", self.refused())

    # Guards: the restart gate no longer refusing a shared script that does not parse
    def test_a_shared_script_that_does_not_parse_is_refused(self):
        if not tool.node():
            self.skipTest("this Mac holds no Node")
        tool.parsed({})
        with tempfile.TemporaryDirectory() as folder, patch.object(tool.live, "SCRIPTS", folder):
            with open(os.path.join(folder, "broken.js"), "w") as f:
                f.write("(() => { const live = ; })();\n")
            with self.assertRaises(SyntaxError) as caught:
                tool.parsed({})
        self.assertIn("broken.js", str(caught.exception))


class RestartTest(unittest.TestCase):
    """Code that fails the gate never reaches 1100: restart() keeps the server it runs.

    restart() names its port and its pid file by this file's PORT and
    SKILL, so here they are this session's: 11NN, and the folder
    `serve --port 11NN` keeps its pid in. Nothing keeps the server, so a
    stop would show."""

    # Guards: restart() no longer refusing code that fails the gate, and stopping the running 1100 for it
    def test_a_red_gate_leaves_the_running_server_its_pid_its_port_and_its_answer(self):
        if not NN:
            self.skipTest("no session number given, so no port of its own to serve on")
        port = 1100 + int(NN) + tool.ports.SHIFT
        skill = f"{tool.SKILL}-{port % 100:02d}"
        self.assertFalse(tool.ports.answering(port), f"{port} already answers, so it is not this test's to serve on")
        folder = tempfile.mkdtemp(prefix="sessions-dashboard-test-")
        site = os.path.join(folder, "site")
        os.makedirs(site)
        # usercustomize, since Homebrew's Python finds its own packages through its sitecustomize.
        with open(os.path.join(site, "usercustomize.py"), "w") as f:
            f.write(SITE.format(fault=FAULT, lib=os.path.join(os.path.dirname(HERE), "lib")))
        started = tool.serve.start
        # Should the gate pass all the same, the code it starts serves the made-up folder too.
        made_up = lambda s, p, script: started(s, p, os.path.abspath(__file__))
        searched = os.pathsep.join(p for p in (site, os.environ.get("PYTHONPATH", "")) if p)
        try:
            with patch.dict(os.environ, {MADE_UP: folder}):
                self.assertEqual(started(skill, port, os.path.abspath(__file__)), "")
                before = (tool.serve.holder(port), tool.serve.kept(skill), tool.serve.healthy(port))
                began = time.time()
                with patch.dict(os.environ, {"PYTHONPATH": searched, FAULT: "1"}), \
                        patch.object(tool, "PORT", port), patch.object(tool, "SKILL", skill), \
                        patch.object(tool.serve, "start", made_up):
                    said = tool.restart()
                took = time.time() - began
                after = (tool.serve.holder(port), tool.serve.kept(skill), tool.serve.healthy(port))
            print(f"With its gate red, restart() took {took:.1f} s and said: {said} On {port}, before "
                  f"(listener, pid file, /health): {before}; after: {after}.", file=sys.stderr)
            self.assertTrue(before[0] and before[0] == before[1] and before[2], before)
            self.assertTrue(said.startswith("1100 kept its old code. The new code fails to draw:"), said)
            self.assertIn("logged an error", said)
            self.assertEqual(after, before)
        finally:
            # The port was free before, so whatever holds it now is this test's.
            tool.serve.stop(skill, port)
            for _ in range(50):
                if not tool.ports.answering(port):
                    break
                time.sleep(0.1)
            shutil.rmtree(folder, ignore_errors=True)


# Set to a folder, `serve` also watches its *.py as 1100 watches its own
# files, and answers /probe with probe.py's MARK, as loaded. Its `check`
# imports each file there, and its `restart` restarts this file's server.
WATCHED = "SESSIONS_DASHBOARD_TEST_WATCHED"


class WatchTest(unittest.TestCase):
    """A file written restarts the server on the new code. A file that will not load leaves it serving, and says so.

    The server is this file's `serve` on this session's port, watching a
    folder of the test's own, so no real file of 1100's is written."""

    def get(self, port: int, path: str) -> str:
        try:
            asked = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            asked.request("GET", path)
            return asked.getresponse().read().decode()
        except (OSError, http.client.HTTPException):
            return ""

    def status(self, port: int) -> str:
        """What sessions-dashboard.py status prints for `port`."""
        return subprocess.run([sys.executable, os.path.join(HERE, "sessions-dashboard.py"), "status", "--port",
                               str(port)], capture_output=True, text=True).stdout.strip()

    def until(self, fn):
        """fn()'s first truthy answer, and how long it took, else (None, seconds) once a minute
        shows it never comes."""
        began = time.time()
        while time.time() - began < 60:
            if got := fn():
                return got, time.time() - began
            time.sleep(0.1)
        return None, 60

    # Guards: 1100's watch no longer keeping the old code when new code will not load, nor saying so
    def test_a_file_written_restarts_it_and_one_that_will_not_load_leaves_it_serving(self):
        if not NN:
            self.skipTest("no session number given, so no port of its own to serve on")
        port = 1100 + int(NN) + tool.ports.SHIFT
        skill = f"{tool.SKILL}-{port % 100:02d}"
        self.assertFalse(tool.ports.answering(port), f"{port} already answers, so it is not this test's to serve on")
        folder = tempfile.mkdtemp(prefix="sessions-dashboard-watch-")
        probe = os.path.join(folder, "probe.py")
        with open(probe, "w") as f:
            f.write('MARK = "one"\n')
        try:
            with patch.dict(os.environ, {MADE_UP: folder, WATCHED: folder}):
                self.assertEqual(tool.serve.start(skill, port, os.path.abspath(__file__)), "")
            first = tool.serve.holder(port)
            self.assertEqual(self.get(port, "/probe"), "one")

            time.sleep(1.1)
            with open(probe, "w") as f:
                f.write('MARK = "two"\n')
            got, took = self.until(lambda: self.get(port, "/probe") == "two")
            second = tool.serve.holder(port)
            print(f"A file written: {port} served the new code in {took:.1f} s, pid {first} then {second}.",
                  file=sys.stderr)
            self.assertTrue(got, "the new code never served")
            self.assertNotEqual(second, first)

            time.sleep(1.1)
            with open(probe, "w") as f:
                f.write('MARK = "three\n')
            said, took = self.until(lambda: "kept its old code" in self.status(port) and self.status(port))
            print(f"A file that will not load: in {took:.1f} s status said: {said}", file=sys.stderr)
            self.assertTrue(said, "status never said the old code was kept")
            self.assertEqual((tool.serve.holder(port), self.get(port, "/probe")), (second, "two"))
            with open(tool.serve.logfile(skill)) as f:
                self.assertIn("kept its old code", f.read())

            time.sleep(1.1)
            with open(probe, "w") as f:
                f.write('MARK = "four"\n')
            got, _ = self.until(lambda: self.get(port, "/probe") == "four")
            self.assertTrue(got, "fixed code never served")
            self.assertNotIn("kept its old code", self.status(port))
        finally:
            tool.serve.stop(skill, port)
            for _ in range(50):
                if not tool.ports.answering(port):
                    break
                time.sleep(0.1)
            shutil.rmtree(folder, ignore_errors=True)


def watched(port: int) -> None:
    """The watch of WATCHED's folder, on PORT, and /probe answering its probe.py's MARK."""
    folder = os.environ[WATCHED]
    sys.path.insert(0, folder)
    import probe
    route = tool.route
    tool.route = lambda path: (probe.MARK.encode(), "text/plain") if path == "/probe" else route(path)
    threading.Thread(target=tool.watch, args=(port, os.path.abspath(__file__), [os.path.join(folder, "*.py")]),
                     daemon=True).start()


def loads() -> None:
    """WATCHED's every file, imported as a fresh server would: one that fails exits red, naming why."""
    folder = os.environ.get(WATCHED, "")
    sys.path.insert(0, folder)
    for f in sorted(os.listdir(folder)):
        if f.endswith(".py"):
            importlib.import_module(f[:-3])
    print("The watched files load.")


def serving(port: int) -> None:
    """1100's own code, its serve verb, on PORT over lib/trial.py's made-up folder. Watching, the
    test asks it only /probe, so it runs outside the made-up folder, which refuses the program a
    restart is."""
    sys.argv = [os.path.join(HERE, "sessions-dashboard.py"), "serve", "--port", str(port)]
    if os.environ.get(WATCHED):
        watched(port)
        tool.main()
        return
    tempfile.tempdir = os.environ.get(MADE_UP) or None
    with tool.trial.world():
        tool.main()


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        serving(int(sys.argv[sys.argv.index("--port") + 1]))
    elif sys.argv[1:2] == ["check"]:
        loads()
    elif sys.argv[1:2] == ["restart"]:
        print(tool.restart(int(sys.argv[sys.argv.index("--port") + 1]), os.path.abspath(__file__)))
    else:
        unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:] if a != NN])
