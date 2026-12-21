#!/usr/bin/env python3
"""Check band-start.py starts every dev script, passes no line itself, and keeps the band up past one failure."""

import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "band-start.py")


def load():
    spec = importlib.util.spec_from_file_location("band_start", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class BandStart(unittest.TestCase):
    def workspace(self, scripts: dict) -> str:
        """A workspace holding one package per script, by its name."""
        root = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", root], check=False))
        with open(os.path.join(root, "pnpm-workspace.yaml"), "w") as f:
            f.write("packages:\n  - code/*\n\nworkspaceConcurrency: 16\n")
        for name, script in scripts.items():
            folder = os.path.join(root, "code", name)
            os.makedirs(folder)
            with open(os.path.join(folder, "package.json"), "w") as f:
                json.dump({"name": name, "scripts": {"dev": script} if script else {}}, f)
        return root

    def start(self, root: str, log: str) -> subprocess.Popen:
        """The tool run on that workspace, as 1100 runs it: its log appended to, its own session."""
        code = ("import sys, importlib.util as u; "
                f"s=u.spec_from_file_location('b', {TOOL!r}); m=u.module_from_spec(s); "
                f"s.loader.exec_module(m); m.PAUSE = 0.3; sys.exit(m.run({root!r}))")
        out = open(log, "ab")
        self.addCleanup(out.close)
        return subprocess.Popen([sys.executable, "-c", code], stdout=out, stderr=out, start_new_session=True)

    # Guards: a package with a dev script left unstarted; each server writes the log itself,
    # in its package's folder, its own bin first.
    def test_each_dev_script_starts_and_its_lines_reach_the_log(self):
        root = self.workspace({"b": "echo b", "a": "echo a", "none": ""})
        self.assertEqual([os.path.basename(f) for f, _, _ in load().servers(root)], ["a", "b"])
        root =self.workspace({"a": "pwd; echo $PATH | cut -d: -f1", "b": "echo from-b >&2"})
        log = os.path.join(root, "log")
        self.assertEqual(self.start(root, log).wait(20), 0)
        said = open(log).read()
        self.assertIn("code/a\n", said)
        self.assertIn("code/a/node_modules/.bin", said)
        self.assertIn("from-b", said)

    # Guards: one failing server taking the band down, its restarts past three, and 1100
    # never told its error line.
    def test_a_failed_server_is_restarted_alone_three_times_then_waits_red(self):
        root = self.workspace({"a": "echo x >> ../starts; echo loading >&2; echo 'Error: no such file' >&2; "
                                    "echo at main >&2; exit 3", "b": "sleep 60"})
        p = self.start(root, os.path.join(root, "log"))
        self.addCleanup(lambda: p.poll() is None and p.send_signal(signal.SIGTERM))
        failed, got = load().failed(root), {}
        for _ in range(60):
            time.sleep(0.25)
            if os.path.isfile(failed):
                with open(failed) as f:
                    got = json.load(f).get(os.path.join("code", "a"), {})
            if got.get("waits"):
                break
        self.assertEqual((got.get("tries"), got.get("waits"), got.get("line")), (3, True, "Error: no such file"))
        with open(os.path.join(root, "code", "starts")) as f:
            self.assertEqual(f.read(), "x\n" * 4)
        self.assertIsNone(p.poll())
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(20), 0)

        root = self.workspace({"a": "exit 3"})
        self.assertEqual(self.start(root, os.path.join(root, "log")).wait(20), 1)

    # Guards: a server ending well let go, and TERM reaching what a shell started under it,
    # as a chained script does.
    def test_it_ends_on_term(self):

        root = self.workspace({"a": "true", "b": "sleep 60"})
        p = self.start(root, os.path.join(root, "log"))
        time.sleep(3)
        self.assertIsNone(p.poll())
        p.send_signal(signal.SIGTERM)
        p.wait(20)

        root =self.workspace({"a": "true && sleep 61 && true"})
        p = self.start(root, os.path.join(root, "log"))
        time.sleep(1.5)
        p.send_signal(signal.SIGTERM)
        p.wait(20)
        time.sleep(0.5)
        left = subprocess.run(["ps", "-axo", "pid,pgid,command"], capture_output=True, text=True).stdout
        self.assertEqual([x for x in left.splitlines() if x.split()[1:2] == [str(p.pid)] and "sleep 61" in x], [])


if __name__ == "__main__":
    unittest.main()
