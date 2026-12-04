#!/usr/bin/env python3
"""Check chrome.py reads a profile's Playwright key as Chrome stores it.

  python3 .claude/tools/chrome-test.py [-v]
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chrome  # noqa: E402


class Key(unittest.TestCase):
    def kept(self, write):
        real = chrome.newest
        chrome.newest = lambda store, wanted=None: {chrome.KEY: write} if write else {}
        self.addCleanup(setattr, chrome, "newest", real)

    def test_a_latin1_value_reads_whole(self):
        self.kept((7, 1, b"\x01abc-123"))
        self.assertEqual(chrome.key("Profile 6"), "abc-123")

    def test_a_utf16_value_reads_whole(self):
        self.kept((7, 1, b"\x00" + "abc".encode("utf-16-le")))
        self.assertEqual(chrome.key("Profile 6"), "abc")

    # Guards: a deleted key, or none, reads as no key.
    def test_no_key_reads_empty(self):
        self.kept(None)
        self.assertEqual(chrome.key("Profile 6"), "")
        self.kept((7, 0, b""))
        self.assertEqual(chrome.key("Profile 6"), "")


if __name__ == "__main__":
    unittest.main()
