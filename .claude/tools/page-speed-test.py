#!/usr/bin/env python3
"""Check page-speed.py refuses a page failed, slow at every opening, or grown heavier, and no other, and opens a browser only where due."""

import importlib.util
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("page_speed_test", os.path.join(HERE, "page-speed.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def page(took: list, files: int = 40, memory: float = 4.0, elements: int = 2000) -> dict:
    return {"/a": {"at": "/a", "took": took, "weight": {"files": files, "MB of memory": memory, "elements": elements}}}


class Judged(unittest.TestCase):
    # Guards: a bug that happened: the Prototype tab took 27.8 seconds, and no check had seen it.
    def test_a_slow_page_and_a_heavier_one_are_refused_and_no_other(self):
        live = page([100])
        for now, code, said in (
                (page([27800, 9300, 3500]), 1, "Slow: /a took 27.8, 9.3, 3.5 seconds."),
                (page([1400, 200, 180]), 0, ""),
                (page([200, 200, 200], files=2223), 2, "Heavier: /a takes 2223 files, from 40."),
                (page([200, 200, 200], memory=9.0), 2, "Heavier: /a takes 9.0 MB of memory, from 4.0."),
                (page([200, 200, 200], files=42, elements=2040), 0, "")):
            with self.subTest(now=now):
                got, lines = tool.judged(now, live)
                self.assertEqual((got, lines[1:]), (code, [said] if said else []))


def answer(failed: bool = False, script: str = "a", files: int = 4) -> dict:
    return {"took": [2, 1, 1], "failed": failed, "scripts": [("", script)],
            "weight": {"files": files, "MB of files": 0.1, "elements": 100}}


class Checked(unittest.TestCase):
    # Guards: bugs that happened: one colour changed opened 17 pages in a browser, six minutes; a Screenshots tab that failed to draw.
    def test_a_browser_opens_only_the_pages_whose_script_changed_and_a_failed_page_needs_none(self):
        was = {"/a": answer(), "/b": answer()}
        for now, server, opened, code, said in (
                ({"/a": answer(), "/b": answer()}, False, [], 0, "No page's script changed: no browser opened."),
                ({"/a": answer(), "/b": answer(script="b")}, False, ["/b"], 0, "1 page opened in a browser"),
                ({"/a": answer(), "/b": answer()}, True, ["/a", "/b"], 0, "2 pages opened in a browser"),
                ({"/a": answer(failed=True), "/b": answer(script="b")}, False, [], 1, "Failed: /a does not draw."),
                ({"/a": answer(files=90), "/b": answer()}, False, [], 2, "Heavier: /a takes 90 files, from 4.")):
            with self.subTest(said=said):
                due = []

                def measured(root, port, runs, project, pages):
                    due[:] = pages
                    return {at: page([200])["/a"] for at in pages}
                with patch.object(tool, "asked", lambda root, port, project, now=now: was if root == "live" else now), \
                        patch.object(tool, "measured", measured), \
                        patch.object(tool, "read", lambda path: path.startswith("live").to_bytes() if server else b""):
                    got, lines = tool.checked(1105, "live")
                self.assertEqual((got, due), (code, opened), lines)
                self.assertIn(said, "\n".join(lines))

    # Guards: a page's data, its own key or an order's moment read as its script, so every page opens a browser again.
    def test_a_page_says_its_scripts_its_files_and_its_failure(self):
        drawn = ('<script type="application/json" id="data">{"at": 1}</script><script>go(\'c7055f8eba1e\'\'1795547145759\')</script>'
                 '<script src="/pages/a.js?v=1"></script><img alt="" src="/shot?a=1&amp;b=2"><a href="/library">Library</a>')
        self.assertEqual(tool.scripts(drawn), [("", "go()"), (' src="/pages/a.js?v=1"', "")])
        self.assertEqual([a or b for a, b in tool.LOADS.findall(drawn)], ["/pages/a.js?v=1", "/shot?a=1&amp;b=2"])
        self.assertTrue(tool.FAILED.search('<p class="note">This page failed to draw. The log holds'))
        self.assertFalse(tool.FAILED.search("<p>Session 05: the tab failed to draw.</p>"))


if __name__ == "__main__":
    unittest.main()
