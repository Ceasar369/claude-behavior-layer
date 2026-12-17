#!/usr/bin/env python3
"""Check chrome-new-window, lib/sessions_window.py's one caller with no .py ending, opens each page behind mine."""

import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class ChromeNewWindow(unittest.TestCase):
    def run_it(self, running=True, **bodies):
        """What chrome-new-window ran, each program of BODIES a stand-in writing its own words down."""
        stubs = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", stubs], check=False))
        record = os.path.join(stubs, "ran")
        if running:
            os.symlink(f"this-mac-{os.getpid()}", os.path.join(stubs, "SingletonLock"))
        for name, body in bodies.items():
            path = os.path.join(stubs, name)
            with open(path, "w") as f:
                f.write(f'#!/bin/sh\necho "{name} $@" >> "{record}"\n{body}\n')
            os.chmod(path, 0o755)
        done = subprocess.run([os.path.join(HERE, "chrome-new-window"), "--profile-directory=Profile 6",
                               "chrome-extension://x/connect.html?a=b"], capture_output=True, text=True, timeout=20,
                              env={**os.environ, "PATH": f"{stubs}:/bin", "SESSIONS_WINDOW_FOLDER": stubs,
                                   "SESSIONS_WINDOW_BINARY": os.path.join(stubs, "chrome")})
        if not os.path.exists(record):
            self.fail(f"chrome-new-window ran nothing: {done.stderr.strip().splitlines()[-1:]}")
        with open(record) as f:
            return done.returncode, f.read()

    # Guards: Chrome started as a session's child, so it ended with that session.
    def test_a_chrome_not_running_is_started_by_macos_never_as_a_child(self):
        # open fails, so the script stops before it would start the real Chrome.
        code, ran = self.run_it(False, open="exit 1", osascript="echo noted", chrome="")
        self.assertEqual(code, 1)
        self.assertIn("open -g -a Google Chrome", ran)
        self.assertNotIn("\nchrome ", ran)

    # Guards: each session's page opening a window of its own, in front of what I was typing in.
    # Guards too: a name it calls, gone from lib/sessions_window.py, so no session's Chrome connected.
    def test_a_page_opens_behind_in_the_sessions_window_and_never_in_a_new_one(self):
        page = "chrome-extension://x/connect.html?a=b&background=true"
        code, ran = self.run_it(osascript="echo done", chrome="")
        self.assertEqual(code, 0)
        self.assertIn(f"manage.html#Profile%206 {page}", ran)
        self.assertNotIn("\nchrome ", ran)
        # Guards: Chrome's new tab took my front, with nothing handing it back.
        self.assertIn("com.google.Chrome 3", ran)
        self.assertLess(ran.index("com.google.Chrome 3"), ran.index(f"manage.html#Profile%206 {page}"))
        _, ran = self.run_it(osascript="echo no window", chrome="")
        self.assertIn(f"\nchrome --profile-directory=Profile 6 --open-in-background {page}", ran)
        self.assertNotIn("--new-window", ran)


if __name__ == "__main__":
    unittest.main()
