#!/usr/bin/env python3
"""Check tools/push-run.py: a Mac not ready for its own checks spends no try."""
# Its green and red roads are walked in 8-ship-test.py, through the ship.

import importlib.util
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RUN = load("push_run", os.path.join(HERE, "push-run.py"))
SHIP = load("ship", os.path.join(os.path.dirname(HERE), "hooks", "8-ship.py"))


class NotReady(unittest.TestCase):
    # Guards: a Mac with Docker off read as a red, spending one of my word's three tries.
    def test_a_mac_not_ready_spends_no_try(self):
        root = tempfile.mkdtemp(prefix="push-run-")
        self.addCleanup(shutil.rmtree, root)
        self.addCleanup(setattr, SHIP.hook, "ROOT", SHIP.hook.ROOT)
        SHIP.hook.ROOT = root
        os.makedirs(os.path.join(root, os.path.dirname(SHIP.PROOF_FILE)))
        open(os.path.join(root, SHIP.PROOF_FILE), "w").close()

        def prove(sha, log):
            with open(log, "w") as f:
                f.write("Not ready: Docker never answered. Start it: python3 .claude/tools/docker-box.py up\n")
            return 3
        said = RUN.checked("1a2b3c4d5e", "", True, SHIP, prove)
        self.assertEqual(said, "1a2b3c4d, your push: this Mac's own checks were not ready. "
                               "Not ready: Docker never answered. Start it: python3 .claude/tools/docker-box.py up "
                               "Start it: the deploy's door then runs them itself.")
        self.assertEqual(SHIP.tries(), {})


if __name__ == "__main__":
    unittest.main()
