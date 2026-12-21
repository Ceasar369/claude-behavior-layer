#!/usr/bin/env python3
"""serve-test.py — checks lib/serve.py's server: its watches, and the order its line serves."""

import http.client
import importlib.util
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import registry  # noqa: E402
import serve  # noqa: E402

# serve-test.py [NN]: the server runs on 12NN, NN else the session running it.
NN = sys.argv[1] if len(sys.argv) > 1 else registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "06"
PORT = 1100 + int(NN) + serve.ports.SHIFT

HEARD_PORT = PORT + 100
HEARD_SKILL = f"serve-test-heard-{NN}"
serve.HOLD = 2
# A page drawn off the queue, as the launch page is, whose key moves with
# no file written, as a pane opening moves it.
MOVES = ["a"]
# Each page a press reached.
PRESSED = []


def typed(path):
    if path != "/typed":
        return None
    worn = MOVES[0]
    return serve.Typing(lambda: f'<div id="watch" data-key="{worn}"></div>')


def serving(skill: str, port: int, render, **more) -> None:
    """A server on its own thread, up once its pid file is written."""
    threading.Thread(target=serve.run, args=(skill, port, render), kwargs=more, daemon=True).start()
    for _ in range(50):
        if os.path.exists(serve.pidfile(skill)):
            break
        time.sleep(0.1)


def asked_of_heard(path: str, headers: dict | None = None) -> http.client.HTTPConnection:
    """A GET sent to the watches' server, its answer not yet read."""
    c = http.client.HTTPConnection("127.0.0.1", HEARD_PORT, timeout=10)
    c.request("GET", path, headers=headers or {})
    return c


def get(path: str) -> str:
    return asked_of_heard(path).getresponse().read().decode()


class HeardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        serving(HEARD_SKILL, HEARD_PORT, lambda: '<div id="watch" data-key="k"></div>',
                recheck=1.5, route=typed, keyof=lambda p: MOVES[0] if p == "/typed" else None,
                take=lambda form, path: PRESSED.append(path) or "")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(os.path.dirname(serve.pidfile(HEARD_SKILL)), ignore_errors=True)

    # Guards: a page drawn off the queue reloading nonstop; every held watch breaking past
    # socket 1024, which select() refuses.
    def test_a_watch_holds_until_its_key_moves_on_any_socket(self):
        was = get("/typed").split('data-key="')[1].split('"')[0]
        threading.Thread(target=get, args=(f"/heard?path=/typed&key={was}",), daemon=True).start()
        time.sleep(0.2)
        MOVES[0] = "b"
        wears = get("/typed").split('data-key="')[1].split('"')[0]
        asked = time.time()
        told = get(f"/heard?path=/typed&key={wears}")
        # Told at once, it would reload nonstop.
        self.assertEqual((wears, told), ("b", "b"))
        self.assertGreaterEqual(time.time() - asked, 1)

        # A new socket takes the lowest free number: fill every one below 1100,
        # so both ends of the watch land past 1024.
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        resource.setrlimit(resource.RLIMIT_NOFILE, (max(soft, min(hard, 4096)), hard))
        filler = []
        try:
            while True:
                fd = os.open(os.devnull, os.O_RDONLY)
                if fd >= 1100:
                    os.close(fd)
                    break
                filler.append(fd)
            r = asked_of_heard("/heard?path=/&key=k").getresponse()
            # The page at / wears key k: its hold ends unchanged.
            self.assertEqual((r.status, r.read()), (200, b"k"))
        finally:
            for fd in filler:
                os.close(fd)

    # Guards: an AI inside its lock could press Launch, or my agree, on any page of mine; a second opinion
    # could not place its own verdicts on the wave it was asked about.
    def test_a_press_from_inside_an_outside_ais_lock_is_refused_but_its_signed_opinion_and_mine_go_through(self):
        spec = importlib.util.spec_from_file_location("outside_ai", os.path.join(ROOT, ".claude", "tools", "outside-ai.py"))
        outside = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(outside)
        by = serve.pressed_by
        with tempfile.TemporaryDirectory() as top:
            root = os.path.join(os.path.realpath(top), "project")
            may, never = os.path.join(root, "code", "prototypes", "package.json"), os.path.join(root, ".git", "config")
            for path in (may, never):
                os.makedirs(os.path.dirname(path))
                open(path, "w").close()
            with patch.object(outside, "ROOT", root), patch.object(outside, "HOME", os.path.dirname(root)):
                inside = outside.locked([])
            press = ["/usr/bin/curl", "-s", "-d", "act=launch"]
            at = f"http://127.0.0.1:{HEARD_PORT}/p/launch"
            with patch.object(by, "MAY", may), patch.object(by, "NEVER", never), \
                    subprocess.Popen([*inside, "/bin/sleep", "20"]) as runs:
                self.addCleanup(runs.kill)
                said = lambda *c: subprocess.run([*c, at], capture_output=True, text=True).stdout
                while runs.pid not in by.locked():
                    time.sleep(0.05)
                self.assertEqual(said(*inside, *press), by.WHY)
                # A program it left behind is inside all the same.
                self.assertEqual(said(*inside, "/usr/bin/nohup", *press), by.WHY)
                self.assertEqual(PRESSED, [])
                said(*press)
                self.assertEqual(PRESSED, ["/p/launch"])
                # By my phone's address: this Mac asking is refused, another machine is not.
                self.assertEqual(said(*press, "-H", "X-Forwarded-For: 127.0.0.1"), by.MINE)
                said(*press, "-H", "X-Forwarded-For: 100.64.0.9")
                self.assertEqual(len(PRESSED), 2)
                # Its own opinion on a session's wave, signed by its company's name, passes; signed as a session,
                # or any other press there, does not.
                wave = f"http://127.0.0.1:{HEARD_PORT}/p/clarify/35"
                opinion = lambda signed, act="propose": subprocess.run(
                    [*inside, "/usr/bin/curl", "-s", "--data-urlencode", f"act={act}", "--data-urlencode",
                     f"text=agree\nby: {signed}", wave], capture_output=True, text=True).stdout
                self.assertEqual(opinion("Codex"), "")
                self.assertEqual(PRESSED[2:], ["/p/clarify/35"])
                for refused in (opinion("02"), opinion("Codex\nby: 02"), opinion("Codex", "agree")):
                    self.assertEqual(refused, by.WHY)
                self.assertEqual(len(PRESSED), 3)
                runs.kill()


class TurnsTest(unittest.TestCase):
    def served(self, ranks: list, gives: float) -> list:
        """The order waiters of `ranks` are served in, behind one draw holding the line past `gives`."""
        turns, out, threads, serve.GIVES = serve.Turns(), [], [], gives

        def wait(n: int, rank: int) -> None:
            with turns.take(rank):
                out.append(n)
        with turns.take(serve.ACT):
            for n, rank in enumerate(ranks):
                threads.append(threading.Thread(target=wait, args=(n, rank)))
                threads[-1].start()
                time.sleep(0.02)
            time.sleep(0.2)
        for t in threads:
            t.join(5)
        self.assertEqual(turns.waiting, [])
        return out

    def tearDown(self):
        serve.GIVES = 1.0

    # Guards: a press, or a transcript's newest line, waiting behind a page I only read;
    # a page I read waiting forever behind busy ones; a page I opened waiting out every redraw in line.
    def test_a_press_goes_first_and_a_page_i_read_waits_no_longer_than_its_bound(self):
        self.assertEqual(self.served([serve.ACT, serve.READ, serve.OPEN, serve.PRESS], 10), [3, 2, 0, 1])
        self.assertEqual(self.served([serve.READ, serve.ACT, serve.ACT, serve.PRESS], 10), [3, 1, 2, 0])
        self.assertEqual(self.served([serve.READ, serve.ACT, serve.PRESS], 0.1), [2, 0, 1])


class BehindTest(unittest.TestCase):
    """A server whose own file was written after its pid file says so, by name, until it restarts."""

    def setUp(self):
        self.skill = f"serve-test-behind-{NN}"
        self.code = os.path.join(serve.SERVERS, self.skill, "code")
        os.makedirs(self.code, exist_ok=True)
        self.addCleanup(shutil.rmtree, os.path.dirname(self.code), ignore_errors=True)
        self.patterns = [os.path.join(self.code, "*.py")]

    def write(self, path, at):
        with open(path, "w") as f:
            f.write("x")
        os.utime(path, (at, at))

    def test_a_file_newer_than_its_start_is_named_until_it_restarts(self):
        now = time.time()
        self.assertEqual(serve.behind(self.skill, self.patterns), "")
        self.write(os.path.join(self.code, "page.py"), now - 60)
        self.write(serve.pidfile(self.skill), now - 30)
        self.assertEqual(serve.behind(self.skill, self.patterns), "")
        self.write(os.path.join(self.code, "page.py"), now)
        self.assertIn("page.py", serve.behind(self.skill, self.patterns))
        self.write(serve.pidfile(self.skill), now + 1)
        self.assertEqual(serve.behind(self.skill, self.patterns), "")


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
