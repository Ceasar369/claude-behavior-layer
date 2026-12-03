#!/usr/bin/env python3
"""Check Files on lib/trial.py's made-up folder: it lists, reads and sends
nothing outside a session's own folder.

  files-page-test.py
"""

import os
import sys
import unittest
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import page  # noqa: E402
import trial  # noqa: E402

files = page.tool("files-page")


class Drawn(unittest.TestCase):
    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)

    # Guards: a file outside a session's own folder listed, read or sent, so a secret gets out.
    def test_a_query_outside_a_session_folder_names_nothing(self):
        """Nor do /tree, /text and /raw list, read or send anything there."""
        self.w.put("10", "outside/ten.md", "Held by 10 alone.\n")
        there = os.path.realpath(os.path.join(self.w.work, "10", "outside", "ten.md"))
        for query in ("f=05/../../etc/passwd", "f=05/../10/outside/ten.md", f"f=05/{urllib.parse.quote(there)}",
                      "f=../x", "f=5/x", ""):
            self.assertEqual(files.named(query), "", query)
            self.assertIn('{"mark": "none"}', files.drawn(query))
        # A real file and folder, outside 05's own, reached by ".." or by its whole path.
        for rel in ("..", "../10/outside", os.path.dirname(there)):
            self.assertEqual(files.tree("05", rel), "", rel)
        for rel in ("../10/outside/ten.md", there):
            self.assertEqual(files.text("05", rel), '<p class="cut">This file is gone.</p>', rel)
        for rel in ("../10/outside/ten.md", "..%2F10%2Foutside%2Ften.md", there):
            self.assertIsNone(files.raw(f"/raw/05/{rel}"), rel)
        # Asked of 10, its own, each of the three answers it.
        self.assertIn("ten.md", files.tree("10", "outside"))
        self.assertIn("Held by 10 alone.", files.text("10", "outside/ten.md"))
        self.assertEqual(files.raw("/raw/10/outside/ten.md"), there)


if __name__ == "__main__":
    unittest.main()
