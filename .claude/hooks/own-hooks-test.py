#!/usr/bin/env python3
"""Check hooks/own-hooks.py runs every AfterShip hook side by side, each one's line joining in order."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("own_hooks", os.path.join(HERE, "own-hooks.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)


class AfterShip(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="own-hooks-")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def hook(self, name: str, body: str) -> dict:
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            f.write("import json, sys, time\nevent = json.load(sys.stdin)\n" + body)
        return {"file": path, "timeout": 5}

    def said(self, owns: list) -> tuple:
        out, began = io.StringIO(), time.monotonic()
        with contextlib.redirect_stdout(out):
            HOOK.after_ship(json.dumps({"hook_event_name": "AfterShip", "paths": ["x"]}), owns)
        return out.getvalue().splitlines(), time.monotonic() - began

    # Guards: one road's red, or its slowness, holding the next road's publish.
    def test_every_hook_runs_side_by_side_and_a_failure_ends_none(self):
        owns = [self.hook("slow.py", "time.sleep(1)\nsys.exit('boom')\n"),
                self.hook("fast.py", "time.sleep(1)\nprint('fast published', event['paths'][0])\n")]
        lines, took = self.said(owns)
        self.assertEqual(lines, [f"{owns[0]['file']} failed: boom", "fast published x"])
        self.assertLess(took, 1.9)

    # Guards: a hung publish holding the ship forever.
    def test_a_hook_past_its_timeout_is_stopped_and_named(self):
        owns = [{**self.hook("hung.py", "time.sleep(30)\n"), "timeout": 1},
                self.hook("next.py", "print('next')\n")]
        lines, took = self.said(owns)
        self.assertEqual(lines, [f"{owns[0]['file']} ran past 1 seconds, and was stopped.", "next"])
        self.assertLess(took, 5)


if __name__ == "__main__":
    unittest.main()
