#!/usr/bin/env python3
"""Reason: data lost. Check my agenda's own tool never loses a wait: an item coming down, or renamed, hands its waits on."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "agenda.py")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import agenda  # noqa: E402

TOPIC = agenda.NAMES[0]
PHASE = agenda.PHASES[0] if agenda.PHASES else ""


class Waits(unittest.TestCase):
    """A made-up folder of three items: the roof waits on the walls, the walls on the ground."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="agenda-test-")
        self.addCleanup(shutil.rmtree, self.folder)
        self.tool("add", "Pour the ground", "--note", "What: Do, medium: pour the ground.")
        self.tool("add", "Raise the walls", "--after", "Pour the ground", "--note", "What: Do, medium: raise the walls.")
        self.tool("add", "Lay the roof", "--after", "Raise the walls", "--note", "What: Do, large: lay the roof.")

    def tool(self, verb: str, *args: str) -> str:
        extra = ["--topics", TOPIC] + (["--phase", PHASE] if PHASE else []) if verb == "add" else []
        r = subprocess.run([sys.executable, TOOL, "--dir", self.folder, verb, *args, *extra],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def waits(self) -> dict:
        items, broken = agenda.read(self.folder)
        self.assertEqual(broken, [])
        return {i: it["after"] for i, it in items.items()}

    # Guards: a wait lost when an item comes down or takes a new name.
    def test_a_wait_is_handed_on_when_an_item_comes_down_or_is_renamed(self):
        self.tool("rename", "Raise the walls", "Raise the frame")
        self.assertEqual(self.waits()["lay-the-roof"], ["raise-the-frame"])
        self.tool("down", "Raise the frame")
        self.assertEqual(self.waits(), {"pour-the-ground": [], "lay-the-roof": ["pour-the-ground"]})
        self.assertEqual(self.tool("check").strip(), "The agenda checks: nothing is broken.")


if __name__ == "__main__":
    unittest.main()
