#!/usr/bin/env python3
"""Check page-speed.py refuses a page slow at every opening, or grown heavier, and no other."""

import importlib.util
import os
import unittest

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


if __name__ == "__main__":
    unittest.main()
