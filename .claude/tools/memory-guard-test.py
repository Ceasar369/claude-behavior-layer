#!/usr/bin/env python3
"""memory-guard-test.py — proves the memory guard's fence, that a frozen row keeps its Thaw, and that an
app of mine is never lowered.

The fence tells Claude Code's own grep and find from a stray session. In a
session's shell, grep runs Claude Code's own program file under the name
ugrep, find under bfs. At 20:04, 20:13 and 20:15 on 25 November the fence
took each for a stray session and ended them, five sessions' commands with
them.

Nothing here touches a program of mine: the fence reads a made-up process
table, its signals kept, never sent, and the rest freeze, thaw and watch
only sleeps this test starts.

  python3 .claude/tools/tool-tests.py run .claude/tools/memory-guard-test.py
"""

import collections
import importlib.util
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))

spec = importlib.util.spec_from_file_location("memory_guard", os.path.join(HERE, "memory-guard.py"))
mg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mg)

VERSION = "/Users/me/.local/share/claude/versions/2.1.332"
UGREP = ["ugrep", "-G", "--ignore-files", "--hidden", "-I", "^# fail"]


def row(ppid: int, name: str, path: str, start: int) -> tuple:
    return (ppid, os.getuid(), name, 30 * 2**20, path, start, 0, 0)


def table(argvs: list) -> tuple:
    """One pane's session per command, 102, 202, 302 and on, each running
    one Claude program under its Bash tool's shell, with the command line
    given. Returns the table and each program's command line."""
    t = {1: row(0, "launchd", "/sbin/launchd", 1)}
    argv = {}
    for i, words in enumerate(argvs):
        base = 100 * (i + 1)
        t[base] = row(1, "login", "/usr/bin/login", base)
        t[base + 1] = row(base, "zsh", "/bin/zsh", base + 1)
        t[base + 2] = row(base + 1, "2.1.332", VERSION, base + 2)
        t[base + 10] = row(base + 2, "bash", "/bin/bash", base + 10)
        t[base + 20] = row(base + 10, "2.1.332", VERSION, base + 20)
        argv[base + 20] = words
    return t, argv


def priority(pid: int) -> int:
    return int(subprocess.run(["/bin/ps", "-o", "pri=", "-p", str(pid)], capture_output=True, text=True).stdout)


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="memory-guard-test-")
        self.st = mg.Store(self.folder)

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)


class TheFenceKnowsClaudeCodesOwnTools(Folder):
    def fenced(self, argvs: list) -> list:
        g = mg.Guard(2.0, False, self.st)
        t, argv = table(argvs)
        g.last = {"table": t}
        sent = []
        g.sig = lambda pid, sig, start: sent.append((pid, sig)) or True
        real = mg.environment
        mg.environment = lambda p: (argv.get(p, []), {})
        try:
            g.fence(100.0)
        finally:
            mg.environment = real
        return sent

    # Guards: the 25 November fence that ended five sessions' grep commands as stray sessions.
    def test_four_sessions_piping_into_grep_lose_nothing(self):
        # grep, find and rg under a shell, by any path: none is a stray.
        t, argv = table([UGREP, ["bfs", "-S", "dfs", "."], ["rg", "x"], ["/usr/local/bin/ugrep", "y"]])
        self.assertEqual(mg.strays(t, lambda p: {}, lambda p: argv.get(p, [])), {})
        self.assertEqual(self.fenced([UGREP] * (mg.STRAYS + 1)), [])
        self.assertEqual(self.st.findings(), [], "no finding, no notice")
        print(f"kept: {mg.STRAYS + 1} sessions' grep, as at 20:04 on 25 November")

    # Guards: the fence no longer ending stray Claude sessions past its cap.
    def test_four_stray_sessions_are_still_ended(self):
        sent = self.fenced([["claude", "-p", "x"]] * (mg.STRAYS + 1))
        killed = {p for p, s in sent if s == signal.SIGKILL}
        self.assertEqual(killed, {100 * (i + 1) + 20 for i in range(mg.STRAYS + 1)})
        print(f"ended: {mg.STRAYS + 1} stray Claude sessions past the cap of {mg.STRAYS}")


# A made-up session's Claude program, in the guard's table alone.
SESSION = 4_000_001
FAKE = {SESSION: row(1, "2.1.332", VERSION, 1)}


class ASleepOfMine(Folder):
    """A guard watching sleeps this test starts. The first is a made-up session's program; each the guard sees
    under the parent, name and file given, in a table of its own."""

    def setUp(self):
        super().setUp()
        self.g = mg.Guard(2.0, False, self.st)
        self.g.last = {"table": dict(FAKE), "pids": {}}
        self.sleeps = []
        self.tid = self.program("sleep 120", "A", SESSION)
        self.base = priority(self.tid[0])       # 31, or 20 under the test turn's utility class

    def program(self, what: str, cls: str = "C", up: int = 1, name: str = "", path: str = "") -> tuple:
        p = subprocess.Popen(["/bin/sleep", "120"])
        self.sleeps.append(p)
        real = mg.table()[p.pid]
        self.g.last["table"][p.pid] = (up, real[1], name or real[2], real[3], path or real[4], real[5], real[6], real[7])
        tid = (p.pid, real[5])
        self.g.last["pids"][tid] = [p.pid]
        self.g.meta[tid] = {"born": 0.0, "cls": cls, "claude": up if up == SESSION else 0, "session": None,
                            "what": what, "rose_since": None, "root": p.pid, "rstart": real[5], "kept": False}
        return tid

    def tearDown(self):
        for p in self.sleeps:
            p.kill()
            p.wait()
        super().tearDown()

    def busy(self, now: float, cores: float, tid: tuple = None) -> None:
        """A tree, the first sleep's by default, used `cores` cores each second of the last 60."""
        self.g.cpu[tid or self.tid] = collections.deque((now - 59 + i, int(cores * 1e9)) for i in range(60))


class ASlowRowStaysToBePressed(ASleepOfMine):
    def opened(self, now: float) -> str:
        self.busy(now, 3.0)
        fid = "burst-%s-%s" % self.tid
        self.g.burst(self.tid, now, fid, 300.0)
        return fid

    def calm(self, now: float) -> None:
        self.g.cpu[self.tid] = collections.deque([(now - 60, 1)])

    # Guards: a program frozen for good, its row and Thaw button closed.
    def test_a_row_frozen_by_its_button_keeps_its_thaw(self):
        fid = self.opened(1000.0)
        self.assertEqual(mg.press(self.st, fid, "freeze"), "froze 1 programs")
        self.g.holds = self.st.frozen()
        self.calm(1001.0)
        for later in (1001.0, 1001.0 + mg.CALM_SECS, 1001.0 + 3 * mg.CALM_SECS):
            self.g.settle(later)
        self.assertIn("thaw", [b["verb"] for b in self.st.findings()[0]["buttons"]])
        self.assertEqual(mg.press(self.st, fid, "thaw"), "thawed 1 programs")
        print("kept: a frozen row and its Thaw, 90 calm seconds on")


class AFullMacLowersOnlyMyCodingWork(ASleepOfMine):
    """The user's ruling, 25 November: limit it to Claude Code, iTerm2 and related coding work, not any app."""

    # Guards: an app of mine slowed to a crawl by the guard.
    def test_an_app_busiest_on_a_full_mac_is_left_alone(self):
        self.busy(1000.0, 0.5)
        app = self.program("Fake", name="Fake", path="/Applications/Fake.app/Contents/MacOS/Fake")
        self.busy(1000.0, 4.0, app)
        self.g.lower_busiest(1000.0)
        self.assertEqual(priority(app[0]), self.base, "my app runs at full speed")
        f, = self.st.findings()
        self.assertEqual(f["kind"], "spared")
        self.assertIn("Fake used the most, 4 cores. It is your app, so nothing was lowered.", f["line"])
        self.g.lower_busiest(1000.0)
        self.assertEqual(len(self.st.findings()), 1, "said once")
        print("left alone: a made-up app using 4 cores on a full Mac")


if __name__ == "__main__":
    unittest.main(verbosity=2)
