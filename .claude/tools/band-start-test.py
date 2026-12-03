#!/usr/bin/env python3
"""Check band-start.py starts every dev script, passes no line itself, and ends as pnpm ended.

Each test makes a workspace of its own in a temporary folder. No server of
the project runs.

  python3 .claude/tools/band-start-test.py [-v]
"""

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
                f"s.loader.exec_module(m); sys.exit(m.run({root!r}))")
        out = open(log, "ab")
        self.addCleanup(out.close)
        return subprocess.Popen([sys.executable, "-c", code], stdout=out, stderr=out, start_new_session=True)

    def test_each_package_with_a_dev_script_is_named(self):
        root = self.workspace({"b": "echo b", "a": "echo a", "none": ""})
        self.assertEqual([os.path.basename(f) for f, _, _ in load().servers(root)], ["a", "b"])

    # Guards: each server writes the log itself, in its package's folder, its own bin first.
    def test_lines_reach_the_log(self):
        root = self.workspace({"a": "pwd; echo $PATH | cut -d: -f1", "b": "echo from-b >&2"})
        log = os.path.join(root, "log")
        self.assertEqual(self.start(root, log).wait(20), 0)
        said = open(log).read()
        self.assertIn("code/a\n", said)
        self.assertIn("code/a/node_modules/.bin", said)
        self.assertIn("from-b", said)

    def test_one_error_ends_them_all(self):
        root = self.workspace({"a": "exit 3", "b": "sleep 60"})
        began = time.time()
        self.assertEqual(self.start(root, os.path.join(root, "log")).wait(20), 1)
        self.assertLess(time.time() - began, 15)

    def test_a_server_ending_well_is_let_go(self):
        root = self.workspace({"a": "true", "b": "sleep 60"})
        p = self.start(root, os.path.join(root, "log"))
        time.sleep(3)
        self.assertIsNone(p.poll())
        p.send_signal(signal.SIGTERM)
        p.wait(20)

    # Guards: TERM reaches what a shell started under it, as a chained script does.
    def test_term_ends_what_a_script_started(self):
        root = self.workspace({"a": "true && sleep 61 && true"})
        p = self.start(root, os.path.join(root, "log"))
        time.sleep(1.5)
        p.send_signal(signal.SIGTERM)
        p.wait(20)
        time.sleep(0.5)
        left = subprocess.run(["ps", "-axo", "pid,pgid,command"], capture_output=True, text=True).stdout
        self.assertEqual([x for x in left.splitlines() if x.split()[1:2] == [str(p.pid)] and "sleep 61" in x], [])


if __name__ == "__main__":
    unittest.main()
